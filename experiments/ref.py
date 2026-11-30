"""Referans maskeleme uygulamasi (yalniz stdlib, `re` yok). Kullanim: python experiments/ref.py selftest"""
import base64, hashlib, hmac, json, math, random, sys, unicodedata

TYPES = ["TCKN", "TR_VKN", "DE_STEUER_ID", "ES_DNI", "ES_NIE", "JP_MY_NUMBER", "KR_RRN", "IN_AADHAAR", "IN_PAN",
         "IN_GSTIN", "IBAN", "CREDIT_CARD", "EMAIL", "PHONE_E164", "SECRET_PREFIXED", "SECRET_ASSIGNED", "TERM"]
WEAK = {"TR_VKN", "IN_PAN", "JP_MY_NUMBER", "KR_RRN", "IN_AADHAAR"}  # baglam ister (VKN/PAN: SPEC §4 + konsey tur-10); oneksiz telefon ayrica tier 1 eklenir
# Placeholder TYPE kodlari (SPEC §3.11 kumesi); L_MAX tablodan TURETILIR: `[[` + TYPE + `_` + 10 haneli id + `]]`
TYPE_CODE = {"TCKN": "NATID", "TR_VKN": "NATID", "DE_STEUER_ID": "NATID", "ES_DNI": "NATID", "ES_NIE": "NATID", "JP_MY_NUMBER": "NATID", "KR_RRN": "NATID",
             "IN_AADHAAR": "NATID", "IN_PAN": "NATID", "IN_GSTIN": "NATID", "IBAN": "IBAN", "CREDIT_CARD": "CARD", "EMAIL": "EMAIL", "PHONE_E164": "PHONE",
             "SECRET_PREFIXED": "SECRET", "SECRET_ASSIGNED": "SECRET", "TERM": "TERM"}
CODES = sorted(set(TYPE_CODE.values()) | {"TERM"})  # PERSON/ADDRESS rezerve (uretilmez, tabloda yok)
TYPE_MAX = max(map(len, CODES)); L_MAX = 2 + TYPE_MAX + 1 + 10 + 2
B32 = set("abcdefghijklmnopqrstuvwxyz234567")
# Rastgele gecme orani (baglamsiz, tek aday): verify.py D1 olcumu (SONUC.md D1, 200,000 rastgele dize/tur, seed 1000+)
P_RAND = {"TCKN": 0.00909, "DE_STEUER_ID": 0.00297, "CREDIT_CARD": 0.02903, "ES_DNI": 0.03851, "ES_NIE": 0.03886}
DENSITY_RULES = ("fixed30", "excess", "binom", "always")
AL = "abcdefghijklmnopqrstuvwxyz"; UP = AL.upper(); DG = "0123456789"
FOLD = ({c: c - 0xFEE0 for c in range(0xFF01, 0xFF5F)} | {0x966 + i: 48 + i for i in range(10)} | {0x30FC: 45, 0x2010: 45, 0x2011: 45, 0x2013: 45})  # SPEC §3.3: FF01-FF5E -> ASCII, Devanagari rakam, ayraclar -> '-'
SEP = " -\u00a0\u202f\u3000"  # SPEC §3.4 rakam-dizisi ayraclari (`.` ve zero-width: bkz. SONUC.md SPEC↔REF FARKI)
LOW = {c: c + 32 for c in range(65, 91)}
AN = set(AL + UP + DG); ID_ = AN | set("-_"); IDC = set(AL + DG + "_.-"); HEX = set("0123456789abcdef")

def an(c): return c.isascii() and c.isalnum()
def isal(c): return an(c) or c == "_"
def isdig(c): return "0" <= c <= "9"
def alld(d, n): return len(d) == n and all(isdig(c) for c in d)
def _d(s): return "".join(c for c in s.translate(FOLD) if c not in SEP)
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

IBANLEN = {x[:2]: int(x[2:]) for x in ("AD24 AE23 AL28 AT20 AZ28 BA20 BE16 BG22 BH22 BR29 CH21 CY28 CZ24 DE22 DK18 EE20 EG29 ES24 FI18 FR27 GB22 "
           "GR27 HR21 HU28 IE22 IL23 IS26 IT27 JO30 KW30 LB28 LI21 LT20 LU20 LV21 MC27 ME22 MK19 MT31 NL18 NO15 PK24 PL28 PT25 QA29 RO24 RS22 "
           "SA24 SE24 SI19 SK24 SM27 TR26 UA29 XK20").split()}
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
PFX = ([(p, ID_, 20, 0) for p in ("sk-ant-", "sk-proj-", "sk-svcacct-", "sk-admin-")] + [(p, AN, 30, 0) for p in ("ghp_", "gho_", "ghu_", "ghs_", "ghr_")] +
       [("github_pat_", AN | {"_"}, 20, 0), ("AIza", ID_, 35, 35), ("glpat-", ID_, 20, 0), ("npm_", AN, 36, 0), ("hf_", AN, 30, 0), ("sk-", AN, 32, 0),
        ("hooks.slack.com/services/", AN | set("+/"), 20, 0)] + [(p, AN, 20, 0) for p in ("sk_live_", "rk_live_", "sk_test_", "rk_test_")] +
       [(p, set(UP + DG), 16, 16) for p in ("AKIA", "ASIA", "ABIA", "ACCA")] + [(p, AN | {"-"}, 10, 0) for p in ("xoxb-", "xoxp-", "xoxa-", "xoxr-", "xoxs-", "xapp-")])
