"""Referans maskeleme uygulamasi (yalniz stdlib, `re` yok). Kullanim: python experiments/ref.py selftest"""
import base64, hashlib, hmac, json, math, random, sys, unicodedata, urllib.parse, bisect

TYPES = ["TCKN", "TR_VKN", "DE_STEUER_ID", "ES_DNI", "ES_NIE", "JP_MY_NUMBER", "KR_RRN", "IN_AADHAAR", "IN_PAN",
         "IN_GSTIN", "US_SSN", "IBAN", "CREDIT_CARD", "EMAIL", "PHONE_E164", "SECRET_PREFIXED", "SECRET_ASSIGNED", "TERM"]
WEAK = {"TR_VKN", "IN_PAN", "JP_MY_NUMBER", "KR_RRN", "IN_AADHAAR", "US_SSN"}  # baglam ister (VKN/PAN: SPEC §4 + konsey tur-10); oneksiz telefon ayrica tier 1 eklenir
# Placeholder TYPE kodlari (SPEC §3.11 kumesi); L_MAX tablodan TURETILIR: `[[` + TYPE + `_` + 10 haneli id + `]]`
TYPE_CODE = {"TCKN": "NATID", "TR_VKN": "NATID", "DE_STEUER_ID": "NATID", "ES_DNI": "NATID", "ES_NIE": "NATID", "JP_MY_NUMBER": "NATID", "KR_RRN": "NATID",
             "IN_AADHAAR": "NATID", "IN_PAN": "NATID", "IN_GSTIN": "NATID", "IBAN": "IBAN", "CREDIT_CARD": "CARD", "EMAIL": "EMAIL", "PHONE_E164": "PHONE",
             "SECRET_PREFIXED": "SECRET", "SECRET_ASSIGNED": "SECRET", "TERM": "TERM", "US_SSN": "NATID"}
CODES = sorted(set(TYPE_CODE.values()) | {"TERM"})  # PERSON/ADDRESS rezerve (uretilmez, tabloda yok)
TYPE_MAX = max(map(len, CODES)); L_MAX = 2 + TYPE_MAX + 1 + 10 + 2
B32 = set("abcdefghijklmnopqrstuvwxyz234567")
# Rastgele gecme orani (baglamsiz, tek aday): verify.py D1 olcumu (SONUC.md D1, 200,000 rastgele dize/tur, seed 1000+)
P_RAND = {"TCKN": 0.00909, "DE_STEUER_ID": 0.00297, "CREDIT_CARD": 0.02903, "ES_DNI": 0.03851, "ES_NIE": 0.03886}
DENSITY_RULES = ("fixed30", "excess", "binom", "always")
AL = "abcdefghijklmnopqrstuvwxyz"; UP = AL.upper(); DG = "0123456789"
FOLD = ({c: c - 0xFEE0 for c in range(0xFF01, 0xFF5F)} | {0x966 + i: 48 + i for i in range(10)} | {0x30FC: 45, 0x2010: 45, 0x2011: 45, 0x2013: 45})  # SPEC §3.3: FF01-FF5E -> ASCII, Devanagari rakam, ayraclar -> '-'
SEP = " -\u00a0\u202f\u3000"  # SPEC §3.4 rakam-dizisi ayraclari; `.` (SEPD) ve zero-width (ZW, yok sayilir) da: SPEC §3.4
SEPD = SEP + "."; ZW = "\u200b\u200c\u200d\ufeff"
LOW = {c: c + 32 for c in range(65, 91)}
AN = set(AL + UP + DG); ID_ = AN | set("-_"); IDC = set(AL + DG + "_.-"); HEX = set("0123456789abcdef")

def an(c): return c.isascii() and c.isalnum()
def isal(c): return an(c) or c == "_"
def isdig(c): return "0" <= c <= "9"
def alld(d, n): return len(d) == n and all(isdig(c) for c in d)
def _d(s): return "".join(c for c in s.translate(FOLD) if c not in SEPD and c not in ZW)
def shan(s): return -sum(k / len(s) * math.log2(k / len(s)) for k in map(s.count, set(s))) if s else 0.0

# ---------------- dogrulayicilar (bicim + checksum; baglamsiz) ----------------
def luhn(d):
    t = 0
    for i, c in enumerate(reversed(d)):
        n = int(c) * (2 if i % 2 else 1)
        t += n - 9 if n > 9 else n
    return t % 10 == 0

def net_ok(d):
    n = len(d); p2, p3, p4 = int(d[:2]), int(d[:3]), int(d[:4])
    if d[0] == "4": return n in (13, 16, 19)
    if 51 <= p2 <= 55 or 2221 <= p4 <= 2720: return n == 16
    if p2 in (34, 37): return n == 15
    if p4 == 6011 or p2 == 65 or 644 <= p3 <= 649 or 3528 <= p4 <= 3589 or p2 == 62: return 16 <= n <= 19
    if 300 <= p3 <= 305 or p2 in (36, 38): return 14 <= n <= 19
    return (p2 in (60, 81, 82) or p3 == 508 or p4 == 9792) and n == 16

def card_ok(d): return 13 <= len(d) <= 19 and all(isdig(c) for c in d) and net_ok(d) and luhn(d)

def tckn_ok(d):
    if not alld(d, 11) or d[0] == "0": return False
    v = [int(c) for c in d]
    return (sum(v[0:9:2]) * 7 - sum(v[1:8:2])) % 10 == v[9] and sum(v[:10]) % 10 == v[10]

def vkn_ok(d):
    if not alld(d, 10): return False
    s = 0
    for i in range(9):
        t = (int(d[i]) + 9 - i) % 10
        r = t * 2 ** (9 - i) % 9
        s += 9 if t and r == 0 else r
    return (10 - s % 10) % 10 == int(d[9])

def steuer_ok(d):
    if not alld(d, 11) or d[0] == "0": return False
    cnt = {c: d[:10].count(c) for c in set(d[:10])}
    rep = [c for c, k in cnt.items() if k > 1]
    if len(rep) != 1 or cnt[rep[0]] > 3 or (cnt[rep[0]] == 3 and rep[0] * 3 in d[:10]): return False
    p = 10
    for c in d[:10]:
        p = 2 * ((int(c) + p) % 10 or 10) % 11
    return (11 - p) % 10 == int(d[10])

LET = "TRWAGMYFPDXBNJZSQVHLCKE"
def dni_ok(t): return len(t) == 9 and alld(t[:8], 8) and t[8] == LET[int(t[:8]) % 23]
def nie_ok(t): return len(t) == 9 and t[0] in "XYZ" and alld(t[1:8], 7) and t[8] == LET[int(str("XYZ".index(t[0])) + t[1:8]) % 23]

def jp_ok(d):
    if not alld(d, 12): return False
    r = sum(int(c) * w for c, w in zip(d, (6, 5, 4, 3, 2, 7, 6, 5, 4, 3, 2))) % 11
    return int(d[11]) == (0 if r <= 1 else 11 - r)

VD = ["0123456789", "1234067895", "2340178956", "3401289567", "4012395678", "5987604321", "6598710432", "7659821043", "8765932104", "9876543210"]
VP = ["0123456789", "1576283094", "5803796142", "8916043527", "9453126870", "4286573901", "2793806415", "7046913258"]
def verhoeff(d):
    c = 0
    for i, ch in enumerate(reversed(d)): c = int(VD[c][int(VP[i % 8][int(ch)])])
    return c == 0
def aadhaar_ok(d): return alld(d, 12) and d[0] in "23456789" and verhoeff(d)

def kr_ok(d):  # 2020 sonrasi checksum gecerli degil: yalniz tarih + G
    if not alld(d, 13) or d[6] not in "12345678": return False
    m, dd = int(d[2:4]), int(d[4:6])
    return 1 <= m <= 12 and 1 <= dd <= (31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)[m - 1]

def pan_ok(t): return len(t) == 10 and all(c in UP for c in t[:3]) and t[3] in "ABCFGHJLPT" and t[4] in UP and alld(t[5:9], 4) and t[9] in UP
B36 = DG + UP
def gstin_ok(t):
    if len(t) != 15 or not alld(t[:2], 2) or not all(c in UP for c in t[2:7]) or not alld(t[7:11], 4) or t[11] not in UP or t[12] not in B36[1:] or t[13] != "Z": return False
    s = 0
    for i, c in enumerate(t[:14]):
        p = B36.index(c) * (1 + i % 2); s += p // 36 + p % 36
    return B36[(36 - s % 36) % 36] == t[14]

IBANLEN = {x[:2]: int(x[2:]) for x in ("AD24 AE23 AL28 AT20 AZ28 BA20 BE16 BG22 BH22 BR29 BY28 CH21 CR22 CY28 CZ24 DE22 DJ27 DK18 DO28 EE20 EG29 ES24 FI18 FK18 FO18 FR27 GB22 GE22 GI23 GL18 "
           "GR27 GT28 HR21 HU28 IE22 IL23 IQ23 IS26 IT27 JO30 KW30 KZ20 LB28 LC32 LI21 LT20 LU20 LV21 LY25 MC27 MD24 ME22 MK19 MN20 MR27 MT31 MU30 NI28 NL18 NO15 OM23 PK24 "
           "PL28 PS29 PT25 QA29 RO24 RS22 RU33 SA24 SC31 SD18 SE24 SI19 SK24 SM27 SO23 ST25 SV28 TL23 TN24 TR26 UA29 VA22 VG24 XK20 YE30").split()}  # SPEC §4: ~80 ulke
def ssn_ok(a, g, s): return alld(a, 3) and alld(g, 2) and alld(s, 4) and a not in ("000", "666") and a[0] != "9" and g != "00" and s != "0000"  # SPEC §4: area/group/serial kurallari, checksum yok
def iban_ok(s):
    s = s.replace(" ", "")
    if not (s.isascii() and s.isalnum() and s == s.upper() and IBANLEN.get(s[:2]) == len(s) and alld(s[2:4], 2)): return False
    return int("".join(str(int(c, 36)) for c in s[4:] + s[:4])) % 97 == 1

LOC = set(AL + UP + DG + "._%+-"); DOM = set(AL + UP + DG + ".-")
def email_ok(s):
    l, _, d = s.partition("@")
    if not l or "@" in d or "." not in d or not all(c in LOC for c in l) or not all(c in DOM for c in d): return False
    tld = d.rsplit(".", 1)[1]
    return len(tld) >= 2 and tld.isalpha() and d[0] not in ".-" and d[-1] not in ".-" and ".." not in d

def phone_ok(s):
    s = s.translate(FOLD)
    d = s[1:].replace(" ", "").replace("-", "")
    return s[:1] == "+" and alld(d, len(d)) and d[:1] not in ("", "0") and 7 <= len(d) <= 15

def hexhash(v): return len(v) in (40, 64) and all(c in HEX for c in v.lower())
def uuid_ok(v): return len(v) == 36 and [len(p) for p in v.split("-")] == [8, 4, 4, 4, 12] and all(c in HEX or c == "-" for c in v.lower())

def pct_tmpl(v): return v == "%s" or (len(v) > 2 and v[0] == v[-1] == "%" and all(c.isalnum() or c == "_" for c in v[1:-1]))  # SPEC §3.8 `^%\w+%$` (+ yalin printf `%s`): yalniz degerin TAMAMI

def placeholder_like(v):
    l = v.lower().strip()
    if (v[:1] == "<" and v[-1:] == ">") or v[:2] in ("${", "{{") or (v[:1] == "$" and v[1:].replace("_", "a").isalnum()) or pct_tmpl(v): return True
    if len(set(l)) == 1 or l.startswith(("xxx", "***", "your_", "your-", "changeme", "change_me", "example")): return True
    return l in ("password", "null", "none", "undefined", "true", "false", "redacted", "secret") or "process.env" in l or "os.environ" in l or "getenv" in l

# ---------------- secret taramasi ----------------
class BudgetExceeded(ValueError): pass
def _spend(bud, n):  # SPEC §3.5: toplam validator isi <= 8 x govde byte'i; asim = 400
    if bud is not None:
        bud[0] -= n
        if bud[0] < 0: raise BudgetExceeded("validator is butcesi asildi")

HEXL = set("0123456789abcdef"); SU = set(UP + DG)
# SPEC §3.4/§3.5: 43 onek kurali = (onek literal'i, govde alfabesi, min govde, tam govde (0 = yok), Shannon tabani 2.0-3.0). AC-A: 43 + 5 (-----BEGIN eyJ :// Bearer Basic) + 16 base64 literal'i = 64
PFX = ([(p, ID_, 20, 0, 2.5) for p in ("sk-ant-api03-", "sk-ant-admin01-", "sk-ant-oat01-", "sk-proj-", "sk-svcacct-", "sk-admin-")] + [("sk-", AN, 32, 0, 2.5)] +
       [(p, AN, 30, 0, 2.5) for p in ("ghp_", "gho_", "ghu_", "ghs_", "ghr_")] + [("github_pat_", AN | {"_"}, 20, 0, 2.5)] +
       [(p, SU, 16, 16, 2.5) for p in ("AKIA", "ASIA", "ABIA", "ACCA")] + [("A3T", SU, 17, 17, 2.5)] +
       [(p, AN | {"-"}, 10, 0, 2.5) for p in ("xoxb-", "xoxp-", "xoxa-", "xoxr-", "xoxs-", "xapp-")] +
       [("hooks.slack.com/" + k + "/", AN | set("+/"), 20, 0, 2.5) for k in ("services", "workflows", "triggers")] +
       [("AIza", ID_, 35, 35, 2.5), ("glpat-", ID_, 20, 0, 2.5), ("glrt-", ID_, 20, 0, 2.5), ("npm_", AN, 36, 0, 2.5), ("hf_", AN, 30, 0, 2.5)] +
       [(p, AN, 20, 0, 2.5) for p in ("sk_live_", "rk_live_", "sk_test_", "rk_test_", "whsec_")] +
       [("sq0atp-", ID_, 22, 0, 2.5), ("SG.", ID_ | {"."}, 60, 0, 2.5), ("dop_v1_", HEXL, 64, 64, 2.0), ("shpat_", HEXL, 32, 32, 2.0),
        ("pypi-AgEIcHlwaS5vcmc", ID_, 50, 0, 2.5), ("discord.com/api/webhooks/", ID_ | {"/"}, 40, 0, 2.5)])
