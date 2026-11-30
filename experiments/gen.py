#!/usr/bin/env python3
"""Seeded, labelled synthetic test-data generator (stdlib only, Python 3.12).

Deliberately shares NO code with the detector (experiments/ref.py): generators and the
selftest checkers below are written from research/02 + research/03 only.
Determinism: only random.Random(seed); no hash(), time, os.urandom, set iteration.
Usage: gen.py corpus --seed S --n N | negatives --seed S --kb K | selftest
"""
import base64, datetime, json, random, re, string, sys
from collections import Counter

DIG, UP = string.digits, string.ascii_uppercase
ALN = string.ascii_letters + DIG
B64U = ALN + "-_"
HEX = "0123456789abcdef"

def random_run(rng, length):
    return "".join(rng.choices(DIG, k=length))

def _pick(rng, alpha, n):
    return "".join(rng.choices(alpha, k=n))

def _b64(rng, nbytes):  # eyJ filtered so negatives never look like a JWT head
    return base64.b64encode(rng.randbytes(nbytes)).decode().replace("eyJ", "eyK")

def _b64u(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")

# ---------------------------------------------------------------- valid generators
def tckn(rng):
    d = [rng.randint(1, 9)] + [rng.randint(0, 9) for _ in range(8)]
    d.append((sum(d[0::2]) * 7 - sum(d[1::2])) % 10)
    d.append(sum(d) % 10)
    return "".join(map(str, d))

def tr_vkn(rng):
    d = [rng.randint(0, 9) for _ in range(9)]
    s = 0
    for i, x in enumerate(d):
        t = (x + 9 - i) % 10
        r = (t * 2 ** (9 - i)) % 9
        s += 9 if (t != 0 and r == 0) else r
    return "".join(map(str, d)) + str((10 - s % 10) % 10)

def de_steuer(rng):
    while True:  # one value repeats 2-3x (never 3 in a row), others unique
        rep, k = rng.randint(0, 9), rng.choice((2, 3))
        d = [rep] * k + rng.sample([x for x in range(10) if x != rep], 10 - k)
        rng.shuffle(d)
        if d[0] and not any(d[i] == d[i + 1] == d[i + 2] for i in range(8)):
            break
    p = 10
    for x in d:
        s = (x + p) % 10 or 10
        p = 2 * s % 11
    return "".join(map(str, d)) + str((11 - p) % 10)

L23 = "TRWAGMYFPDXBNJZSQVHLCKE"

def es_dni(rng):
    n = rng.randrange(10**8)
    return f"{n:08d}{L23[n % 23]}"

def es_nie(rng):
    p, n = rng.randrange(3), rng.randrange(10**7)
    return "XYZ"[p] + f"{n:07d}" + L23[int(f"{p}{n:07d}") % 23]

def jp_my_number(rng):
    d = [rng.randint(0, 9) for _ in range(11)]
    r = sum(x * w for x, w in zip(d, (6, 5, 4, 3, 2, 7, 6, 5, 4, 3, 2))) % 11
    return "".join(map(str, d)) + str(0 if r <= 1 else 11 - r)

def kr_rrn(rng):  # post-2020 numbers have random last digit: half legacy-checksummed, half random
    y, m, dd = rng.randint(1920, 2024), rng.randint(1, 12), rng.randint(1, 28)
    g = rng.choice((1, 2) if y < 2000 else (3, 4))
    s = f"{y % 100:02d}{m:02d}{dd:02d}{g}{random_run(rng, 5)}"
    c = (11 - sum(int(x) * w for x, w in zip(s, (2, 3, 4, 5, 6, 7, 8, 9, 2, 3, 4, 5))) % 11) % 10
    return f"{s[:6]}-{s[6:]}{c if rng.random() < .5 else rng.randint(0, 9)}"

_D = [[0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 2, 3, 4, 0, 6, 7, 8, 9, 5], [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
      [3, 4, 0, 1, 2, 8, 9, 5, 6, 7], [4, 0, 1, 2, 3, 9, 5, 6, 7, 8], [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
      [6, 5, 9, 8, 7, 1, 0, 4, 3, 2], [7, 6, 5, 9, 8, 2, 1, 0, 4, 3], [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
      [9, 8, 7, 6, 5, 4, 3, 2, 1, 0]]
_P = [[0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 5, 7, 6, 2, 8, 3, 0, 9, 4], [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
      [8, 9, 1, 6, 0, 4, 3, 5, 2, 7], [9, 4, 5, 3, 1, 2, 6, 8, 7, 0], [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
      [2, 7, 9, 3, 8, 0, 6, 4, 1, 5], [7, 0, 4, 6, 9, 1, 3, 2, 5, 8]]

def in_aadhaar(rng):
    s = rng.choice("23456789") + random_run(rng, 10)
    c = 0
    for i, ch in enumerate(reversed(s)):
        c = _D[c][_P[(i + 1) % 8][int(ch)]]
    s += str([0, 4, 3, 2, 1, 5, 6, 7, 8, 9][c])
    return f"{s[:4]} {s[4:8]} {s[8:]}" if rng.random() < .5 else s

def in_pan(rng):
    return _pick(rng, UP, 3) + rng.choice("PPPABCFGHJLT") + _pick(rng, UP, 1) + random_run(rng, 4) + _pick(rng, UP, 1)

def in_gstin(rng):
    s = f"{rng.randint(1, 37):02d}" + in_pan(rng) + rng.choice("123456789" + UP) + "Z"
    a, t = DIG + UP, 0
    for i, ch in enumerate(s):
        p = a.index(ch) * (1 + i % 2)
        t += p // 36 + p % 36
    return s + a[(36 - t % 36) % 36]

def iban(rng):
    cc = rng.choice(("TR", "DE", "ES"))
    bban = {"TR": lambda: random_run(rng, 5) + "0" + random_run(rng, 16),
            "DE": lambda: random_run(rng, 18), "ES": lambda: random_run(rng, 20)}[cc]()
    n = int("".join(str(int(c, 36)) for c in bban + cc + "00"))
    return f"{cc}{98 - n % 97:02d}{bban}"

def credit_card(rng):
    if rng.random() < 1 / 3:
        pre, n, grp = rng.choice(("34", "37")), 15, (4, 6, 5)
    else:
        pre, n, grp = rng.choice(("4", str(rng.randint(51, 55)), str(rng.randint(2221, 2720)))), 16, (4, 4, 4, 4)
    body = pre + random_run(rng, n - 1 - len(pre))
    s = 0
    for i, ch in enumerate(reversed(body)):
        x = int(ch) * (2 if i % 2 == 0 else 1)
        s += x - 9 if x > 9 else x
    num = body + str((10 - s % 10) % 10)
    if rng.random() < .5:
        cuts = [sum(grp[:i]) for i in range(len(grp) + 1)]
        num = " ".join(num[a:b] for a, b in zip(cuts, cuts[1:]))
    return num

def email(rng):
    return (_pick(rng, string.ascii_lowercase, rng.randint(3, 8)) + rng.choice((".", "_", "")) +
            _pick(rng, string.ascii_lowercase + DIG, rng.randint(2, 5)) + "@" +
            _pick(rng, string.ascii_lowercase, rng.randint(6, 10)) + "." + rng.choice(("com", "org", "net", "de", "es", "tr", "jp", "kr", "in")))

def phone_e164(rng):
    cc, n = rng.choice((("90", 10), ("49", 11), ("34", 9), ("81", 10), ("82", 10), ("91", 10), ("1", 10), ("44", 10)))
    return "+" + cc + rng.choice("123456789") + random_run(rng, n - 1)

def jwt(rng):
    h = {"alg": rng.choice(("HS256", "HS384", "RS256")), "typ": "JWT"}
    p = {"sub": random_run(rng, 10), "iat": rng.randint(1600000000, 1800000000), "name": _pick(rng, string.ascii_lowercase, 6)}
    enc = lambda o: _b64u(json.dumps(o, separators=(",", ":")).encode())
    return f"{enc(h)}.{enc(p)}.{_b64u(rng.randbytes(32))}"

def pem(rng):
    kind = rng.choice(("PRIVATE KEY", "RSA PRIVATE KEY", "EC PRIVATE KEY"))
    b = base64.b64encode(rng.randbytes(rng.randint(150, 900))).decode()
    body = "\n".join(b[i:i + 64] for i in range(0, len(b), 64))
    return f"-----BEGIN {kind}-----\n{body}\n-----END {kind}-----"

SECRET_RULES = ("sk-ant", "sk-proj", "ghp", "github_pat", "AKIA", "xoxb", "AIza", "glpat", "npm", "hf", "sk_live", "JWT", "PEM")  # sirasi SHAPES ile ayni

def secret_prefixed_r(rng):  # -> (kural, deger); rng tuketimi eski secret_prefixed ile ayni
    fns = (
        lambda: "sk-ant-api03-" + _pick(rng, B64U, 93) + "AA",
        lambda: "sk-proj-" + _pick(rng, ALN, 74) + "T3BlbkFJ" + _pick(rng, ALN, 74),
        lambda: "ghp_" + _pick(rng, ALN, 36),
        lambda: "github_pat_" + _pick(rng, ALN, 22) + "_" + _pick(rng, ALN, 59),
        lambda: "AKIA" + _pick(rng, UP + "234567", 16),
        lambda: f"xoxb-{random_run(rng, 12)}-{random_run(rng, 12)}-{_pick(rng, ALN, 24)}",
        lambda: "AIza" + _pick(rng, B64U, 35),
        lambda: "glpat-" + _pick(rng, B64U, 20),
        lambda: "npm_" + _pick(rng, string.ascii_lowercase + DIG, 36),
        lambda: "hf_" + _pick(rng, string.ascii_letters, 34),
        lambda: "sk_live_" + _pick(rng, ALN, 24),
        lambda: jwt(rng), lambda: pem(rng))
    i = rng.choice(range(len(fns)))
    return SECRET_RULES[i], fns[i]()

def secret_prefixed(rng):
    return secret_prefixed_r(rng)[1]

def secret_assigned(rng):  # alphabet avoids quotes, backslash, space, comma, '=' and '@'
    return _pick(rng, ALN + "-_.!%^*+", rng.randint(16, 40))

VALID = {"TCKN": tckn, "TR_VKN": tr_vkn, "DE_STEUER_ID": de_steuer, "ES_DNI": es_dni, "ES_NIE": es_nie,
         "JP_MY_NUMBER": jp_my_number, "KR_RRN": kr_rrn, "IN_AADHAAR": in_aadhaar, "IN_PAN": in_pan,
         "IN_GSTIN": in_gstin, "IBAN": iban, "CREDIT_CARD": credit_card, "EMAIL": email,
         "PHONE_E164": phone_e164, "SECRET_PREFIXED": secret_prefixed, "SECRET_ASSIGNED": secret_assigned}

# ---------------------------------------------------------------- corpus
LOCS = ("tr", "en", "de", "es", "ja", "ko", "hi")
LOC_T = {"tr": ("TCKN", "TR_VKN", "IBAN"), "en": ("CREDIT_CARD", "EMAIL", "PHONE_E164", "SECRET_PREFIXED"),
         "de": ("DE_STEUER_ID", "IBAN"), "es": ("ES_DNI", "ES_NIE", "IBAN"), "ja": ("JP_MY_NUMBER",),
         "ko": ("KR_RRN",), "hi": ("IN_AADHAAR", "IN_PAN", "IN_GSTIN")}
GENERIC = ("CREDIT_CARD", "EMAIL", "PHONE_E164", "SECRET_PREFIXED")
CTX = {"TCKN": "TC kimlik no", "TR_VKN": "vergi kimlik no", "DE_STEUER_ID": "Steuer-ID", "ES_DNI": "DNI",
       "ES_NIE": "NIE", "JP_MY_NUMBER": "マイナンバー", "KR_RRN": "주민등록번호", "IN_AADHAAR": "आधार",
       "IN_PAN": "PAN", "IN_GSTIN": "GSTIN", "IBAN": "IBAN", "CREDIT_CARD": "card", "EMAIL": "email",
       "PHONE_E164": "tel", "SECRET_PREFIXED": "token"}
KEYS = ("DB_PASSWORD", "API_SECRET", "SECRET_KEY", "AUTH_TOKEN", "REDIS_PASSWORD", "JWT_SECRET", "SMTP_PASS", "CLIENT_SECRET")
WORDS = ("user", "order", "invoice", "session", "report", "cache", "queue", "worker", "batch", "audit", "config", "client", "ledger", "export")
# (template, holdout). Tokens: @V value (exactly once), @K key, @C context word, @W word, @I int
TPL = {
    "env": [("@K=@V", 0), ('@K="@V"', 0), ('export @K="@V"', 0), ("set @K=@V", 1), ("@K: '@V'  # rotated @I", 1)],
    "json_log": [('{"level":"info","ts":@I,"@K":"@V"}', 0), ('{"level":"warn","msg":"login","@K":"@V","req":"@W"}', 0),
                 ('{"@K": "@V", "svc": "@W"}', 0), ('{"event":"@W","data":{"@K":"@V"},"ts":@I}', 1),
                 ('[@I] INFO {"@K":"@V"}', 1)],
    "sql_dump": [("INSERT INTO users (id, @K) VALUES (@I, '@V');", 0), ("INSERT INTO @W (@K) VALUES ('@V');", 0),
                 ("INSERT INTO `@W` (`id`,`@K`) VALUES (@I,'@V');", 0), ("INSERT INTO @W VALUES (@I, '@W', '@V', NOW());", 1),
                 ("UPDATE @W SET @K = '@V' WHERE id = @I;", 1)],
    "csv": [("@I,@W,@V,@I", 0), ("@V,@W,@I", 0), ("@I,@V", 0), ('"@W";@V;@I', 1), ("@W|@V|@I", 1)],
    "stack_trace": [('  File "@W.py", line @I, in @W\n    validate("@V")', 0), ("ValueError: invalid @K: @V", 0),
                    ('  File "app/@W.py", line @I\n    raise ValueError("bad @K @V")', 0),
                    ("    at com.@W.@W(@W.java:@I) - invalid value @V", 1), ("Error: cannot parse @V (line @I)", 1)],
    "code": [('@K = "@V"', 0), ('const @W = "@V";', 0), ('String @W = "@V";', 0),
             ("let @W: &str = \"@V\";", 1), ("$@W = '@V'; // @K", 1)],
}
PROSE = {
    "tr": [("Müşterinin @C numarası @V olarak kaydedildi.", 0), ("Lütfen @C bilgisini (@V) kimseyle paylaşmayın.", 0),
           ("Formda @C alanına @V yazılmış.", 1)],
    "en": [("The customer's @C is @V, please verify.", 0), ("Please update the @C (@V) on file.", 0),
           ("Ticket @I mentions @C @V in the notes.", 1)],
    "de": [("Die @C des Kunden lautet @V.", 0), ("Bitte @C @V prüfen.", 0), ("Im Formular steht unter @C der Wert @V.", 1)],
    "es": [("El @C del cliente es @V.", 0), ("Por favor verifique @C @V.", 0), ("En el formulario figura @C @V.", 1)],
    "ja": [("お客様の@Cは@Vです。", 0), ("@C：@V を確認してください。", 0), ("申請書に@C @Vと記載されています。", 1)],
    "ko": [("고객의 @C는 @V입니다.", 0), ("@C @V 를 확인해 주세요.", 0), ("신청서에 @C @V 가 적혀 있습니다.", 1)],
    "hi": [("ग्राहक का @C @V है।", 0), ("कृपया @C @V जाँचें।", 0), ("फ़ॉर्म में @C @V लिखा है।", 1)],
}
CARRIERS = tuple(TPL) + ("prose",)
KEYED = ("env", "json_log", "code")

def _doc(rng):
    carrier, loc, ho = rng.choice(CARRIERS), rng.choice(LOCS), int(rng.random() < .35)
    pool = LOC_T[loc] if carrier == "prose" else LOC_T[loc] + GENERIC
    if carrier in KEYED:
        pool += ("SECRET_ASSIGNED",) * 2
    tpls = [t for t, h in (PROSE[loc] if carrier == "prose" else TPL[carrier]) if h == ho]
    text, spans, keyed, rules = "", [], [], []
    for _ in range(rng.randint(1, 5)):
        ty = rng.choice(pool)
        if ty == "SECRET_PREFIXED": rule, v = secret_prefixed_r(rng); rules.append(rule)  # side field only; span type unchanged
        else: v = VALID[ty](rng)
        v = v.replace("\n", "\\n")  # PEM newlines as literal \n, one line per record
        key = rng.choice(KEYS) if ty.startswith("SECRET") else ty.lower()
        pre, post = rng.choice(tpls).split("@V")
        if ty == "SECRET_ASSIGNED":
            keyed.append("@K" in pre)  # key name is written before the value (document-level info, not part of the span contract)
        fill = lambda s: (s.replace("@K", key).replace("@C", CTX.get(ty, "")).replace("@W", rng.choice(WORDS))
                          .replace("@I", str(rng.randint(1, 99999))))
        pre, post = fill(pre), fill(post)
        text += "\n" if text else ""
        spans.append([len(text) + len(pre), len(text) + len(pre) + len(v), ty])
        text += pre + v + post
    return {"text": text, "spans": spans, "carrier": carrier, "locale": loc, "holdout": bool(ho), "assigned_keyed": keyed, "secret_rule": rules}

def corpus(seed, n):
    rng = random.Random(seed)
    for _ in range(n):
        yield _doc(rng)

# ---------------------------------------------------------------- negatives (zero sensitive data, no '@')
def _ident(r):
    return "_".join(r.sample(WORDS, 2)) + str(r.randint(0, 999))

def _ts(r):
    return f"{r.randint(2015, 2026)}-{r.randint(1, 12):02d}-{r.randint(1, 28):02d}T{r.randint(0, 23):02d}:{r.randint(0, 59):02d}:{r.randint(0, 59):02d}Z"

def _uuid(r):
    h = _pick(r, HEX, 32)
    return f"{h[:8]}-{h[8:12]}-4{h[13:16]}-{r.choice('89ab')}{h[17:20]}-{h[20:]}"

def _min_js(r):
    a, b, c, d = (r.choice(string.ascii_lowercase) for _ in range(4))
    arr = ",".join(str(r.randint(0, 999)) for _ in range(r.randint(5, 25)))
    return (f"!function({a},{b}){{var {c}={a}.length,{d}=function({a}){{return {a}*{r.randint(2, 99)}+{r.randint(0, 255)}}};"
            f"for(;{c}--;){b}[{c}]={d}({b}[{c}])}}(window,[{arr}]);")

_NEG = (
    lambda r: f"commit {_pick(r, HEX, 40)}",
    lambda r: f"sha256:{_pick(r, HEX, 64)}  {_ident(r)}.tar.gz",
    lambda r: f"request_id={_uuid(r)} status={r.choice((200, 404, 500))}",
    lambda r: f'      "integrity": "sha512-{_b64(r, 64)}",',
    lambda r: f"[{_ts(r)}] INFO {_ident(r)} completed in {r.randint(1, 900)}ms",
    lambda r: f"ts={r.randint(1400000000, 1790000000)} ts_ms={r.randint(1400000000000, 1790000000000)}",
    lambda r: f"order_no={random_run(r, 11)} ref={random_run(r, 13)}",
    lambda r: f'"version": "{r.randint(0, 20)}.{r.randint(0, 99)}.{r.randint(0, 99)}-beta.{r.randint(1, 9)}"',
    lambda r: f"color: #{_pick(r, HEX, 6)}; background: #{_pick(r, HEX, 3)};",
    lambda r: f'url("data:image/png;base64,{_b64(r, r.randint(40, 120))}")',
    lambda r: f"{_ident(r)} = {_ident(r)}({r.randint(0, 9999)})",
    _min_js,
)

def negatives(seed, kb):
    rng, out, size = random.Random(seed), [], 0
    while True:
        line = rng.choice(_NEG)(rng) + "\n"
        if size + len(line) > kb * 1024:
            return "".join(out)
        out.append(line)
        size += len(line)

# ---------------------------------------------------------------- dense_leaf
LETTERED = ("ES_DNI", "ES_NIE")  # values with letters; every other dense type is all digits

def _id_value(rng, type, length, valid):
    if valid:
        for _ in range(2000):
            v = VALID[type](rng).replace(" ", "").replace("-", "")
            if (v.isdigit() or type in LETTERED) and len(v) == length:
                return v
        raise ValueError(f"{type} cannot yield {length}-char values")
    if type == "ES_DNI":
        return random_run(rng, 8) + rng.choice(UP)
    if type == "ES_NIE":
        return rng.choice("XYZ") + random_run(rng, 7) + rng.choice(UP)
    return random_run(rng, length)

def dense_leaf(seed, n_runs, length, valid_fraction, type):
    rng = random.Random(seed)
    good = set(rng.sample(range(n_runs), round(n_runs * valid_fraction)))  # membership only
    parts, spans, pos = ["id,value\n"], [], 9
    for i in range(n_runs):
        v = _id_value(rng, type, length, i in good)
        row = f"{i},"
        if i in good:
            spans.append([pos + len(row), pos + len(row) + length, type])
        parts.append(row + v + "\n")
        pos += len(row) + length + 1
    return {"text": "".join(parts), "spans": spans}

DENSE_LEN = {"TCKN": 11, "DE_STEUER_ID": 11, "CREDIT_CARD": 16, "ES_DNI": 9, "ES_NIE": 9, "TR_VKN": 10}

def mixed_column(seed, n_rows, type, valid_fraction, with_other_columns):
    """Realistic CSV or SQL-INSERT dump (format chosen by seed): one identity column, optionally amount/date/order-no
    columns; no header row, no context word. Spans = identity values only (quotes excluded)."""
    rng = random.Random(seed)
    length = DENSE_LEN[type]
    good = set(rng.sample(range(n_rows), round(n_rows * valid_fraction)))
    sql, idpos = rng.random() < .5, rng.randrange(4 if with_other_columns else 1)
    table = "t_" + rng.choice(WORDS)
    lines, spans, pos = [], [], 0
    for i in range(n_rows):
        cols = [(_id_value(rng, type, length, i in good), True, True)]  # (text, is_identity, quoted in SQL)
        if with_other_columns:
            amount = f"{rng.randint(1, 99999)}.{rng.randint(0, 99):02d}"
            date = f"{rng.randint(2015, 2026)}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
            order = random_run(rng, rng.choice((8, 10, 11, 12)))
            cols = [(amount, False, False), (date, False, True), (order, False, False)]
            cols.insert(idpos, (_id_value(rng, type, length, i in good), True, True))
        head, sep, tail = (f"INSERT INTO {table} VALUES (", ", ", ");") if sql else ("", ",", "")
        line = head
        for k, (v, is_id, q) in enumerate(cols):
            line += sep if k else ""
            q = "'" if sql and q else ""
            line += q
            if is_id and i in good:
                spans.append([pos + len(line), pos + len(line) + len(v), type])
            line += v + q
        line += tail + "\n"
        lines.append(line)
        pos += len(line)
    return {"text": "".join(lines), "spans": spans}

# ---------------------------------------------------------------- B3-B6 ureteclari (ref.py ile kod paylasimi YOK)
BENIGN_NAMES = (
    "primary_key", "foreign_key", "sort_key", "cache_key", "partition_key", "shard_key", "lookup_key", "idempotency_key", "group_key", "hash_key",
    "range_key", "object_key", "s3_key", "row_key", "map_key", "i18n_key", "translation_key", "route_key", "keyboard", "keymap", "keycode", "keyword",
    "monkey", "donkey", "turkey", "hockey", "tokenizer", "tokenizer_path", "token_count", "max_tokens", "num_tokens", "token_type", "token_endpoint",
    "tokens_per_second", "pageToken", "nextPageToken", "next_page_token", "csrfToken", "passenger_count", "passage_id", "passthrough", "bypass_cache",
    "bypassAuth", "compass_heading", "trespass_count", "author", "author_name", "authors", "authority", "authorization_header", "auth_mode", "auth_provider",
    "auth_url", "auth_method", "private_ip", "private_subnet", "privateNetwork", "secretary", "secret_name", "secret_manager_region", "password_policy",
    "password_min_length", "password_field", "password_reset_url", "show_password", "forgot_password_link", "passwordless", "credentials_path",
    "credential_provider", "OLDPWD", "PWD", "cwd", "api_key_header", "private_registry")
SECRET_NAMES = (
    "ENCRYPTION_KEY", "encryption_key", "SIGNING_KEY", "signingKey", "license_key", "LICENSE_KEY", "passphrase", "PASSPHRASE", "apiToken", "API_TOKEN", "ACCESS_TOKEN",
    "accessToken", "access_token", "auth_token", "AUTH_TOKEN", "authToken", "GITHUB_TOKEN", "GH_TOKEN", "NPM_TOKEN", "SLACK_BOT_TOKEN", "SENTRY_AUTH_TOKEN", "DISCORD_TOKEN",
    "TELEGRAM_BOT_TOKEN", "HF_TOKEN", "STRIPE_API_KEY", "STRIPE_SECRET_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "SENDGRID_API_KEY", "api_key", "apiKey", "API_KEY",
    "x-api-key", "X_API_KEY", "private_key", "privateKey", "PRIVATE_KEY", "secret", "SECRET", "secret_key", "SECRET_KEY", "client_secret", "clientSecret", "CLIENT_SECRET",
    "app_secret", "jwt_secret", "JWT_SECRET", "webhook_secret", "session_secret", "SMTP_PASS", "SMTP_PASSWORD", "smtp_pass", "db_pass", "DB_PASSWORD", "db_password",
    "dbPassword", "REDIS_PASSWORD", "MYSQL_PWD", "ldapPwd", "root_password", "admin_pass", "passwd", "password", "passwort", "user_password", "credentials",
    "DB_CREDENTIALS", "aws_secret_access_key", "AWS_SECRET_ACCESS_KEY", "bearer_token", "refresh_token", "REFRESH_TOKEN", "deploy_key", "DEPLOY_KEY", "master_key",
    "MASTER_KEY", "hmac_key", "HMAC_KEY", "session_key", "SESSION_KEY")

def id_dump(seed, n, weak=False):
    """B3 1. tur dokumu: n gecerli kimlik, duz yazim. weak=True: baglamli (JP/KR/Aadhaar) satirlar. -> {"text", "spans": [[a, b, tur]]}"""
    rng = random.Random(seed)
    types, w = (("JP_MY_NUMBER", "KR_RRN", "IN_AADHAAR"), (1, 1, 1)) if weak else (("TCKN", "DE_STEUER_ID", "CREDIT_CARD", "IBAN", "ES_DNI"), (4, 2, 2, 1, 1))
    parts, spans, pos = [], [], 0
    for i in range(n):
        ty = rng.choices(types, weights=w)[0]
        v = VALID[ty](rng).replace(" ", "")
        head = f"{CTX[ty]}: " if weak else f"{i},"
        spans.append([pos + len(head), pos + len(head) + len(v), ty])
        parts.append(head + v + "\n"); pos += len(parts[-1])
    return {"text": "".join(parts), "spans": spans}

def assistant_turn(seed, values, k):
    """B3 2. tur 'asistan' metni: values'tan rastgele k tanesi baglam kelimesi olmadan, acik degerle (duz / bosluk / tire ayracli). -> {"text", "planted": [[a, b, deger, bicim]]}"""
    rng = random.Random(seed); text, planted = "", []
    for i in rng.sample(range(len(values)), k):
        v, form = values[i], rng.choices(("plain", "space", "dash"), weights=(6, 2, 2))[0]
        flat = v.replace("-", "").replace(" ", "")
        shown = v if form == "plain" else ("-" if form == "dash" else " ").join(flat[j:j + 4] for j in range(0, len(flat), 4))
        pre = f"{rng.choice(WORDS)} {rng.choice(WORDS)} "
        planted.append([len(text) + len(pre), len(text) + len(pre) + len(shown), v, form])
        text += pre + shown + f" {rng.choice(WORDS)}.\n"
    return {"text": text, "planted": planted}

NAT_CTX = {"TR": "tel", "DE": "Tel", "ES": "teléfono", "JP": "電話", "KR": "전화", "IN": "mobile", "US": "phone"}

def _grp(d, sizes, sep):
    out, p = [], 0
    for s in sizes:
        out.append(d[p:p + s]); p += s
    return sep.join(x for x in out + [d[p:]] if x)

def phone_national(rng, cc):
    """Ulusal cep numarasi (duz ya da ayracli yazim); US yalniz `(NXX) NXX-XXXX`."""
    pl = rng.random() < .5
    if cc == "TR": d = "05" + random_run(rng, 9); return d if pl else _grp(d, (4, 3, 2), " ")
    if cc == "DE": d = "01" + rng.choice("567") + random_run(rng, rng.choice((8, 9))); return d if pl else _grp(d, (4,), " ")
    if cc == "ES": d = rng.choice("67") + random_run(rng, 8); return d if pl else _grp(d, (3, 3), " ")
    if cc == "JP": d = rng.choice(("070", "080", "090")) + random_run(rng, 8); return d if pl else _grp(d, (3, 4), "-")
    if cc == "KR": d = "010" + random_run(rng, 8); return d if pl else _grp(d, (3, 4), "-")
    if cc == "IN": d = rng.choice("6789") + random_run(rng, 9); return d if pl else _grp(d, (5,), " ")
    return f"({rng.choice('23456789')}{random_run(rng, 2)}) {rng.choice('23456789')}{random_run(rng, 2)}-{random_run(rng, 4)}"

def nat_phone_docs(seed, n, with_ctx):
    """n belge, her biri tek ulusal cep numarasi; with_ctx: yaninda spec baglam kelimesi, degilse yok. spans = [[a, b, ulke]]"""
    rng, docs = random.Random(seed), []
    for _ in range(n):
        cc = rng.choice(tuple(NAT_CTX)); v = phone_national(rng, cc)
        pre = rng.choice((f"{NAT_CTX[cc]}: ", f"{NAT_CTX[cc]} ", f'"{NAT_CTX[cc]}": "')) if with_ctx else rng.choice(("ref ", "id=", "no: ", ""))
        post = '"' if pre.endswith('"') else ""
        docs.append({"text": pre + v + post + "\n", "spans": [[len(pre), len(pre) + len(v), cc]]})
    return docs

def phone_negatives(seed, kb):
    """Kod-benzeri negatifler (gen.negatives satirlari) + baglam kelimesi (phone/mobile/cell/tel/gsm/cep) tasiyan, telefon OLMAYAN 9-11 haneli rastgele sayi satirlari. -> (metin, baglamli satir sayisi)"""
    rng, out, size, nctx = random.Random(seed), [], 0, 0
    run = lambda: random_run(rng, rng.choice((9, 10, 11)))
    ctx = (lambda: f"cell_id={run()} lac={rng.randint(1, 65000)}", lambda: f"mobile_build={run()}", lambda: f'"phone_type": "work", "ref": "{run()}"',
           lambda: f"tel_ref={run()} ttl={rng.randint(1, 99)}", lambda: f"gsm_band_id: {run()}", lambda: f"cep_order_no={run()}", lambda: f"phone.cache_gen={run()}")
    while True:
        if rng.random() < .25: line, c = rng.choice(ctx)() + "\n", 1
        else: line, c = rng.choice(_NEG)(rng) + "\n", 0
        if size + len(line) > kb * 1024:
            return "".join(out), nctx
        out.append(line); size += len(line); nctx += c

# near-miss secret'lar: (kural, onek, alfabe, gercek govde uzunlugu, kisa onek mi)
NM_SPEC = {"sk-ant": ("sk-ant-api03-", B64U, 93, 0), "sk-proj": ("sk-proj-", ALN, 74, 0), "ghp": ("ghp_", ALN, 36, 1), "github_pat": ("github_pat_", ALN, 22, 0),
           "AKIA": ("AKIA", UP + "234567", 16, 1), "xoxb": ("xoxb-", DIG, 12, 1), "AIza": ("AIza", B64U, 35, 1), "glpat": ("glpat-", B64U, 20, 0),
           "npm": ("npm_", string.ascii_lowercase + DIG, 36, 1), "hf": ("hf_", string.ascii_letters, 34, 1), "sk_live": ("sk_live_", ALN, 24, 0)}

def near_miss(seed, per_rule):
    """Maskelenmemesi gereken sahte/yakin-kacik secret'lar: kisa govde, dusuk entropi, (kisa onekte) sol sinir ihlali; JWT'de alg'siz baslik; PEM'de acik materyal. -> [(kural, metin)]"""
    rng, out = random.Random(seed), []
    for rule, (pre, al, ln, short) in NM_SPEC.items():
        for i in range(per_rule):
            kind = i % (3 if short else 2)
            if kind == 0: x = pre + _pick(rng, al, rng.randint(4, 9))
            elif kind == 1: x = pre + rng.choice(al) * ln
            else: x = "Z" + pre + _pick(rng, al, ln)
            out.append((rule, f"see {x} here"))
    for i in range(per_rule):
        h = _b64u(json.dumps({"typ": "JWT", "k": random_run(rng, 3)}, separators=(",", ":")).encode())
        out.append(("JWT", f"see {h}.{_b64u(rng.randbytes(20))}.{_b64u(rng.randbytes(32))} here"))
        k = rng.choice(("PUBLIC KEY", "CERTIFICATE")); b = base64.b64encode(rng.randbytes(120)).decode()
        out.append(("PEM", f"-----BEGIN {k}-----\n{b}\n-----END {k}-----"))
    return out

_TR_G = ("Ahmet", "Ayşe", "Mehmet", "Fatma", "Elif", "Mustafa", "Zeynep", "Emre", "Özge", "Ömer", "Şule", "Çağla", "Gökhan", "İsmail", "Ilgaz", "Işıl", "Buğra", "Cem", "Deniz", "Can")
_TR_F = ("Yılmaz", "Kaya", "Demir", "Çelik", "Şahin", "Öztürk", "Arslan", "Doğan", "Kılıç", "Aydın", "Işık", "Güneş")
_DE_G = ("Jürgen", "Björn", "Käthe", "Hans", "Greta", "Lukas", "Anja", "Jörg", "Sören", "Mathilde"); _DE_F = ("Müller", "Schröder", "Weiß", "Köhler", "Bäcker", "Fischer", "Großmann", "Schäfer", "Neumann", "Zöllner")
_ES_G = ("José", "María", "Ángel", "Lucía", "Iñaki", "Raúl", "Inés", "Álvaro", "Pilar", "Nuño"); _ES_F = ("García", "Núñez", "Peña", "Muñoz", "Hernández", "Martínez", "Gómez", "Ibáñez", "Sánchez", "Ortega")
_JA_F = ("田中", "佐藤", "鈴木", "高橋", "渡辺", "山本", "中村", "小林"); _JA_G = ("太郎", "花子", "健一", "美咲", "翔太", "さくら")
_KO_F = ("김", "이", "박", "최", "정", "강", "조"); _KO_G = ("민준", "서연", "지후", "하윤", "도윤", "수빈")
_HI_G = ("राहुल", "प्रिया", "अमित", "सुनीता", "विजय", "अनिल"); _HI_F = ("शर्मा", "वर्मा", "गुप्ता", "सिंह", "पटेल")
_ASC = str.maketrans("şŞçÇğĞıİöÖüÜâÂîÎûÛáÁéÉíÍóÓúÚñÑäÄåÅ", "sScCgGiIoOuUaAiIuUaAeEiIoOuUnNaAaA")
_DEA = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue"})

def name_terms(seed, n):
    """B6-c: n rastgele (kurgusal) isim terimi, TR/DE/ES/JA/KO/HI; her terim icin tasiyici metinli bicimler [(tur, metin, bas, bit)], bas/bit = terimin beklenen span'i (None = beklenen kacak).
    Latin: yazildigi gibi, TR/genel BUYUK, TR/genel kucuk, ASCII (+ DE `ae/oe/ue`); TR: `'in 'ye 'nin ...` (apostrof) ve apostrofsuz cekim (bilincli kacak)."""
    rng, out = random.Random(seed), []
    for _ in range(n):
        loc = rng.choice(("tr", "de", "es", "ja", "ko", "hi"))
        g, f = {"tr": (_TR_G, _TR_F), "de": (_DE_G, _DE_F), "es": (_ES_G, _ES_F), "ja": (_JA_G, _JA_F), "ko": (_KO_G, _KO_F), "hi": (_HI_G, _HI_F)}[loc]
        term = (rng.choice(f) + rng.choice(g)) if loc in ("ja", "ko") else rng.choice(g) + " " + rng.choice(f)
        pre, post = ("昨日", "が来ました") if loc in ("ja", "ko", "hi") else ("Not: ", " yarın gelecek.")
        forms, seen = [], set()
        def add(kind, x, s_e=True, suffix=""):
            if s_e and not suffix and x in seen: return
            seen.add(x); forms.append((kind, pre + x + suffix + post, len(pre) if s_e else None, len(pre) + len(x) if s_e else None))
        add("written", term)
        if loc in ("tr", "de", "es"):
            add("tr_upper", term.replace("i", "İ").replace("ı", "I").upper()); add("upper", term.upper())
            add("tr_lower", term.replace("İ", "i").replace("I", "ı").lower()); add("lower", term.lower())
            add("ascii", term.translate(_ASC).replace("ß", "ss"))
            if loc == "de": add("de_ascii", term.translate(_DEA).translate(_ASC).replace("ß", "ss"))
        if loc == "tr":
            suf = rng.choice(("in", "ye", "nin", "e", "den"))
            add("apos", term, True, "'" + suf); add("miss_noapos", term, False, suf)
        out.append({"term": term, "loc": loc, "forms": forms})
    return out

COLLISION_TERMS = ("Deniz", "Can", "Will", "May", "Bill", "Mark", "Rose", "Grace", "Hope", "Art")
_COL = ("We can ship it on Friday.", "It will be ready soon.", "You may now proceed.", "May was a busy month.", "Deniz kenarında oturduk.", "Can you check the build?",
        "The bill is due Monday.", "Mark the task as done.", "She rose early and left.", "The grace period ends today.", "Hope this helps with the deploy.", "The art of testing is patience.",
        "Please Cancel the order.", "The Canada office is closed.", "The Mayor opened the meeting.", "A Willow tree stood outside.", "Market data arrives hourly.", "The Marketing plan is final.",
        "Candy was served at the party.", "Arthur joined the call late.", "Bundan sonra deniz mavisi kullan.", "We will see what we can do.", "This may take a while.", "The deniz raporu hazır.",
        "Open the door and mark the page.", "The report will be sent; it may change.", "Hopeful teams can win.", "Rosebud was a sled.", "Artifact storage is full.", "Gracefully stop the worker.")

def collision_prose(seed, kb):
    """B6-c: gercek isim iceren hicbir cumle yok; sozluk kelimesi (can/will/may/deniz...) ve alt-dizi tuzaklari (Cancel, Canada, Mayor, Willow, Market...) dogal kullanimda."""
    rng, out, size = random.Random(seed), [], 0
    while size < kb * 1024:
        s = rng.choice(_COL) + (f" Ticket {rng.randint(1, 9999)}." if rng.random() < .3 else "") + "\n"
        out.append(s); size += len(s.encode())
    return "".join(out)

LEAF_KEYS = {"SECRET_ASSIGNED": ("password", "db_password", "dbPassword", "client_secret", "clientSecret", "SMTP_PASS", "GITHUB_TOKEN", "API_KEY", "api_key", "auth_token", "jwt_secret",
                                 "DB_CREDENTIALS", "passwd", "secret", "pwd", "ENCRYPTION_KEY"),
             "TCKN": ("tc_kimlik_no", "tckn", "kimlik_no"), "TR_VKN": ("vkn", "vergi_no", "vergi_kimlik_no"), "JP_MY_NUMBER": ("my_number", "myNumber", "マイナンバー", "個人番号"),
             "KR_RRN": ("rrn", "주민등록번호", "주민번호"), "IN_AADHAAR": ("aadhaar", "aadhar", "uid", "आधार"), "IN_PAN": ("pan",)}

def leaf_cases(seed, n):
    """B5-b: anahtar adi AYRI yaprak, deger AYRI yaprak: [{key, value, type}] (yapilandirilmis JSON: {"password": "..."} vb.)"""
    rng, out = random.Random(seed), []
    for _ in range(n):
        ty = rng.choice(tuple(LEAF_KEYS))
        out.append({"key": rng.choice(LEAF_KEYS[ty]), "value": VALID[ty](rng), "type": ty})
    return out

CTX_BENIGN_KEYS = ("uid", "pan", "cell", "cell_id", "mobile", "mobile_os", "phone_type", "tel_ext", "gsm_band", "cep_no")  # spec baglam kelimesi tasiyan iyi huylu anahtar adlari

def leaf_negatives(seed, n):
    """B5-b negatifleri: iyi huylu anahtar adi + hassas olmayan tek satirlik deger. -> [{key, value, ctx}] (ctx: anahtar spec baglam kelimesi tasir)"""
    rng, out = random.Random(seed), []
    vals = (lambda: random_run(rng, rng.randint(8, 16)), lambda: random_run(rng, rng.randint(8, 16)), lambda: random_run(rng, rng.randint(9, 13)), lambda: _uuid(rng), lambda: _pick(rng, HEX, 40),
            lambda: _ts(rng), lambda: str(rng.randint(1400000000000, 1790000000000)), lambda: _ident(rng), lambda: f"{rng.randint(0, 20)}.{rng.randint(0, 99)}.{rng.randint(0, 99)}")
    for _ in range(n):
        c = rng.random() < .3
        out.append({"key": rng.choice(CTX_BENIGN_KEYS if c else BENIGN_NAMES), "value": rng.choice(vals)(), "ctx": c})
    return out

# ================================================================ tur-11 eklemeleri (yeni alanlar; eski uretecler ve seed'li ciktilari DEGISMEZ)
# ---- genisletilmis ad havuzlari (>= 150'ser): eski 74/80 havuzun ust kumesi
_SVC = ("GITHUB", "GITLAB", "BITBUCKET", "SLACK", "STRIPE", "TWILIO", "SENDGRID", "MAILGUN", "AWS", "GCP", "AZURE", "DATADOG", "SENTRY", "NPM", "PYPI", "DOCKERHUB", "HEROKU", "NETLIFY",
        "VERCEL", "CLOUDFLARE", "OPENAI", "ANTHROPIC", "HUGGINGFACE", "PAGERDUTY", "JIRA", "NOTION", "LINEAR", "FIGMA", "DISCORD", "TELEGRAM", "TWITTER", "FACEBOOK", "SHOPIFY", "PAYPAL",
        "SQUARE", "ALGOLIA", "MAPBOX", "FIREBASE", "SUPABASE", "MONGODB", "REDIS", "POSTGRES", "RABBITMQ", "KAFKA", "VAULT", "CONSUL", "TERRAFORM", "JENKINS", "CIRCLECI", "TRAVIS")
SECRET_NAMES2 = SECRET_NAMES + tuple(n for i, s in enumerate(_SVC) for n in (f"{s}_TOKEN", f"{s}_API_KEY", f"{s}_SECRET" if i % 2 else f"{s}_PASSWORD")) + (
    "SECRET_KEY_BASE", "RAILS_MASTER_KEY", "DJANGO_SECRET_KEY", "FLASK_SECRET_KEY", "NEXTAUTH_SECRET", "SUPABASE_SERVICE_ROLE_KEY", "AWS_SESSION_TOKEN", "kubeconfig_token", "ssh_passphrase",
    "gpg_passphrase", "keystore_password", "truststore_password", "oauth_client_secret", "webhook_signing_secret", "cookie_secret", "githubToken", "slackBotToken", "stripeSecretKey", "sendgridApiKey",
    "x-auth-token", "x-access-token", "X-Api-Key", "proxy_password", "ftp_password", "imap_password", "bind_password", "vpn_psk", "wifi_password", "rootPassword", "adminPassword", "userPassword")
BENIGN_NAMES2 = BENIGN_NAMES + (
    "PRIMARY_KEY", "FOREIGN_KEY", "NEXT_PAGE_TOKEN", "CONTINUATION_TOKEN", "PAGINATION_TOKEN", "SYNC_TOKEN", "RESUME_TOKEN", "CURSOR_TOKEN", "IDEMPOTENCY_KEY", "PARTITION_KEY", "SORT_KEY",
    "SHARD_KEY", "CACHE_KEY", "S3_KEY", "OBJECT_KEY", "ROUTE_KEY", "DEDUP_KEY", "LOCK_KEY", "GROUP_KEY", "KEYSPACE", "DEFAULT_TOKEN_TTL", "TOKEN_URL", "TOKEN_ENDPOINT", "AUTH_TOKEN_URL",
    "AUTH_TOKEN_TYPE", "ACCESS_TOKEN_URL", "ACCESS_TOKEN_EXPIRY", "ACCESS_TOKEN_TTL", "API_KEY_NAME", "API_KEY_PREFIX", "API_KEY_ID", "PRIVATE_KEY_PATH", "PRIVATE_KEY_ID", "PRIVATE_KEY_FILE",
    "PRIVATE_KEY_ALGORITHM", "SECRET_ARN", "SECRET_VERSION", "SECRET_STORE", "SECRETS_DIR", "SECRET_MOUNT_PATH", "PASSWORD_MIN_LENGTH", "PASSWORD_REGEX", "PASSWORD_RESET_TOKEN_TTL",
    "PASSWORD_HASH_ALGORITHM", "PASSWORD_SALT_ROUNDS", "PASSWORD_EXPIRY_DAYS", "PASSWD_FILE", "PWD_MAX_AGE", "CREDENTIAL_ID", "CREDENTIALS_FILE", "CREDENTIALS_DIR", "CREDENTIAL_TYPE",
    "BYPASS_KEY_NAME", "TOKENIZER_NAME", "MAX_TOKENS", "TOKEN_COUNT", "KEYBOARD_LAYOUT", "AUTHORIZATION_URL", "AUTH_MODE", "OAUTH_REDIRECT_URI", "PASS_THROUGH", "COMPASS_API_URL",
    "PASSENGER_COUNT", "SECRETARY_NAME", "PRIVATE_NETWORK", "PRIVATE_SUBNET_ID", "DEBUG", "LOG_LEVEL", "PORT", "HOST", "DATABASE_URL", "REGION", "TIMEOUT_SECONDS", "NODE_ENV",
    "continuationToken", "idempotencyKey", "cacheKey", "partitionKey", "s3Key", "objectKey", "routingKey", "dedupKey", "apiKeyHeader", "apiKeyName", "privateKeyPath", "privateKeyId",
    "secretName", "secretArn", "passwordPolicy", "passwordMinLength", "passwordHashAlgorithm", "credentialsFile", "credentialId", "authTokenType")
assert len(BENIGN_NAMES2) >= 150 and len(SECRET_NAMES2) >= 150 and len(set(BENIGN_NAMES2)) == len(BENIGN_NAMES2) and not set(BENIGN_NAMES2) & set(SECRET_NAMES2)

# ---- tum onek kurallari icin sekil tablosu (research/02 §3'ten ayri yazildi): (etiket, onek, alfabe, govde uzunlugu | (parcalar...))
_AZ2 = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"; _LC = string.ascii_lowercase + DIG
PFX_GEN = ([("sk-ant-api03-", "sk-ant-api03-", B64U, 93), ("sk-ant-admin01-", "sk-ant-admin01-", B64U, 93), ("sk-ant-oat01-", "sk-ant-oat01-", B64U, 80),
            ("sk-proj-", "sk-proj-", ALN, 74), ("sk-svcacct-", "sk-svcacct-", ALN, 74), ("sk-admin-", "sk-admin-", ALN, 74), ("sk-", "sk-", ALN, 48)] +
           [(p, p, ALN, 36) for p in ("ghp_", "gho_", "ghu_", "ghs_", "ghr_")] + [("github_pat_", "github_pat_", ALN + "_", 82)] +
           [(p, p, _AZ2, 16) for p in ("AKIA", "ASIA", "ABIA", "ACCA")] + [("A3T", "A3T", UP + DIG, 1), ("xoxb-", "xoxb-", DIG, 12), ("xoxp-", "xoxp-", DIG, 12), ("xoxa-", "xoxa-", DIG, 12),
            ("xoxr-", "xoxr-", DIG, 12), ("xoxs-", "xoxs-", DIG, 12), ("xapp-", "xapp-", DIG, 12)] +
           [("hooks.slack.com/" + k + "/", "hooks.slack.com/" + k + "/", ALN, 43) for k in ("services", "workflows", "triggers")] +
           [("AIza", "AIza", B64U, 35), ("glpat-", "glpat-", B64U, 20), ("glrt-", "glrt-", B64U, 20), ("npm_", "npm_", _LC, 36), ("hf_", "hf_", string.ascii_letters, 34)] +
           [(p, p, ALN, 24) for p in ("sk_live_", "rk_live_", "sk_test_", "rk_test_")] + [("whsec_", "whsec_", ALN, 32), ("sq0atp-", "sq0atp-", B64U, 22), ("SG.", "SG.", B64U, 66),
            ("dop_v1_", "dop_v1_", HEX, 64), ("shpat_", "shpat_", HEX, 32), ("pypi-AgEIcHlwaS5vcmc", "pypi-AgEIcHlwaS5vcmc", B64U, 120), ("discord.com/api/webhooks/", "discord.com/api/webhooks/", B64U, 80)])

def pfx_value(rng, i):  # i-nci kural icin rastgele deger
    lab, pre, al, ln = PFX_GEN[i]
    if lab == "A3T": return pre + rng.choice(UP + DIG) + _pick(rng, _AZ2, 16)
    if lab.startswith("xox") or lab == "xapp-": return pre + _pick(rng, DIG, rng.randint(10, 13)) + "-" + _pick(rng, DIG, rng.randint(10, 13)) + "-" + _pick(rng, ALN, 24)
    if lab == "SG.": return pre + _pick(rng, B64U, 22) + "." + _pick(rng, B64U, 43)
    if lab.startswith("hooks.slack.com/services"): return pre + "T" + _pick(rng, UP + DIG, 8) + "/B" + _pick(rng, UP + DIG, 8) + "/" + _pick(rng, ALN, 24)
    if lab.startswith("discord"): return pre + _pick(rng, DIG, 18) + "/" + _pick(rng, B64U, 68)
    return pre + _pick(rng, al, ln)

def prefix_docs(seed, per_rule):  # [(etiket, metin, deger)]: her kural, 4 tasiyici (duz, env, json, kod)
    rng, out = random.Random(seed), []
    for i, (lab, *_r) in enumerate(PFX_GEN):
        for k in range(per_rule):
            v = pfx_value(rng, i); w = rng.choice(("deploy", "ci", "worker", "app"))
            t = (f"{w} uses {v} today", f"export {w.upper()}_CRED={v}", f'{{"{w}": "{v}", "n": {rng.randint(1, 99)}}}', f'const {w} = "{v}";')[k % 4]
            out.append((lab, t, v))
    return out

def prefix_short(seed, per_rule):  # kisa govde (reddedilmeli): [(etiket, metin)]
    rng = random.Random(seed)
    return [(lab, "see " + PFX_GEN[i][1] + _pick(rng, PFX_GEN[i][2], 5) + " here") for i, (lab, *_r) in enumerate(PFX_GEN) for _ in range(per_rule)]

# ---- base64 sarmali secret (Basic / token= / ham); hizalama 0/1/2 bayt on ek
B64_RULES = ("sk-ant-api03-", "ghp_", "github_pat_", "AKIA", "xoxb-")
def b64_cases(seed, per):  # [(etiket, metin, hizalama)]; metin icindeki b64 run'in icinde secret'in base64'u vardir
    rng, out = random.Random(seed), []
    for lab in B64_RULES:
        i = [p[0] for p in PFX_GEN].index(lab)
        for k in range(per):
            v = pfx_value(rng, i); pre = ("abc:", "ab:", "a:")[k % 3]  # 4,3,2 bayt on ek: hizalama 1,0,2
            raw = base64.b64encode((pre + v).encode()).decode()
            out.append((lab, (f"Authorization: Basic {raw}", f"token={raw}", f'{{"auth": "{raw}"}}')[k % 3], (len(pre)) % 3))
    return out

def b64_neg(seed, n):  # secret icermeyen base64 run'lari (maskelenmemeli)
    rng = random.Random(seed)
    return [f"data={base64.b64encode(rng.randbytes(rng.randint(30, 90))).decode()}" for _ in range(n)]

# ---- SSN
def ssn_value(rng):
    while True:
        a = rng.randint(1, 899)
        if a != 666: break
    return f"{a:03d}-{rng.randint(1, 99):02d}-{rng.randint(1, 9999):04d}"

def ssn_docs(seed, n, ctx):  # [(metin, a, b)]; ctx=False: baglam kelimesi yok
    rng, out = random.Random(seed), []
    for _ in range(n):
        v = ssn_value(rng); pre = (rng.choice(("ssn: ", "SSN ", "social security number ")) if ctx else rng.choice(("ref: ", "order ", "code ")))
        out.append((pre + v + rng.choice((" ok", ".", "")), len(pre), len(pre) + len(v)))
    return out

def ssn_invalid(seed, n):  # area 000/666/9xx, group 00, serial 0000 + baglam kelimesi: maskelenmemeli
    rng, out = random.Random(seed), []
    for _ in range(n):
        k = rng.randrange(5); a, g, s = rng.randint(1, 899), rng.randint(1, 99), rng.randint(1, 9999)
        if k == 0: a = 0
        elif k == 1: a = 666
        elif k == 2: a = rng.randint(900, 999)
        elif k == 3: g = 0
        else: s = 0
        out.append(f"ssn: {a:03d}-{g:02d}-{s:04d}")
    return out

# ---- URL yolundaki kimlik (SPEC §3.5 base64 run >= 24 olcumu)
def url_path_docs(seed, n):  # [(metin, deger, tur)]; deger URL yolunda '/' ile cevrili (run >= 24 olusur)
    rng, out = random.Random(seed), []
    for _ in range(n):
        ty = rng.choice(("TCKN", "CREDIT_CARD", "DE_STEUER_ID")); v = VALID[ty](rng).replace(" ", "")
        out.append((f"GET /api/v1/customers/{v}/profile HTTP/1.1", v, ty))
    return out

# ---- terms: cok kelimeli sozluk-kelimesi terimleri + dogal bigram'lar
MW_TERMS = ("Will Mark", "May Hope", "Will Grace", "Bill May", "Art Will", "Mark May")
_MW = ("We will mark the date.", "You may hope so.", "It will grace the stage.", "The bill may pass.", "The art will last.", "The mark may fade.", "Will mark be there?", "We may hope for rain.",
       "Prices will mark a record.", "That will grace the cover.", "Each bill may change.", "The mark may stay.", "Plain text about the deploy.", "Please check the queue.", "Hope will grace us.")
def collision_multi(seed, kb):
    rng, out, size = random.Random(seed), [], 0
    while size < kb * 1024:
        s = rng.choice(_MW) + "\n"; out.append(s); size += len(s.encode())
    return "".join(out)

# ---- Anthropic Messages gövdesi uretici (SPEC §3.2 tablosu; walker + redact_request olcumu)
_SYS = ("You are an agent working in a repository. Follow the user's instructions carefully, use tools when needed and keep answers short. " * 3)
_TOOLS = [{"name": n, "description": d, "input_schema": {"type": "object", "properties": {p: {"type": "string", "description": pd}}, "required": [p]}}
          for n, d, p, pd in (("Bash", "Run a shell command in the project directory.", "command", "The command to run."), ("Read", "Read a file from disk.", "file_path", "Absolute path."),
                              ("Edit", "Edit a file by exact string replacement.", "file_path", "Path to edit."), ("Grep", "Search file contents.", "pattern", "Search pattern."),
                              ("WebFetch", "Fetch a URL.", "url", "URL to fetch."))]
_VT = ("TCKN", "DE_STEUER_ID", "CREDIT_CARD", "IBAN", "EMAIL", "SECRET_PREFIXED", "ES_DNI", "SECRET_ASSIGNED", "TR_VKN", "JP_MY_NUMBER", "IN_AADHAAR", "KR_RRN")

def anthropic_session(seed, turns=4):
    """-> {"bodies": [bytes; k. govde = k kullanici turu + k-1 asistan turu], "labels": [{type, value, turn, kind, text}], "thinking": [(metin, imza)], "turns": turns}.
    kind = system | tool_desc | user_text | tool_result | tool_result_json | assistant_echo | tool_use_input | thinking. `text` = degerin ilk gectigi leaf'in duz metni (tek-leaf tespit karari icin)."""
    rng = random.Random(seed); labels = []; seen = []  # seen: (tur, tur adi, deger) -- yalniz o turdan SONRA tekrar yazilabilir
    def doc(kind, turn):
        d = _doc(rng); t = d["text"]
        for a, b, ty in d["spans"]: labels.append({"type": ty, "value": t[a:b], "turn": turn, "kind": kind, "text": t}); seen.append((turn, ty, t[a:b]))
        return t
    sysdoc = doc("system", 0) if rng.random() < .3 else ""
    tools = [dict(t) for t in _TOOLS]
    if rng.random() < .25:
        e = email(rng); tools[0] = dict(tools[0], description=tools[0]["description"] + " Contact " + e + " for access.")
        labels.append({"type": "EMAIL", "value": e, "turn": 0, "kind": "tool_desc", "text": tools[0]["description"]}); seen.append((0, "EMAIL", e))
    system = [{"type": "text", "text": "x-anthropic-billing-header: cc_version=2.1.332; cc_entrypoint=cli; cch=" + _pick(rng, HEX, 5) + ";"},
              {"type": "text", "text": _SYS + sysdoc, "cache_control": {"type": "ephemeral"}}]
    u0 = doc("user_text", 1); msgs = [{"role": "user", "content": u0 if rng.random() < .5 else [{"type": "text", "text": u0}]}]; thinking = []
    for k in range(1, turns):
        blocks = []; sig = base64.b64encode(rng.randbytes(60)).decode(); e = rng.choice(seen) if seen else None
        th = "Let me think about the task " + (f"and the value {e[2]} " if e and rng.random() < .5 else "") + "before acting."
        if e and f"the value {e[2]}" in th: labels.append({"type": e[1], "value": e[2], "turn": e[0], "kind": "thinking", "text": th})
        thinking.append((th, sig)); blocks.append({"type": "thinking", "thinking": th, "signature": sig})
        e = rng.choice(seen) if seen else None
        if e: labels.append({"type": e[1], "value": e[2], "turn": e[0], "kind": "assistant_echo", "text": "x"}); blocks.append({"type": "text", "text": f"I will use {e[2]} now."})
        else: blocks.append({"type": "text", "text": "Running the next command."})
        e2 = rng.choice(seen) if seen else None; tid = "toolu_" + _pick(rng, ALN, 20)
        if e2: labels.append({"type": e2[1], "value": e2[2], "turn": e2[0], "kind": "tool_use_input", "text": "x"})
        blocks.append({"type": "tool_use", "id": tid, "name": "Bash", "input": {"command": "echo " + (e2[2] if e2 else "hi"), "description": "print"}})
        msgs.append({"role": "assistant", "content": blocks})
        if rng.random() < .6: t = doc("tool_result", k + 1)
        else:  # JSON-in-string tool_result
            d = _doc(rng); t = json.dumps({"stdout": d["text"], "exit_code": 0})
            for a, b, ty in d["spans"]: labels.append({"type": ty, "value": d["text"][a:b], "turn": k + 1, "kind": "tool_result_json", "text": d["text"]}); seen.append((k + 1, ty, d["text"][a:b]))
        msgs.append({"role": "user", "content": [{"type": "tool_result", "tool_use_id": tid, "content": t if rng.random() < .5 else [{"type": "text", "text": t}]}]})
    ea = seed % 2 == 0
    bodies = [json.dumps({"model": "claude-sonnet-4-5", "max_tokens": 32000, "system": system, "tools": tools, "stream": True, "messages": msgs[:2 * k - 1]}, ensure_ascii=ea).encode() for k in range(1, turns + 1)]
    return {"bodies": bodies, "labels": labels, "thinking": thinking, "turns": turns}

# ---- rastgele JSON (walker olcumu): bicim cesitli, kacis cesitli; tanimlanabilir hassas veri YOK
_RK = ("role", "type", "name", "content", "text", "input", "system", "tools", "description", "thinking", "signature", "data", "arguments", "output", "parts", "args", "source", "id")
_RW = ("alpha", "beta", "gamma", "delta", "config", "report", "queue", "cache", "plain", "value", "item", "node", "tree", "list", "run", "mode", "stage", "x", "yz")
def _rjs(rng):
    k = rng.randrange(7)
    if k == 0: return json.dumps(" ".join(rng.choice(_RW) for _ in range(rng.randint(0, 6))), ensure_ascii=rng.random() < .5)
    if k == 1: return json.dumps("line one\nline \"two\"\t\\ end " + rng.choice(_RW))
    if k == 2: return '"caf\\u00e9 \\ud83d\\ude00 ' + rng.choice(_RW) + '"'
    if k == 3: return '"' + rng.choice(("şğü İ ", "日本語 ", "한국어 ", "😀 ", "é ")) + rng.choice(_RW) + '"'
    if k == 4: return '"' + rng.choice(_RW) + " " + str(rng.randint(0, 99999)) + '"'
    if k == 5: return '"\\/' + rng.choice(_RW) + '\\b\\f\\r"'
    return '""'
def _rj(rng, d, maxd):
    r = rng.random()
    if d >= maxd or r < .45: return rng.choice((_rjs(rng), _rjs(rng), str(rng.randint(-99999, 99999)), "%.3f" % rng.uniform(-9, 9), "1.5e+10", "true", "false", "null", "0"))
    ws = lambda: rng.choice(("", " ", "\n  ", "\t"))
    if r < .75:
        keys = rng.sample(_RK, rng.randint(0, 3)) + ["k%d" % i for i in range(rng.randint(0, 2))]
        return "{" + ws() + ("," + ws()).join(json.dumps(k) + ws() + ":" + ws() + _rj(rng, d + 1, maxd) for k in keys) + ws() + "}"
    return "[" + ws() + ("," + ws()).join(_rj(rng, d + 1, maxd) for _ in range(rng.randint(0, 3))) + ws() + "]"
def random_json(seed, maxd=10):  # kok daima nesne; tanınan key bir nesnede en fazla bir kez
    rng = random.Random(seed); return ("{" + ("," ).join(json.dumps(k) + ":" + _rj(rng, 1, maxd) for k in rng.sample(_RK, rng.randint(1, 5))) + "}").encode()
def dup_json(seed):  # bir nesnede tanınan key iki kez (parser-differential): walker reddetmeli
    rng = random.Random(seed); k = rng.choice(_RK); return ('{"%s":%s,"other":1,"%s":%s}' % (k, _rjs(rng), k, _rjs(rng))).encode()
def trunc_json(seed):  # gecerli belgenin kesilmis hali: walker reddetmeli
    b = random_json(seed); return b[:rng_cut(seed, len(b))]
def rng_cut(seed, n): return random.Random(seed * 7 + 1).randint(1, n - 1)

# ---------------------------------------------------------------- selftest: separately written checkers
def _dg(s, n):
    return s.isascii() and s.isdigit() and len(s) == n

def c_tckn(s):
    if not (_dg(s, 11) and s[0] != "0"):
        return False
    d = [int(c) for c in s]
    return d[9] == (7 * (d[0] + d[2] + d[4] + d[6] + d[8]) - (d[1] + d[3] + d[5] + d[7])) % 10 and d[10] == sum(d[:10]) % 10

def c_vkn(s):
    if not _dg(s, 10):
        return False
    d, tot = [int(c) for c in s], 0
    for i in range(9):
        t = (d[i] + 9 - i) % 10
        r = t * (1 << (9 - i)) % 9
        tot += 9 if t and r == 0 else r
    return d[9] == (10 - tot % 10) % 10

def c_steuer(s):
    if not (_dg(s, 11) and s[0] != "0"):
        return False
    d = [int(c) for c in s]
    reps = [v for v in Counter(d[:10]).values() if v > 1]
    if len(reps) != 1 or reps[0] > 3 or any(d[i] == d[i + 1] == d[i + 2] for i in range(8)):
        return False
    p = 10
    for x in d[:10]:
        p = 2 * ((x + p) % 10 or 10) % 11
    return d[10] == (11 - p) % 10

def c_dni(s):
    return bool(re.fullmatch(r"\d{8}[A-Z]", s)) and s[8] == L23[int(s[:8]) % 23]

def c_nie(s):
    return bool(re.fullmatch(r"[XYZ]\d{7}[A-Z]", s)) and s[8] == L23[int("XYZ".index(s[0]) * 10**7 + int(s[1:8])) % 23]

def c_my(s):
    if not _dg(s, 12):
        return False
    r = sum(int(x) * (n + 1 if n <= 6 else n - 5) for n, x in enumerate(s[10::-1], 1)) % 11  # weights counted from the right
    return int(s[11]) == (0 if r <= 1 else 11 - r)

def c_rrn(s):  # format + date + sex digit only: checksum is not required since 2020
    m = re.fullmatch(r"(\d\d)(\d\d)(\d\d)-([1-4])\d{6}", s)
    if not m:
        return False
    yy, mm, dd, g = (int(x) for x in m.groups())
    try:
        datetime.date((1900 if g < 3 else 2000) + yy, mm, dd)
    except ValueError:
        return False
    return True

def _vd(a, b):  # dihedral D5 product, formula form
    if a < 5:
        return (a + b) % 5 + (0 if b < 5 else 5)
    return (a - b) % 5 + (5 if b < 5 else 0)

def c_verhoeff(s):
    c = 0
    for i, ch in enumerate(reversed(s)):
        x = int(ch)
        for _ in range(i % 8):  # P_i = p1 applied i times
            x = (1, 5, 7, 6, 2, 8, 3, 0, 9, 4)[x]
        c = _vd(c, x)
    return c == 0

def c_aadhaar(s):
    s = s.replace(" ", "")
    return _dg(s, 12) and s[0] in "23456789" and c_verhoeff(s)

def c_pan(s):
    return bool(re.fullmatch(r"[A-Z]{3}[ABCFGHJLPT][A-Z]\d{4}[A-Z]", s))

def c_gstin(s):
    if not re.fullmatch(r"(0[1-9]|[1-2]\d|3[0-7])[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]", s):
        return False
    a, t = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ", 0
    for i, c in enumerate(s[:14]):
        p = a.index(c) * (2 if i % 2 else 1)
        t += p // 36 + p % 36
    return s[14] == a[(36 - t % 36) % 36]

def c_iban(s):
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]+", s) or {"TR": 26, "DE": 22, "ES": 24}.get(s[:2]) != len(s):
        return False
    r = 0
    for ch in s[4:] + s[:4]:
        for dg in str(int(ch, 36)):
            r = (r * 10 + int(dg)) % 97
    return r == 1

def c_luhn(s):
    return s.isdigit() and sum(int(c) if i % 2 == 0 else sum(divmod(2 * int(c), 10)) for i, c in enumerate(reversed(s))) % 10 == 0

def c_cc(s):
    n = s.replace(" ", "")
    ok = (len(n) == 15 and n[:2] in ("34", "37")) or (len(n) == 16 and (n[0] == "4" or 51 <= int(n[:2]) <= 55 or 2221 <= int(n[:4]) <= 2720))
    return ok and c_luhn(n)

SHAPES = (r"sk-ant-api03-[A-Za-z0-9_-]{93}AA", r"sk-proj-[A-Za-z0-9]{74}T3BlbkFJ[A-Za-z0-9]{74}", r"ghp_[0-9a-zA-Z]{36}",
          r"github_pat_\w{82}", r"AKIA[A-Z2-7]{16}", r"xoxb-\d{10,13}-\d{10,13}-[a-zA-Z0-9]{24}", r"AIza[\w-]{35}",
          r"glpat-[\w-]{20}", r"npm_[a-z0-9]{36}", r"hf_[a-zA-Z]{34}", r"sk_live_[a-zA-Z0-9]{24}",
          r"ey[\w-]{10,}\.ey[\w-]{10,}\.[\w-]{43}", r"-----BEGIN ((?:RSA |EC )?PRIVATE KEY)-----\n[A-Za-z0-9+/=\n]+\n-----END \1-----")

def shape_of(s):  # index into SHAPES or -1
    for i, p in enumerate(SHAPES):
        if re.fullmatch(p, s):
            if i == 11:
                h = s.split(".")[0]
                if "alg" not in json.loads(base64.urlsafe_b64decode(h + "=" * (-len(h) % 4))):
                    continue
            return i
    return -1

def c_secp(s):
    return shape_of(s.replace("\\n", "\n")) >= 0

def c_assigned(s):
    return 16 <= len(s) <= 40 and bool(re.fullmatch(r"[A-Za-z0-9\-_.!%^*+]+", s))

CHECK = {"TCKN": c_tckn, "TR_VKN": c_vkn, "DE_STEUER_ID": c_steuer, "ES_DNI": c_dni, "ES_NIE": c_nie,
         "JP_MY_NUMBER": c_my, "KR_RRN": c_rrn, "IN_AADHAAR": c_aadhaar, "IN_PAN": c_pan, "IN_GSTIN": c_gstin,
         "IBAN": c_iban, "CREDIT_CARD": c_cc, "EMAIL": lambda s: bool(re.fullmatch(r"[a-z0-9._]+@[a-z]+\.[a-z]{2,}", s)),
         "PHONE_E164": lambda s: bool(re.fullmatch(r"\+[1-9]\d{7,14}", s)), "SECRET_PREFIXED": c_secp,
         "SECRET_ASSIGNED": c_assigned}

def selftest():
    # official/published vectors (research/03) must pass the checkers; one-digit mutations must fail
    good = [(c_tckn, "12345678950"), (c_steuer, "86095742719"), (c_dni, "12345678Z"), (c_nie, "X1234567L"),
            (c_my, "123456789018"), (c_verhoeff, "2363"), (c_verhoeff, "123456789010"), (c_gstin, "29ABCDE1234F1ZW"),
            (c_gstin, "33AAACC1206D1ZN"), (c_iban, "TR330006100519786457841326"), (c_iban, "DE89370400440532013000"),
            (c_luhn, "4111111111111111"), (c_luhn, "490154203237518")]
    bad = [(c_tckn, "12345678951"), (c_steuer, "86095742718"), (c_dni, "12345678A"), (c_nie, "X1234567A"),
           (c_my, "123456789019"), (c_verhoeff, "2364"), (c_gstin, "29ABCDE1234F1ZX"), (c_iban, "DE89370400440532013001"),
           (c_luhn, "4111111111111112"), (c_aadhaar, "123456789010")]  # last: valid Verhoeff, first digit 1
    assert all(f(v) for f, v in good) and not any(f(v) for f, v in bad), "checker vs vectors"
    # 1000 values per type; every SECRET_PREFIXED shape must occur
    for t, f in VALID.items():
        rng = random.Random(1)
        vals = [f(rng) for _ in range(1000)]
        assert all(CHECK[t](v) for v in vals), f"{t}: invalid value " + next(v for v in vals if not CHECK[t](v))[:40]
        if t == "SECRET_PREFIXED":
            assert len({shape_of(v) for v in vals}) == len(SHAPES), "missing secret shapes"
        print(f"{t:16s} 1000/1000 ok")
    rng = random.Random(2)
    runs = [random_run(rng, 11) for _ in range(1000)]
    assert all(len(r) == 11 and r.isdigit() for r in runs) and "0" in {r[0] for r in runs}, "random_run"
    # corpus: spans, structure, holdout templates
    docs = list(corpus(7, 2000))
    for d in docs:
        assert set(d) == {"text", "spans", "carrier", "locale", "holdout", "assigned_keyed", "secret_rule"} and 1 <= len(d["spans"]) <= 5
        prev = 0
        for a, b, t in d["spans"]:
            assert prev <= a < b <= len(d["text"]) and CHECK[t](d["text"][a:b]), (d["carrier"], t, d["text"][a:b][:40])
            prev = b
            if d["carrier"] == "prose":
                assert CTX[t] in d["text"], "context word missing"
    assert {d["carrier"] for d in docs} == set(CARRIERS) and {d["locale"] for d in docs if d["carrier"] == "prose"} == set(LOCS)
    assert {s[2] for d in docs for s in d["spans"]} == set(VALID), "type coverage"
    allt = [x for v in list(TPL.values()) + list(PROSE.values()) for x in v]
    assert sum(h for _, h in allt) / len(allt) >= .3 and all(sum(h for _, h in v) / len(v) >= .3 for v in list(TPL.values()) + list(PROSE.values()))
    hd = sum(d["holdout"] for d in docs) / len(docs)
    print(f"docs 2000 spans ok; holdout templates {sum(h for _, h in allt)}/{len(allt)}; holdout docs {hd:.2f}")
    assert 0.2 < hd < 0.5
    # determinism
    dump = lambda s: json.dumps(list(corpus(s, 300)), ensure_ascii=False)
    assert dump(5) == dump(5) and dump(5) != dump(6)
    assert negatives(3, 20) == negatives(3, 20) and dense_leaf(4, 200, 11, .3, "TCKN") == dense_leaf(4, 200, 11, .3, "TCKN")
    # negatives: size, no email, no secret prefixes
    n = negatives(1, 5)
    assert 4500 <= len(n.encode()) <= 5500, len(n)
    big = negatives(2, 300)
    assert "@" not in big and not re.search(r"sk-|sk_|ghp_|github_pat|AKIA|xox[bp]|AIza|glpat|npm_|hf_|eyJ|BEGIN|password|secret", big)
    # dense_leaf
    dl = dense_leaf(3, 500, 11, .3, "TCKN")
    assert len(dl["spans"]) == 150 and all(c_tckn(dl["text"][a:b]) and t == "TCKN" for a, b, t in dl["spans"])
    dl = dense_leaf(3, 100, 12, .5, "IN_AADHAAR")
    assert len(dl["spans"]) == 50 and all(c_aadhaar(dl["text"][a:b]) for a, b, _ in dl["spans"])
    for t, ln in (("ES_DNI", 9), ("ES_NIE", 9), ("CREDIT_CARD", 16), ("DE_STEUER_ID", 11)):  # ES_DNI used to raise ValueError
        dl = dense_leaf(3, 200, ln, .25, t)
        assert len(dl["spans"]) == 50 and all(CHECK[t](dl["text"][a:b]) and len(dl["text"][a:b]) == ln for a, b, _ in dl["spans"]), t
    # assigned_keyed: one bool per SECRET_ASSIGNED span (span order); True <=> a KEYS name precedes the value on its line
    nas = nk = 0
    for d in docs:
        asg = [(a, b) for a, b, t in d["spans"] if t == "SECRET_ASSIGNED"]
        assert len(d["assigned_keyed"]) == len(asg), "assigned_keyed length"
        for (a, b), kf in zip(asg, d["assigned_keyed"]):
            line = d["text"][d["text"].rfind("\n", 0, a) + 1:a]
            assert kf == any(k in line for k in KEYS), ("keyed flag", line)
            nas += 1; nk += kf
    assert 0 < nk < nas, (nk, nas)
    print(f"assigned spans {nas}, keyed {nk}")
    # mixed_column: no header, no context word; spans = identity column only; with/without other numeric columns
    for t, ln in (("TCKN", 11), ("DE_STEUER_ID", 11), ("CREDIT_CARD", 16), ("ES_DNI", 9), ("ES_NIE", 9)):
        for oc in (False, True):
            mc = mixed_column(9, 120, t, .25, oc)
            assert set(mc) == {"text", "spans"} and len(mc["spans"]) == 30, (t, oc)
            assert all(CHECK[t](mc["text"][a:b]) and len(mc["text"][a:b]) == ln and x == t for a, b, x in mc["spans"]), (t, oc)
            low = mc["text"].lower()
            assert not any(w.lower() in low for w in CTX.values()) and "id,value" not in low, "context/header word in mixed_column"
            assert (len(mc["text"].splitlines()) == 120) and (mc["text"] != mixed_column(9, 120, t, .25, not oc)["text"])
            assert mixed_column(9, 120, t, .25, oc) == mc
    # ---- B3-B6 ureteclari (secret_rule, ad havuzlari, vault senaryosu, ulusal mobil, near-miss, terms, yaprak)
    assert all(set(d) == {"text", "spans", "carrier", "locale", "holdout", "assigned_keyed", "secret_rule"} for d in docs), "doc alanlari"
    for d in docs:
        sp = [(a, b) for a, b, t in d["spans"] if t == "SECRET_PREFIXED"]
        assert len(d["secret_rule"]) == len(sp) and all(r in SECRET_RULES for r in d["secret_rule"]), "secret_rule uzunlugu"
        for (a, b), r in zip(sp, d["secret_rule"]):
            assert SECRET_RULES.index(r) == shape_of(d["text"][a:b].replace("\\n", "\n")), ("secret_rule != sekil", r)
    assert {r for d in docs for r in d["secret_rule"]} == set(SECRET_RULES) and len(SECRET_RULES) == 13, "13 kuralin hepsi"
    assert len(BENIGN_NAMES) >= 60 and len(SECRET_NAMES) >= 60 and len(set(BENIGN_NAMES)) == len(BENIGN_NAMES) and len(set(SECRET_NAMES)) == len(SECRET_NAMES) and not set(BENIGN_NAMES) & set(SECRET_NAMES), "ad havuzlari"
    assert {"primary_key", "keyboard", "monkey", "tokenizer", "passenger_count", "author", "sort_key", "cache_key", "foreign_key", "max_tokens"} <= set(BENIGN_NAMES), "iyi huylu ornekler"
    assert {"ENCRYPTION_KEY", "signingKey", "license_key", "passphrase", "apiToken", "client_secret", "SMTP_PASS"} <= set(SECRET_NAMES), "gizli ornekler"
    for n_ in (500, 2000):
        dmp = id_dump(11, n_)
        assert dmp == id_dump(11, n_) and len(dmp["spans"]) == n_ and all(CHECK[t](dmp["text"][a:b]) for a, b, t in dmp["spans"]), "id_dump"
        vals = [dmp["text"][a:b] for a, b, _ in dmp["spans"]]
        at = assistant_turn(12, vals, 200)
        assert at == assistant_turn(12, vals, 200) and len(at["planted"]) == 200 and {f for *_, f in at["planted"]} == {"plain", "space", "dash"}, "assistant_turn"
        for a, b, v, f in at["planted"]:
            assert at["text"][a:b].replace(" ", "").replace("-", "") == v.replace(" ", "").replace("-", "") and (f == "plain") == (at["text"][a:b] == v), ("planted", f)
    wk = id_dump(13, 300, weak=True)
    assert {t for *_, t in wk["spans"]} == {"JP_MY_NUMBER", "KR_RRN", "IN_AADHAAR"} and all(CHECK[t](wk["text"][a:b]) for a, b, t in wk["spans"]) and "マイナンバー" in wk["text"], "weak dump"
    pat = {"TR": r"05\d{9}", "DE": r"01[567]\d{8,9}", "ES": r"[67]\d{8}", "JP": r"0[789]0\d{8}", "KR": r"01[016789]\d{7,8}", "IN": r"[6-9]\d{9}", "US": r"[2-9]\d{2}[2-9]\d{6}"}
    for ctx in (True, False):
        pd = nat_phone_docs(14, 700, ctx)
        assert pd == nat_phone_docs(14, 700, ctx) and {cc for d in pd for *_, cc in d["spans"]} == set(pat), "nat_phone_docs"
        for d in pd:
            for a, b, cc in d["spans"]:
                assert re.fullmatch(pat[cc], re.sub(r"[ ()\-]", "", d["text"][a:b])), (cc, d["text"][a:b])
            assert ctx == any(w in d["text"].lower() for w in ("tel", "phone", "teléfono", "móvil", "mobile", "電話", "전화")), "ctx carrier"
    pn, nctx = phone_negatives(15, 50)
    assert pn == phone_negatives(15, 50)[0] and nctx > 20 and "@" not in pn and not re.search(r"\+\d{8}", pn), "phone_negatives"
    nm = near_miss(16, 5)
    assert nm == near_miss(16, 5) and {r for r, _ in nm} == set(SECRET_RULES) and len(nm) >= 13 * 5, "near_miss"
    assert any("ZAKIA" in x for _, x in nm) and any("see sk_live_" in x and len(set(x.split()[1])) <= 9 for _, x in nm), "near_miss: sol sinir + dusuk entropi ornekleri"
    nt = name_terms(17, 200)
    assert nt == name_terms(17, 200) and len(nt) == 200 and {t["loc"] for t in nt} == {"tr", "de", "es", "ja", "ko", "hi"}, "name_terms"
    for t in nt:
        assert all(t["term"] in x or k.startswith("miss") or k in ("upper", "tr_upper", "lower", "tr_lower", "ascii", "de_ascii") for k, x, *_ in t["forms"]), t["term"]
        assert any(k == "apos" for k, *_ in t["forms"]) == (t["loc"] == "tr") and t["forms"][0][0] == "written", "forms"
    assert {"Ahmet", "Ayşe"} <= {t["term"].split()[0] for t in nt} | {"Ahmet", "Ayşe"} and sum(t["loc"] == "tr" for t in nt) >= 20
    cp = collision_prose(18, 20)
    assert cp == collision_prose(18, 20) and len(cp.encode()) >= 18000 and all(w in cp for w in ("Cancel", "Canada", "Mayor", "Willow")) and "@" not in cp, "collision_prose"
    lc = leaf_cases(19, 600)
    assert lc == leaf_cases(19, 600) and {c["type"] for c in lc} == {"SECRET_ASSIGNED", "TCKN", "TR_VKN", "JP_MY_NUMBER", "KR_RRN", "IN_AADHAAR", "IN_PAN"} and all(CHECK[c["type"]](c["value"]) for c in lc), "leaf_cases"
    ln = leaf_negatives(20, 600)
    assert ln == leaf_negatives(20, 600) and len(ln) == 600 and {c["key"] for c in ln} & set(BENIGN_NAMES), "leaf_negatives"
    # ---- tur-11 eklemeleri
    assert len(BENIGN_NAMES2) >= 150 and len(SECRET_NAMES2) >= 150 and BENIGN_NAMES2[:len(BENIGN_NAMES)] == BENIGN_NAMES and SECRET_NAMES2[:len(SECRET_NAMES)] == SECRET_NAMES, "ad havuzlari"
    assert len(PFX_GEN) == 43 and len({p[0] for p in PFX_GEN}) == 43, "43 onek sekli"
    pd = prefix_docs(21, 8)
    assert pd == prefix_docs(21, 8) and len(pd) == 43 * 8 and all(v in t and t.count(v) == 1 for _, t, v in pd) and not any(re.search(r"[\s\"']", v) for _, _, v in pd), "prefix_docs"
    for lab, t, v in pd:
        if lab == "AKIA": assert re.fullmatch(r"AKIA[A-Z2-7]{16}", v), v
        if lab == "xoxb-": assert re.fullmatch(r"xoxb-\d{10,13}-\d{10,13}-[A-Za-z0-9]{24}", v), v
        if lab == "dop_v1_": assert re.fullmatch(r"dop_v1_[0-9a-f]{64}", v), v
        if lab == "SG.": assert re.fullmatch(r"SG\.[A-Za-z0-9_-]{22}\.[A-Za-z0-9_-]{43}", v), v
    assert len(prefix_short(22, 2)) == 86 and prefix_short(22, 2) == prefix_short(22, 2), "prefix_short"
    for lab, t, al in b64_cases(23, 9):
        run = t.split("Basic ")[-1] if "Basic " in t else t.split("token=")[-1] if "token=" in t else t.split('"auth": "')[-1].rstrip('"}')
        assert any(lab in base64.b64decode(run + "=" * (-len(run) % 4)).decode() for _ in (0,)), lab
    assert len(b64_cases(23, 9)) == 45 and all("@" not in x for x in b64_neg(24, 5)) and len(b64_neg(24, 5)) == 5, "b64"
    for t, a, b in ssn_docs(25, 200, True) + ssn_docs(25, 50, False): assert re.fullmatch(r"(?!000|666|9)\d{3}-(?!00)\d{2}-(?!0000)\d{4}", t[a:b]), t
    assert all(re.search(r"(000-|666-|9\d\d-|-00-|-0000)", x) for x in ssn_invalid(26, 100)), "ssn_invalid"
    up = url_path_docs(27, 50)
    assert up == url_path_docs(27, 50) and all(f"/{v}/" in t and CHECK[ty](v) for t, v, ty in up), "url_path_docs"
    cm = collision_multi(28, 20)
    assert cm == collision_multi(28, 20) and len(cm.encode()) >= 20480 and "will mark" in cm.lower() and "@" not in cm, "collision_multi"
    for sd in (3, 4):
        s = anthropic_session(sd, 4); assert s == anthropic_session(sd, 4) and len(s["bodies"]) == 4 and s["turns"] == 4, "session"
        js = [json.loads(b) for b in s["bodies"]]
        assert [len(j["messages"]) for j in js] == [1, 3, 5, 7] and all(j["messages"][-1]["role"] == "user" for j in js), "mesaj sayilari"
        assert all(s["bodies"][k + 1].startswith(s["bodies"][k][:-2]) for k in range(3)), "onek: tur N govdesi tur N+1'in baytlari"
        full = json.dumps(js[-1], ensure_ascii=False)
        assert all(l["value"] in json.dumps(js[-1], ensure_ascii=False) or json.dumps(l["value"], ensure_ascii=False)[1:-1] in full or json.dumps(json.dumps(l["value"], ensure_ascii=False), ensure_ascii=False)[1:-1] in full
               for l in s["labels"] if l["kind"] not in ("thinking",) and l["turn"] <= 4), "etiketli degerler govdede"
        assert any(m["content"][0]["type"] == "thinking" for m in js[-1]["messages"] if m["role"] == "assistant"), "thinking blogu"
    assert {l["kind"] for sd in range(5, 30) for l in anthropic_session(sd, 4)["labels"]} >= {"system", "user_text", "tool_result", "tool_result_json", "assistant_echo", "tool_use_input", "thinking"}, "etiket turleri"
    for sd in range(300):
        b = random_json(sd); assert isinstance(json.loads(b), dict), sd
        try: json.loads(trunc_json(sd)); raise AssertionError("trunc gecerli")
        except ValueError: pass
        assert len(json.loads(dup_json(sd))) <= 2, "dup"
    print("SELFTEST OK")

def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    a = dict(zip(argv[2::2], argv[3::2]))
    if argv[1:2] == ["corpus"]:
        for d in corpus(int(a["--seed"]), int(a["--n"])):
            print(json.dumps(d, ensure_ascii=False))
    elif argv[1:2] == ["negatives"]:
        sys.stdout.write(negatives(int(a["--seed"]), int(a["--kb"])))
    elif argv[1:2] == ["selftest"]:
        selftest()
    else:
        sys.exit(__doc__)

if __name__ == "__main__":
    main(sys.argv)