# SPEC §3.5: uzun (>= 6 char) onekte sol sinir ve kesin uzunluk aranmaz, onek + charset run >= 20; kisa onekte sol sinir + uzunluk araligi sart

def scan_prefixed(t): return [(a, b) for a, b, _ in scan_prefixed_rules(t)]

def scan_prefixed_rules(t):  # [(bas, bit, kural_id)]; kural_id = onek literal'i | JWT | PEM | DBURL | Bearer | Basic
    out = []; n = len(t)
    for lit, cs, mn, ex in PFX:
        i = t.find(lit)
        while i >= 0:
            b = i + len(lit); j = b
            while j < n and t[j] in cs: j += 1
            body = t[b:j]
            if (len(lit) >= 6 or i == 0 or not isal(t[i - 1])) and len(body) >= mn and (not ex or (len(body) == ex and not (j < n and isal(t[j])))) and shan(body) >= 2.5:
                out.append((i, j, lit))
            i = t.find(lit, i + 1)
    i = t.find("eyJ")  # JWT: baslik base64url -> JSON "alg"
    while i >= 0:
        j = i
        while j < n and (t[j] in ID_ or t[j] == "."): j += 1
        p = t[i:j].split(".")
        if (i == 0 or not isal(t[i - 1])) and len(p) == 3 and len(p[1]) >= 6:
            try: ok = b'"alg"' in base64.urlsafe_b64decode(p[0] + "=" * (-len(p[0]) % 4))
            except ValueError: ok = False
            if ok: out.append((i, j, "JWT"))
        i = t.find("eyJ", i + 1)
    i = t.find("-----BEGIN ")  # PEM ozel anahtar
    while i >= 0:
        h = t.find("-----", i + 11)
        if h > 0 and t[i + 11:h].endswith("PRIVATE KEY"):
            k = t.find("-----END ", h + 5); m = t.find("-----", k + 9) if k > 0 else -1
            if m > 0: out.append((i, m + 5, "PEM"))
        i = t.find("-----BEGIN ", i + 11)
    i = t.find("://")  # URL icindeki parola (yalniz parola span'i)
    while i >= 0:
        j = i + 3
        while j < n and not t[j].isspace() and t[j] not in "/?#\"'`<>": j += 1
        a = t[i + 3:j]; at = a.rfind("@")
        if at > 0 and ":" in a[:at]:
            c = a.index(":")
            if c < at - 1 and not placeholder_like(a[c + 1:at]): out.append((i + 4 + c, i + 3 + at, "DBURL"))
        i = t.find("://", i + 3)
    for lit in ("Bearer ", "bearer ", "Basic ", "basic "):
        i = t.find(lit)
        while i >= 0:
            b = i + len(lit); j = b
            while j < n and (t[j] in ID_ or t[j] in "._~+/="): j += 1
            tok = t[b:j]
            if (i == 0 or not isal(t[i - 1])) and len(tok) >= 20 and not hexhash(tok) and any(map(isdig, tok)) and shan(tok) >= 3.0: out.append((b, j, lit.strip().capitalize()))
            i = t.find(lit, i + 1)
    return out

KEY_RULES = ("spec", "old", "bare", "specn")  # spec = SPEC §3.8 tam kural (varsayilan); old = eski ref kurali (token/auth/private/credential parcalari, `api`+`key` cifti); bare = old + cipli `key` parcasi; specn = spec + ad snake_case normalizasyonu (OLCUM ADAYI, SPEC degil)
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

def spec_group(name, norm=False):  # SPEC §3.8: "A" = `passw`|`pwd`|`secret` altdizisi veya tam parca `pass`; "B" = `api_key apikey private_key access_token auth_token credential` altdizisi
    low = "_".join(name_parts(name, False)) if norm else name.lower()  # norm=True (specn): `signingKey`/`x-api-key`/`accessToken` -> snake_case, yalniz literal listesi icin; veya BUYUK harfli env adinin `_TOKEN`/`_KEY` soneki; None = tetiklemez
    if "passw" in low or "pwd" in low or "secret" in low or "pass" in name_parts(name, False): return "A"
    if any(k in low for k in LITB): return "B"
    k = len(name)
    while k and name[k - 1] in ENVCS: k -= 1
    return "B" if (k == 0 or name[k - 1] in ".-") and name[k:].endswith(("_TOKEN", "_KEY")) else None