# SPEC §3.5: uzun (>= 6 char) onekte sol sinir ve kesin uzunluk aranmaz, onek + charset run >= 20; kisa onekte sol sinir + uzunluk araligi sart; yuruyus cap'leri: onek 512 B, DB-URL 256 B, JWT 8 KB, PEM 16 KB
def _b64lits():  # SPEC §3.4: 5 secret x 3 hizalama + PEM; her hizalamada YALNIZ literal'in tam belirledigi karakterler
    out = []
    for p in ("sk-ant-", "ghp_", "github_pat_", "AKIA", "xoxb-"):
        for s in (0, 1, 2): out.append((base64.b64encode(b"\0" * s + p.encode()).decode()[(8 * s + 5) // 6:8 * (s + len(p)) // 6], "B64:" + p))
    return out + [(base64.b64encode(b"-----BEGIN ").decode()[:14], "B64:PEM")]
B64LITS = _b64lits(); B64S = AN | set("+/-_")
PRI_R = {"PEM": 9, "DBURL": 8, "JWT": 6}  # SPEC §3.9 oncelik: PEM > DB-URL parolasi > onek secret (B64, Bearer/Basic dahil) > JWT > atama > checksum ID > email > context'li sinif > vault/terms
def rpri(rid): return PRI_R.get(rid, 7)

def scan_prefixed(t, bud=None): return [(a, b) for a, b, _ in scan_prefixed_rules(t, bud)]

def scan_prefixed_rules(t, bud=None, b64=True):  # [(bas, bit, kural_id)]; kural_id = onek literal'i | JWT | PEM | DBURL | Bearer | Basic | B64:<literal>
    out = []; n = len(t)
    for lit, cs, mn, ex, fl in PFX:
        i = t.find(lit)
        while i >= 0:
            _spend(bud, 1); b = i + len(lit); j = b; cap = min(n, b + 512)
            while j < cap and t[j] in cs: j += 1
            _spend(bud, j - b); body = t[b:j]
            if (len(lit) >= 6 or i == 0 or not isal(t[i - 1])) and len(body) >= mn and (not ex or (len(body) == ex and not (j < n and isal(t[j])))) and shan(body) >= fl:
                out.append((i, j, lit)); i = t.find(lit, j)  # basarili eslesme cursor'i ilerletir
            else: i = t.find(lit, i + 1)
    i = t.find("eyJ")  # JWT: baslik base64url -> JSON "alg"; yuruyus <= 8 KB
    while i >= 0:
        j = i; cap = min(n, i + 8192)
        while j < cap and (t[j] in ID_ or t[j] == "."): j += 1
        _spend(bud, j - i); p = t[i:j].split(".")
        if (i == 0 or not isal(t[i - 1])) and len(p) == 3 and len(p[1]) >= 6:
            try: ok = b'"alg"' in base64.urlsafe_b64decode(p[0] + "=" * (-len(p[0]) % 4))
            except ValueError: ok = False
            if ok: out.append((i, j, "JWT")); i = t.find("eyJ", j); continue
        i = t.find("eyJ", i + 1)
    i = t.find("-----BEGIN ")  # PEM ozel anahtar; END <= 16 KB
    while i >= 0:
        h = t.find("-----", i + 11)
        if h > 0 and t[i + 11:h].endswith("PRIVATE KEY"):
            k = t.find("-----END ", h + 5, i + 16384); m = t.find("-----", k + 9) if k > 0 else -1
            if m > 0: _spend(bud, m - i); out.append((i, m + 5, "PEM"))
        i = t.find("-----BEGIN ", i + 11)
    i = t.find("://")  # URL icindeki parola (yalniz parola span'i); yuruyus <= 256 B
    while i >= 0:
        j = i + 3; cap = min(n, i + 3 + 256)
        while j < cap and not t[j].isspace() and t[j] not in "/?#\"'`<>": j += 1
        _spend(bud, j - i); a = t[i + 3:j]; at = a.rfind("@")
        if at > 0 and ":" in a[:at]:
            c = a.index(":")
            if c < at - 1 and not placeholder_like(a[c + 1:at]): out.append((i + 4 + c, i + 3 + at, "DBURL"))
        i = t.find("://", i + 3)
    for lit in ("Bearer ", "bearer ", "Basic ", "basic "):
        i = t.find(lit)
        while i >= 0:
            b = i + len(lit); j = b; cap = min(n, b + 512)
            while j < cap and (t[j] in ID_ or t[j] in "._~+/="): j += 1
            _spend(bud, j - b); tok = t[b:j]
            if (i == 0 or not isal(t[i - 1])) and len(tok) >= 20 and not hexhash(tok) and any(map(isdig, tok)) and shan(tok) >= 3.0: out.append((b, j, lit.strip().capitalize()))
            i = t.find(lit, i + 1)
    if b64:  # SPEC §3.5: base64 literal hit'i -> cevredeki b64 run (<= 8 KB) decode, ic deger validator'dan gecerse TUM run
        for lit, rid in B64LITS:
            i = t.find(lit)
            while i >= 0:
                a = i; e = i + len(lit)
                while a > 0 and i - a < 8192 and t[a - 1] in B64S: a -= 1
                while e < n and e - a < 8192 and t[e] in B64S: e += 1
                while e < n and t[e] == "=" and e - a < 8192: e += 1
                _spend(bud, e - a)
                if e - a >= 24:
                    raw = t[a:e].replace("-", "+").replace("_", "/").rstrip("=")
                    try: dec = base64.b64decode(raw + "=" * (-len(raw) % 4), validate=True).decode("latin-1")
                    except ValueError: dec = ""
                    if dec and scan_prefixed_rules(dec, bud, False): out.append((a, e, rid)); i = t.find(lit, e); continue
                i = t.find(lit, i + 1)
    return out

KEY_RULES = ("spec", "old", "bare", "nonorm", "nosuffix", "narrow")  # narrow = spec + A grubu yalniz SON parca ise (SPEC §10-5 ADAYI: duz metindeki §3.8 kuralina da daraltma; SPEC degil); spec = SPEC §3.4/§3.8 tam kural (varsayilan: normalizasyon + _TOKEN/_KEY); nonorm / nosuffix = spec eksi o kural (OLCUM); old = eski ref kurali (token/auth/private/credential parcalari, `api`+`key` cifti); bare = old + cipli `key` parcasi
TRIG = {"pass", "passwd", "password", "pwd", "secret", "token", "key", "apikey", "auth", "credential", "credentials", "private"}  # old/bare: anahtar adi PARCALARI
PW = {"pass", "passwd", "password", "pwd"}  # old/bare: alfabetik-yalniz degere izin veren parcalar
BENIGN = {"id", "type", "name", "url", "uri", "version", "endpoint", "path", "file", "header", "expires", "expiry", "count", "limit", "length", "hash", "prefix", "field"}  # yalniz old/bare
LOCK = ("integrity", "sha1-", "sha256-", "sha512-", "checksum", "digest", "hash", "commit", "etag", "nonce", "resolved")  # yalniz old/bare
HASHCTX = ("integrity", "checksum", "digest", "hash", "commit", "rev", "etag", "nonce", "resolved")  # SPEC §3.8 (+ sha1-/sha256-/sha512- onekleri), kelime sinirli
LITB = ("api_key", "apikey", "private_key", "access_token", "auth_token", "credential")  # SPEC §3.4 AC-B, `passw pwd secret` disindakiler
ENVCS = set(UP + DG + "_")

def aval_ok(v, pw=True, line=""):  # OLD kural: SECRET_ASSIGNED degeri >=8, placeholder/hash/UUID degil (SPEC disi korumalar dahil)
    if len(v) < 8 or placeholder_like(v) or hexhash(v) or uuid_ok(v) or v.endswith(("(", ")", "]")): return False
    if ("://" in v and "@" not in v) or (v[0] == "[" and isinstance(ph_scan(v, 0), int)): return False
    if any(w in line for w in ("integrity", "sha1-", "sha256-", "sha512-")) or (len(v) == 32 and all(c in HEX for c in v.lower()) and any(w in line for w in LOCK)): return False
    return pw or not (v.isalpha() and (v.islower() or v.isupper()))

def words(s):  # ASCII alnum kelimeler
    out = set(); cur = ""
    for c in s + " ":
        if an(c): cur += c
        elif cur: out.add(cur); cur = ""
    return out

def tmpl_shape(v):  # SPEC §3.8 tam-bicim sablonlar: ^\$\{?[A-Za-z_]\w*\}?$  ^<[^>]+>$  ^\{\{.*\}\}$  ^%\w+%$  ^\*+$
    s = v[1:] if v[:1] == "$" else None
    if s is not None:
        s = s[1:] if s[:1] == "{" else s; s = s[:-1] if s[-1:] == "}" else s
        if s and (an(s[0]) and not isdig(s[0]) or s[0] == "_") and all(isal(c) for c in s): return True
    return ((v[:1] == "<" and v[-1:] == ">" and len(v) > 2 and ">" not in v[1:-1]) or (v[:2] == "{{" and v[-2:] == "}}" and len(v) >= 4) or
            (len(v) > 2 and v[0] == v[-1] == "%" and all(isal(c) for c in v[1:-1])) or set(v) == {"*"})

def seq_run(v): return len(v) > 1 and any(all(ord(v[i + 1]) - ord(v[i]) == d for i in range(len(v) - 1)) for d in (1, -1))

def aval_spec(v, grp="A", line=""):  # SPEC §3.8 deger kurallari. grp A (passw|pwd|secret|pass): >= 8, rastgelelik yok; grp B: >= 16 + rakam + Shannon >= 3.5 (yalniz-hex 3.0)
    n = len(v)
    if n < 8 or n > 150 or tmpl_shape(v) or v.startswith(("process.env.", "os.environ[")): return False
    if len(set(v)) == 1 or seq_run(v) or v.lower() in ("changeme", "password", "example") or uuid_ok(v): return False
    if any(w in HASHCTX for w in words(line.lower())) or any(p in line.lower() for p in ("sha1-", "sha256-", "sha512-")): return False
    if v[0] == "[" and isinstance(ph_scan(v, 0), int): return False  # SPEC §3.9: girdide zaten bulunan [[TYPE_id]]
    return grp == "A" or (n >= 16 and any(map(isdig, v)) and shan(v) >= (3.0 if all(c in HEX for c in v.lower()) else 3.5))

def name_parts(w, digits=True):  # tanimlayici -> kucuk harfli parcalar: `_ - .`, camelCase (digits=True: harf/rakam siniri da)
    out = []; cur = ""
    for i, c in enumerate(w):
        if c in "_-.":
            if cur: out.append(cur); cur = ""
            continue
        if cur:
            p = cur[-1]; nx = w[i + 1:i + 2]
            if (c.isupper() and (p.islower() or isdig(p))) or (c.isupper() and p.isupper() and nx.islower()) or (digits and isdig(c) != isdig(p)): out.append(cur); cur = ""
        cur += c
    return [x.lower() for x in out + ([cur] if cur else [])]

ALAST = {"pass", "passw", "passwd", "password", "passwords", "passwort", "pwd", "secret", "secrets"}  # SPEC §3.2 daraltma: A grubu yalniz eslesen parca key adinin SON parcasi ise
def spec_group(name, norm=True, suffix=True, narrow=False):  # SPEC §3.4/§3.8: "A" = `passw`|`pwd`|`secret` altdizisi veya tam parca `pass`; "B" = `api_key apikey private_key access_token auth_token credential` altdizisi veya BUYUK harfli env `_TOKEN`/`_KEY`
    ps = name_parts(name, False); low = "_".join(ps) if norm else name.lower()  # norm: `signingKey`/`x-api-key`/`accessToken` -> snake_case (SPEC §3.4); None = tetiklemez
    if "passw" in low or "pwd" in low or "secret" in low or "pass" in ps: return "A" if not narrow or (ps and ps[-1] in ALAST) else "B"  # narrow: son parca degilse deger B testinden gecmeli
    if any(k in low for k in LITB): return "B"
    k = len(name)
    while k and name[k - 1] in ENVCS: k -= 1
    return "B" if suffix and (k == 0 or name[k - 1] in ".-") and name[k:].endswith(("_TOKEN", "_KEY")) else None

def key_hit(ps, key_part):  # old/bare: son tetikleyici parcanin indeksi (yoksa -1); key_part=False: tek basina `key` yok, `api`+`key` ciftine izin
    hit = -1
    for x, p in enumerate(ps):
        if p in TRIG and (key_part or p != "key") or (not key_part and p == "key" and x and ps[x - 1] == "api"): hit = x
    return hit

def scan_assigned(t, lt, rule="spec"):
    if rule not in KEY_RULES: raise ValueError("key_rule: %r" % (rule,))
    out = []; n = len(t); i = 0; sp = rule in ("spec", "nonorm", "nosuffix", "narrow")
    while i < n:
        if not (an(t[i]) or t[i] in "_-."): i += 1; continue
        j = i
        while j < n and (an(t[j]) or t[j] in "_-."): j += 1
        name = t[i:j]; b = i; i = j
        if sp:
            g = spec_group(name, rule != "nonorm", rule != "nosuffix", rule == "narrow")
            if not g: continue
        else:
            ps = name_parts(name); h = key_hit(ps, rule == "bare")
            if h < 0 or any(w in BENIGN for w in ps[h + 1:]): continue
        k = j
        while k < n and t[k] in "\"'`]": k += 1
        while k < n and t[k] in " \t": k += 1
        if t.startswith((":=", "=>"), k): k += 2
        elif k < n and t[k] in "=:" and not t.startswith("==", k): k += 1
        else: continue
        while k < n and t[k] in " \t": k += 1
        if k >= n: continue
        q = t[k] if t[k] in "\"'`" else ""; k += bool(q)
        le = t.find("\n", k); le = n if le < 0 else le
        if q: e = t.find(q, k, le)
        else:
            e = k
            while e < n and not t[e].isspace() and t[e] not in "\"'`": e += 1
            while e > k and t[e - 1] in ",;": e -= 1
        line = lt[lt.rfind("\n", 0, b) + 1:le]
        if e > k and (aval_spec(t[k:e], g, line) if sp else aval_ok(t[k:e], bool(PW & set(ps)), line)): out.append((k, e))
    return out

# ---------------- baglam kapisi ----------------
def norm(s): return s.replace("İ", "i").replace("I", "i").replace("ı", "i").lower()
_C = {
    "TCKN": "tckn|tc kimlik|kimlik|t.c.|vatandaş|national id|identity|id number|ausweis|identidad|身分証|本人|주민|पहचान",
    "TR_VKN": "vkn|vergi no|vergi kimlik",  # SPEC §4 (zayif turler: SPEC listesi birebir; guclu turlerin listeleri yalniz eski yogunluk varyantlari icin)
    "DE_STEUER_ID": "steuer|idnr|tax id|tax number|vergi|impuesto|税|세금|कर",
    "ES_DNI": "dni|nif|nie|identidad|documento|identity|id number|kimlik|ausweis|身分|주민|पहचान",
    "CREDIT_CARD": "card|kart|kredi|karte|tarjeta|visa|mastercard|amex|cvv|payment|ödeme|zahlung|pago|カード|クレジット|支払|카드|결제|कार्ड|भुगतान",
    "JP_MY_NUMBER": "マイナンバー|個人番号|my number",
    "KR_RRN": "주민등록번호|주민번호|rrn",
    "IN_AADHAAR": "aadhaar|aadhar|आधार|uid",
    "PHONE_E164": "tel|telefon|cep|gsm|phone|cell|teléfono|móvil|電話|携帯|전화|휴대폰|연락처|mobile|मोबाइल|फोन",  # SPEC §4 ulusal mobil baglamlari (yerel listelerin birlesimi)
    "IN_PAN": "pan|पैन", "US_SSN": "ssn|social security"}  # SPEC §4
_C["ES_NIE"] = _C["ES_DNI"]  # §3.7: DNI/NIE ayni yogunluk + baglam kurali
CTXW = {k: tuple(norm(w) for w in v.split("|")) for k, v in _C.items()}

def _win(text, s, e):  # SPEC §3.6: [-64, +32] BAYT penceresi (UTF-8); pencereyi tasiran karakter alinmaz
    l = text[max(0, s - 64):s]; r = text[e:e + 32]
    if l.isascii() and r.isascii(): return l + text[s:e] + r  # sicak yol: bayt = karakter
    enc = lambda c: len(c.encode("utf-8", "surrogatepass"))
    a = s; b = 0
    while a > 0 and b + enc(text[a - 1]) <= 64: a -= 1; b += enc(text[a])
    z = e; b = 0
    while z < len(text) and b + enc(text[z]) <= 32: b += enc(text[z]); z += 1
    return text[a:z]

def has_ctx(text, s, e, ty):  # pencere [-64,+32] bayt, ASCII kelimeler sinirli, CJK/Devanagari birebir
    w = norm(_win(text, s, e))
    for k in CTXW[ty]:
        i = w.find(k)
        while i >= 0:
            if not k.isascii() or ((i == 0 or not an(w[i - 1])) and (i + len(k) == len(w) or not an(w[i + len(k)]))): return True
            i = w.find(k, i + 1)
    return False

# ---------------- aday gecisleri ----------------
def toks(f):
    out = []; i = 0; n = len(f)
    while i < n:
        if isal(f[i]):
            j = i + 1
            while j < n and isal(f[j]): j += 1
            out.append((i, j)); i = j
        else: i += 1
    return out

def iban_end(f, s):
    L = IBANLEN.get(f[s:s + 2]); n = len(f)
    if not L or not alld(f[s + 2:s + 4], 2): return None
    j = s; c = 0
    while j < n and c < L:
        if an(f[j]): c += 1; j += 1
        elif f[j] == " " and c % 4 == 0 and j + 1 < n and an(f[j + 1]): j += 1
        else: break
    return j if c == L and not (j < n and isal(f[j])) and iban_ok(f[s:j]) else None

def dtypes(d, sep):  # guclu checksum turleri
    L = len(d); r = []
    if L == 11:
        if not sep and tckn_ok(d): r.append("TCKN")
        if steuer_ok(d): r.append("DE_STEUER_ID")
    if 13 <= L <= 19 and card_ok(d): r.append("CREDIT_CARD")
    return r

def phone_nat(d):  # SPEC §4 ulusal mobil, yalniz DESEN (baglam ayri): TR 05xx (11), ES [67]x (9), JA 0[789]0 (11), KO 01x (10-11), IN [6-9]x (10). US: us_phones. DE: SPEC'te yok
    n = len(d)
    return (n == 11 and d[:2] == "05") or (n == 9 and d[0] in "67") or (n == 11 and d[:3] in ("070", "080", "090")) or (n in (10, 11) and d[:2] == "01") or (n == 10 and d[0] in "6789")

def us_phones(f):  # `(NXX) NXX-XXXX`, N = 2-9; [(bas, bit)]
    out = []; i = f.find("(")
    while i >= 0:
        a = f[i + 1:i + 4]
        if len(a) == 3 and alld(a, 3) and a[0] in "23456789" and f[i + 4:i + 5] == ")":
            k = i + 5 + (f[i + 5:i + 6] == " "); x = f[k:k + 3]
            if len(x) == 3 and alld(x, 3) and x[0] in "23456789" and f[k + 3:k + 4] == "-" and alld(f[k + 4:k + 8], 4) and not isal(f[k + 8:k + 9]): out.append((i, k + 8))
        i = f.find("(", i + 1)
    return out

def wtypes(d, sep):  # zayif / checksum'siz: baglam ister
    L = len(d); r = []
    if L == 10 and not sep and vkn_ok(d): r.append("TR_VKN")
    if L == 12: r += (["JP_MY_NUMBER"] if jp_ok(d) else []) + (["IN_AADHAAR"] if aadhaar_ok(d) else [])
    if L == 13 and kr_ok(d): r.append("KR_RRN")
    if phone_nat(d): r.append("PHONE_E164")
    return r

def binom_tail(k, n, p):  # P(X >= k), X ~ Bin(n, p)
    if k <= 0: return 1.0
    if k > n: return 0.0
    lp, lq, c = math.log(p), math.log1p(-p), math.lgamma(n + 1)
    return min(1.0, sum(math.exp(c - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq) for i in range(k, n + 1)))

def density_gated(rule, thr, runs_min, s, ty):  # True -> bu uzunluktaki `ty` adaylari yalniz baglamla maskelenir; s = [aday sayisi, {tur: gecen}]
    if rule == "always" or not s or s[0] < runs_min: return False
    n, k = s[0], s[1].get(ty, 0)
    if rule == "fixed30": return k / n < thr
    p = P_RAND[ty]
    if rule == "excess": return not (k >= 2 and k > 3 * p * n)  # gecen >= 2 ve oran > 3 x rastgele oran
    return not binom_tail(k, n, p) < 0.001  # binom

STAT = {}
HEXC = set("0123456789abcdefABCDEF"); B64C = AN | set("+/")  # base64 alfabesi; `=` yalniz run SONUNDAKI dolgu (_in_run pad)
RUNS = {"hex": 16, "b64": 24, "b64cs": None}  # SPEC §3.5: digit adayi hex run >= 16 / base64 run >= 24 icindeyse atlanir (None = kapali; yalniz OLCUM icin)
# SPEC §3.5 belge degerleri (tam eslesme): maskelenmez. Rakam-tabanli olanlar ayrac/fold atilmis biciminde de eslesir.
ALLOW = {"AKIAIOSFODNN7EXAMPLE", "ASIAIOSFODNN7EXAMPLE", "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
         "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"}
ALLOWD = {"12345678950", "123456789", "078051120", "4111111111111111", "4242424242424242", "4012888888881881", "4000056655665556", "5555555555554444", "5105105105105100",
          "5200828282828210", "2223003122003222", "378282246310005", "371449635398431", "378734493671000", "6011111111111117", "6011000990139424", "30569309025904", "38520000023237",
          "3530111333300000", "3566002020360505", "6200000000000005", "6759649826438453", "4917610000000000", "4000000000000002", "4000000000009995"}
EMAIL_DOM = {"example.com", "example.org", "example.net", "users.noreply.github.com"}
EMAIL_TLD = (".test", ".example", ".invalid", ".localhost"); EMAIL_LOC = {"noreply", "no-reply", "git"}

def _allowed(text, x):
    v = text[x[0]:x[1]]; ty = x[2]
    if ty == "TERM": return False
    if v in ALLOW: return True
    if ty in ("CREDIT_CARD", "TCKN", "US_SSN", "DE_STEUER_ID") and _d(v) in ALLOWD: return True
    if ty == "EMAIL":
        l, _, d = v.partition("@"); d = d.lower()
        return d in EMAIL_DOM or d.endswith(EMAIL_TLD) or l.lower() in EMAIL_LOC
    return False

def _open_spans(t):  # SPEC §3.5 acik materyal: ssh-rsa/ssh-ed25519 satiri, PUBLIC KEY / CERTIFICATE bloklari, pk_live_/pk_test_
    out = []
    for lit in ("ssh-rsa ", "ssh-ed25519 ", "pk_live_", "pk_test_"):
        i = t.find(lit)
        while i >= 0:
            j = i + len(lit)
            while j < len(t) and (an(t[j]) or t[j] in "+/=_"): j += 1
            out.append((i, j)); i = t.find(lit, j)
    for k in ("PUBLIC KEY", "CERTIFICATE"):
        i = t.find("-----BEGIN " + k + "-----")
        while i >= 0:
            j = t.find("-----END " + k + "-----", i); j = len(t) if j < 0 else j + 10 + len(k) + 5
            out.append((i, j)); i = t.find("-----BEGIN " + k + "-----", j)
    return out

def _ph_spans(t):  # girdide zaten bulunan [[TYPE_id]] (SPEC §3.9)
    out = []; i = t.find("[[")
    while i >= 0:
        k = ph_scan(t, i)
        if isinstance(k, int): out.append((i, i + k))
        i = t.find("[[", i + 1)
    return out

def _gap_ok(g): return bool(g) and sum(c in SEPD for c in g) <= 1 and all(c in SEPD or c in ZW for c in g)  # SPEC §3.4: tek ayrac + sinirsiz zero-width

def _in_run(f, s, e, cs, mn, pad=False):  # [s, e) mn'den uzun, cs alfabeli (zero-width yok sayilir) bir run'in STRICT icinde mi; aday ayrac/alfabe disi karakter iceriyorsa run icinde olamaz
    if any(c not in cs and c not in ZW for c in f[s:e]): return False
    a = s; n = len(f)
    while a > 0 and s - a < mn and (f[a - 1] in cs or f[a - 1] in ZW): a -= 1
    b = e
    while b < n and b - e < mn and (f[b] in cs or f[b] in ZW): b += 1
    if pad:
        while b < n and f[b] == "=" and b - e < mn: b += 1
    return (a < s or b > e) and b - a >= mn

def _nb_bad(f, s, e):  # SPEC §3.5: ondalik / us / 0x komsulugu, hex run >= 16, base64 run >= 24
    p = f[s - 1:s]; q = f[e:e + 1]
    if p == "+" or (p == "." and isdig(f[s - 2:s - 1])) or (q == "." and isdig(f[e + 1:e + 2])): return True
    if (p == "+" or p == "-") and f[s - 2:s - 1] in ("e", "E") and isdig(f[s - 3:s - 2]): return True
    if f[s - 2:s] in ("0x", "0X"): return True
    return bool((RUNS["hex"] and _in_run(f, s, e, HEXC, RUNS["hex"])) or (RUNS["b64"] and _in_run(f, s, e, RUNS["b64cs"] or B64C, RUNS["b64"], True)))

def _dwin(f, ts, fb=None):  # SPEC §3.4 rakam-dizisi penceleri: [(bas, bit, rakamlar, ayracli_mi)]; uzunluk 8-19; ayrac: bosluk - NBSP NNBSP U+3000 `.`; zero-width yok sayilir (rakamlar arasi ZW belirteci birlestirir)
    t2 = []
    for s, e in ts:
        w = f[s:e]; dg = w if (w.isdigit() and w.isascii()) else None
        if dg is not None and t2 and t2[-1][2] is not None and f[t2[-1][1]:s] and all(c in ZW for c in f[t2[-1][1]:s]): ps, _, pd = t2.pop(); t2.append((ps, e, pd + dg))
        else: t2.append((s, e, dg))
    runs = []; cur = []
    for s, e, dg in t2:
        if dg is not None and len(dg) <= 19:
            if cur and _gap_ok(f[cur[-1][1]:s]): cur.append((s, e, dg))
            else:
                if cur: runs.append(cur)
                cur = [(s, e, dg)]
        else:
            if cur: runs.append(cur)
            cur = []
    if cur: runs.append(cur)
    out = []
    for g in runs:
        for i in range(len(g)):
            d = ""; sep = False
            for j in range(i, min(len(g), i + 8)):
                if j > i: sep = sep or any(c in SEPD for c in f[g[j - 1][1]:g[j][0]])
                d += g[j][2]
                if len(d) > 19: break
                s0, e0 = g[i][0], g[j][1]
                if len(d) >= 8 and (fb is None or not any(fb[s0:e0])) and not _nb_bad(f, s0, e0): out.append((s0, e0, d, sep))
    return out

def _phone_cc(f):  # +CC telefon: [(bas, bit)]
    out = []; n = len(f); i = f.find("+")
    while i >= 0:
        j = i + 1; dg = 0; end = i
        while j < n:
            k = j
            while k < n and isdig(f[k]): k += 1
            if k == j or dg + k - j > 15: break
            dg += k - j; end = k; j = k
            if j + 1 < n and f[j] in " -" and isdig(f[j + 1]): j += 1
            else: break
        if (i == 0 or not an(f[i - 1])) and not (end < n and isal(f[end])) and phone_ok(f[i:end]): out.append((i, end))
        i = f.find("+", i + 1)
    return out

def _email_spans(text):
    out = []; n = len(text); i = text.find("@")
    while i >= 0:
        a = i; b = i + 1
        while a > 0 and text[a - 1] in LOC: a -= 1
        while b < n and text[b] in DOM: b += 1
        while b > i + 1 and text[b - 1] in ".-": b -= 1
        if email_ok(text[a:b]): out.append((a, b))
        i = text.find("@", i + 1)
    return out

def _cands(text, rule="always", thr=0.30, runs_min=8, key_rule="spec", terms=None, mode="TEXT", bud=None, key_name=None, narrow=True):
    """[(bas, bit, tur, oncelik, kural_id)]. mode: TEXT = tum dedektorler; STRONG = yalniz strong (baglamli/zayif sinif ve keyword-assignment yok). key_name: yapilandirilmis yaprak (SPEC §3.2)."""
    if rule not in DENSITY_RULES: raise ValueError("density_rule: %r" % (rule,))
    strong = mode == "STRONG"; f = text.translate(FOLD); n = len(text); ts = toks(f); fb = bytearray(n); c = []
    uu = []
    for s, e in ts:
        if e - s in (40, 64) and hexhash(f[s:e]): fb[s:e] = b"\1" * (e - s)
        uu = uu + [(s, e)] if uu and uu[-1][1] == s - 1 and f[s - 1] == "-" else [(s, e)]
        if len(uu) >= 5 and [x[1] - x[0] for x in uu[-5:]] == [8, 4, 4, 4, 12] and uuid_ok(f[uu[-5][0]:e]): fb[uu[-5][0]:e] = b"\1" * (e - uu[-5][0])
    for p in ("sha1-", "sha256-", "sha384-", "sha512-"):
        i = f.find(p)
        while i >= 0:
            j = i + len(p)
            while j < n and (an(f[j]) or f[j] in "+/="): j += 1
            fb[i:j] = b"\1" * (j - i); i = f.find(p, j)
    free = lambda s, e: not any(fb[s:e])
    add = lambda s, e, ty, pri, rid="": free(s, e) and c.append((s, e, ty, pri, rid or ty))
    st = {}; tc = []
    def stat(k, tys):  # k: aday sinifi (rakam uzunlugu | "dni" | "nie"); tys: bu adayin gectigi turler
        a = st.setdefault(k, [0, {}]); a[0] += 1
        for t in tys: a[1][t] = a[1].get(t, 0) + 1
    dcs = [x for x in _dwin(f, ts, fb)]
    for s, e, d, sep in dcs:
        if len(d) in (10, 11) or len(d) >= 13: stat(len(d), dtypes(d, sep))
    for s, e in ts:  # belirteç tabanlı türler
        t = f[s:e]; L = e - s
        if L == 9 and t[8] in UP and alld(t[:8], 8): stat("dni", ["ES_DNI"] * dni_ok(t)); dni_ok(t) and tc.append((s, e, "ES_DNI", "dni"))
        if L == 9 and t[0] in "XYZ" and t[8] in UP and alld(t[1:8], 7): stat("nie", ["ES_NIE"] * nie_ok(t)); nie_ok(t) and tc.append((s, e, "ES_NIE", "nie"))
        if not strong and L == 10 and pan_ok(t) and has_ctx(text, s, e, "IN_PAN"): add(s, e, "IN_PAN", 2)
        if L == 15 and gstin_ok(t): add(s, e, "IN_GSTIN", 4)
        if L >= 4 and (j := iban_end(f, s)): add(s, j, "IBAN", 4)
    gated = lambda k, ty: density_gated(rule, thr, runs_min, st.get(k), ty)
    for s, e, ty, k in tc:
        if not gated(k, ty) or (not strong and has_ctx(text, s, e, ty)): add(s, e, ty, 4)
    for s, e, d, sep in dcs:
        for ty in dtypes(d, sep):
            if not gated(len(d), ty) or (not strong and has_ctx(text, s, e, ty)): add(s, e, ty, 4)
        if not strong:
            for ty in wtypes(d, sep):
                if ty == "KR_RRN" and not (e - s == 14 and f[s + 6] == "-"): continue  # SPEC §4: tireli YYMMDD-G\d{6}
                if has_ctx(text, s, e, ty): add(s, e, ty, 2)
    if not strong:  # SSN: tireli 3-2-4 + area/group/serial + baglam
        for k in range(len(ts) - 2):
            (a, b), (a2, b2), (a3, b3) = ts[k:k + 3]
            if b - a == 3 and b2 - a2 == 2 and b3 - a3 == 4 and a2 == b + 1 and a3 == b2 + 1 and f[b] == "-" and f[b2] == "-" and ssn_ok(f[a:b], f[a2:b2], f[a3:b3]) and has_ctx(text, a, b3, "US_SSN"): add(a, b3, "US_SSN", 2)
    for a, b in _email_spans(text): add(a, b, "EMAIL", 3)
    for i, end in _phone_cc(f): add(i, end, "PHONE_E164", 3)
    if not strong:
        for s, e in us_phones(f):
            if has_ctx(text, s, e, "PHONE_E164"): add(s, e, "PHONE_E164", 2)
    for s, e, r in scan_prefixed_rules(text, bud): add(s, e, "SECRET_PREFIXED", rpri(r), r)
    if not strong:
        for s, e in scan_assigned(text, text.translate(LOW), key_rule): add(s, e, "SECRET_ASSIGNED", 5, "ASSIGNED")
    for s, e in term_spans(text, terms): c.append((s, e, "TERM", 1, "TERM"))
    if key_name and not strong:  # SPEC §3.2: yapilandirilmis yaprak: key adi (i) baglam kelimesi, (ii) atama anahtari (daraltilmis)
        pre = key_words(key_name) + ": "
        c += [(s - len(pre), e - len(pre), ty, p, r) for s, e, ty, p, r in _cands(pre + text, rule, thr, runs_min, key_rule, None, mode, bud) if s >= len(pre) and (not narrow or r != "ASSIGNED")]
        g = spec_group(key_name, narrow=narrow)
        if g and aval_spec(text, g, (key_name + " " + text).lower()): c.append((0, n, "SECRET_ASSIGNED", 5, "ASSIGNED"))
    STAT.clear(); STAT.update(st)  # verify.py: aday sinifi basina gecen sayisi (H1 gate (ii))
    om = _open_spans(text); ph = _ph_spans(text)
    return [x for x in c if not _allowed(text, x) and not any(x[0] < b and a < x[1] for a, b in om + ph)]

def tpri(ty): return {"SECRET_PREFIXED": 7, "SECRET_ASSIGNED": 5, "EMAIL": 3, "PHONE_E164": 3, "TERM": 1}.get(ty, 2 if ty in WEAK else 4)

def resolve(c):  # SPEC §3.9: (bas, -uzunluk, oncelik, kural_id) sirasi; tam kapsanan dusuk oncelikli atilir, kismi kesisimde BIRLESIM (tip = yuksek oncelikli)
    c = sorted(c, key=lambda x: (x[0], x[0] - x[1], -x[3], TYPES.index(x[2]) if x[2] in TYPES else len(TYPES), x[4] if len(x) > 4 else ""))
    out = []
    for s, e, ty, pri, *_ in c:
        if out and s < out[-1][1]:
            ps, pe, pt, pp = out[-1]
            if e <= pe and pri <= pp: continue
            out[-1] = (ps, max(pe, e), ty if pri > pp else pt, max(pp, pri))
        else: out.append((s, e, ty, pri))
    return [(s, e, ty) for s, e, ty, _ in out]

# ---------------- terms.txt (SPEC §8): mask literal + <= 8 varyant, allow = tam deger muafiyeti ----------------
NOLATIN = ((0xAC00, 0xD7AF), (0x4E00, 0x9FFF), (0x3040, 0x30FF), (0x0900, 0x097F))  # Hangul, Han, Kana, Devanagari: sinir aranmaz, >= 2 karakter
TR_UP = {ord("i"): "İ", ord("ı"): "I"}; TR_LOW = {ord("İ"): "i", ord("I"): "ı"}
def _noL(s): return any(a <= ord(c) <= b for c in s for a, b in NOLATIN)
def _ascii(s): return "".join(c for c in unicodedata.normalize("NFD", s.replace("ı", "i").replace("ß", "ss")) if not unicodedata.combining(c))
def term_variants(lit, lower="spec"):  # yazildigi gibi; BUYUK (TR + genel); kucuk harf (lower=True: hep; False: yok; "spec": yalniz COK KELIMELI terim, SPEC §8); ASCII katlama (+ DE: ae/oe/ue); en fazla 8, sirali tekil
    de = lit.translate({ord("ä"): "ae", ord("ö"): "oe", ord("ü"): "ue", ord("Ä"): "Ae", ord("Ö"): "Oe", ord("Ü"): "Ue"})
    lo = lower is True or (lower == "spec" and len(lit.split()) > 1)
    v = [lit, lit.translate(TR_UP).upper(), lit.upper()] + ([lit.translate(TR_LOW).lower(), lit.lower()] if lo else []) + [_ascii(lit), _ascii(de)] + ([_ascii(lit).lower()] if lo else [])
    return list(dict.fromkeys(x for x in v if x))[:8]

def term_spans(text, terms):
    if not terms: return []
    ms = terms.get("mask", ())
    if len(ms) > 512: raise ValueError("terms: > 512 satir")
    out = []
    for lit in ms:
        lat = not _noL(lit)
        if (lat and sum(c.isalpha() for c in lit) < 3) or (not lat and len(lit) < 2): raise ValueError("terms: cok kisa %r" % lit)
        for v in term_variants(lit, terms.get("lower", "spec")):
            i = text.find(v)
            while i >= 0:
                e = i + len(v)
                if not lat or ((i == 0 or not text[i - 1].isalnum()) and (e == len(text) or not text[e].isalnum())): out.append((i, e))
                i = text.find(v, i + 1)
    return sorted(set(out))

def _allow(sp, text, terms): return [x for x in sp if text[x[0]:x[1]] not in (terms or {}).get("allow", ())]

def detect(text, density_rule="always", density_threshold=0.30, density_min_runs=8, key_rule="spec", terms=None, mode="TEXT", bud=None):
    # density_rule="always": SPEC §3.7 (yogunluk kurali yok). Diger kurallar yalniz verify.py karsilastirmasi icindir.
    return _allow(resolve(_cands(text, density_rule, density_threshold, density_min_runs, key_rule, terms, mode, bud)), text, terms)

def merge_spans(sp):  # SPEC §3.9: kismi kesisimde BIRLESIM, tip = yuksek oncelik (tpri, sonra uzun)
    out = []
    for s, e, ty in sorted(set(sp), key=lambda x: (x[0], x[0] - x[1], TYPES.index(x[2]) if x[2] in TYPES else len(TYPES))):
        if out and s < out[-1][1]:
            ps, pe, pt = out[-1]; out[-1] = (ps, max(pe, e), pt if (tpri(pt), pe - ps) >= (tpri(ty), e - s) else ty)
        else: out.append((s, e, ty))
    return out

def key_words(k): return " ".join(name_parts(k, False))  # JSON anahtar adi -> baglam metni (`my_number`/`myNumber` -> `my number`)

def detect_leaf(value, key_name=None, narrow=True, **kw):
    """SPEC §3.2 yapilandirilmis yaprak: yaprağın kendi JSON anahtar adi (1) baglam kelimesi (`<anahtar>: ` oneki) ve (2) atama anahtari (§3.8; narrow=True: A grubu yalniz SON parca ise, aksi halde B testi; narrow=False = daraltmasiz, OLCUM)."""
    a = {k: kw.pop(k) for k in ("density_rule", "density_threshold", "density_min_runs", "key_rule", "terms", "mode", "bud") if k in kw}
    c = _cands(value, a.get("density_rule", "always"), a.get("density_threshold", .3), a.get("density_min_runs", 8), a.get("key_rule", "spec"), a.get("terms"), a.get("mode", "TEXT"), a.get("bud"), key_name, narrow)
    return _allow(resolve(c), value, a.get("terms"))

# ---------------- JSON kacisi: decode + ofset haritasi ----------------
JESC = {'"': '"', "\\": "\\", "/": "/", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}; HX = set("0123456789abcdefABCDEF")

def json_unescape(s):  # -> (decoded, om); om[i] = decoded[i]'nin HAM baslangic ofseti, om[len(decoded)] = len(s). Gecersiz kacis aynen kalir.
    out = []; om = []; i = 0; n = len(s)
    while i < n:
        om.append(i); c = s[i]
        if c == "\\" and i + 1 < n:
            d = s[i + 1]
            if d in JESC: out.append(JESC[d]); i += 2; continue
            if d == "u" and i + 6 <= n and set(s[i + 2:i + 6]) <= HX:
                u = int(s[i + 2:i + 6], 16); j = i + 6
                if 0xD800 <= u < 0xDC00 and s[j:j + 2] == "\\u" and j + 6 <= n and set(s[j + 2:j + 6]) <= HX and 0xDC00 <= int(s[j + 2:j + 6], 16) < 0xE000:
                    u = 0x10000 + ((u - 0xD800) << 10) + int(s[j + 2:j + 6], 16) - 0xDC00; j += 6  # surrogate cifti -> tek kod noktasi
                out.append(chr(u)); i = j; continue
        out.append(c); i += 1
    om.append(n)
    return "".join(out), om

def json_str_leaves(t):  # t = JSON metni -> string DEGERLERININ (anahtar degil) ham ic araliklari [(a, b)]; gecerli JSON degilse None (SPEC §3.2: duz metin olarak taranir)
    try: json.loads(t)
    except ValueError: return None
    out = []; i = 0; n = len(t)
    while i < n:
        if t[i] == '"':
            j = i + 1
            while j < n and t[j] != '"': j += 2 if t[j] == "\\" else 1
            k = j + 1
            while k < n and t[k] in " \t\r\n": k += 1
            if not (k < n and t[k] == ":"): out.append((i + 1, j))
            i = j + 1
        else: i += 1
    return out

def json_str_leaves_k(t):  # json_str_leaves + her degerin kendi JSON key adi (nesne uyesi degilse None); gecerli JSON degilse None
    try: json.loads(t)
    except ValueError: return None
    out = []; i = 0; n = len(t); key = None
    while i < n:
        if t[i] == '"':
            j = i + 1
            while j < n and t[j] != '"': j += 2 if t[j] == "\\" else 1
            k = j + 1
            while k < n and t[k] in " \t\r\n": k += 1
            if k < n and t[k] == ":": key = json_unescape(t[i + 1:j])[0]
            else: out.append((i + 1, j, key)); key = None
            i = j + 1
        else:
            if t[i] in "[{,": key = None
            i += 1
    return out

def _esc_t(raw, depth, merge, det, key=None):
    """raw -> (t, om, span'ler t ofsetlerinde: [(bas, bit, tur, deger, derinlik)]). deger = span'in KENDI katmaninda decode edilmis metni (HMAC + restore buna dayanir), derinlik = 0 dis, 1 ic JSON katmani.
    det(t, key) -> [(bas, bit, tur)] bir katmanin kendi taramasi; ic JSON katmaninda yaprak key adiyla cagrilir."""
    t, om = json_unescape(raw); sp = [(s, e, ty, t[s:e], 0) for s, e, ty in det(t, key)]
    lv = json_str_leaves_k(t) if depth > 1 and t.lstrip()[:1] in ("{", "[") else None
    inner = []
    for a, b, k in lv or ():
        _, om2, s2 = _esc_t(t[a:b], depth - 1, merge, det, k)
        inner += [(a + om2[x], a + om2[y], ty, v, d + 1) for x, y, ty, v, d in s2]
    if not lv: return t, om, sp
    if merge == "inner": return t, om, sorted([o for o in sp if not any(o[0] < x[1] and x[0] < o[1] for x in inner)] + inner)
    return t, om, [(s, e, ty, t[s:e], 0) for s, e, ty in merge_spans([x[:3] for x in sp + inner])]

def detect_escaped(raw, depth=2, merge="inner", **kw):
    """JSON-kacisli ham metin: decode -> detect; decode edilmis metin `{`/`[` ile basliyorsa (gecerli JSON) her string degeri re-entrant taranir (depth cap 2, ofset haritasi bilesimi); span'ler HAM ofsetlerde.
    merge='inner' (SPEC §3.2, varsayilan): ic yaprak span'iyle kesisen dis span atilir, kesismeyen korunur. merge='union' (eski; OLCUM): dis + ic birlesim, kismi kesisimde birlesim. Ic yaprak, kendi key adiyla taranir (detect_leaf)."""
    t, om, sp = _esc_t(raw, depth, merge, lambda x, k: detect_leaf(x, k, **kw) if k else detect(x, **kw))
    return [(om[a], om[b], ty) for a, b, ty, *_ in sp]

def vault_spans(text, vault, strategy="cap", cap=1024):
    """B3 vault geçişi (yalniz tarama; maskeleme degil). vault = {placeholder: deger}, ekleme sirasi = konuma gore. -> [(bas, bit)]
    'cap'  : ilk `cap` deger literal olarak aranir, kalani aranmaz (SPEC §3.10 bugunku hal).
    'hash' : SECRET/TERM disindaki rakam-dizisi degerleri normalize edilip sozlukte O(1) aranir (cap'siz; ayracli yazim dahil); kalan literal'ler cap'li.
    'hash+': 'hash' + 9-34 karakterlik alnum kimlikler (IBAN, DNI, NIE, GSTIN...) de sozlukte."""
    f = text.translate(FOLD); lit = []; dic = {}; out = set()
    for ph, v in vault.items():
        ty = ph[2:-2].rsplit("_", 1)[0]; nv = _d(v)
        if strategy != "cap" and ty not in ("SECRET", "TERM") and nv.isascii() and (nv.isdigit() or (strategy == "hash+" and nv.isalnum() and 9 <= len(nv) <= 34)): dic[nv] = ph
        else: lit.append(v)
    for v in lit[:cap]:
        i = text.find(v) if v else -1
        while i >= 0:
            e = i + len(v)
            if not (isal(v[0]) and i and isal(text[i - 1])) and not (isal(v[-1]) and e < len(text) and isal(text[e])): out.add((i, e))
            i = text.find(v, e)
    if dic:
        tk = [(s, e) for s, e in toks(f) if f[s:e].isalnum() and f[s:e].isascii() and (strategy == "hash+" or f[s:e].isdigit())]
        for i in range(len(tk)):
            d = ""
            for j in range(i, min(len(tk), i + 8)):
                if j > i and not (tk[j][0] == tk[j - 1][1] + 1 and f[tk[j][0] - 1] in SEP): break
                d += f[tk[j][0]:tk[j][1]]
                if len(d) > 34: break
                if d in dic: out.add((tk[i][0], tk[j][1]))
    return sorted(out)

VALIDATORS = {
    "TCKN": lambda s: tckn_ok(_d(s)), "TR_VKN": lambda s: vkn_ok(_d(s)), "DE_STEUER_ID": lambda s: steuer_ok(_d(s)),
    "ES_DNI": lambda s: dni_ok(s.translate(FOLD)), "ES_NIE": lambda s: nie_ok(s.translate(FOLD)), "JP_MY_NUMBER": lambda s: jp_ok(_d(s)),
    "KR_RRN": lambda s: kr_ok(_d(s)), "IN_AADHAAR": lambda s: aadhaar_ok(_d(s)), "IN_PAN": pan_ok, "IN_GSTIN": gstin_ok, "IBAN": iban_ok,
    "CREDIT_CARD": lambda s: card_ok(_d(s)), "EMAIL": email_ok, "PHONE_E164": phone_ok,
    "SECRET_PREFIXED": lambda s: any(a == 0 and b == len(s) for a, b in scan_prefixed(s)), "SECRET_ASSIGNED": lambda s: aval_spec(s, "A", ""), "US_SSN": lambda s: len(s.split("-")) == 3 and ssn_ok(*s.split("-"))}

# ---------------- maskeleme / geri yukleme ----------------
def ph_of(key, ty, v):  # SPEC §3.11: TYPE kodu + base32lower(HMAC-SHA256(k, TYPE || 0x00 || deger))[:10]
    c = TYPE_CODE.get(ty, ty)
    return "[[%s_%s]]" % (c, base64.b32encode(hmac.new(key, (c + "\0" + v).encode("utf-8", "surrogatepass"), hashlib.sha256).digest()).decode().lower()[:10])

def ph_scan(s, i):  # s[i]=='[' ; tam eslesme -> uzunluk, olasi onek -> "p", aksi None
    r = s[i:i + L_MAX]
    if len(r) == 1: return "p"
    b = r[2:]
    if r[1] != "[": return None
    if not b: return "p"
    if b[0] not in UP: return None
    res = None
    for tl in range(1, TYPE_MAX + 1):
        if len(b) <= tl: return res or ("p" if all(c in UP for c in b) else None)
        if b[tl - 1] not in UP: break
        if b[tl] != "_": continue
        h = b[tl + 1:tl + 11]
        if not all(c in B32 for c in h): continue
        if len(h) < 10: res = res or "p"; continue
        e = b[tl + 11:tl + 13]
        if e == "]]": return tl + 15
        if "]]".startswith(e): res = res or "p"
    return res

def restore(text, vault):
    out = []; i = 0
    while (j := text.find("[[", i)) >= 0:
        k = ph_scan(text, j)
        if isinstance(k, int) and text[j:j + k] in vault: out += [text[i:j], vault[text[j:j + k]]]; i = j + k
        else: out.append(text[i:j + 1]); i = j + 1
    return "".join(out) + text[i:]

class StreamRestorer:
    def __init__(self, vault): self.vault = vault; self.buf = ""; self.max_holdback = 0
    def feed(self, chunk):
        d = self.buf + chunk; out = []; i = 0; self.buf = ""
        while (j := d.find("[", i)) >= 0:
            out.append(d[i:j]); k = ph_scan(d, j)
            if k == "p": self.buf = d[j:]; i = len(d); break
            if k is None: out.append("["); i = j + 1
            else: out.append(self.vault.get(d[j:j + k], d[j:j + k])); i = j + k
        else: out.append(d[i:])
        self.max_holdback = max(self.max_holdback, len(self.buf))
        return "".join(out)
    def flush(self): b = self.buf; self.buf = ""; return b

# ---------------- SPEC §3.10 vault-pass: birim / first_unit, Yol 1 (aday + sozluk, sinirsiz), Yol 2 (AC, cap 256, turev formlar) ----------------
def _nk(v):  # SPEC §3.10 Yol 1: adayin normalize bicimi (ayrac atilmis, fold edilmis); kimlik belirteci degilse birebir; +CC telefon: "+" + rakamlar
    f = v.translate(FOLD); p = "+" if f[:1] == "+" else ""; g = f[len(p):]
    if len(g) <= 40 and g.isascii() and all(c.isalnum() or c in SEPD or c in ZW for c in g): return p + "".join(c for c in g if c not in SEPD and c not in ZW)
    return f

def b64_forms(v):  # SPEC §3.10: base64 x 3 hizalama (yalniz degerin tam belirledigi karakterler) + percent-encoded; <= 8 byte formlar atilir
    b = v.encode("utf-8", "surrogatepass"); out = []
    for s in (0, 1, 2):
        e = base64.b64encode(b"\0" * s + b).decode()[(8 * s + 5) // 6:8 * (s + len(b)) // 6]
        if len(e) >= 8: out.append((e, False))  # b64 formu run icinde aranir: alnum siniri yok
    q = urllib.parse.quote(v, safe="")
    return out + ([(q, True)] if q != v and len(q) >= 8 else [])

def _classes(v): return sum(map(bool, (any(c.islower() for c in v), any(c.isupper() for c in v), any(isdig(c) for c in v), any(not c.isalnum() for c in v))))

class Vault:  # RAM-only, request govdesinden yeniden kurulur; ph2v = restore tablosu
    def __init__(self, key, cap=256):
        self.key = key; self.cap = cap; self.ph2v = {}; self.p1 = {}; self.p2 = []; self.slots = set(); self.dropped = 0; self.late = 0
    def add(self, ty, v, unit):  # ty: ref turu ya da TYPE kodu; unit: ilk tespit birimi (kucuk olan kazanir)
        if ty == "TERM": return
        if ty == "SECRET": ty = "SECRET_PREFIXED" if any(a == 0 and b == len(v) for a, b in scan_prefixed(v)) else "SECRET_ASSIGNED"
        if ty != "SECRET_ASSIGNED":
            o = self.p1.get(_nk(v)); self.p1[_nk(v)] = (ty, min(unit, o[1]) if o else unit)  # Yol 1: sayi siniri yok
            if ty != "SECRET_PREFIXED": return
        elif not (len(v.encode("utf-8", "surrogatepass")) >= 8 and any(map(isdig, v)) and _classes(v) >= 2): return  # Yol 2 sarti: >= 8 B, rakam + >= 2 sinif (zehirleme: password="function")
        if v in self.slots: return
        if len(self.slots) >= self.cap: self.dropped += 1; return  # cap 256: yerinde maskelenir, yayilmaz
        self.slots.add(v)
        self.p2 += ([(v, ty, unit, True)] if ty == "SECRET_ASSIGNED" else []) + [(f, ty, unit, bd) for f, bd in b64_forms(v)]
    def load(self, ph, v): self.ph2v[ph] = v; self.add(ph[2:-2].rsplit("_", 1)[0], v, 0)  # eski API: {placeholder: deger}; birim 0
    def scan(self, t, unit):  # vault hit'leri -> [(bas, bit, tur, 1, "VAULT")]; first_unit > unit ise maskelenmez (LATE-DETECT sayilir)
        out = []; late = set()
        if self.p1:
            f = t.translate(FOLD); ts = toks(f); cs = [(s, e) for s, e, _, _ in _dwin(f, ts)]
            at = [(s, e) for s, e in ts if f[s:e].isalnum() and f[s:e].isascii()]  # <= 34 karakterlik alnum kimlik belirteci; ayracla (bosluk - . ...) birlesen belirtecler tek aday
            for i, (s, _) in enumerate(at):
                d = ""
                for j in range(i, min(len(at), i + 10)):
                    if j > i and not _gap_ok(f[at[j - 1][1]:at[j][0]]): break
                    d += f[at[j][0]:at[j][1]]
                    if len(d) > 34: break
                    if len(d) >= 8 and not d.isdigit(): cs.append((s, at[j][1]))
            cs += _email_spans(t) + scan_prefixed(t) + _phone_cc(f)
            for s, e in cs:
                r = self.p1.get(_nk(t[s:e]))
                if r and r[1] <= unit: out.append((s, e, r[0], 1, "VAULT"))
                elif r: late.add((s, e))
        for lit, ty, fu, bd in self.p2:
            i = t.find(lit)
            while i >= 0:
                e = i + len(lit)
                if not bd or (not (isal(lit[0]) and i and isal(t[i - 1])) and not (isal(lit[-1]) and e < len(t) and isal(t[e]))):
                    if fu <= unit: out.append((i, e, ty, 1, "VAULT"))
                    else: late.add((i, e))
                i = t.find(lit, e)
        self.late += len(late); return out

def _mask(t, V, sp):  # [(bas, bit, tur)] -> (maskeli metin, ph listesi); ph2v'ye kaydeder; ayni id farkli deger = hata
    parts = []; p = 0
    for s, e, ty in sp:
        v = t[s:e]; ph = ph_of(V.key, ty, v)
        if V.ph2v.setdefault(ph, v) != v: raise ValueError("id cakismasi")
        parts += [t[p:s], ph]; p = e
    return "".join(parts) + t[p:]

def redact(text, key, vault=None, terms=None):  # duz metin: tek leaf, birim 0
    V = Vault(key)
    for ph, v in (vault or {}).items(): V.load(ph, v)
    sp = _allow(resolve(_cands(text, terms=terms) + V.scan(text, 0)), text, terms)
    return _mask(text, V, sp), V.ph2v

# ---------------- SPEC §3.1 byte-preserving walker + §3.2 leaf siniflari (Anthropic Messages) ----------------
class WalkError(ValueError): pass
WS = frozenset(b" \t\r\n"); DELIM = frozenset(b",]} \t\r\n"); CTRL = bytes(range(32))
RECOG = frozenset(b"role type name content text input system tools description thinking signature data arguments output parts args encrypted_content authorization_token source messages "
                  b"model metadata cache_control tool_use_id id media_type input_schema properties tool_choice mcp_servers stop_sequences citations title context is_error stream max_tokens "
                  b"temperature top_p top_k service_tier".split())  # SPEC §3.1: ~40 girisli key tablosu; tanimayan = OTHER
OPQ = frozenset((b"id", b"tool_use_id", b"name", b"type", b"model", b"cache_control", b"metadata", b"authorization_token", b"media_type"))  # degeri OPAQUE olan key adlari
OPQB = frozenset((b"server_tool_use", b"web_search_tool_result", b"mcp_tool_use", b"mcp_tool_result", b"code_execution_tool_result", b"web_fetch_tool_result"))  # server-tool block'lari
SCAN = ("TEXT", "STRONG", "ASSISTANT")

class Walker:
    def __init__(self, b): self.b = b; self.n = len(b)
    def ws(self, i):
        b = self.b; n = self.n
        while i < n and b[i] in WS: i += 1
        return i
    def string(self, i):  # b[i] == '"' -> (ic_bas, ic_bit, sonraki)
        b = self.b; j = i + 1
        while True:
            q = b.find(b'"', j)
            if q < 0: raise WalkError("kesik string")
            k = b.find(b"\\", j, q)
            if k < 0: break
            j = k + 2
        seg = b[i + 1:q]
        if len(seg.translate(None, CTRL)) != len(seg): raise WalkError("string icinde kontrol karakteri")
        return i + 1, q, q + 1
    def value(self, i, d):
        if d > 128: raise WalkError("derinlik > 128")
        i = self.ws(i); b = self.b
        if i >= self.n: raise WalkError("kesik")
        c = b[i]
        if c == 0x22: a, e, nx = self.string(i); return ("s", a, e), nx
        if c == 0x7B: return self.obj(i + 1, d + 1)
        if c == 0x5B: return self.arr(i + 1, d + 1)
        j = i
        while j < self.n and b[j] not in DELIM: j += 1
        if j == i: raise WalkError("beklenmeyen bayt")
        return ("x",), j  # sayi/literal dogrulanmaz
    def obj(self, i, d):
        if d > 128: raise WalkError("derinlik > 128")
        items = []; seen = set(); b = self.b; i = self.ws(i)
        if b[i:i + 1] == b"}": return ("o", items), i + 1
        while True:
            i = self.ws(i)
            if b[i:i + 1] != b'"': raise WalkError("key bekleniyordu")
            a, e, i = self.string(i); kb = b[a:e]
            if b"\\" in kb:
                try: kb = json.loads(b'"' + kb + b'"').encode("utf-8", "surrogatepass")
                except ValueError: raise WalkError("gecersiz key kacisi")
            i = self.ws(i)
            if b[i:i + 1] != b":": raise WalkError("':' bekleniyordu")
            v, i = self.value(i + 1, d)
            if kb in RECOG:
                if kb in seen: raise WalkError("yinelenen key")
                seen.add(kb)
            items.append((kb, v)); i = self.ws(i); c = b[i:i + 1]
            if c == b",": i += 1; continue
            if c == b"}": return ("o", items), i + 1
            raise WalkError("nesne sonu")
    def arr(self, i, d):
        if d > 128: raise WalkError("derinlik > 128")
        items = []; b = self.b; i = self.ws(i)
        if b[i:i + 1] == b"]": return ("a", items), i + 1
        while True:
            v, i = self.value(i, d); items.append(v); i = self.ws(i); c = b[i:i + 1]
            if c == b",": i += 1; continue
            if c == b"]": return ("a", items), i + 1
            raise WalkError("dizi sonu")
    def tree(self):
        root, i = self.value(0, 0)
        if self.ws(i) != self.n: raise WalkError("govde sonrasi bayt")
        if root[0] != "o": raise WalkError("kok nesne degil")
        return root
    def sv(self, nd): return self.b[nd[1]:nd[2]] if nd and nd[0] == "s" else b""
    # ---- sinif tablosu (nesne kapandiktan sonra cozulur)
    def deep(self, nd, cls, out, unit):
        k = nd[0]
        if k == "s": out.append((nd[1], nd[2], cls, unit))
        elif k == "o":
            for kb, v in nd[1]:
                if kb not in OPQ: self.deep(v, "REASONING" if kb == b"signature" else cls, out, unit)
        elif k == "a":
            for v in nd[1]: self.deep(v, cls, out, unit)
    def content(self, nd, role, out, unit, sysattr=False):
        T = "ASSISTANT" if role == b"assistant" else "TEXT"
        if nd[0] == "s":
            if not (sysattr and self.sv(nd).startswith(b"x-anthropic-billing-header")): out.append((nd[1], nd[2], T, unit))
            return
        if nd[0] != "a": self.deep(nd, "STRONG", out, unit); return
        for blk in nd[1]:
            if blk[0] != "o": self.deep(blk, "STRONG", out, unit); continue
            d = dict(blk[1]); ty = self.sv(d.get(b"type"))
            if ty in OPQB: continue
            for kb, v in blk[1]:
                if kb in OPQ and kb != b"data": continue
                if ty == b"text" and kb == b"text":
                    if v[0] == "s" and not (sysattr and self.sv(v).startswith(b"x-anthropic-billing-header")): out.append((v[1], v[2], T, unit))
                elif ty == b"tool_use" and kb == b"input": self.deep(v, "ASSISTANT", out, unit)
                elif ty == b"tool_result" and kb == b"content": self.content(v, b"user", out, unit)
                elif (ty == b"thinking" and kb in (b"thinking", b"signature")) or (ty == b"redacted_thinking" and kb == b"data") or kb == b"signature": self.deep(v, "REASONING", out, unit)
                elif kb == b"source" and v[0] == "o":
                    st = self.sv(dict(v[1]).get(b"type"))
                    for k2, v2 in v[1]:
                        if k2 == b"data": 
                            if ty == b"document" and st == b"text" and v2[0] == "s": out.append((v2[1], v2[2], "TEXT", unit))
                        elif k2 not in OPQ: self.deep(v2, "STRONG", out, unit)
                elif kb != b"data": self.deep(v, "STRONG", out, unit)
    def tool_desc(self, nd, out):  # tools[]: yalniz string `description` (STRONG); name / property key / enum / const / pattern opak
        if nd[0] == "o":
            for kb, v in nd[1]:
                if kb == b"description" and v[0] == "s": out.append((v[1], v[2], "STRONG", 0))
                else: self.tool_desc(v, out)
        elif nd[0] == "a":
            for v in nd[1]: self.tool_desc(v, out)
    def leaves(self):  # [(bas, bit, sinif, birim)] ham bayt araligi (tirnaksiz), (birim, bas) sirali
        root = self.tree(); out = []
        for kb, v in root[1]:
            if kb == b"system": self.content(v, b"user", out, 0, True)
            elif kb == b"tools": self.tool_desc(v, out)
            elif kb == b"messages" and v[0] == "a":
                u = 0; prev_a = True
                for m in v[1]:
                    if m[0] != "o": self.deep(m, "STRONG", out, u); continue
                    role = self.sv(dict(m[1]).get(b"role")); a = role == b"assistant"
                    if a or prev_a: u += 1
                    prev_a = a
                    for k2, v2 in m[1]:
                        if k2 == b"content": self.content(v2, role, out, u)
                        elif k2 not in OPQ and k2 != b"role": self.deep(v2, "STRONG", out, u)
            elif kb not in OPQ: self.deep(v, "STRONG", out, 0)
        return sorted(out, key=lambda x: (x[3], x[0]))

def walk(body): return Walker(body).leaves()

def _valid_esc(seg):  # taranacak leaf'te gecersiz escape = hata (SPEC §3.1)
    i = seg.find(b"\\")
    while i >= 0:
        c = seg[i + 1:i + 2]
        if c == b"u":
            if len(seg[i + 2:i + 6]) < 4 or any(x not in b"0123456789abcdefABCDEF" for x in seg[i + 2:i + 6]): return False
        elif c not in (b'"', b"\\", b"/", b"b", b"f", b"n", b"r", b"t"): return False
        i = seg.find(b"\\", i + 2)
    return True

def _leaf_text(seg):  # ham bayt -> (ham str, bayt ofset tablosu | None)
    rs = seg.decode("utf-8", "surrogateescape")
    if seg.isascii(): return rs, None
    bo = [0]
    for ch in rs: bo.append(bo[-1] + (1 if "\udc80" <= ch <= "\udcff" else len(ch.encode("utf-8"))))
    return rs, bo

def redact_request(body, key=b"kakure-key", vault=None, terms=None, stats=None, cap=256):
    """Anthropic Messages gövdesi -> maskelenmis govde (bytes). Eslesme yoksa girdi nesnesi AYNEN doner (bayt-ozdes). Hata (WalkError / BudgetExceeded / ValueError) = fail-closed 400.
    vault: Vault (yoksa yeni; restore icin ph2v disariya verilir). stats: {"late", "reasoning_hits", "unspread", "masked": {tur: n}} doldurulur."""
    V = vault if isinstance(vault, Vault) else Vault(key, cap); st = stats if stats is not None else {}
    leaves = walk(body); bud = [8 * len(body)]; memo = {}
    for a, b, cls, unit in leaves:
        if cls in SCAN and not _valid_esc(body[a:b]): raise WalkError("gecersiz escape")
    def cands(t, cls, k):
        key_ = (t, cls == "TEXT", k)
        if key_ not in memo: memo[key_] = _cands(t, mode="TEXT" if cls == "TEXT" else "STRONG", bud=bud, key_name=k)
        return memo[key_]
    for a, b, cls, unit in leaves:  # gecis A: Tier-0 tespit -> vault kaydi (birim sirasiyla)
        if cls in ("TEXT", "STRONG"):
            def reg(t, k, cls=cls, unit=unit):
                sp = resolve(cands(t, cls, k))
                for s, e, ty in sp: V.add(ty, t[s:e], unit)
                return sp
            _esc_t(_leaf_text(body[a:b])[0], 2, "inner", reg)
    out = []; p = 0; masked = st.setdefault("masked", {})
    for a, b, cls, unit in leaves:  # gecis B: vault-pass + birlesim
        if cls == "OPAQUE": continue
        rs, bo = _leaf_text(body[a:b])
        if cls == "REASONING":  # salt-okunur tarama: yazma yok
            t, _ = json_unescape(rs); st["reasoning_hits"] = st.get("reasoning_hits", 0) + len(V.scan(t, 1 << 30)); continue
        def det(t, k, cls=cls, unit=unit):
            c = ([] if cls == "ASSISTANT" else list(cands(t, cls, k))) + V.scan(t, unit) + [(s, e, "TERM", 1, "TERM") for s, e in term_spans(t, terms)]
            return _allow(resolve(c), t, terms)
        t, om, sp = _esc_t(rs, 2, "inner", det)
        if not sp: continue
        parts = []; q = 0
        for s, e, ty, v, d_ in sp:
            ph = ph_of(V.key, ty, v)
            if V.ph2v.setdefault(ph, v) != v: raise ValueError("id cakismasi")
            ra, rb = om[s], om[e]
            if bo: ra, rb = bo[ra], bo[rb]
            parts += [body[a + q:a + ra], ph.encode()]; q = rb; masked[TYPE_CODE.get(ty, ty)] = masked.get(TYPE_CODE.get(ty, ty), 0) + 1
        out.append(body[p:a]); out += parts; out.append(body[a + q:b]); p = b
    st["late"] = V.late; st["unspread"] = V.dropped
    return body if not out else b"".join(out) + body[p:]

def _restore_raw(rs, vault):  # ham leaf metni: placeholder'lar yerinde degere cevrilir, dokunulmayan baytlar AYNEN kalir (SPEC §3.13: deger JSON derinligi kadar escape: 1 kat dis string, ic JSON string'inde 2 kat)
    if "[[" not in rs: return rs
    t, om = json_unescape(rs); lv = json_str_leaves(t) if t.lstrip()[:1] in ("{", "[") else None
    out = []; p = 0; j = rs.find("[[")
    while j >= 0:
        k = ph_scan(rs, j)
        if isinstance(k, int) and rs[j:j + k] in vault:
            di = bisect.bisect_left(om, j); inner = bool(lv) and any(a <= di < b for a, b in lv)
            e = json.dumps(vault[rs[j:j + k]], ensure_ascii=False)[1:-1]
            if inner: e = json.dumps(e, ensure_ascii=False)[1:-1]
            out += [rs[p:j], e]; p = j + k; j = rs.find("[[", p)
        else: j = rs.find("[[", j + 1)
    return "".join(out) + rs[p:]

def restore_body(body, vault):  # string DEGER leaf'lerinde (TEXT/STRONG/ASSISTANT) placeholder -> deger; REASONING/OPAQUE dokunulmaz; geri kalan baytlar aynen
    out = []; p = 0
    for a, b, cls, _ in sorted(walk(body), key=lambda x: x[0]):
        seg = body[a:b]
        if cls not in SCAN or b"[[" not in seg: continue
        rs = seg.decode("utf-8", "surrogateescape"); r = _restore_raw(rs, vault)
        if r != rs: out += [body[p:a], r.encode("utf-8", "surrogateescape")]; p = b
    return b"".join(out) + body[p:] if out else body


# ---------------- oz-test ----------------
def selftest():
    bad = []
    def ok(c, name):
        if not c: bad.append(name)
    rng = random.Random(20261130); K = b"selftest-key"
    def tr_gen():
        v = [rng.randint(1, 9)] + [rng.randint(0, 9) for _ in range(8)]
        v.append((sum(v[0:9:2]) * 7 - sum(v[1:8:2])) % 10); v.append(sum(v) % 10)
        return "".join(map(str, v))
    def with_check(pre, fn): return next(pre + str(c) for c in range(10) if fn(pre + str(c)))
    aad = with_check("23456789012", aadhaar_ok); vkn = with_check("123456789", vkn_ok); my = "123456789018"
    ok(verhoeff("2363"), "verhoeff tablo")
    vec = {"TCKN": "10000000146", "TR_VKN": vkn, "DE_STEUER_ID": "86095742719", "ES_DNI": "12345678Z", "ES_NIE": "X1234567L", "JP_MY_NUMBER": my,
           "IN_AADHAAR": aad, "IN_PAN": "ABCPE1234F", "IN_GSTIN": "29ABCDE1234F1ZW", "IBAN": "DE89370400440532013000", "CREDIT_CARD": "4532015112830366",
           "EMAIL": "ali.veli@corp.example.org", "PHONE_E164": "+90 532 123 45 67", "SECRET_PREFIXED": "ghp_" + "aB3dE5gH7jK9mN1pQ3sT5vW7yZ9bD1fH3jL5"}
    more = {"IN_GSTIN": ["33AAACC1206D1ZN"], "IBAN": ["TR330006100519786457841326", "GB82WEST12345698765432"], "CREDIT_CARD": ["5555555555554444", "378282246310005", "6011111111111117", "4532 0151 1283 0366"]}
    def bump(s):  # son karakteri bozar
        c = s[-1]; return s[:-1] + (str((int(c) + 1) % 10) if c.isdigit() else "A" if c != "A" else "B")
    for ty, v in vec.items():
        for x in [v] + more.get(ty, []):
            ok(VALIDATORS[ty](x), "gecmeli " + ty + " " + x)
            if ty in ("TCKN", "TR_VKN", "DE_STEUER_ID", "ES_DNI", "ES_NIE", "JP_MY_NUMBER", "IN_AADHAAR", "IN_GSTIN", "IBAN", "CREDIT_CARD"):
                ok(not VALIDATORS[ty](bump(x)), "bozuk kalmali " + ty + " " + x)
    for ty, x in (("TCKN", "10000000146"), ("CREDIT_CARD", "4532015112830366"), ("IBAN", "DE89370400440532013000"), ("IN_AADHAAR", aad)):
        for i in (i for i in range(len(x)) if x[i].isdigit()):  # her rakam konumunda tek hane bozma
            y = x[:i] + str((int(x[i]) + 1) % 10) + x[i + 1:]
            if not (ty == "IN_AADHAAR" and i == 0 and y[0] in "01"): ok(not VALIDATORS[ty](y), "tek hane %s@%d" % (ty, i))
    ok(not VALIDATORS["IN_AADHAAR"]("123456789010") and verhoeff("123456789010"), "aadhaar ilk hane kurali")
    ok(VALIDATORS["KR_RRN"]("900101-1234567") and not VALIDATORS["KR_RRN"]("901301-1234567") and not VALIDATORS["KR_RRN"]("900101-9234567"), "RRN tarih/G")
    ok(not VALIDATORS["SECRET_ASSIGNED"]("changeme") and not VALIDATORS["SECRET_ASSIGNED"]("${DB_PASSWORD}") and VALIDATORS["SECRET_ASSIGNED"]("hunter2hunter"), "assigned deger")
    ty = lambda t, **k: [x[2] for x in detect(t, **k)]
    # dedektor ornekleri
    ok(detect("TCKN: 10000000146") == [(6, 17, "TCKN")], "TCKN span")
    ok(ty("mail ali.veli@corp.example.org!") == ["EMAIL"] and ty("npm i @scope/pkg") == [], "email")
    ok(ty("IBAN DE89 3704 0044 0532 0130 00 ok") == ["IBAN"] and ty("pay 4532 0151 1283 0366 now") == ["CREDIT_CARD"], "iban/kart")
    ok(ty("no " + my) == [] and ty("マイナンバー：" + my.translate({48 + i: 0xFF10 + i for i in range(10)})) == ["JP_MY_NUMBER"], "JP baglam + tam genislik")
    ok(ty(aad) == [] and ty("आधार " + aad.translate({48 + i: 0x966 + i for i in range(10)})) == ["IN_AADHAAR"], "aadhaar baglam + Devanagari")
    ok(ty("주민등록번호: 900101-1234567") == ["KR_RRN"] and ty("kimlik no: 900101-1234567") == [] and ty("x 900101-1234567") == [], "RRN baglam (SPEC §4 listesi)")
    ok(ty("tel: 05321234567") == ["PHONE_E164"] and ty("05321234567") == [] and ty("ara +90 532 123 45 67") == ["PHONE_E164"], "telefon")
    ok(ty("DNI 12345678Z ve X1234567L") == ["ES_DNI", "ES_NIE"] and ty("PAN ABCPE1234F GST 29ABCDE1234F1ZW") == ["IN_PAN", "IN_GSTIN"], "DNI/NIE/PAN/GSTIN")
    ok(ty("AWS AKIAJ5Q2W7E9R3T6Y8U1 x") == ["SECRET_PREFIXED"] and ty("ghp_" + "a" * 36) == [], "prefix + sahte entropi")
    t = "DB_PASSWORD=hunter2hunter\n"
    ok(detect(t) == [(12, 25, "SECRET_ASSIGNED")], "assigned span")
    for neg in ("max_tokens: 4096", "password=changeme", "token=<your-token-here>", "api_key=${API_KEY}", "auth: Bearer", "tokenizer = 'sentencepiece-model'"):
        ok(ty(neg) == [], "assigned negatif " + neg)
    ok(ty("postgres://app:s3cretPw9@db.internal/x") == ["SECRET_ASSIGNED"] or ty("postgres://app:s3cretPw9@db.internal/x")[0].startswith("SECRET"), "DB-URL")
    jwt = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.abcDEF123_-xyz"
    pem = "-----BEGIN RSA PRIVATE KEY-----\nMIIBOgIBAAJBAKj34GkxFhD90vcNLYLInFEX6Ppy1tPf9Cnzj4p4WGeKLs1Pt8Qu\n-----END RSA PRIVATE KEY-----"
    ok(ty("t " + jwt) == ["SECRET_PREFIXED"] and ty(pem) == ["SECRET_PREFIXED"], "JWT/PEM")
    # hash / UUID / lockfile: asla
    hx = "da39a3ee5e6b4b0d3255bfef95601890afd80709"
    neg = ('commit %s\nsha256: %s\nid 550e8400-e29b-41d4-a716-446655440000 and 12345678-1234-1234-1234-123456789012\n'
           '"integrity": "sha512-AbC+10000000146/4532015112830366+AKIAJ5Q2W7E9R3T6Y8U1==" %s' % (hx, hx * 1 + hx[:24], "1234567890123456789012345678901234567890"))
    ok(detect(neg) == [], "hash/UUID/sha512 bos: %r" % detect(neg))
    # yogunluk kurali
    rnd = lambda: str(rng.randint(10 ** 10, 10 ** 11 - 1))
    good = [tr_gen() for _ in range(10)]
    ok(ty("\n".join(good)) == ["TCKN"] * 10, "yogun gecen oran -> hepsi")
    mixed = [rnd() for _ in range(18)]; mixed = [x for x in mixed if not dtypes(x, False)][:18] + good[:2]
    fx = lambda t, **k: ty(t, density_rule="fixed30", **k)  # eski varyant yalniz karsilastirma icin
    ok(fx("\n".join(mixed)) == [] and len(fx("\n".join(mixed[:3] + good[:2]))) == 2 and fx("TCKN listesi:\n" + "\n".join(good[:2] + mixed[:6])) == ["TCKN"] * 2 and fx("TCKN:\n" + "\n".join(mixed[-2:])) == ["TCKN"] * 2, "fixed30: yogun dusuk oran -> baglam ister")
    ok(len(fx("\n".join(mixed), density_min_runs=100)) == 2, "esik parametresi")
    # saflik, gidis-donus, determinizm
    samples = ["", "merhaba dunya", "TCKN: 10000000146", "mail ali.veli@corp.example.org, tel +90 532 123 45 67", "IBAN DE89 3704 0044 0532 0130 00 ve kart 4532 0151 1283 0366",
               "マイナンバー：" + my, "आधार " + aad, "AWS AKIAJ5Q2W7E9R3T6Y8U1 key", "DB_PASSWORD=hunter2hunter\nX=1\n", "t " + jwt, pem, "postgres://app:s3cretPw9@db.internal/x",
               "dizi a[[1,2]] ve [[ -n x ]] ve [x] [[", "ES 12345678Z, NIE X1234567L", "VKN " + vkn + " ve " + vkn, "Steuer-ID 86095742719.", "KR 주민등록번호 900101-1234567",
               "token=ghp_" + "aB3dE5gH7jK9mN1pQ3sT5vW7yZ9bD1fH3jL5" + " " + "ghp_" + "aB3dE5gH7jK9mN1pQ3sT5vW7yZ9bD1fH3jL5", "a@b.co a@b.co a@b.co", "GSTIN 33AAACC1206D1ZN PAN ABCPE1234F",
               "[[TCKN_0000000000]] bozuk [[tckn_0123456789]]", "ünïcödé ş ğ İ ı 10000000146 çğ", "+1 202 555 0143 / +44 20 7946 0958", neg, "\n".join(good)]
    for x in samples:
        r, v = redact(x, K)
        ok(restore(r, v) == x, "gidis-donus %r" % x[:30])
        ok(redact(x, K) == (r, v) and redact(x, K)[0].encode() == r.encode() and detect(x) == detect(x), "determinizm %r" % x[:30])
    ok(len(samples) >= 20, "20+ ornek")
    r, v = redact("tel +90 532 123 45 67 ve TCKN 10000000146", K)
    ok(r.count("[[") == 2 and "10000000146" not in r and redact("TCKN 10000000146", b"baska")[0] != redact("TCKN 10000000146", K)[0], "placeholder / anahtar")
    ok(list(v)[0].startswith("[[PHONE_") and len(list(v)[0]) == len("[[PHONE_]]") + 10, "placeholder biçimi")
    r1, v1 = redact("マイナンバー " + my, K); r2, v2 = redact("bos metin " + my + " son", K, v1)
    ok("[[" in r2 and my not in r2 and ty("bos metin " + my) == [], "vault gecisi")
    ok(restore("[[TCKN_0000000000]] [[tckn_x]]", v) == "[[TCKN_0000000000]] [[tckn_x]]", "bozuk placeholder dokunulmaz")
    # akis
    big = "mail ali.veli@corp.example.org, TCKN 10000000146; a[[1,2]] [[ -n x ]] [[TCKN_0000000000]] [x] AKIAJ5Q2W7E9R3T6Y8U1 sonra 田中さん[["
    rb, vb = redact(big, K); want = restore(rb, vb)
    ok(want == big and len(vb) == 3, "akis ornegi")
    def stream(chunks):
        sr = StreamRestorer(vb); return "".join(sr.feed(c) for c in chunks) + sr.flush(), sr.max_holdback
    ok(all(stream([rb[:i], rb[i:]])[0] == want for i in range(len(rb) + 1)), "her bolunme noktasi")
    worst = 0
    for _ in range(200):
        cuts = sorted(rng.sample(range(1, len(rb)), rng.randint(2, 4))); ch = [rb[a:b] for a, b in zip([0] + cuts, cuts + [len(rb)])]
        o, hb = stream(ch); worst = max(worst, hb); ok(o == want and len(ch) in (3, 4, 5), "rastgele bolunme %r" % ch)
    ok(stream(list(rb))[0] == want and stream(list(rb))[1] <= L_MAX, "karakter karakter + holdback<=L_MAX")
    ok(StreamRestorer({}).feed("a") == "a", "bos vault")
    # ---- tur-10 konsey degisiklikleri
    # VKN / PAN baglam sartli
    ok(ty("sayi " + vkn + " bitti") == [] and ty("vergi no: " + vkn) == ["TR_VKN"] and ty("VKN " + vkn) == ["TR_VKN"], "VKN baglamsiz eslesmez")
    ok(ty("kod ABCPE1234F bitti") == [] and ty("PAN ABCPE1234F") == ["IN_PAN"], "PAN baglamsiz eslesmez")
    # placeholder_like: yalniz degerin TAMAMI sablonsa
    ok(ty("DB_PASSWORD=ab%scdefgh12") == ["SECRET_ASSIGNED"] and ty("password: 'Zf3Yj_%s_7cq!+AefKR'") == ["SECRET_ASSIGNED"], "%s iceren parola maskelenir")
    ok(ty("password=%s") == [] and ty("password=%DB_PASS%") == [], "tam sablon reddedilir")
    # atama anahtari parcalari
    for gd in ("SMTP_PASS=hunter2hunter", 'dbPassword: "hunter2hunter"', "AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMIK7MDENG", "db.pass = hunter2hunter", "ldapPwd=hunter2hunter",
                 "x_auth_token: Zk3pQ9rT5vXw8mLc2dNf", "export DB_CREDENTIALS=Zk3pQ9rT5vXw8mLc2dNf"):
        ok(ty(gd) == ["SECRET_ASSIGNED"], "atama tetiklenir " + gd)
    for ng in ("bypass=hunter2hunter", "compass: hunter2hunter9", "max_tokens: 4096123456", "pageSize=hunter2hunter", "password_hash=hunter2hunter"):
        ok(ty(ng) == [], "atama tetiklenmez " + ng)
    ok(ty("cache_key=Zk3pQ9rT5vXw", key_rule="bare") == ["SECRET_ASSIGNED"] and ty("cache_key=Zk3pQ9rT5vXw", key_rule="old") == [] and ty("cache_key=Zk3pQ9rT5vXw") == [], "key_rule bare/old/spec")
    ok(ty("api_key=Zk3pQ9rT5vXw", key_rule="old") == ["SECRET_ASSIGNED"] and ty("secret_key=Zk3pQ9rT5vXw", key_rule="old") == ["SECRET_ASSIGNED"], "old: api_key / secret_key korunur")
    # JSON kacis: json_unescape + detect_escaped (ham ofsetler)
    raw = json.dumps("üç  😀 TCKN: 10000000146\nDB_PASSWORD=hunter2hunter \"q\" a/b マイナンバー：" + my + " \\x", ensure_ascii=True)[1:-1]
    dec, om = json_unescape(raw)
    ok(dec == json.loads('"' + raw + '"') and len(om) == len(dec) + 1 and om[0] == 0 and om[-1] == len(raw) and om == sorted(om), "json_unescape")
    ok(json_unescape("a\\/b\\\\c\\\"d\\n\\ud83d\\ude00x") [0] == 'a/b\\c"d\n😀x' and json_unescape("\\q\\u12")[0] == "\\q\\u12", "json_unescape kacislar / bozuk")
    for r_ in (raw, json.dumps("üç 😀 TCKN: 10000000146\nDB_PASSWORD=hunter2hunter マイナンバー：" + my, ensure_ascii=False)[1:-1]):
        sp = detect_escaped(r_)
        ok([t_ for _, _, t_ in sp][:2] == ["TCKN", "SECRET_ASSIGNED"] and len(sp) == 3, "detect_escaped turler %r" % sp)
        ok(r_[sp[0][0]:sp[0][1]] == "10000000146" and r_[sp[1][0]:sp[1][1]] == "hunter2hunter" and r_[sp[2][0]:sp[2][1]] == my, "detect_escaped ham ofset")
    ok(detect_escaped("TCKN: 10000000146") == detect("TCKN: 10000000146") and detect_escaped("") == [], "detect_escaped kacissiz = detect")
    ok(detect_escaped('{"k":"TCKN: \\u0031\\u0030000000146"}') == [(12, 33, "TCKN")], "detect_escaped \\uXXXX ofseti %r" % detect_escaped('{"k":"TCKN: \\u0031\\u0030000000146"}'))
    # yogunluk kurallari
    ok(set(DENSITY_RULES) == {"fixed30", "excess", "binom", "always"}, "dort kural")
    r92 = [x for x in (str(rng.randint(10 ** 10, 10 ** 11 - 1)) for _ in range(400)) if not dtypes(x, False)][:92]
    txt = "\n".join(r92 + good[:8])  # %8 gercek, baglam yok
    cnt = {r_: len(detect(txt, density_rule=r_)) for r_ in DENSITY_RULES}
    ok(cnt == {"fixed30": 0, "always": 8, "excess": 8, "binom": 8}, "kural farki yuzde-8 gercek: %s" % cnt)
    cnt = {r_: len(detect("\n".join(r92 + good[:1]), density_rule=r_)) for r_ in DENSITY_RULES}
    ok(cnt == {"fixed30": 0, "always": 1, "excess": 0, "binom": 0}, "tek gercek: excess/binom kacirir, always yakalar: %s" % cnt)
    ok(len(detect("\n".join(good[:3] + r92[:3]), density_rule="binom")) == 3 and len(detect("\n".join(good[:3] + r92[:3]), density_rule="fixed30")) == 3, "n<8: kural kapali")
    # placeholder: kisa kod tablosu, L_MAX tablodan turetilir
    ok(L_MAX == 2 + max(map(len, set(TYPE_CODE.values()) | {"TERM"})) + 1 + 10 + 2 and L_MAX <= 25, "L_MAX turetilmis ve <= 25: %s" % L_MAX)
    ok(set(TYPE_CODE) == set(TYPES) and all(len(c_) <= 10 and c_.isalpha() and c_.isupper() for c_ in TYPE_CODE.values()), "tur kodu tablosu")
    ok(all(len(p_) <= L_MAX and p_[2:-2].rsplit("_", 1)[0] in TYPE_CODE.values() and set(p_[-12:-2]) <= set("abcdefghijklmnopqrstuvwxyz234567") for p_ in v) and len(v) == 2, "placeholder biçimi SPEC: tur kodu + base32 id")
    ok(worst <= L_MAX, "max_holdback <= L_MAX: %d > %d" % (worst, L_MAX))
    vv = {"[[%s_abcdefghij]]" % c_: "x" for c_ in set(TYPE_CODE.values())}; mh_ = 0
    for p_ in vv:
        sr = StreamRestorer(vv); "".join(sr.feed(c_) for c_ in "a" + p_ + "b[[") ; mh_ = max(mh_, sr.max_holdback)
    ok(mh_ == L_MAX - 1, "en uzun tur kodunda holdback = L_MAX-1: %d" % mh_)
    # ---- SPEC hizalama (§3.7 yogunluk kurali yok, §3.8 tam anahtar kurali, §4 baglam/mobil, B3 vault_spans, B5 detect_leaf/re-entrant, B6 terms)
    ok(detect("\n".join(mixed)) == detect("\n".join(mixed), density_rule="always") and len(ty("\n".join(mixed))) == 2 and len(ty("\n".join(mixed[:3] + good[:2]))) == 2, "varsayilan = yogunluk kurali yok")
    v20 = "Zk3pQ9rT5vXw8mLc2dNf"
    for gd in ("ENCRYPTION_KEY=" + v20, "STRIPE_API_KEY: " + v20, "GITHUB_TOKEN = '%s'" % v20, "api_key=" + v20, "x_auth_token: " + v20, "DB_CREDENTIALS=" + v20, "process.env.GH_TOKEN = '%s'" % v20,
               "password=hunterhunter", "clientSecret: hunterhunter", "SMTP_PASS=hunter2hunter", "dbPass: 'hunter2hunter'", "password=" + "Zk3pQ9rT5v" * 15):
        ok(ty(gd) == ["SECRET_ASSIGNED"], "spec anahtar tetikler " + gd[:40])
    for ng in ("cache_key=" + v20, "primary_key=" + v20, "pageToken=" + v20, "signingKey=" + v20, "github_token=" + v20, "license_key=" + v20, "passphrase=" + v20,
               "GITHUB_TOKEN=abc12345", "api_key=Zk3pQ9", "password=12345678", "password=87654321", "password=abcdefgh", "password=aaaaaaaaaa", "password_hash=hunter2hunter",
               "password = <hunter2hunter>", "password=${DB_PASS_VALUE}", "password=process.env.DB_PASS", "password=" + "Zk3pQ9rT5v" * 15 + "Z", "password: 5f4dcc3b5aa765d61d8327deb882cf99 # md5 hash"):
        ok(ty(ng) == [], "spec anahtar tetiklemez " + ng[:40])
    ok(ty("password: 5f4dcc3b5aa765d61d8327deb882cf99") == ["SECRET_ASSIGNED"], "hex yalniz hash baglaminda reddedilir")
    ok(ty("pageToken=" + v20, key_rule="old") == ["SECRET_ASSIGNED"] and ty("token=hunterhunter", key_rule="old") == [] and ty("token=hunterhunter") == [], "key_rule old: token parcasi dahil, alfabetik deger red")
    ok(detect_leaf("hunter2hunter", "password") == [(0, 13, "SECRET_ASSIGNED")] and detect_leaf("hunter2hunter") == [] and detect_leaf("abc", "password") == [] and detect_leaf(v20, "GITHUB_TOKEN") == [(0, 20, "SECRET_ASSIGNED")], "detect_leaf password")
    ok(detect_leaf(my, "my_number") == [(0, 12, "JP_MY_NUMBER")] and detect_leaf(my, "myNumber") == [(0, 12, "JP_MY_NUMBER")] and detect_leaf(my) == [] and detect_leaf(my, "order_id") == [], "detect_leaf my_number")
    ok(detect_leaf(vkn, "vergi_no") == [(0, 10, "TR_VKN")] and detect_leaf("900101-1234567", "주민등록번호") == [(0, 14, "KR_RRN")] and detect_leaf("10000000146", "tc_kimlik_no") == [(0, 11, "TCKN")] and detect_leaf(aad, "uid") == [(0, 12, "IN_AADHAAR")], "detect_leaf tur anahtarlari")
    inner = json.dumps({"stdout": "x\n10000000146 ve\nDB_PASSWORD=hunter2hunter"}); raw2 = json.dumps(inner)[1:-1]
    ok([raw2[a:b] for a, b, _ in detect_escaped(raw2)] == ["10000000146", "hunter2hunter"] and [raw2[a:b] for a, b, _ in detect_escaped(raw2, depth=1)] == ["hunter2hunter"], "detect_escaped re-entrant: %r" % [raw2[a:b] for a, b, _ in detect_escaped(raw2)])
    tm = lambda t, **m: detect(t, terms=m)
    ok(tm("Ahmet'in kitabı", mask=["Ahmet"]) == [(0, 5, "TERM")] and tm("Ahmetin kitabı", mask=["Ahmet"]) == [] and tm("We cancel. Can you?", mask=["Can"]) == [(11, 14, "TERM")], "terms: apostrof siniri, alt-dizi tuzagi")
    tv = term_variants("Deniz")
    ok({"Deniz", "DENİZ", "DENIZ"} <= set(tv) and "deniz" not in tv and len(tv) <= 8 and tv[0] == "Deniz" and "Ayse Yilmaz" in term_variants("Ayşe Yılmaz") and {"Mueller", "Muller"} <= set(term_variants("Müller")), "terms varyantlari %r" % tv)
    ok(tm("これは田中さん", mask=["田中"]) == [(3, 5, "TERM")] and detect("TCKN: 10000000146", terms={"allow": ["10000000146"]}) == [] and detect("TCKN: 10000000146") != [], "terms CJK sinirsiz + allow")
    try: detect("x", terms={"mask": ["Al"]}); ok(False, "Latin < 3 harf hata")
    except ValueError: pass
    for t_ in ("tel: 05321234567", "tel: 0532 123 45 67", "teléfono 612345678", "móvil 612 345 678", "電話 090-1234-5678", "전화 010-1234-5678", "mobile 9876543210", "phone (202) 555-0143"):
        ok(ty(t_) == ["PHONE_E164"], "ulusal mobil " + t_)
    for t_ in ("612345678", "9876543210", "tel: 15321234567", "tel: 5321234567", "mobile 1234567890", "phone (102) 555-0143", "tel: 0151 23456789"):
        ok(ty(t_) == [], "ulusal mobil degil " + t_)
    vt = {"[[NATID_aaaaaaaaaa]]": "10000000146", "[[NATID_bbbbbbbbbb]]": "86095742719"}; vtx = "x 100 000 001 46 y 86095742719 z"
    ok(vault_spans(vtx, vt, "cap", 1) == [] and vault_spans(vtx, vt, "cap", 2) == [(19, 30)] and vault_spans(vtx, vt, "hash", 1) == [(2, 16), (19, 30)], "vault_spans stratejileri")
    ok(ty("Zsk-ant-api03-aB3dE5gH7jK9mN1pQ3sT5vW7") == ["SECRET_PREFIXED"] and ty("sk_live_aB3dE5gH7jK9mN1pQ3sT5vW7") == ["SECRET_PREFIXED"] and ty("sk_live_aB3dE5gH7jK9") == [] and ty("ZAKIAJ5Q2W7E9R3T6Y8U1") == [], "prefix: uzun onekte sol sinir yok, min 20")
    ok({r_ for _, _, r_ in scan_prefixed_rules("AKIAJ5Q2W7E9R3T6Y8U1 " + jwt)} == {"AKIA", "JWT"} and FOLD[0xFF21] == 65 and FOLD[0x30FC] == 45, "kural adlari + fold FF01-FF5E")
    # ---- SPEC hizalama turu 2 (A: referans <-> SPEC farklari; her madde oz-teste bagli)
    def T(f, name):
        try: ok(f(), name)
        except Exception as ex: bad.append("%s [%s: %s]" % (name, type(ex).__name__, str(ex)[:60]))
    TC = "10000000146"; CARD = "4532015112830366"
    T(lambda: ty("kart 4532.0151.1283.0366 ok") == ["CREDIT_CARD"] and ty("kart 4532\u200b0151 1283 0366") == ["CREDIT_CARD"] and detect("a 4532\u200b0151 1283 0366")[0][:2] == (2, 21), "§3.4 `.` ayraci + zero-width")
    T(lambda: ty("v 0." + CARD) == [] and ty("v " + CARD + ".5") == [] and ty("v 1e+" + CARD) == [] and ty("v 0x" + CARD) == [] and ty("v 3.14159265358979 x") == [], "§3.5 ondalik/us/0x komsulugu")
    T(lambda: ty("x/%s/y" % CARD) == ["CREDIT_CARD"] and ty("QXNzZXQ/%s/QXNzZXQ=" % CARD) == [] and ty("abcdef0123456789\u200b" + CARD) == [], "§3.5 base64 run >= 24 / hex run >= 16 (zero-width yok sayilir)")
    def _runs_off():
        RUNS["b64"] = None
        try: return ty("QXNzZXQ/%s/QXNzZXQ=" % CARD) == ["CREDIT_CARD"]
        finally: RUNS["b64"] = 24
    T(_runs_off, "RUNS kapaliyken b64 run kurali devre disi")
    T(lambda: all(ty(t) == [] for t in ("AWS AKIAIOSFODNN7EXAMPLE", "TCKN: 12345678950", "kart 4111111111111111", "kart 4111 1111 1111 1111", "ssn 123-45-6789", "ssn 078-05-1120",
          "a@example.com", "a@example.org", "x@foo.test", "x@foo.invalid", "noreply@corp.io", "git@corp.io", "123+bot@users.noreply.github.com", "key=pk_live_" + "aB3dE5gH7jK9mN1pQ3sT5vW7",
          "ssh-rsa AAAAB3NzaC1yc2E" + CARD + " ali", "-----BEGIN PUBLIC KEY-----\nMFww" + CARD + "\n-----END PUBLIC KEY-----", "aws_secret_access_key=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
          "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c")), "§3.5 belge allowlist'i")
    T(lambda: ty("ali@corp.io") == ["EMAIL"] and ty("a@sub.example.org") == ["EMAIL"] and ty("sk_test_aB3dE5gH7jK9mN1pQ3sT5vW7") == ["SECRET_PREFIXED"] and ty("ssn 219-09-9999") == ["US_SSN"], "allowlist tam eslesme: alt alan / sk_test_ maskelenir")
    T(lambda: len(PFX) == 43 and len(PFX) + 5 + len(B64LITS) == 64 and len(B64LITS) == 16, "§3.4 43 onek kurali, AC-A 64 literal")
    def _every_rule():
        rng2 = random.Random(7); bad_ = []
        for lit, cs, mn, ex, fl in PFX:
            body = "".join(rng2.choice(sorted(cs)) for _ in range(ex or mn + 6))
            if detect("x " + lit + body, key_rule="spec") != [(2, 2 + len(lit) + len(body), "SECRET_PREFIXED")]: bad_.append(lit)
            if detect("x " + lit + body[:mn - 4]): bad_.append(lit + "(kisa)")
        return not bad_
    T(_every_rule, "§3.5 her onek kurali: tam eslesme + kisa govde reddi")
    T(lambda: ty("Zsk-ant-api03-aB3dE5gH7jK9mN1pQ3sT5vW7") == ["SECRET_PREFIXED"] and ty("ZAKIAJ5Q2W7E9R3T6Y8U1") == [] and ty("a ghp_" + "aB3dE5gH7jK9mN1pQ3sT5vW7yZ9bD1fH3jL5") != [], "uzun onekte sol sinir yok, kisada var")
    GH = "ghp_aB3dE5gH7jK9mN1pQ3sT5vW7yZ9bD1fH3jL5"
    T(lambda: all(ty(t) == ["SECRET_PREFIXED"] for t in ("Authorization: Basic " + base64.b64encode(b"app:" + GH.encode()).decode(), "x=" + base64.b64encode(b"u:" + GH.encode()).decode(), "x=" + base64.b64encode(b":" + GH.encode()).decode(), "x=" + base64.b64encode(b"ab:" + GH.encode()).decode(),
          "k " + base64.b64encode(("-----BEGIN RSA PRIVATE KEY-----\nMIIBOgIBAAJBAKj34GkxFhD90vcNLYLInFEX6Ppy1tPf9Cnzj4p4WGeKLs1Pt8Qu\n-----END RSA PRIVATE KEY-----").encode()).decode())) and ty("x=" + base64.b64encode(b"zz hello world not a secret at all").decode()) == [], "§3.5 base64 literal hit'i + iç validator")
    T(lambda: ty("postgres://u:" + "p" * 300 + "@h/x") == [] and ty("postgres://u:" + "aB3dE5gH7j" * 20 + "@h/x") != [] and ty("-----BEGIN RSA PRIVATE KEY-----" + "A" * 17000 + "-----END RSA PRIVATE KEY-----") == []
          and ty("-----BEGIN RSA PRIVATE KEY-----" + "A" * 9000 + "-----END RSA PRIVATE KEY-----") != [], "§3.5 yuruyus cap'leri (DB-URL 256, PEM 16 KB)")
    def _bud():
        try: detect(("sk-ant-api03-" + "a" * 19) * 400, bud=[8 * 32 * 400]); return False
        except BudgetExceeded: return detect("ghp_x " * 10, bud=[8 * 60]) == []
    T(_bud, "§3.5 validator is butcesi: asim = BudgetExceeded")
    wcjk = "マイナンバー"; myv = "123456789018"
    T(lambda: ty(wcjk + "あ" * 10 + " " + myv) == ["JP_MY_NUMBER"] and ty(wcjk + "あ" * 22 + " " + myv) == [] and ty("my number " + "x" * 50 + " " + myv) == ["JP_MY_NUMBER"], "§3.6 bayt tabanli pencere")
    T(lambda: resolve([(0, 10, "EMAIL", 3, "a"), (5, 15, "TCKN", 4, "b")]) == [(0, 15, "TCKN")] and resolve([(0, 10, "TCKN", 4, "a"), (2, 5, "EMAIL", 3, "b")]) == [(0, 10, "TCKN")]
          and resolve([(0, 10, "EMAIL", 3, "a"), (2, 5, "TCKN", 4, "b")]) == [(0, 10, "TCKN")] and resolve([(0, 5, "TCKN", 4, "a"), (3, 9, "EMAIL", 3, "b")]) == [(0, 9, "TCKN")], "§3.9 kismi kesisimde birlesim")
    T(lambda: tpri("SECRET_PREFIXED") > tpri("SECRET_ASSIGNED") > tpri("TCKN") > tpri("EMAIL") > tpri("IN_PAN") > tpri("TERM") and rpri("PEM") > rpri("DBURL") > rpri("ghp_") > rpri("JWT"), "§3.9 oncelik sirasi")
    T(lambda: detect("[[NATID_abcdefghij]] 4532015112830366 x") == [(21, 37, "CREDIT_CARD")] and detect("[[SECRET_" + "2" * 8 + CARD[:8] + "]]") == [], "§3.9 girdideki placeholder ile cakisan span reddi")
    T(lambda: detect_leaf("hunter2hunter", "db_password") == [(0, 13, "SECRET_ASSIGNED")] and detect_leaf("hunter2hunter", "password_policy") == [] and detect_leaf("hunter2hunter", "secretary") == []
          and detect_leaf("hunter2hunter", "password_policy", narrow=False) == [(0, 13, "SECRET_ASSIGNED")] and detect_leaf("Zk3pQ9rT5vXw8mLc2dNf", "password_policy") == [(0, 20, "SECRET_ASSIGNED")], "§3.2 daraltilmis key-adi kurali")
    T(lambda: all(ty(t) == ["SECRET_ASSIGNED"] for t in ("privateKey: Zk3pQ9rT5vXw8mLc2dNf", "accessToken=Zk3pQ9rT5vXw8mLc2dNf", "x-api-key: Zk3pQ9rT5vXw8mLc2dNf", "authToken: Zk3pQ9rT5vXw8mLc2dNf"))
          and ty("signingKey=Zk3pQ9rT5vXw8mLc2dNf") == [] and ty("privateKey: Zk3pQ9rT5vXw8mLc2dNf", key_rule="nonorm") == [] and ty("MY_TOKEN=Zk3pQ9rT5vXw8mLc2dNf") == ["SECRET_ASSIGNED"] and ty("MY_TOKEN=Zk3pQ9rT5vXw8mLc2dNf", key_rule="nosuffix") == [], "§3.4 snake_case normalizasyonu + _TOKEN/_KEY (kural cikarilabilir)")
    j2 = json.dumps({"a": "k " + TC + "\nDB_PASSWORD=hunter2hunter9\nz"}); raw3 = json.dumps(j2)[1:-1]
    T(lambda: detect_escaped(raw3) == detect_escaped(raw3, merge="inner") != detect_escaped(raw3, merge="union"), "§3.2 inner varsayilan")
    T(lambda: ty("ssn 219-09-9999") == ["US_SSN"] and ty("219-09-9999") == [] and all(ty("ssn %s" % x) == [] for x in ("000-12-3456", "666-12-3456", "900-12-3456", "219-00-9999", "219-09-0000")), "§4 SSN")
    T(lambda: len(IBANLEN) >= 80 and all(iban_ok(x) for x in ("NO9386011117947", "KZ86125KZT5004100100", "LB62099900000001001901229114", "BY13NBRB3600900000002Z00AB00")), "§4 IBAN ~80 ulke")
    tv2 = term_variants("Deniz"); tv3 = term_variants("Ayşe Yılmaz")
    T(lambda: "deniz" not in tv2 and {"ayşe yılmaz", "ayse yilmaz"} <= set(tv3) and "deniz" in term_variants("Deniz", True) and "deniz" not in term_variants("Deniz", False), "§8 kucuk harf varyanti yalniz cok kelimeli")
    # ---- §3.1/§3.2 walker + sinif tablosu + redact_request
    SIG = "EqQBCkYIBhgCKkA" + "x" * 30
    def mk(msgs, system=None, tools=None, extra=""):
        return json.dumps({"model": "claude-x", "max_tokens": 10, **({"system": system} if system is not None else {}), **({"tools": tools} if tools else {}), "messages": msgs}, ensure_ascii=False).encode()
    def cls_of(body): return [(body[a:b].decode(), c, u) for a, b, c, u in walk(body)]
    b0 = mk([{"role": "user", "content": [{"type": "text", "text": "hi", "cache_control": {"type": "ephemeral"}}, {"type": "image", "source": {"type": "base64", "data": "QUJD"}}, {"type": "weird", "k": "zz"}]},
             {"role": "assistant", "content": [{"type": "thinking", "thinking": "th", "signature": SIG}, {"type": "text", "text": "as"}, {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"cmd": "ls"}}]},
             {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t1", "content": [{"type": "text", "text": "out"}]}]}],
            system=[{"type": "text", "text": "x-anthropic-billing-header: cch=1"}, {"type": "text", "text": "sys"}], tools=[{"name": "Bash", "description": "run", "input_schema": {"type": "object", "properties": {"cmd": {"type": "string", "description": "c"}}}}])
    want = [("run", "STRONG", 0), ("c", "STRONG", 0), ("sys", "TEXT", 0), ("hi", "TEXT", 1), ("zz", "STRONG", 1), ("th", "REASONING", 2), (SIG, "REASONING", 2), ("as", "ASSISTANT", 2), ("ls", "ASSISTANT", 2), ("out", "TEXT", 3)]
    T(lambda: sorted(cls_of(b0)) == sorted(want), "§3.2 leaf sinif tablosu: %r" % (sorted(set(cls_of(b0)) ^ set(want))[:4],))
    T(lambda: redact_request(b0) is b0 or redact_request(b0) == b0, "eslesme yok -> bayt-ozdes")
    def _fc(f):
        try: f(); return False
        except WalkError: return True
    T(lambda: _fc(lambda: walk(b'{"role":"user","role":"x","messages":[]}')) and _fc(lambda: walk(b'{"a":' + b"[" * 129 + b"]" * 129 + b"}")) and _fc(lambda: walk(b'{"messages":[{"role":"user","content":"x"}')) and _fc(lambda: walk(b'{"ro\\u006ce":"a","role":"b"}')), "§3.1 fail-closed: yinelenen key, derinlik, dengesiz")
    T(lambda: _fc(lambda: redact_request(b'{"messages":[{"role":"user","content":"a\\qb"}]}')) and redact_request(b'{"messages":[{"role":"user","content":"a\\qb"}],"model":"x"}'.replace(b"a\\qb", b"ab")) is not None, "§3.1 gecersiz escape = hata")
    K1 = b"k1"
    bs = mk([{"role": "user", "content": "TCKN: %s ve DB_PASSWORD=Zk3pQ9rT5vXw8mLc2dNf" % TC}, {"role": "assistant", "content": [{"type": "thinking", "thinking": "id %s" % TC, "signature": SIG}, {"type": "text", "text": "kayit %s ve %s" % (TC, "100 000 001 46")},
              {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"cmd": "echo %s" % TC}}]}, {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t1", "content": "100-000-001-46 DB=Zk3pQ9rT5vXw8mLc2dNf b64 %s pct %s" % (base64.b64encode(b"u:Zk3pQ9rT5vXw8mLc2dNf").decode(), "Zk3pQ9rT5vXw8mLc2dNf")}]}])
    st1 = {}; V1 = Vault(K1); r1 = redact_request(bs, K1, V1, stats=st1)
    T(lambda: all(x not in r1.decode().replace("id %s" % TC, "") for x in (TC, "100 000 001 46", "100-000-001-46", "Zk3pQ9rT5vXw8mLc2dNf", base64.b64encode(b"u:Zk3pQ9rT5vXw8mLc2dNf").decode())), "§3.10 vault-pass: 2. turda acik/ayracli/b64/duz degerler gitti")
    T(lambda: (SIG in r1.decode()) and ("id %s" % TC) in r1.decode() and st1.get("reasoning_hits", 0) >= 1, "§3.15 thinking/signature bayt-ozdes, salt-okunur tarama")
    T(lambda: json.loads(restore_body(r1, V1.ph2v)) == json.loads(bs.replace(b'"id %s"' % TC.encode(), b'"id %s"' % TC.encode())), "restore_body gidis-donus (spaced/dash yazim byte-exact)")
    T(lambda: redact_request(bs, K1, Vault(K1)) == r1, "determinizm")
    bl = mk([{"role": "user", "content": "merhaba"}, {"role": "assistant", "content": "id %s" % TC}, {"role": "user", "content": "TCKN: %s" % TC}]); stl = {}
    rl = redact_request(bl, K1, stats=stl)
    T(lambda: TC in json.loads(rl)["messages"][1]["content"] and TC not in json.loads(rl)["messages"][2]["content"] and stl["late"] == 1, "§3.10 first_unit: assistant birimi erken, LATE-DETECT sayilir")
    def _cap():
        V = Vault(b"k", 256)
        for i in range(300): V.add("SECRET_ASSIGNED", "Zk3pQ9rT5vXw%04d" % i, 1)
        return len(V.slots) == 256 and V.dropped == 44 and len(V.p2) == 256 * 4
    T(_cap, "§3.10 automaton cap 256, asim sayilir")
    T(lambda: Vault(b"k").add("SECRET_ASSIGNED", "functionfunction", 1) is None and not Vault(b"k").slots, "§3.10 zehirleme: rakamsiz atama degeri yayilmaz")
    pre = mk([{"role": "user", "content": "TCKN: %s" % TC}, {"role": "assistant", "content": "ok"}])
    nxt = mk([{"role": "user", "content": "TCKN: %s" % TC}, {"role": "assistant", "content": "ok"}, {"role": "user", "content": "yine %s" % TC}])
    T(lambda: redact_request(nxt, K1).startswith(redact_request(pre, K1)[:-2]), "§1-5 onek determinizmi (N -> N+1)")
    T(lambda: ty("주민등록번호: 900101-1234567") == ["KR_RRN"] and ty("주민등록번호: 9001011234567") == [] and ty("주민등록번호: 900101 1234567") == [], "§4 RRN tireli")
    T(lambda: ty("kart " + "\ufeff".join(CARD) + " ok") == ["CREDIT_CARD"], "§3.4 zero-width rakamlar arasinda (belirtec birlestirme)")
    DNI = "12345678Z"; IB = "TR330006100519786457841326"; PH = "+811354227312"
    bv = mk([{"role": "user", "content": "DNI %s IBAN %s tel %s" % (DNI, IB, PH)}, {"role": "assistant", "content": "a %s, b %s, c %s d %s e %s, f %s" % ("1234 5678 Z", "TR33-0006-1005-1978-6457-8413-26", "TR33 0006 1005 1978 6457 8413 26", "+81 135 422 7312", PH, DNI)}, {"role": "user", "content": "x"}])
    Vb = Vault(K1); rb = redact_request(bv, K1, Vb); ab = json.loads(rb)["messages"][1]["content"]
    T(lambda: not any(x in ab for x in ("1234 5678 Z", "TR33", "0006", "+81", "135 422", "811354227312", DNI)) and ab.count("[[") == 6, "§3.10 Yol 1: ayracli alnum kimlik, tireli/bosluklu IBAN, +CC telefon (bosluklu dahil) vault-pass'ta maskelenir: %r" % ab[:120])
    bj = mk([{"role": "user", "content": json.dumps({"stdout": "k ç %s\nDB_PASSWORD=hunter2hunter9" % TC, "n": 1})}, {"role": "assistant", "content": "ok"}])
    Vj = Vault(K1); rj = redact_request(bj, K1, Vj)
    T(lambda: restore_body(rj, Vj.ph2v) == bj and rj != bj and restore_body(bv, Vb.ph2v) == bv, "restore_body: dokunulmayan baytlar aynen (JSON-in-string, \\uXXXX), gidis-donus byte-exact")

    if bad: print("\n".join("FAIL: " + b for b in bad[:30])); print("SELFTEST FAIL (%d)" % len(bad)); sys.exit(1)
    print("max_holdback (200 rastgele bolunme, en kotu) = %d; L_MAX = %d" % (worst, L_MAX)); print("SELFTEST OK")

if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]: selftest()
    else: sys.exit("kullanim: python experiments/ref.py selftest")