def key_hit(ps, key_part):  # old/bare: son tetikleyici parcanin indeksi (yoksa -1); key_part=False: tek basina `key` yok, `api`+`key` ciftine izin
    hit = -1
    for x, p in enumerate(ps):
        if p in TRIG and (key_part or p != "key") or (not key_part and p == "key" and x and ps[x - 1] == "api"): hit = x
    return hit

def scan_assigned(t, lt, rule="spec"):
    if rule not in KEY_RULES: raise ValueError("key_rule: %r" % (rule,))
    out = []; n = len(t); i = 0
    while i < n:
        if not (an(t[i]) or t[i] in "_-."): i += 1; continue
        j = i
        while j < n and (an(t[j]) or t[j] in "_-."): j += 1
        name = t[i:j]; b = i; i = j
        if rule in ("spec", "specn"):
            g = spec_group(name, rule == "specn")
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
        if e > k and (aval_spec(t[k:e], g, line) if rule in ("spec", "specn") else aval_ok(t[k:e], bool(PW & set(ps)), line)): out.append((k, e))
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
    "IN_PAN": "pan|पैन"}  # SPEC §4
_C["ES_NIE"] = _C["ES_DNI"]  # §3.7: DNI/NIE ayni yogunluk + baglam kurali
CTXW = {k: tuple(norm(w) for w in v.split("|")) for k, v in _C.items()}

def has_ctx(text, s, e, ty):  # pencere [-64,+32], ASCII kelimeler sinirli, CJK/Devanagari birebir
    w = norm(text[max(0, s - 64):e + 32])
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

def _cands(text, rule="always", thr=0.30, runs_min=8, key_rule="spec", terms=None):
    if rule not in DENSITY_RULES: raise ValueError("density_rule: %r" % (rule,))
    f = text.translate(FOLD); n = len(text); ts = toks(f); fb = bytearray(n); c = []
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
    add = lambda s, e, ty, tier: free(s, e) and c.append((s, e, ty, tier))
    st = {}; tc = []
    def stat(k, tys):  # k: aday sinifi (rakam uzunlugu | "dni" | "nie"); tys: bu adayin gectigi turler
        a = st.setdefault(k, [0, {}]); a[0] += 1
        for t in tys: a[1][t] = a[1].get(t, 0) + 1
    # rakam dizileri (ayracli: bosluk / tire)
    cur = []; rs = []
    for s, e in ts:
        w = f[s:e]
        okd = w.isdigit() and w.isascii() and len(w) <= 19 and not (s >= 2 and f[s - 1] == "." and isdig(f[s - 2])) and not (e + 1 < n and f[e] == "." and isdig(f[e + 1])) and f[s - 1:s] != "+"
        if okd and cur and s == cur[-1][1] + 1 and f[s - 1] in SEP: cur.append((s, e))
        else:
            if cur: rs.append(cur)
            cur = [(s, e)] if okd else []
    if cur: rs.append(cur)
    dcs = []
    for g in rs:
        for i in range(len(g)):
            d = ""
            for j in range(i, min(len(g), i + 8)):
                d += f[g[j][0]:g[j][1]]
                if len(d) > 19: break
                if len(d) >= 9 and free(g[i][0], g[j][1]): dcs.append((g[i][0], g[j][1], d, j > i))
    for s, e, d, sep in dcs:
        if len(d) in (10, 11) or len(d) >= 13: stat(len(d), dtypes(d, sep))
    for s, e in ts:  # belirteç tabanlı türler
        t = f[s:e]; L = e - s
        if L == 9 and t[8] in UP and alld(t[:8], 8): stat("dni", ["ES_DNI"] * dni_ok(t)); dni_ok(t) and tc.append((s, e, "ES_DNI", "dni"))
        if L == 9 and t[0] in "XYZ" and t[8] in UP and alld(t[1:8], 7): stat("nie", ["ES_NIE"] * nie_ok(t)); nie_ok(t) and tc.append((s, e, "ES_NIE", "nie"))
        if L == 10 and pan_ok(t) and has_ctx(text, s, e, "IN_PAN"): add(s, e, "IN_PAN", 1)
        if L == 15 and gstin_ok(t): add(s, e, "IN_GSTIN", 2)
        if L >= 4 and (j := iban_end(f, s)): add(s, j, "IBAN", 2)
    gated = lambda k, ty: density_gated(rule, thr, runs_min, st.get(k), ty)
    for s, e, ty, k in tc:
        if not gated(k, ty) or has_ctx(text, s, e, ty): add(s, e, ty, 2)
    for s, e, d, sep in dcs:
        for ty in dtypes(d, sep):
            if not gated(len(d), ty) or has_ctx(text, s, e, ty): add(s, e, ty, 2)
        for ty in wtypes(d, sep):
            if has_ctx(text, s, e, ty): add(s, e, ty, 1)
    i = text.find("@")  # email
    while i >= 0:
        a = i; b = i + 1
        while a > 0 and text[a - 1] in LOC: a -= 1
        while b < n and text[b] in DOM: b += 1
        while b > i + 1 and text[b - 1] in ".-": b -= 1
        if email_ok(text[a:b]): add(a, b, "EMAIL", 2)
        i = text.find("@", i + 1)
    i = f.find("+")  # +CC telefon
    while i >= 0:
        j = i + 1; dg = 0; end = i
        while j < n:
            k = j
            while k < n and isdig(f[k]): k += 1
            if k == j or dg + k - j > 15: break
            dg += k - j; end = k; j = k
            if j + 1 < n and f[j] in " -" and isdig(f[j + 1]): j += 1
            else: break
        if (i == 0 or not an(f[i - 1])) and not (end < n and isal(f[end])) and phone_ok(f[i:end]): add(i, end, "PHONE_E164", 2)
        i = f.find("+", i + 1)
    for s, e in us_phones(f):
        if has_ctx(text, s, e, "PHONE_E164"): add(s, e, "PHONE_E164", 1)
    for s, e in scan_prefixed(text): add(s, e, "SECRET_PREFIXED", 3)
    for s, e in scan_assigned(text, text.translate(LOW), key_rule): add(s, e, "SECRET_ASSIGNED", 3)
    for s, e in term_spans(text, terms): c.append((s, e, "TERM", 0))
    return c

def tier(ty): return 0 if ty == "TERM" else 3 if ty.startswith("SECRET") else 1 if ty in WEAK else 2

def resolve(c):  # SECRET > guclu > zayif; esitlikte uzun; sonra baslangic, tur sirasi
    c = sorted(c, key=lambda x: (-x[3], x[0] - x[1], x[0], TYPES.index(x[2]) if x[2] in TYPES else len(TYPES)))  # vault gecisi TYPE kodu tasir
    occ = bytearray(max((x[1] for x in c), default=0)); out = []
    for s, e, ty, _ in c:
        if not any(occ[s:e]): occ[s:e] = b"\1" * (e - s); out.append((s, e, ty))
    return sorted(out)

# ---------------- terms.txt (SPEC §8): mask literal + <= 8 varyant, allow = tam deger muafiyeti ----------------
NOLATIN = ((0xAC00, 0xD7AF), (0x4E00, 0x9FFF), (0x3040, 0x30FF), (0x0900, 0x097F))  # Hangul, Han, Kana, Devanagari: sinir aranmaz, >= 2 karakter
TR_UP = {ord("i"): "İ", ord("ı"): "I"}; TR_LOW = {ord("İ"): "i", ord("I"): "ı"}
def _noL(s): return any(a <= ord(c) <= b for c in s for a, b in NOLATIN)
def _ascii(s): return "".join(c for c in unicodedata.normalize("NFD", s.replace("ı", "i").replace("ß", "ss")) if not unicodedata.combining(c))
def term_variants(lit, lower=True):  # yazildigi gibi; BUYUK/kucuk (TR + genel); ASCII katlama (+ DE: ae/oe/ue); en fazla 8, sirali tekil
    de = lit.translate({ord("ä"): "ae", ord("ö"): "oe", ord("ü"): "ue", ord("Ä"): "Ae", ord("Ö"): "Oe", ord("Ü"): "Ue"})
    v = [lit, lit.translate(TR_UP).upper(), lit.upper()] + ([lit.translate(TR_LOW).lower(), lit.lower()] if lower else []) + [_ascii(lit), _ascii(de)]
    return list(dict.fromkeys(x for x in v if x))[:8]

def term_spans(text, terms):
    if not terms: return []
    ms = terms.get("mask", ())
    if len(ms) > 512: raise ValueError("terms: > 512 satir")
    out = []
    for lit in ms:
        lat = not _noL(lit)
        if (lat and sum(c.isalpha() for c in lit) < 3) or (not lat and len(lit) < 2): raise ValueError("terms: cok kisa %r" % lit)
        for v in term_variants(lit, terms.get("lower", True)):
            i = text.find(v)
            while i >= 0:
                e = i + len(v)
                if not lat or ((i == 0 or not text[i - 1].isalnum()) and (e == len(text) or not text[e].isalnum())): out.append((i, e))
                i = text.find(v, i + 1)
    return sorted(set(out))

def _allow(sp, text, terms): return [x for x in sp if text[x[0]:x[1]] not in (terms or {}).get("allow", ())]

def detect(text, density_rule="always", density_threshold=0.30, density_min_runs=8, key_rule="spec", terms=None):
    # density_rule="always": SPEC §3.7 (yogunluk kurali yok). Diger kurallar yalniz verify.py karsilastirmasi icindir.
    return _allow(resolve(_cands(text, density_rule, density_threshold, density_min_runs, key_rule, terms)), text, terms)

def merge_spans(sp):  # SPEC §3.9: kismi kesisimde BIRLESIM, tip = yuksek oncelik (tier, sonra uzun)
    out = []
    for s, e, ty in sorted(set(sp), key=lambda x: (x[0], x[0] - x[1], TYPES.index(x[2]) if x[2] in TYPES else len(TYPES))):
        if out and s < out[-1][1]:
            ps, pe, pt = out[-1]; out[-1] = (ps, max(pe, e), pt if (tier(pt), pe - ps) >= (tier(ty), e - s) else ty)
        else: out.append((s, e, ty))
    return out

def key_words(k): return " ".join(name_parts(k, False))  # JSON anahtar adi -> baglam metni (`my_number`/`myNumber` -> `my number`)

def detect_leaf(value, key_name=None, **kw):
    """B5-b: yaprak degeri + yaprağın kendi JSON anahtar adi. Anahtar adi (1) baglam kelimesi (`<anahtar>: ` oneki) ve (2) atama anahtari (SPEC §3.8 grubu) sayilir."""
    sp = detect(value, **kw)
    if key_name:
        pre = key_words(key_name) + ": "
        sp += [(a - len(pre), b - len(pre), ty) for a, b, ty in detect(pre + value, **kw) if a >= len(pre)]
        g = spec_group(key_name)
        if g and aval_spec(value, g, (key_name + " " + value).lower()): sp.append((0, len(value), "SECRET_ASSIGNED"))
        sp = merge_spans(sp)
    return sp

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

def detect_escaped(raw, depth=2, merge="union", **kw):
    """JSON-kacisli ham metin: decode -> detect; decode edilmis metin `{`/`[` ile basliyorsa (gecerli JSON) her string degeri re-entrant taranir (depth cap 2, ofset haritasi bilesimi); span'ler HAM ofsetlerde.
    merge='union': SPEC §3.2 + §3.9 (dis duz tarama + ic yaprak taramasi, kismi kesisimde birlesim). merge='inner' (OLCUM ADAYI, SPEC degil): ic yaprak span'iyle kesisen dis span atilir."""
    t, om = json_unescape(raw); sp = detect(t, **kw)
    lv = json_str_leaves(t) if depth > 1 and t.lstrip()[:1] in ("{", "[") else None
    inner = [(a + x, a + y, ty) for a, b in lv or () for x, y, ty in detect_escaped(t[a:b], depth - 1, merge, **kw)]
    if merge == "inner": sp = [o for o in sp if not any(o[0] < i1 and i0 < o[1] for i0, i1, _ in inner)]
    return [(om[a], om[b], ty) for a, b, ty in (merge_spans(sp + inner) if lv else sp)]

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
    "SECRET_PREFIXED": lambda s: any(a == 0 and b == len(s) for a, b in scan_prefixed(s)), "SECRET_ASSIGNED": lambda s: aval_spec(s, "A", "")}

# ---------------- maskeleme / geri yukleme ----------------
def ph_of(key, ty, v):  # SPEC §3.11: TYPE kodu + base32lower(HMAC-SHA256(k, TYPE || 0x00 || deger))[:10]
    c = TYPE_CODE.get(ty, ty)
    return "[[%s_%s]]" % (c, base64.b32encode(hmac.new(key, (c + "\0" + v).encode(), hashlib.sha256).digest()).decode().lower()[:10])

def redact(text, key, vault=None, terms=None):
    out = dict(vault or {}); c = _cands(text, terms=terms)
    for ph, v in sorted((vault or {}).items(), key=lambda x: -len(x[1])):  # vault gecisi: bilinen deger tam eslesme
        ty = ph[2:-2].rsplit("_", 1)[0]; i = text.find(v) if v else -1
        while i >= 0:
            e = i + len(v)
            if not (isal(v[0]) and i and isal(text[i - 1])) and not (isal(v[-1]) and e < len(text) and isal(text[e])): c.append((i, e, ty, tier(ty)))
            i = text.find(v, e)
    parts = []; p = 0
    for s, e, ty in _allow(resolve(c), text, terms):
        ph = ph_of(key, ty, text[s:e]); out[ph] = text[s:e]; parts += [text[p:s], ph]; p = e
    return "".join(parts) + text[p:], out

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
    vec = {"TCKN": "12345678950", "TR_VKN": vkn, "DE_STEUER_ID": "86095742719", "ES_DNI": "12345678Z", "ES_NIE": "X1234567L", "JP_MY_NUMBER": my,
           "IN_AADHAAR": aad, "IN_PAN": "ABCPE1234F", "IN_GSTIN": "29ABCDE1234F1ZW", "IBAN": "DE89370400440532013000", "CREDIT_CARD": "4111111111111111",
           "EMAIL": "ali.veli@corp.example.org", "PHONE_E164": "+90 532 123 45 67", "SECRET_PREFIXED": "ghp_" + "aB3dE5gH7jK9mN1pQ3sT5vW7yZ9bD1fH3jL5"}
    more = {"IN_GSTIN": ["33AAACC1206D1ZN"], "IBAN": ["TR330006100519786457841326", "GB82WEST12345698765432"], "CREDIT_CARD": ["5555555555554444", "378282246310005", "6011111111111117", "4111 1111 1111 1111"]}
    def bump(s):  # son karakteri bozar
        c = s[-1]; return s[:-1] + (str((int(c) + 1) % 10) if c.isdigit() else "A" if c != "A" else "B")
    for ty, v in vec.items():
        for x in [v] + more.get(ty, []):
            ok(VALIDATORS[ty](x), "gecmeli " + ty + " " + x)
            if ty in ("TCKN", "TR_VKN", "DE_STEUER_ID", "ES_DNI", "ES_NIE", "JP_MY_NUMBER", "IN_AADHAAR", "IN_GSTIN", "IBAN", "CREDIT_CARD"):
                ok(not VALIDATORS[ty](bump(x)), "bozuk kalmali " + ty + " " + x)
    for ty, x in (("TCKN", "12345678950"), ("CREDIT_CARD", "4111111111111111"), ("IBAN", "DE89370400440532013000"), ("IN_AADHAAR", aad)):
        for i in (i for i in range(len(x)) if x[i].isdigit()):  # her rakam konumunda tek hane bozma
            y = x[:i] + str((int(x[i]) + 1) % 10) + x[i + 1:]
            if not (ty == "IN_AADHAAR" and i == 0 and y[0] in "01"): ok(not VALIDATORS[ty](y), "tek hane %s@%d" % (ty, i))
    ok(not VALIDATORS["IN_AADHAAR"]("123456789010") and verhoeff("123456789010"), "aadhaar ilk hane kurali")
    ok(VALIDATORS["KR_RRN"]("900101-1234567") and not VALIDATORS["KR_RRN"]("901301-1234567") and not VALIDATORS["KR_RRN"]("900101-9234567"), "RRN tarih/G")
    ok(not VALIDATORS["SECRET_ASSIGNED"]("changeme") and not VALIDATORS["SECRET_ASSIGNED"]("${DB_PASSWORD}") and VALIDATORS["SECRET_ASSIGNED"]("hunter2hunter"), "assigned deger")
    ty = lambda t, **k: [x[2] for x in detect(t, **k)]
    # dedektor ornekleri
    ok(detect("TCKN: 12345678950") == [(6, 17, "TCKN")], "TCKN span")
    ok(ty("mail ali.veli@corp.example.org!") == ["EMAIL"] and ty("npm i @scope/pkg") == [], "email")
    ok(ty("IBAN DE89 3704 0044 0532 0130 00 ok") == ["IBAN"] and ty("pay 4111 1111 1111 1111 now") == ["CREDIT_CARD"], "iban/kart")
    ok(ty("no " + my) == [] and ty("マイナンバー：" + my.translate({48 + i: 0xFF10 + i for i in range(10)})) == ["JP_MY_NUMBER"], "JP baglam + tam genislik")
    ok(ty(aad) == [] and ty("आधार " + aad.translate({48 + i: 0x966 + i for i in range(10)})) == ["IN_AADHAAR"], "aadhaar baglam + Devanagari")
    ok(ty("주민등록번호: 900101-1234567") == ["KR_RRN"] and ty("kimlik no: 900101-1234567") == [] and ty("x 900101-1234567") == [], "RRN baglam (SPEC §4 listesi)")
    ok(ty("tel: 05321234567") == ["PHONE_E164"] and ty("05321234567") == [] and ty("ara +90 532 123 45 67") == ["PHONE_E164"], "telefon")
    ok(ty("DNI 12345678Z ve X1234567L") == ["ES_DNI", "ES_NIE"] and ty("PAN ABCPE1234F GST 29ABCDE1234F1ZW") == ["IN_PAN", "IN_GSTIN"], "DNI/NIE/PAN/GSTIN")
    ok(ty("AWS AKIAIOSFODNN7EXAMPLE x") == ["SECRET_PREFIXED"] and ty("ghp_" + "a" * 36) == [], "prefix + sahte entropi")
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
           '"integrity": "sha512-AbC+12345678950/4111111111111111+AKIAIOSFODNN7EXAMPLE==" %s' % (hx, hx * 1 + hx[:24], "1234567890123456789012345678901234567890"))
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
    samples = ["", "merhaba dunya", "TCKN: 12345678950", "mail ali.veli@corp.example.org, tel +90 532 123 45 67", "IBAN DE89 3704 0044 0532 0130 00 ve kart 4111 1111 1111 1111",
               "マイナンバー：" + my, "आधार " + aad, "AWS AKIAIOSFODNN7EXAMPLE key", "DB_PASSWORD=hunter2hunter\nX=1\n", "t " + jwt, pem, "postgres://app:s3cretPw9@db.internal/x",
               "dizi a[[1,2]] ve [[ -n x ]] ve [x] [[", "ES 12345678Z, NIE X1234567L", "VKN " + vkn + " ve " + vkn, "Steuer-ID 86095742719.", "KR 주민등록번호 900101-1234567",
               "token=ghp_" + "aB3dE5gH7jK9mN1pQ3sT5vW7yZ9bD1fH3jL5" + " " + "ghp_" + "aB3dE5gH7jK9mN1pQ3sT5vW7yZ9bD1fH3jL5", "a@b.co a@b.co a@b.co", "GSTIN 33AAACC1206D1ZN PAN ABCPE1234F",
               "[[TCKN_0000000000]] bozuk [[tckn_0123456789]]", "ünïcödé ş ğ İ ı 12345678950 çğ", "+1 202 555 0143 / +44 20 7946 0958", neg, "\n".join(good)]
    for x in samples:
        r, v = redact(x, K)
        ok(restore(r, v) == x, "gidis-donus %r" % x[:30])
        ok(redact(x, K) == (r, v) and redact(x, K)[0].encode() == r.encode() and detect(x) == detect(x), "determinizm %r" % x[:30])
    ok(len(samples) >= 20, "20+ ornek")
    r, v = redact("tel +90 532 123 45 67 ve TCKN 12345678950", K)
    ok(r.count("[[") == 2 and "12345678950" not in r and redact("TCKN 12345678950", b"baska")[0] != redact("TCKN 12345678950", K)[0], "placeholder / anahtar")
    ok(list(v)[0].startswith("[[PHONE_") and len(list(v)[0]) == len("[[PHONE_]]") + 10, "placeholder biçimi")
    r1, v1 = redact("マイナンバー " + my, K); r2, v2 = redact("bos metin " + my + " son", K, v1)
    ok("[[" in r2 and my not in r2 and ty("bos metin " + my) == [], "vault gecisi")
    ok(restore("[[TCKN_0000000000]] [[tckn_x]]", v) == "[[TCKN_0000000000]] [[tckn_x]]", "bozuk placeholder dokunulmaz")
    # akis
    big = "mail ali.veli@corp.example.org, TCKN 12345678950; a[[1,2]] [[ -n x ]] [[TCKN_0000000000]] [x] AKIAIOSFODNN7EXAMPLE sonra 田中さん[["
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
    raw = json.dumps("üç  😀 TCKN: 12345678950\nDB_PASSWORD=hunter2hunter \"q\" a/b マイナンバー：" + my + " \\x", ensure_ascii=True)[1:-1]
    dec, om = json_unescape(raw)
    ok(dec == json.loads('"' + raw + '"') and len(om) == len(dec) + 1 and om[0] == 0 and om[-1] == len(raw) and om == sorted(om), "json_unescape")
    ok(json_unescape("a\\/b\\\\c\\\"d\\n\\ud83d\\ude00x") [0] == 'a/b\\c"d\n😀x' and json_unescape("\\q\\u12")[0] == "\\q\\u12", "json_unescape kacislar / bozuk")
    for r_ in (raw, json.dumps("üç 😀 TCKN: 12345678950\nDB_PASSWORD=hunter2hunter マイナンバー：" + my, ensure_ascii=False)[1:-1]):
        sp = detect_escaped(r_)
        ok([t_ for _, _, t_ in sp][:2] == ["TCKN", "SECRET_ASSIGNED"] and len(sp) == 3, "detect_escaped turler %r" % sp)
        ok(r_[sp[0][0]:sp[0][1]] == "12345678950" and r_[sp[1][0]:sp[1][1]] == "hunter2hunter" and r_[sp[2][0]:sp[2][1]] == my, "detect_escaped ham ofset")
    ok(detect_escaped("TCKN: 12345678950") == detect("TCKN: 12345678950") and detect_escaped("") == [], "detect_escaped kacissiz = detect")
    ok(detect_escaped('{"k":"TCKN: \\u0031\\u0032345678950"}') == [(12, 33, "TCKN")], "detect_escaped \\uXXXX ofseti %r" % detect_escaped('{"k":"TCKN: \\u0031\\u0032345678950"}'))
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
    for ng in ("cache_key=" + v20, "primary_key=" + v20, "pageToken=" + v20, "signingKey=" + v20, "github_token=" + v20, "license_key=" + v20, "passphrase=" + v20, "x-api-key: " + v20,
               "GITHUB_TOKEN=abc12345", "api_key=Zk3pQ9", "password=12345678", "password=87654321", "password=abcdefgh", "password=aaaaaaaaaa", "password_hash=hunter2hunter",
               "password = <hunter2hunter>", "password=${DB_PASS_VALUE}", "password=process.env.DB_PASS", "password=" + "Zk3pQ9rT5v" * 15 + "Z", "password: 5f4dcc3b5aa765d61d8327deb882cf99 # md5 hash"):
        ok(ty(ng) == [], "spec anahtar tetiklemez " + ng[:40])
    ok(ty("password: 5f4dcc3b5aa765d61d8327deb882cf99") == ["SECRET_ASSIGNED"], "hex yalniz hash baglaminda reddedilir")
    ok(ty("pageToken=" + v20, key_rule="old") == ["SECRET_ASSIGNED"] and ty("token=hunterhunter", key_rule="old") == [] and ty("token=hunterhunter") == [], "key_rule old: token parcasi dahil, alfabetik deger red")
    ok(detect_leaf("hunter2hunter", "password") == [(0, 13, "SECRET_ASSIGNED")] and detect_leaf("hunter2hunter") == [] and detect_leaf("abc", "password") == [] and detect_leaf(v20, "GITHUB_TOKEN") == [(0, 20, "SECRET_ASSIGNED")], "detect_leaf password")
    ok(detect_leaf(my, "my_number") == [(0, 12, "JP_MY_NUMBER")] and detect_leaf(my, "myNumber") == [(0, 12, "JP_MY_NUMBER")] and detect_leaf(my) == [] and detect_leaf(my, "order_id") == [], "detect_leaf my_number")
    ok(detect_leaf(vkn, "vergi_no") == [(0, 10, "TR_VKN")] and detect_leaf("900101-1234567", "주민등록번호") == [(0, 14, "KR_RRN")] and detect_leaf("12345678950", "tc_kimlik_no") == [(0, 11, "TCKN")] and detect_leaf(aad, "uid") == [(0, 12, "IN_AADHAAR")], "detect_leaf tur anahtarlari")
    inner = json.dumps({"stdout": "x\n12345678950 ve\nDB_PASSWORD=hunter2hunter"}); raw2 = json.dumps(inner)[1:-1]
    ok([raw2[a:b] for a, b, _ in detect_escaped(raw2)] == ["12345678950", "hunter2hunter"] and [raw2[a:b] for a, b, _ in detect_escaped(raw2, depth=1)] == ["hunter2hunter"], "detect_escaped re-entrant: %r" % [raw2[a:b] for a, b, _ in detect_escaped(raw2)])
    tm = lambda t, **m: detect(t, terms=m)
    ok(tm("Ahmet'in kitabı", mask=["Ahmet"]) == [(0, 5, "TERM")] and tm("Ahmetin kitabı", mask=["Ahmet"]) == [] and tm("We cancel. can you?", mask=["Can"]) == [(11, 14, "TERM")], "terms: apostrof siniri, alt-dizi tuzagi")
    tv = term_variants("Deniz")
    ok({"Deniz", "DENİZ", "DENIZ", "deniz"} <= set(tv) and len(tv) <= 8 and tv[0] == "Deniz" and "Ayse Yilmaz" in term_variants("Ayşe Yılmaz") and {"Mueller", "Muller"} <= set(term_variants("Müller")), "terms varyantlari %r" % tv)
    ok(tm("これは田中さん", mask=["田中"]) == [(3, 5, "TERM")] and detect("TCKN: 12345678950", terms={"allow": ["12345678950"]}) == [] and detect("TCKN: 12345678950") != [], "terms CJK sinirsiz + allow")
    try: detect("x", terms={"mask": ["Al"]}); ok(False, "Latin < 3 harf hata")
    except ValueError: pass
    for t_ in ("tel: 05321234567", "tel: 0532 123 45 67", "teléfono 612345678", "móvil 612 345 678", "電話 090-1234-5678", "전화 010-1234-5678", "mobile 9876543210", "phone (202) 555-0143"):
        ok(ty(t_) == ["PHONE_E164"], "ulusal mobil " + t_)
    for t_ in ("612345678", "9876543210", "tel: 15321234567", "tel: 5321234567", "mobile 1234567890", "phone (102) 555-0143", "tel: 0151 23456789"):
        ok(ty(t_) == [], "ulusal mobil degil " + t_)
    vt = {"[[NATID_aaaaaaaaaa]]": "12345678950", "[[NATID_bbbbbbbbbb]]": "86095742719"}; vtx = "x 123 456 789 50 y 86095742719 z"
    ok(vault_spans(vtx, vt, "cap", 1) == [] and vault_spans(vtx, vt, "cap", 2) == [(19, 30)] and vault_spans(vtx, vt, "hash", 1) == [(2, 16), (19, 30)], "vault_spans stratejileri")
    ok(ty("Zsk-ant-api03-aB3dE5gH7jK9mN1pQ3sT5vW7") == ["SECRET_PREFIXED"] and ty("sk_live_aB3dE5gH7jK9mN1pQ3sT5vW7") == ["SECRET_PREFIXED"] and ty("sk_live_aB3dE5gH7jK9") == [] and ty("ZAKIAIOSFODNN7EXAMPLE") == [], "prefix: uzun onekte sol sinir yok, min 20")
    ok({r_ for _, _, r_ in scan_prefixed_rules("AKIAIOSFODNN7EXAMPLE " + jwt)} == {"AKIA", "JWT"} and FOLD[0xFF21] == 65 and FOLD[0x30FC] == 45, "kural adlari + fold FF01-FF5E")
    if bad: print("\n".join("FAIL: " + b for b in bad[:30])); print("SELFTEST FAIL (%d)" % len(bad)); sys.exit(1)
    print("max_holdback (200 rastgele bolunme, en kotu) = %d; L_MAX = %d" % (worst, L_MAX)); print("SELFTEST OK")

if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]: selftest()
    else: sys.exit("kullanim: python experiments/ref.py selftest")
