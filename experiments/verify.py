#!/usr/bin/env python3
"""Konsey/SPEC sayisal iddialarini rastgele veriyle OLCEN harness (tek dosya, yalniz stdlib, Python 3.12).
gen.py (etiketli uretec) + ref.py (referans dedektor) birlestirilir; sonuc experiments/SONUC.md'ye yazilir.
Kullanim: python experiments/verify.py   (VERIFY_QUICK=1 -> ornek sayilari /100, yalniz gelistirme icin)
Hiz/bellek olculmez. Sabit seed'ler; SONUC.md'de zaman/yol yok -> iki kosu bayt-ozdes."""
import os, sys
if os.environ.get("PYTHONHASHSEED") != "0":  # ref.py set() uzerinde float toplar; sirayi sabitle
    os.environ["PYTHONHASHSEED"] = "0"
    os.execv(sys.executable, [sys.executable] + sys.argv)
import json, math, random, time
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen, ref

Q = 100 if os.environ.get("VERIFY_QUICK") else 1
N_D1, N_D2, D3_SEEDS = 200000 // Q, 20000 // Q, max(2, 50 // Q)
D4_SEEDS, D4_KB = max(2, 100 // Q), 50
N_D5, N_D6S, N_D6E, N_D7 = 20000 // Q, 2000 // Q, 1000 // Q, 5000 // Q
KEY = b"verify-key"
T0 = time.time()
OUT, R = [], {}

def log(m): print(f"[{time.time() - T0:7.1f}s] {m}", flush=True)
def pmap(fn, items):
    with Pool(min(os.cpu_count() or 1, 12)) as p:
        return p.map(fn, items, chunksize=1)
def wilson(k, n):
    if not n: return 0.0, 0.0
    p, z = k / n, 1.96; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, c - h) * 100, min(1, c + h) * 100
def pc(k, n, dec=2): return f"{100 * k / n:.{dec}f}" if n else "-"
def ci(k, n): lo, hi = wilson(k, n); return f"[{lo:.2f}, {hi:.2f}]"
def esc(s): return str(s).replace("|", "\\|").replace("\n", "<NL>").replace("`", "'")
def tbl(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(esc(c) for c in r) + " |" for r in rows] + [""]
def H(s): OUT.append(s); OUT.append("")
def P(s): OUT.append(s)
def snip(t, a, b, w=25): return (t[max(0, a - w):a] + "<<" + t[a:b][:60] + ">>" + t[b:b + w]).replace("\n", "<NL>")

# ============================================================ D1
L1 = {"TCKN": "11 hane (rastgele)", "TR_VKN": "10 hane", "DE_STEUER_ID": "11 hane (TCKN ile ayni ornek)", "ES_DNI": "8 hane + rastgele A-Z",
      "ES_NIE": "XYZ + 7 hane + A-Z", "JP_MY_NUMBER": "12 hane", "KR_RRN": "6 hane-7 hane", "IN_AADHAAR": "12 hane (ilk hane 0-9)",
      "IN_PAN": "konuma gore harf/rakam (A-Z x5, 4 hane, A-Z)", "IN_GSTIN": "2 hane,5 harf,4 hane,harf,3 alnum", "IBAN": "TR/DE/ES + 2 hane + rastgele hane (gercek uzunluk)",
      "CREDIT_CARD": "16 hane", "EMAIL": "[biçim-only] a-z0-9 @ a-z . a-z", "PHONE_E164": "[biçim-only] + 11 hane",
      "SECRET_PREFIXED": "[biçim-only] 40 alnum (onek yok)", "SECRET_ASSIGNED": "[biçim-only] 16-40 alnum"}
def rnd1(ty, r):
    R_, UP, AL, ALN = gen.random_run, gen.UP, "abcdefghijklmnopqrstuvwxyz", gen.ALN
    pk = lambda a, n: "".join(r.choices(a, k=n))
    if ty in ("TCKN", "DE_STEUER_ID"): return R_(r, 11)
    return {"TR_VKN": lambda: R_(r, 10), "ES_DNI": lambda: R_(r, 8) + r.choice(UP), "ES_NIE": lambda: r.choice("XYZ") + R_(r, 7) + r.choice(UP),
            "JP_MY_NUMBER": lambda: R_(r, 12), "KR_RRN": lambda: R_(r, 6) + "-" + R_(r, 7), "IN_AADHAAR": lambda: R_(r, 12),
            "IN_PAN": lambda: pk(UP, 5) + R_(r, 4) + r.choice(UP), "IN_GSTIN": lambda: R_(r, 2) + pk(UP, 5) + R_(r, 4) + r.choice(UP) + pk(gen.DIG + UP, 3),
            "IBAN": lambda: (lambda c: c + R_(r, {"TR": 24, "DE": 20, "ES": 22}[c]))(r.choice(("TR", "DE", "ES"))),
            "CREDIT_CARD": lambda: R_(r, 16), "EMAIL": lambda: pk(AL + gen.DIG, 8) + "@" + pk(AL, 8) + "." + pk(AL, 3),
            "PHONE_E164": lambda: "+" + R_(r, 11), "SECRET_PREFIXED": lambda: pk(ALN, 40), "SECRET_ASSIGNED": lambda: pk(ALN, r.randint(16, 40))}[ty]()

def d1_worker(ty):
    r = random.Random(1000 + (11 if ty in ("TCKN", "DE_STEUER_ID") else list(gen.VALID).index(ty)))
    f, k, kt, ks, ku = ref.VALIDATORS[ty], 0, 0, 0, 0
    for _ in range(N_D1):
        v = rnd1(ty, r); k += bool(f(v))
        if ty in ("TCKN", "DE_STEUER_ID"):
            a, b = ref.VALIDATORS["TCKN"](v), ref.VALIDATORS["DE_STEUER_ID"](v); kt += a; ks += b; ku += a or b
    return ty, k, kt, ks, ku

def d1():
    res = pmap(d1_worker, list(gen.VALID)); R["d1"] = {t: k for t, k, *_ in res}
    H("## D1. Rastgele gecme orani (checksum/biçim validator'u, baglamsiz)")
    P(f"Ornek: her tur {N_D1:,} rastgele dize (`gen.random_run` + tura uygun alfabe), seed 1000+. Aralik: Wilson %95. "
      "`[biçim-only]` satirlari checksum'sizdir; 'rastgele gecme' kavrami anlamsizdir (yalniz bilgi).")
    P("")
    rows = [[t, L1[t], f"{k:,}", pc(k, N_D1, 3), ci(k, N_D1)] for t, k, *_ in res]
    OUT.extend(tbl(["tur", "uretilen dize", "gecen", "gecme %", "%95 GA"], rows))
    _, _, kt, ks, ku = next(x for x in res if x[0] == "TCKN")
    R["d1_11"] = (kt, ks, ku)
    P(f"11 haneli ayni ornekte: TCKN {pc(kt, N_D1, 3)} %, Steuer-ID {pc(ks, N_D1, 3)} %, ikisinden en az biri {pc(ku, N_D1, 3)} %.")
    P("")
    top = sorted(((k / N_D1, t) for t, k, *_ in res if not L1[t].startswith("[biçim")), reverse=True)[:4]
    P("Tum checksum'li/biçimli turlerde en yuksek rastgele gecme: " + "; ".join(f"{t} %{100 * p:.2f}" for p, t in top) + ".")
    gt = sorted(((k / N_D1, t) for t, k, *_ in res if t in ("TCKN", "DE_STEUER_ID", "ES_DNI", "ES_NIE", "CREDIT_CARD")), reverse=True)
    P("SPEC §3.7'nin yogun-leaf kurali turleri (TCKN, Steuer, DNI/NIE, kart) icinde en yuksek: " + "; ".join(f"{t} %{100 * p:.2f}" for p, t in gt) + ".")
    R["d1_top"] = gt
    P("")
    P("**Konsey/SPEC iddialari ile yan yana**")
    P("")
    k = R["d1"]; cl = [("11 haneli rastgele ~%1.4 TCKN/Steuer'den gecer (konsey)", "1.4", f"TCKN {pc(kt, N_D1, 3)} / Steuer {pc(ks, N_D1, 3)} / birlesim {pc(ku, N_D1, 3)}"),
                       ("VKN rastgele gecis ~1/10 (SPEC §4)", "10", pc(k["TR_VKN"], N_D1, 3)),
                       ("kart rastgele gecis ~%10, 'en yuksek' (SPEC §3.7)", "10", pc(k["CREDIT_CARD"], N_D1, 3))]
    OUT.extend(tbl(["iddia", "iddia %", "olculen %"], cl))

# ============================================================ D2
def d2_worker(ty):
    r = random.Random(2000 + list(gen.VALID).index(ty)); bad = []; nb = nps = 0
    for _ in range(N_D2):
        v = gen.VALID[ty](r)
        if not ref.VALIDATORS[ty](v):
            nb += 1; nps += "%s" in v
            if len(bad) < 3: bad.append(v)
    return ty, nb, bad, nps

CAUSE = {"SECRET_ASSIGNED": "ref.placeholder_like() `\"%s\" in v` ile her '%s' alt dizgisini printf sablonu sayip reddediyor (SPEC §3.8 yalniz tam-biçim `^%\\w+%$` sablonunu reddeder); gen alfabesi '%' ve 's' iceriyor, yani uretec gercekci gizli degerler uretiyor, dedektor bunlari kaciriyor (ref hatasi)."}  # sayi icermez; sayilar canli olculur

def d2():
    res = pmap(d2_worker, list(gen.VALID)); R["d2"] = {t: nb for t, nb, _, _ in res}; R["d2_ps"] = {t: ps for t, _, _, ps in res}
    H("## D2. Capraz dogrulama: `gen.VALID[tur]` -> `ref.VALIDATORS[tur]`")
    P(f"Ornek: her tur {N_D2:,} uretilen deger (seed 2000+). %100 degilse uretec ile dedektor ayni kurali farkli okumustur.")
    P("")
    OUT.extend(tbl(["tur", "n", "gecen", "gecme %", "%95 GA"], [[t, f"{N_D2:,}", f"{N_D2 - nb:,}", pc(N_D2 - nb, N_D2, 3), ci(N_D2 - nb, N_D2)] for t, nb, _, _ in res]))
    fails = [(t, nb, b, ps) for t, nb, b, ps in res if nb]
    if not fails: P("Tum turler %100: uretec/dedektor tutarli.")
    for t, nb, b, ps in fails:
        P(f"- **{t}**: {nb:,} basarisiz. Ilk 3: " + "; ".join("`" + esc(x[:70]) + "`" for x in b) + f". Basarisizlarin {ps}/{nb}'inde `%s` alt dizgisi var. Muhtemel neden: " + CAUSE.get(t, "(otomatik neden yok)"))
    P("")

# ============================================================ D3
D3_T = ("TCKN", "DE_STEUER_ID", "CREDIT_CARD", "ES_DNI")  # TR_VKN cikarildi: artik baglam sartli (ref tur-10), D3'te ayri satir
D3_N = (3, 7, 8, 20, 100, 1000); D3_VF = (0, 0.01, 0.05, 0.1, 0.3, 0.5, 0.9, 1.0); D3_TH = (0.1, 0.2, 0.3, 0.5)

def d3_worker(cell):
    ty, n, vf = cell; out = [[[], []] for _ in D3_TH]
    for s in range(D3_SEEDS):
        seed = s * 1000003 + n * 101 + int(vf * 100)
        d = gen.dense_leaf(seed, n, gen.DENSE_LEN[ty], vf, ty)
        tr = {(a, b) for a, b, _ in d["spans"]}; nr = n - len(tr)
        for j, th in enumerate(D3_TH):
            ds = {(a, b) for a, b, _ in ref.detect(d["text"], density_rule="fixed30", density_threshold=th)}
            if tr: out[j][0].append(len(tr - ds) / len(tr))
            if nr: out[j][1].append(len(ds - tr) / nr)
    return cell, out

def mean_hw(xs):
    if not xs: return None, 0.0
    m = sum(xs) / len(xs); sd = math.sqrt(sum((x - m) ** 2 for x in xs) / max(1, len(xs) - 1))
    return m, 1.96 * sd / math.sqrt(len(xs))

def d3():
    cells = [(t, n, vf) for n in D3_N for t in D3_T for vf in D3_VF] + [(t, 99, 1 / 3) for t in D3_T]
    acc = dict(pmap(d3_worker, cells)); R["d3"] = acc
    H("## D3. Yogunluk (gecme-orani) kurali esigi — baglam kelimesi YOK")
    P(f"Veri: `gen.dense_leaf(seed, n_runs, uzunluk, valid_fraction, tur)`; her hucre {D3_SEEDS} seed ortalamasi. `ref.detect(text, density_threshold=esik)`, `density_min_runs=8` (varsayilan), kural `fixed30` (esik parametreyle degistirilir). "
      "Uzunluklar: TCKN/Steuer 11, kart 16, DNI 9. `gen.dense_leaf(..., 'ES_DNI')` artik dogrudan kullanilir (eski ValueError gen.py'de duzeltildi; D3'te ES_DNI icin ayri leaf kurulmuyor). "
      "TR_VKN bu tablodan cikarildi: ref artik VKN'yi yalniz baglamla maskeliyor (SPEC §4), yogunluk kuralina girmiyor; ayri olcum D3' basinda.")
    P("")
    P("Tanim: **FN** = gecerli kimlik satirlarindan tam span ile maskelenmeyenlerin orani; **FP** = rastgele satirlardan maskelenenlerin orani "
      "(rastgele sayinin kendiliginden checksum'u gecmesi dahil: baglamsiz dedektorun kacinilmaz tabani). `-` = o hucrede payda yok. Hucre: `FN%/FP%`. "
      "Esik < pay ise yogun-leaf kurali o uzunlugu baglama kilitler (gecerli olanlar da maskelenmez); n_runs < 8 ise kural hic devreye girmez.")
    P("")
    for n in D3_N:
        rows, hw = [], 0.0
        for t in D3_T:
            for vf in D3_VF:
                row = [t, f"{vf}"]
                for j, th in enumerate(D3_TH):
                    fn, h1 = mean_hw(acc[(t, n, vf)][j][0]); fp, h2 = mean_hw(acc[(t, n, vf)][j][1]); hw = max(hw, h1, h2)
                    row.append(("-" if fn is None else f"{100 * fn:.0f}") + "/" + ("-" if fp is None else f"{100 * fp:.1f}"))
                rows.append(row)
        P(f"### n_runs = {n}  (en genis %95 GA yari-genisligi: +-{100 * hw:.1f} puan)")
        P("")
        OUT.extend(tbl(["tur", "valid_fraction"] + [f"esik {th}" for th in D3_TH], rows))
    # ozet: esik basina ortalama FN
    P("### Ozet: esik basina ortalama FN% (4 tur ortalamasi) ve rastgele-only FP%")
    P("")
    def avg(ns, vf, j, k):
        xs = [mean_hw(acc[(t, n, vf)][j][k])[0] for t in D3_T for n in ns]; xs = [x for x in xs if x is not None]
        return sum(xs) / len(xs) if xs else None
    rows = []
    for j, th in enumerate(D3_TH):
        rows.append([f"{th}"] + [f"{100 * avg((20, 100, 1000), vf, j, 0):.0f}" for vf in (0.01, 0.05, 0.1, 0.3, 0.5, 0.9)] + [f"{100 * avg((8, 20, 100, 1000), 0, j, 1):.2f}", f"{100 * avg((3, 7), 0, j, 1):.2f}"])
    OUT.extend(tbl(["esik", "FN vf=.01", "FN vf=.05", "FN vf=.1", "FN vf=.3", "FN vf=.5", "FN vf=.9", "FP vf=0 (n>=8)", "FP vf=0 (n<8, kural kapali)"], rows))
    R["d3_sum"] = {th: {vf: avg((20, 100, 1000), vf, j, 0) for vf in (0.01, 0.05, 0.1, 0.3, 0.5, 0.9)} for j, th in enumerate(D3_TH)}
    R["d3_fp_open"] = [avg((8, 20, 100, 1000), 0, j, 1) for j in range(4)]; R["d3_fp_small"] = [avg((3, 7), 0, j, 1) for j in range(4)]
    P("Veriden okunan (n_runs 20/100/1000, 4 tur ortalamasi): her esik icin FN > %50 olan en yuksek valid_fraction ve rastgele-only FP (n>=8):")
    P("")
    for j, th in enumerate(D3_TH):
        lk = [vf for vf in D3_VF if avg((20, 100, 1000), vf, j, 0) is not None and avg((20, 100, 1000), vf, j, 0) > 0.5]
        P(f"- esik {th}: FN>%50 en yuksek vf = {max(lk) if lk else 'yok'}; rastgele-only FP (kural acik) %{100 * avg((8, 20, 100, 1000), 0, j, 1):.2f}")
    P("")
    # SPEC senaryosu: gercek sutun + iki rastgele sutun (1/3)
    P("### SPEC senaryosu: 'gercek kimlik sutunu + iki rastgele sutun' (n_runs=99, valid_fraction=1/3)")
    P("")
    rows = []
    for t in D3_T:
        row = [t]
        for j in range(4):
            fn, _ = mean_hw(acc[(t, 99, 1 / 3)][j][0]); row.append(f"{100 * fn:.0f}")
        rows.append(row)
    R["d3_third"] = [sum(mean_hw(acc[(t, 99, 1 / 3)][j][0])[0] for t in D3_T) / len(D3_T) for j in range(4)]
    OUT.extend(tbl(["tur"] + [f"FN% esik {th}" for th in D3_TH], rows))
    P("Kucuk-n ('n_runs < 8') icin yukaridaki n_runs=3 ve 7 tablolari: kural kapali, FN 0 ve FP = kendiliginden gecme tabani olmali.")
    P("")

# ============================================================ D4
def d4_worker(seed):
    t = gen.negatives(4000 + seed, D4_KB); det = ref.detect(t); lines = t.splitlines(True); hl = []
    for ln in lines:
        for s, e, ty in ref.detect(ln): hl.append(ty)
    return len(t), det, [(ty, snip(t, s, e, 30)) for s, e, ty in det], hl

def d4():
    res = pmap(d4_worker, list(range(1, D4_SEEDS + 1))); size = sum(r[0] for r in res); u = size / 102400
    cnt, ex, lcnt = {}, [], {}
    for _, det, exs, hl in res:
        for _, _, ty in det: cnt[ty] = cnt.get(ty, 0) + 1
        ex += exs
        for ty in hl: lcnt[ty] = lcnt.get(ty, 0) + 1
    tot, ltot = sum(cnt.values()), sum(lcnt.values()); R["d4"] = (tot / u, ltot / u, size, ltot / u)
    H("## D4. Kod-benzeri negatiflerde yanlis pozitif (SPEC §7 H1: A = B ve toplam <= 3.2 / 100 KB)")
    P(f"Veri: `gen.negatives(seed, {D4_KB})` x {D4_SEEDS} seed = {size:,} bayt ({size / 1048576:.2f} MB; {u:.1f} x 100 KB). Etiketli hassas veri 0, '@' yok. "
      "(A) = her 50 KB dosya tek leaf (`ref.detect(dosya)`); (B) = her satir ayri leaf. `ref.detect` varsayilani SPEC §3.7 (yogunluk kurali yok): leaf bolunmesinden bagimsiz olmali, yani **A = B** (esit degilse leaf'e bagli gizli durum var = fail). "
      "Eski yogunluk kurali varyantlari D3'/D4'te karsilastirma icin durur.")
    P("")
    def band(k):  # yaklasik Poisson GA, 100 KB basina
        return f"[{max(0, k - 1.96 * math.sqrt(k)) / u:.2f}, {(k + 1.96 * math.sqrt(k) if k else 3.0) / u:.2f}]"
    rows = [["TOPLAM (A: dosya=leaf)", str(tot), f"{tot / u:.3f}", band(tot), "<= 3.2", "GECIYOR" if tot / u <= 3.2 else "GECMIYOR"],
            ["TOPLAM (B: satir=leaf)", str(ltot), f"{ltot / u:.3f}", band(ltot), "<= 3.2", "GECIYOR" if ltot / u <= 3.2 else "GECMIYOR"],
            ["A = B", f"{tot} / {ltot}", "-", "-", "esit", "GECIYOR" if tot == ltot else "GECMIYOR"]]
    OUT.extend(tbl(["olcum", "isabet", "FP / 100 KB", "yakl. %95 GA (Poisson)", "SPEC kapisi", "karar"], rows))
    P("Tura gore kirilim:")
    P("")
    OUT.extend(tbl(["tur", "A isabet", "A / 100 KB", "B isabet", "B / 100 KB"], [[t, str(cnt.get(t, 0)), f"{cnt.get(t, 0) / u:.3f}", str(lcnt.get(t, 0)), f"{lcnt.get(t, 0) / u:.3f}"] for t in ref.TYPES if cnt.get(t) or lcnt.get(t)] or [["(isabet yok)", "0", "0", "0", "0"]]))
    P("(A) ilk 10 yanlis pozitif (`<<...>>` = maskelenen span, 30 karakter her yanda):")
    P("")
    for ty, s in ex[:10]: P(f"- `{ty}` `{esc(s)}`")
    if not ex: P("- (A'da yanlis pozitif yok)")
    P("")

# ============================================================ D5-D7 ortak
STRONG = ("TCKN", "DE_STEUER_ID", "ES_DNI", "ES_NIE", "IN_GSTIN", "IBAN", "CREDIT_CARD", "EMAIL", "SECRET_PREFIXED", "PHONE_E164")
WEAK = ("TR_VKN", "JP_MY_NUMBER", "KR_RRN", "IN_AADHAAR", "IN_PAN")
GATE = {**{t: 99 for t in STRONG}, **{t: 97 for t in WEAK}, "SECRET_ASSIGNED": 95}
DOCS, DET = [], []

def chunks(n, k=48):
    s = max(1, -(-n // k)); return [(i, min(n, i + s)) for i in range(0, n, s)]
def det_worker(c): return [ref.detect(DOCS[i]["text"]) for i in range(*c)]
def ctx_in(text, a, b, ty): return gen.CTX[ty].lower() in text[max(0, a - 64):b + 32].lower()
def overlap(a, b, s, e): return s < b and e > a
def judged(ty, tx, a, b, keyed=None):
    if ty in WEAK: return ctx_in(tx, a, b, ty)
    if ty == "SECRET_ASSIGNED": return keyed  # gen `assigned_keyed`: anahtar adi degerden ONCE yazilmis (belge duzeyi bayrak)
    return True

def d5():
    global DOCS, DET
    DOCS = list(gen.corpus(5001, N_D5)); DET = [x for part in pmap(det_worker, chunks(len(DOCS))) for x in part]
    rec, fpc, tp_t, fp_t, ex = [], {}, {}, {}, {}
    mism = 0
    for i, d in enumerate(DOCS):
        det, tx = DET[i], d["text"]; ds = {(s, e): t for s, e, t in det}
        ak = iter(d["assigned_keyed"]); sri = iter(d["secret_rule"])
        for a, b, ty in d["spans"]:
            if (a, b) in ds:
                st = "exact"; mism += ds[(a, b)] != ty
            elif any(overlap(a, b, s, e) for s, e, _ in det): st = "partial"
            else: st = "miss"
            jd = judged(ty, tx, a, b, next(ak) if ty == "SECRET_ASSIGNED" else None)
            rec.append((ty, d["carrier"], d["locale"], d["holdout"], st, jd, i, a, b))
            if ty == "SECRET_PREFIXED":
                rl = next(sri)
                for sub in ("all", "ho" if d["holdout"] else "tr"): c_ = R.setdefault("d5_sr", {}).setdefault((rl, sub), [0, 0, 0]); c_[0] += 1; c_[1] += st == "exact"; c_[2] += st == "partial"
            if st != "exact" and jd:
                for key in ((ty, "all"), (ty, "c:" + d["carrier"]), (ty, "l:" + d["locale"]), (ty, "ho" if d["holdout"] else "tr")):
                    L = ex.setdefault(key, [])
                    if len(L) < 3:
                        near = [f"{t}:{tx[s:e][:30]}" for s, e, t in det if overlap(a - 8, b + 8, s, e)]
                        L.append(f"[{st}] {d['carrier']}/{d['locale']}{'/HO' if d['holdout'] else ''} `{esc(snip(tx, a, b))}` dedektor: {esc(near) if near else 'yok'}")
        for s, e, t in det:
            hit = any(overlap(a, b, s, e) for a, b, _ in d["spans"])
            (tp_t if hit else fp_t)[t] = (tp_t if hit else fp_t).get(t, 0) + 1
            if not hit and len(fpc.setdefault("ex", [])) < 5: fpc["ex"].append(f"{t} {esc(snip(tx, s, e))} ({d['carrier']}/{d['locale']})")
            if not hit: fpc[d["carrier"]] = fpc.get(d["carrier"], 0) + 1
    R["d5_mism"] = mism
    H("## D5. Recall / precision (`gen.corpus(5001, n)`)")
    nsp = len(rec)
    P(f"Ornek: {len(DOCS):,} belge, {nsp:,} etiketli span. **tam** = (baslangic, bitis) birebir; **kismi** = ust uste biner ama birebir degil; **kacan** = hic ortusmez. Tur etiketi farkli ama span ayni olan {mism} durum 'tam' sayildi (maskeleme acisindan sizinti degil). "
      "Gate sinifi: guclu >= %99, zayif+baglam >= %97, anahtar-atama >= %95 (gorev metni). Zayif turlerde (VKN, JP, KR, Aadhaar, PAN) payda = etiketli span'in [-64,+32] penceresinde `gen.CTX[tur]` kelimesi OLAN olanlar "
      "(SPEC §3.6 'tetikleyici pencerede'). SECRET_ASSIGNED'da payda = gen `assigned_keyed` bayragi True olan span'ler (anahtar adi degerden ONCE yazilmis; `SMTP_PASS` dahil); "
      "digerleri (anahtar adi yok / deger sonrasi yorumda) 'tetikleyicisiz': ayri tabloda ve D5'te iki paydayla raporlanir. Gate hucre kararlari n>=20 hucrelerde verilir.")
    P("")
    def agg(f):
        xs = [r for r in rec if f(r)]; return len(xs), sum(r[4] == "exact" for r in xs), sum(r[4] == "partial" for r in xs), sum(r[4] == "miss" for r in xs)
    rows, fails, viewrec = [], [], {}
    for ty in gen.VALID:
        for lab, f in (("hepsi", lambda r: True), ("holdout", lambda r: r[3]), ("sablon (holdout degil)", lambda r: not r[3])):
            n, k, p, m = agg(lambda r, f=f, ty=ty: r[0] == ty and r[5] and f(r))
            viewrec[(ty, lab)] = (n, k)
            rows.append([ty, lab, str(n), str(k), str(p), str(m), pc(k, n), ci(k, n), str(GATE[ty]), ("GECIYOR" if 100 * k / n >= GATE[ty] else "GECMIYOR") if n else "-"])
    R["d5_view"] = viewrec
    P("### Tur bazinda recall (gate sinifi hedefiyle)")
    P("")
    OUT.extend(tbl(["tur", "alt-kume", "n", "tam", "kismi", "kacan", "recall %", "%95 GA (Wilson)", "gate %", "karar"], rows))
    P("### Tetikleyicisiz span'ler (zayif: gen.CTX kelimesi pencerede yok; anahtar-atama: anahtar adi degerden once yazilmamis (keyed=False)) — ref'in yine de maskeledigi oran")
    P("(ref'in baglam listesi gen.CTX'ten genis: ornegin `kr_rrn`/`in_aadhaar` anahtar adi ASCII baglam kelimesi tasir.)")
    P("")
    rows = []
    for ty in WEAK + ("SECRET_ASSIGNED",):
        n, k, p, m = agg(lambda r, ty=ty: r[0] == ty and not r[5]); rows.append([ty, str(n), str(k), pc(k, n)])
        R.setdefault("d5_noctx", {})[ty] = (n, k)
    OUT.extend(tbl(["tur", "baglamsiz n", "yine de maskelenen", "%"], rows))
    for dim, ix, vals in (("carrier", 1, gen.CARRIERS), ("locale", 2, gen.LOCS)):
        P(f"### tur x {dim}: recall % (n) — zayif turlerde yalniz baglamli, SECRET_ASSIGNED'da yalniz tetikleyicili span'ler; `*` = gate alti (n>=20)")
        P("")
        rows = []
        for ty in gen.VALID:
            row = [ty]
            for v in vals:
                n, k, p, m = agg(lambda r, ty=ty, v=v: r[0] == ty and r[5] and r[ix] == v)
                bad = n >= 20 and 100 * k / n < GATE[ty]
                row.append("-" if not n else f"{100 * k / n:.1f} ({n}){'*' if bad else ''}")
                if bad: fails.append((ty, dim, v, n, k))
            rows.append(row)
        OUT.extend(tbl(["tur"] + list(vals), rows))
    for ty in gen.VALID:  # tur-genel gate alti (hepsi / holdout)
        for lab in ("hepsi", "holdout"):
            n, k = viewrec[(ty, lab)]
            if n and 100 * k / n < GATE[ty]: fails.append((ty, "tur", lab, n, k))
    R["d5_fails"] = fails
    P("### Gate'i gecemeyen hucreler ve ilk 3 kacan/kismi ornek")
    P("")
    if not fails: P("Yok.")
    for ty, dim, v, n, k in fails:
        key = (ty, "all") if dim == "tur" and v == "hepsi" else (ty, "ho") if dim == "tur" else (ty, ("c:" if dim == "carrier" else "l:") + v)
        P(f"- **{ty} / {dim}={v}**: {k}/{n} = %{100 * k / n:.1f} (gate %{GATE[ty]})")
        for e in ex.get(key, []): P(f"  - {e}")
    P("")
    P("### Precision: dedektorun etiketsiz yerde buldugu span'ler (FP)")
    P("")
    tot_fp, tot_tp = sum(fp_t.values()), sum(tp_t.values()); R["d5_prec"] = (tot_tp, tot_fp)
    OUT.extend(tbl(["dedektor turu", "etiketli yerde (TP)", "etiketsiz (FP)", "precision %"], [[t, str(tp_t.get(t, 0)), str(fp_t.get(t, 0)), pc(tp_t.get(t, 0), tp_t.get(t, 0) + fp_t.get(t, 0))] for t in ref.TYPES if tp_t.get(t) or fp_t.get(t)]
                   + [["TOPLAM", str(tot_tp), str(tot_fp), pc(tot_tp, tot_tp + tot_fp)]]))
    P("FP'nin carrier'a gore dagilimi: " + (", ".join(f"{c}={fpc.get(c, 0)}" for c in gen.CARRIERS) if tot_fp else "FP yok") + ".")
    for e in fpc.get("ex", []): P(f"- ornek FP: {e}")
    P("")

# ============================================================ D6
def d6_worker(c):
    rt = idn = leak = leak_ex = leak_un = nph = maxph = 0; badrt, badleak, lt = [], [], {}
    for i in range(*c):
        d = DOCS[i]; x = d["text"]; r1, v1 = ref.redact(x, KEY); r2, v2 = ref.redact(x, KEY)
        if ref.restore(r1, v1) != x:
            rt += 1
            if len(badrt) < 3: badrt.append((i, x[:80]))
        if (r1, v1) != (r2, v2) or r1.encode() != r2.encode(): idn += 1
        nph += len(v1); maxph = max([maxph] + [len(k) for k in v1])
        ds = {(s, e) for s, e, _ in DET[i]}
        for a, b, ty in d["spans"]:
            if x[a:b] in r1:
                leak += 1
                if (a, b) in ds:
                    leak_ex += 1
                    if len(badleak) < 3: badleak.append(f"{ty} {esc(snip(x, a, b))}")
                else: leak_un += 1; lt[ty] = lt.get(ty, 0) + 1
    return rt, idn, leak, leak_ex, leak_un, nph, maxph, badrt, badleak, lt

def d6s_worker(c):
    viol = violm = mh = mh1 = v1c = nsplit = nmulti = 0; ex = []
    for i in range(*c):
        x = DOCS[i]["text"]; r, v = ref.redact(x, KEY); want = ref.restore(r, v); rg = random.Random(6000 + i)
        for k in range(len(r) + 1):
            sr = ref.StreamRestorer(v); o = sr.feed(r[:k]) + sr.feed(r[k:]) + sr.flush(); nsplit += 1; mh = max(mh, sr.max_holdback)
            if o != want:
                viol += 1
                if len(ex) < 3: ex.append((i, k))
        for _ in range(20):
            if len(r) < 8: break
            cuts = sorted(rg.sample(range(1, len(r)), rg.randint(2, 6))); ch = [r[a:b] for a, b in zip([0] + cuts, cuts + [len(r)])]
            sr = ref.StreamRestorer(v); o = "".join(sr.feed(q) for q in ch) + sr.flush(); nmulti += 1; mh = max(mh, sr.max_holdback)
            if o != want:
                viol += 1
                violm += 1
                if len(ex) < 3: ex.append((i, "multi"))
        sr = ref.StreamRestorer(v); o = "".join(sr.feed(q) for q in r) + sr.flush(); mh1 = max(mh1, sr.max_holdback)  # karakter karakter
        if o != want: v1c += 1
    return viol, mh, mh1, v1c, nsplit, nmulti, ex, violm

def mutate(ph, kind):
    return [ph[1:-1], ph.lower(), ph[:-4] + "]]", "[[PERSON" + ph[ph.index("_", 2):]][kind]

def d6e_worker(c):
    bad, tried, byk, ex = 0, 0, [0] * 4, []
    for m in range(*c):
        for i in range(m, len(DOCS)):  # m. mutasyon icin m'den baslayarak tek-placeholder'li ilk belge
            r, v = ref.redact(DOCS[i]["text"], KEY)
            phs = [p for p in v if r.count(p) == 1]
            if phs: break
        else: continue
        ph = phs[0]; kind = m % 4; mut = mutate(ph, kind); p = r.find(ph)
        exp = ref.restore(r[:p], v) + mut + ref.restore(r[p + len(ph):], v)
        tried += 1
        if ref.restore(r[:p] + mut + r[p + len(ph):], v) != exp:
            bad += 1; byk[kind] += 1
            if len(ex) < 3: ex.append((kind, ph, mut))
    return tried, bad, byk, ex

def d6():
    H("## D6. Degismezler")
    P(f"Ornek: (a)(b)(c) {N_D5:,} corpus belgesi (D5 ile ayni, `corpus(5001, n)`); (d) ilk {N_D6S:,} belge; (e) {N_D6E:,} mutasyon. `ref.redact` anahtari sabit.")
    P("")
    rs = pmap(d6_worker, chunks(len(DOCS))); a = [sum(x) for x in zip(*[r[:6] for r in rs])]; badrt = [e for r in rs for e in r[7]][:3]; badleak = [e for r in rs for e in r[8]][:3]
    rt, idn, leak, lex, lun, nph = a[0], a[1], a[2], a[3], a[4], a[5]; maxph = max(r[6] for r in rs)
    lt = {}
    for r in rs:
        for k, v in r[9].items(): lt[k] = lt.get(k, 0) + v
    R["d6"] = dict(rt=rt, idn=idn, leak=leak, lex=lex, lun=lun, maxph=maxph, lt=lt)
    n = len(DOCS); nsp = sum(len(d["spans"]) for d in DOCS)
    rows = [["(a) `restore(redact(x)) == x`", f"{n:,} belge", f"{rt} ihlal", ci(n - rt, n)],
            ["(b) iki redact bayt-ozdes (metin + vault)", f"{n:,} belge", f"{idn} ihlal", ci(n - idn, n)],
            ["(c) redact ciktisinda etiketli ozgun deger kaldi (toplam)", f"{nsp:,} span", f"{leak}", ci(nsp - leak, nsp)],
            ["(c1) ... bunlardan D5'te TAM tespit edilmis olanlar (gercek sizinti hatasi)", f"{nsp:,} span", f"{lex}", ""],
            ["(c2) ... bunlardan D5'te tespit edilemeyenler/kismi (D5 kaciklari)", f"{nsp:,} span", f"{lun}", ""]]
    OUT.extend(tbl(["degismez", "ornek", "ihlal", "%95 GA gecme % (Wilson)"], rows))
    for e in badrt: P(f"- (a) ihlal ornegi: belge {e[0]} `{esc(e[1])}`")
    for e in badleak: P(f"- (c1) sizinti ornegi: {e}")
    P("(c2) turlere gore: " + (", ".join(f"{k} {v}" for k, v in sorted(lt.items())) if lt else "yok") + ".")
    P(f"Uretilen placeholder'lar: {nph:,}; en uzun placeholder (ref.py biçimi) = {maxph} bayt (ref.L_MAX = {ref.L_MAX}, tur kodu tablosundan turetilir; SPEC tavani 25).")
    P("")
    ss = pmap(d6s_worker, chunks(N_D6S, 24)); viol = sum(s[0] for s in ss); violm = sum(s[7] for s in ss); mh = max(s[1] for s in ss); mh1 = max(s[2] for s in ss); v1c = sum(s[3] for s in ss)
    nsp2, nmu = sum(s[4] for s in ss), sum(s[5] for s in ss); R["d6s"] = dict(viol=viol, violm=violm, mh=mh, mh1=mh1, v1c=v1c, maxph=maxph)
    P("### (d) StreamRestorer")
    P("")
    OUT.extend(tbl(["senaryo", "adet", "degismez ihlali (cikti != restore)", "gorulen en buyuk max_holdback (bayt)"],
                   [["her 2-parca bolunme", f"{nsp2:,}", str(viol - violm), str(mh)],
                    ["belge basina 20 rastgele 2-6 parcali bolunme", f"{nmu:,}", str(violm), ""],
                    ["karakter karakter (ek)", f"{N_D6S:,} belge", str(v1c), str(mh1)]]))
    P(f"Kapi: max_holdback <= L_MAX = {ref.L_MAX}. Olculen en buyuk: {max(mh, mh1)} bayt.")
    for s in ss:
        for e in s[6][:1]: P(f"- ihlal ornegi: belge {e[0]}, bolunme {e[1]}")
    P("")
    es = pmap(d6e_worker, chunks(N_D6E, 24)); tried, bad = sum(e[0] for e in es), sum(e[1] for e in es); byk = [sum(e[2][k] for e in es) for k in range(4)]
    R["d6e"] = (tried, bad)
    P("### (e) Bozulmus placeholder")
    P("")
    nm = ["`[[X]]` -> `[X]`", "kucuk harf", "kirpilmis id (-2 hane)", "TYPE degistirilmis (`PERSON`, uretilmeyen rezerve tur)"]
    OUT.extend(tbl(["mutasyon", "ihlal (restore dokundu / baska seyi bozdu)"], [[nm[k], str(byk[k])] for k in range(4)] + [["TOPLAM", f"{bad} / {tried} mutasyon"]]))
    P("Beklenen: mutasyona ugrayan placeholder aynen kalir, diger placeholder'lar normal restore edilir.")
    for e in es:
        for k in e[3][:1]: P(f"- ihlal ornegi: tur {k[0]} `{esc(k[1])}` -> `{esc(k[2])}`")
    P("")

# ============================================================ D7
FW = ("TCKN", "TR_VKN", "DE_STEUER_ID", "JP_MY_NUMBER", "KR_RRN", "IN_AADHAAR", "CREDIT_CARD")
FWMAP = {48 + i: 0xFF10 + i for i in range(10)} | {45: 0xFF0D}

def esc_doc(text, spans, ea):
    out, p, ns, L = [], 0, [], 0
    for a, b, ty in spans:
        s = json.dumps(text[p:a], ensure_ascii=ea)[1:-1]; out.append(s); L += len(s)
        v = json.dumps(text[a:b], ensure_ascii=ea)[1:-1]; ns.append((L, L + len(v))); out.append(v); L += len(v); p = b
    out.append(json.dumps(text[p:], ensure_ascii=ea)[1:-1]); return "".join(out), ns

def d7_worker(c):
    rows, dec_bad, neq = [], 0, [0, 0]
    for i in range(*c):
        d = DOCS[i]; x, sp = d["text"], d["spans"]; base = {(s, e) for s, e, _ in DET[i]}; flags = []
        res = []
        for j, ea in enumerate((True, False)):
            t, ns = esc_doc(x, sp, ea)
            if json.loads('"' + t + '"') != x: dec_bad += 1
            ds = {(s, e) for s, e, _ in ref.detect(t)}; res.append([n in ds for n in ns])
        b = [(a, bb) in base for a, bb, _ in sp]
        neq[0] += res[0] != b; neq[1] += res[1] != b
        fwx = x
        for a, bb, ty in sp:
            if ty in FW: fwx = fwx[:a] + x[a:bb].translate(FWMAP) + fwx[bb:]
        dsf = {(s, e) for s, e, _ in ref.detect(fwx)}
        for k, (a, bb, ty) in enumerate(sp): rows.append((ty, d["carrier"], b[k], res[0][k], res[1][k], (a, bb) in dsf if ty in FW else None))
    return rows, dec_bad, neq

def d7():
    rs = pmap(d7_worker, chunks(N_D7)); rows = [r for x in rs for r in x[0]]; dec_bad = sum(x[1] for x in rs); neq = [sum(x[2][k] for x in rs) for k in range(2)]
    H("## D7. JSON kacisi ve Unicode")
    P(f"Ornek: `corpus(5001, n)` ilk {N_D7:,} belge ({len(rows):,} etiketli span). Her belge `json.dumps` (tirnaksiz ic metin) ile `ensure_ascii=True/False` kacislandi; "
      "**ham kacisli metinde decode OLMADAN** `ref.detect` kosuldu (ref.py decode etmez) ve etiketli degerin kacisli konumuna tam span eslesmesi arandi. Taban = ayni belgelerin kacissiz recall'i. "
      f"Decode adimi kontrolu: `json.loads(kacisli) == orijinal` ihlali {dec_bad} (0 ise decode sonrasi metin birebir ayni, dolayisiyla recall tabana esit).")
    P("")
    P("Gate'siz genel resim: tum etiketli span'ler (baglamsiz/tetikleyicisiz olanlar dahil, bu yuzden JP/KR/Aadhaar/SECRET_ASSIGNED tabani %100 degil), tam span recall %.")
    P("")
    out, tot = [], [0, 0, 0, 0]
    for ty in gen.VALID:
        xs = [r for r in rows if r[0] == ty]
        if not xs: continue
        n = len(xs); b, a1, a2 = (sum(r[k] for r in xs) for k in (2, 3, 4)); out.append([ty, str(n), pc(b, n), pc(a1, n), pc(a2, n), f"{100 * (a1 - b) / n:+.2f}", f"{100 * (a2 - b) / n:+.2f}"])
        tot[0] += n; tot[1] += b; tot[2] += a1; tot[3] += a2
    n = tot[0]; out.append(["TOPLAM", str(n), pc(tot[1], n), pc(tot[2], n), pc(tot[3], n), f"{100 * (tot[2] - tot[1]) / n:+.2f}", f"{100 * (tot[3] - tot[1]) / n:+.2f}"])
    OUT.extend(tbl(["tur", "n", "taban recall %", "ensure_ascii=True ham %", "ensure_ascii=False ham %", "fark (puan) True", "fark (puan) False"], out))
    R["d7"] = dict(n=n, base=tot[1], a1=tot[2], a2=tot[3], neq=neq)
    P("Carrier'a gore (tum turler):")
    P("")
    out = []
    for c in gen.CARRIERS:
        xs = [r for r in rows if r[1] == c]
        if xs: n = len(xs); out.append([c, str(n), pc(sum(r[2] for r in xs), n), pc(sum(r[3] for r in xs), n), pc(sum(r[4] for r in xs), n)])
    OUT.extend(tbl(["carrier", "n", "taban %", "ascii=True ham %", "ascii=False ham %"], out))
    P(f"Escape esitligi (SPEC §7: ham ve `\\uXXXX` belgede span kumesi birebir): span kumesi tabandan FARKLI belge sayisi: ensure_ascii=True {neq[0]}, ensure_ascii=False {neq[1]} (/ {N_D7:,}).")
    P("")
    P("### Tam genislik rakam (U+FF10-FF19, '-' -> U+FF0D), yalniz rakamli turler")
    P("")
    out, ft = [], [0, 0, 0]
    for ty in FW:
        xs = [r for r in rows if r[0] == ty]
        if not xs: continue
        n = len(xs); b, f = sum(r[2] for r in xs), sum(bool(r[5]) for r in xs); out.append([ty, str(n), pc(b, n), pc(f, n), ci(f, n)]); ft[0] += n; ft[1] += b; ft[2] += f
    out.append(["TOPLAM", str(ft[0]), pc(ft[1], ft[0]), pc(ft[2], ft[0]), ci(ft[2], ft[0])])
    OUT.extend(tbl(["tur", "n", "taban %", "tam genislik recall %", "%95 GA"], out)); R["d7"]["fw"] = ft

# ============================================================ D3' (tur-10: dort yogunluk kurali, iki yaprak tanimi)
D3P_T = ("TCKN", "DE_STEUER_ID", "CREDIT_CARD", "ES_DNI", "ES_NIE")
D3P_N = (8, 20, 100, 1000); D3P_VF = (0, 0.01, 0.02, 0.05, 0.1, 0.3, 1.0)
D3P_SN = (1, 3, 7); D3P_SVF = (0, 0.3, 1.0)
D3P_SEEDS = max(2, 50 // Q)
KINDS = ("dense", "mixed"); RULES = ref.DENSITY_RULES
KIND_TXT = {"dense": "`gen.dense_leaf` (tek sutun, `id,value` basligi)", "mixed": "`gen.mixed_column(..., with_other_columns=True)` (basliksiz CSV/SQL; tutar + tarih + siparis-no sutunlari)"}
RULE_TXT = {"fixed30": "fixed30 (SPEC §3.7: gecen orani < %30 ise baglam)", "excess": "excess (sec: gecen >= 2 ve oran > 3 x p)",
            "binom": "binom (detect: binom ust kuyrugu < 0.001)", "always": "always (yogunluk kurali yok; taban)"}

def d3p_leaf(kind, ty, n, vf, seed):
    return gen.dense_leaf(seed, n, gen.DENSE_LEN[ty], vf, ty) if kind == "dense" else gen.mixed_column(seed, n, ty, vf, True)

def d3p_worker(cell):
    kind, ty, n, vf = cell; out = {r: ([], []) for r in RULES}
    for s in range(D3P_SEEDS):
        d = d3p_leaf(kind, ty, n, vf, s * 1000003 + n * 101 + round(vf * 100) + 17 * (kind == "mixed"))
        tr = {(a, b) for a, b, _ in d["spans"]}; nr = n - len(tr)
        for r in RULES:
            ds = {(a, b) for a, b, _ in ref.detect(d["text"], density_rule=r)}
            if tr: out[r][0].append(len(tr - ds) / len(tr))
            if nr: out[r][1].append(len(ds - tr) / nr)
    return cell, out

def vkn_worker(r):
    k = tot = 0
    for s in range(D3P_SEEDS):
        d = gen.dense_leaf(s + 5, 100, 10, 1.0, "TR_VKN"); ds = {(a, b) for a, b, _ in ref.detect(d["text"], density_rule=r)}
        k += len(ds & {(a, b) for a, b, _ in d["spans"]}); tot += len(d["spans"])
    return r, k, tot

def d3avg(kind, rule, ns, vfs, k, types=D3P_T):
    xs = [mean_hw(R["d3p"][(kind, t, n, vf)][rule][k])[0] for t in types for n in ns for vf in vfs]; xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None

def f1(x, d=1): return "-" if x is None else f"{100 * x:.{d}f}"

def d3p():
    cells = ([(k, t, n, vf) for n in sorted(D3P_N, reverse=True) for k in KINDS for t in D3P_T for vf in D3P_VF] +
             [(k, t, n, vf) for k in KINDS for t in D3P_T for n in D3P_SN for vf in D3P_SVF])
    acc = dict(pmap(d3p_worker, cells)); R["d3p"] = acc
    vk = pmap(vkn_worker, list(RULES)); R["vkn"] = vk
    H("## D3'. Yogunluk kuralinin dort varyanti x iki yaprak tanimi — baglam kelimesi YOK")
    P(f"Veri: **dense** = {KIND_TXT['dense']}; **mixed** = {KIND_TXT['mixed']}. Tur: {', '.join(D3P_T)}; n_runs in {D3P_N} (+ n<8: {D3P_SN}); "
      f"valid_fraction in {D3P_VF}; her hucre {D3P_SEEDS} seed, ayni leaf dort kurala da verilir (eslesmis karsilastirma). `ref.detect(text, density_rule=...)`, `density_min_runs=8`, fixed30 esigi 0.30. "
      "Kurallar: " + "; ".join(RULE_TXT.values()) + ". `p` = `ref.P_RAND` (D1 olcumunden sabit tablo).")
    P("")
    P("**FN** = gecerli kimlik satirlarindan tam span ile maskelenmeyenlerin orani; **FP** = ayni leaf'te gecerli olmayan (rastgele) kimlik satirlarina dusen yanlis maske sayisi / rastgele satir sayisi "
      "(`mixed`'de tutar/tarih/siparis-no sutunlarindaki yanlis maskeler de dahil; rastgele sayinin kendiliginden checksum'u gecmesi dahil: `always` kuralinin tabani). `-` = o hucrede payda yok "
      "(or. n=20, vf=.01 -> 0 gecerli satir). Hucre: `FN%/FP%`.")
    P("")
    P("Kendi tablomuz D1 ile tutarli mi (`ref.P_RAND` vs bu kosunun D1 olcumu):")
    P("")
    OUT.extend(tbl(["tur", "ref.P_RAND %", "D1 olcumu % (bu kosu)", "fark (puan)"], [[t, f"{100 * ref.P_RAND[t]:.3f}", pc(R["d1"][t], N_D1, 3), f"{100 * ref.P_RAND[t] - 100 * R['d1'][t] / N_D1:+.3f}"] for t in D3P_T]))
    P("**TR_VKN (artik baglam sartli; yogunluk kuralina girmez)**: baglamsiz 100 VKN'lik tamamen gecerli sutun (n=100, vf=1.0), maskelenen gecerli VKN orani: " +
      "; ".join(f"{r} %{100 * k / tot:.1f} ({k}/{tot})" for r, k, tot in vk) + " (beklenen 0: VKN tasarim geregi baglam ister; D5 baglamli recall'u olcer).")
    P("")
    for kind in KINDS:
        P(f"### Yaprak: {kind}")
        P("")
        for n in D3P_N:
            rows, hw = [], 0.0
            for t in D3P_T:
                for vf in D3P_VF:
                    row = [t, f"{vf}"]
                    for r in RULES:
                        fn, h1 = mean_hw(acc[(kind, t, n, vf)][r][0]); fp, h2 = mean_hw(acc[(kind, t, n, vf)][r][1]); hw = max(hw, h1, h2)
                        row.append(f1(fn, 0) + "/" + f1(fp))
                    rows.append(row)
            P(f"#### {kind}, n_runs = {n}  (en genis %95 GA yari-genisligi: +-{100 * hw:.1f} puan)")
            P("")
            OUT.extend(tbl(["tur", "valid_fraction"] + list(RULES), rows))
        rows = []
        for t in D3P_T:
            for n in D3P_SN:
                for vf in D3P_SVF:
                    rows.append([t, str(n), f"{vf}"] + [f1(mean_hw(acc[(kind, t, n, vf)][r][0])[0], 0) + "/" + f1(mean_hw(acc[(kind, t, n, vf)][r][1])[0]) for r in RULES])
        P(f"#### {kind}, n_runs < 8 (kural hic devreye girmez: dort kural ayni olmali)")
        P("")
        OUT.extend(tbl(["tur", "n_runs", "valid_fraction"] + list(RULES), rows))
        P(f"### Ozet ({kind}): kural basina ortalama FN% — gercek oran <= %10 sutunlarda ve ustunde (n in 20/100/1000, 5 tur ortalamasi)")
        P("")
        rows = []
        for r in RULES:
            rows.append([r] + [f1(d3avg(kind, r, (20, 100, 1000), (vf,), 0), 0) for vf in (0.01, 0.02, 0.05, 0.1, 0.3, 1.0)] +
                        [f1(d3avg(kind, r, (20, 100, 1000), (0.01, 0.02, 0.05, 0.1), 0)), f1(d3avg(kind, r, (100,), (0.05,), 0), 1)])
        OUT.extend(tbl(["kural", "FN vf=.01", "FN vf=.02", "FN vf=.05", "FN vf=.1", "FN vf=.3", "FN vf=1.0", "FN ort. (vf<=.1)", "FN n=100 vf=.05"], rows))
        P(f"### Ozet ({kind}): rastgele-only (vf=0) FP% — tur basina, n>=8 ortalamasi; son sutunlar n=8 ve n=1000 ve n<8 (kural kapali)")
        P("")
        rows = []
        for r in RULES:
            rows.append([r] + [f1(d3avg(kind, r, D3P_N, (0,), 1, (t,)), 2) for t in D3P_T] + [f1(d3avg(kind, r, D3P_N, (0,), 1), 3), f1(d3avg(kind, r, (8,), (0,), 1), 2),
                                                                                              f1(d3avg(kind, r, (1000,), (0,), 1), 3), f1(d3avg(kind, r, D3P_SN, (0,), 1), 2)])
        OUT.extend(tbl(["kural"] + list(D3P_T) + ["ort. (n>=8)", "n=8", "n=1000", "n<8"], rows))
        rows = []
        for r in RULES:
            rows.append([r] + [f1(d3avg(kind, r, D3P_N, (vf,), 1), 2) for vf in (0.01, 0.05, 0.1, 0.3, 1.0)])
        P(f"FP% (rastgele satirlar) gercek oran arttikca ({kind}, n>=8 ortalamasi):")
        P("")
        OUT.extend(tbl(["kural", "vf=.01", "vf=.05", "vf=.1", "vf=.3", "vf=1.0"], rows))
    crit = {}
    for r in RULES:
        crit[r] = {k: dict(fn5=d3avg(k, r, (100,), (0.05,), 0), fp0=d3avg(k, r, D3P_N, (0,), 1), fn10=d3avg(k, r, (20, 100, 1000), (0.01, 0.02, 0.05, 0.1), 0),
                           fn30=d3avg(k, r, (100, 1000), (0.01, 0.02, 0.05, 0.1), 0), small=d3avg(k, r, D3P_SN, (0, 0.3, 1.0), 0)) for k in KINDS}
    R["crit"] = crit

# ============================================================ D4' (kod negatifleri: dort kural x iki yaprak)
def d4p_worker(seed):
    t = gen.negatives(4000 + seed, D4_KB); lines = t.splitlines(True); out = {}
    for r in RULES:
        out[r] = ([ty for _, _, ty in ref.detect(t, density_rule=r)], [ty for ln in lines for _, _, ty in ref.detect(ln, density_rule=r)])
    kx = [sum(ty == "SECRET_ASSIGNED" for _, _, ty in ref.detect(t, key_rule=kr)) for kr in ref.KEY_RULES]
    return len(t), out, kx

def d4p():
    res = pmap(d4p_worker, list(range(1, D4_SEEDS + 1))); size = sum(r[0] for r in res); u = size / 102400
    cnt = {r: ({}, {}) for r in RULES}
    for _, out, _ in res:
        for r in RULES:
            for j in (0, 1):
                for ty in out[r][j]: cnt[r][j][ty] = cnt[r][j].get(ty, 0) + 1
    R["d4p"] = {r: (sum(cnt[r][0].values()) / u, sum(cnt[r][1].values()) / u) for r in RULES}
    R["d4p_kp"] = {kr: sum(x[2][i] for x in res) for i, kr in enumerate(ref.KEY_RULES)}; R["d4p_u"] = u
    H("## D4'. Kod negatiflerinde FP / 100 KB — dort yogunluk kurali x iki yaprak tanimi")
    P(f"Veri: `gen.negatives(4000+seed, {D4_KB})` x {D4_SEEDS} seed = {size:,} bayt ({u:.1f} x 100 KB), D4 ile ayni korpus. **A** = her dosya tek yaprak (SPEC H1: <= 3.2 ve A = B); **B** = her satir ayri yaprak (rapor; "
      "SPEC kapisi: A = B ve <= 3.2; yalniz `always` yaprak bolunmesinden bagimsizdir).")
    P("")
    rows = [[RULE_TXT[r], str(sum(cnt[r][0].values())), f"{R['d4p'][r][0]:.3f}", "GECIYOR" if R["d4p"][r][0] <= 3.2 else "GECMIYOR", str(sum(cnt[r][1].values())), f"{R['d4p'][r][1]:.3f}",
             "GECIYOR" if R["d4p"][r][1] <= 3.2 else "GECMIYOR"] for r in RULES]
    OUT.extend(tbl(["kural", "A isabet", "A FP/100 KB", "A kapi <= 3.2 (SPEC H1)", "B isabet", "B FP/100 KB", "B kapi <= 3.2"], rows))
    P("Tura gore kirilim (FP/100 KB, `A / B`):")
    P("")
    types = [t for t in ref.TYPES if any(cnt[r][j].get(t) for r in RULES for j in (0, 1))]
    OUT.extend(tbl(["tur"] + list(RULES), [[t] + [f"{cnt[r][0].get(t, 0) / u:.3f} / {cnt[r][1].get(t, 0) / u:.3f}" for r in RULES] for t in types] or [["(isabet yok)"] + ["0 / 0"] * 4]))

# ============================================================ D5' (atama recall'i: uc anahtar kurali x paydalar)
def d5p_worker(c):
    return [{kr: ref.detect(DOCS[i]["text"], key_rule=kr) for kr in ("old", "bare", "nonorm", "nosuffix", "narrow")} if any(t == "SECRET_ASSIGNED" for *_, t in DOCS[i]["spans"]) else None for i in range(*c)]

def d5p():
    global DET2
    DET2 = [x for part in pmap(d5p_worker, chunks(len(DOCS))) for x in part]
    cnt = {}; miss = {k: [] for k in ref.KEY_RULES}; leak = {k: {} for k in ref.KEY_RULES}
    for i, d in enumerate(DOCS):
        if DET2[i] is None: continue
        ak = iter(d["assigned_keyed"]); S = {"spec": {(s, e) for s, e, _ in DET[i]}, **{k_: {(s, e) for s, e, _ in DET2[i][k_]} for k_ in ("old", "bare", "nonorm", "nosuffix", "narrow")}}
        for a, b, ty in d["spans"]:
            if ty != "SECRET_ASSIGNED": continue
            kf = next(ak)
            for var in ref.KEY_RULES:
                for pay in (("keyed", "tumu") if kf else ("tumu",)) + (("keyed-holdout",) if kf and d["holdout"] else ()):
                    c = cnt.setdefault((var, pay), [0, 0]); c[0] += 1; c[1] += (a, b) in S[var]
                if kf and (a, b) not in S[var] and len(miss[var]) < 3: miss[var].append(f"{d['carrier']} `{esc(snip(d['text'], a, b))}`")
    R["d5p"] = cnt
    H("## D5'. Anahtar-atama recall'i: uc anahtar kurali x payda")
    P(f"Veri: `gen.corpus(5001, {len(DOCS):,})` (D5 ile ayni), yalniz SECRET_ASSIGNED etiketli span'ler; tam span eslesmesi. **keyed** payda = gen `assigned_keyed` True (anahtar adi degerden once yazilmis, "
      "KEYS = DB_PASSWORD, API_SECRET, SECRET_KEY, AUTH_TOKEN, REDIS_PASSWORD, JWT_SECRET, SMTP_PASS, CLIENT_SECRET); **tumu** = keyed + anahtarsiz/deger-sonrasi anahtarli. "
      "Kurallar: **spec** = SPEC §3.8 tam kural (ref varsayilani); **old** = eski ref kurali (ad parcalari `pass passwd password pwd secret token key(yalniz api+key) apikey auth credential(s) private`, BENIGN son ekleri); **bare** = old + cipli `key` parcasi; **nonorm** = spec eksi ad normalizasyonu (SPEC §3.4: literal listesi eslesmeden once ad snake_case yapilir; `signingKey`, `accessToken`, `x-api-key`); **nosuffix** = spec eksi BUYUK harfli env `_TOKEN`/`_KEY` soneki.")
    P("")
    rows = []
    for var in ref.KEY_RULES:
        for pay in ("keyed", "tumu", "keyed-holdout"):
            n, k = cnt[(var, pay)]; rows.append([var, pay, str(n), str(k), pc(k, n), ci(k, n)])
    OUT.extend(tbl(["kural", "payda", "n", "tam", "recall %", "%95 GA (Wilson)"], rows))
    for var in ref.KEY_RULES:
        for e in miss[var]: P(f"- keyed kacan ornegi ({var}): {e}")
    kp, u = R["d4p_kp"], R["d4p_u"]
    P("")
    P("Negatiflerde (D4 korpusu, dosya = yaprak) SECRET_ASSIGNED yanlis pozitifi (FP / 100 KB): " + ", ".join(f"{k} {kp[k] / u:.3f} ({kp[k]} isabet)" for k in ref.KEY_RULES) + " (SPEC H1: sinif disi her sinifta 0).")
    P("")

# ============================================================ D7' (detect_escaped: kacisli metinde span kumesi eşitliği)
def esc_len(s, ea): return len(json.dumps(s, ensure_ascii=ea)[1:-1])

D7P_V = (("ensure_ascii=True", True, ""), ("ensure_ascii=False", False, ""), ("ensure_ascii=True + emoji onek (surrogate cifti)", True, "😀 "))

def d7p_worker(c):
    diff = [0] * 3; nsp = [0] * 3; rp = [0] * 3; re_ = [0] * 3; nl = [0] * 3; ex = []
    for i in range(*c):
        x = DOCS[i]["text"]
        for j, (_, ea, pre) in enumerate(D7P_V):
            t = pre + x; plain = ref.detect(t); raw = json.dumps(t, ensure_ascii=ea)[1:-1]
            want = {(esc_len(t[:a], ea), esc_len(t[:b], ea), ty) for a, b, ty in plain}; got = set(ref.detect_escaped(raw)); ps = {(a, b) for a, b, _ in plain}; gs = {(a, b) for a, b, _ in got}
            if want != got:
                diff[j] += 1
                if len(ex) < 3: ex.append((j, i, sorted(want ^ got)[:3]))
            nsp[j] += len(want)
            for a, b, _ in DOCS[i]["spans"]:
                a, b = a + len(pre), b + len(pre); nl[j] += 1; rp[j] += (a, b) in ps; re_[j] += (esc_len(t[:a], ea), esc_len(t[:b], ea)) in gs
    return diff, nsp, rp, re_, nl, ex

def d7p():
    rs = pmap(d7p_worker, chunks(N_D7)); S = lambda k: [sum(x[k][j] for x in rs) for j in range(3)]
    diff, nsp, rp, re_, nl = S(0), S(1), S(2), S(3), S(4); R["d7p"] = dict(diff=diff, nsp=nsp, rp=rp, re=re_, nl=nl)
    H("## D7'. `ref.detect_escaped` (decode + ofset haritasi) — kacisli metinde span kumesi = kacissiz span kumesi mi")
    P(f"Veri: `corpus(5001, n)` ilk {N_D7:,} belge, uc kacis varyanti. Beklenen: `ref.detect(duz)` span'leri `json.dumps` kacis uzunluklariyla ham ofsete tasinir (bagimsiz hesap: `len(json.dumps(duz[:i])[1:-1])`); "
      "`ref.detect_escaped(ham)` ayni (baslangic, bitis, tur) kumesini vermeli. Fark = belge basina kume esitsizligi. Ayrica etiketli span recall'i (duz vs kacisli).")
    P("")
    rows = [[D7P_V[j][0], f"{N_D7:,}", str(nsp[j]), str(diff[j]), pc(rp[j], nl[j]), pc(re_[j], nl[j])] for j in range(3)]
    OUT.extend(tbl(["varyant", "belge", "dedektor span", "kume farki (belge)", "etiketli recall % (duz)", "etiketli recall % (detect_escaped, ham ofset)"], rows))
    for x in rs:
        for j, i, d in x[5][:1]: P(f"- fark ornegi: varyant {D7P_V[j][0]}, belge {i}: {d}")
    P("")

# ============================================================ D8 (kisa placeholder: L_MAX, max_holdback)
def d8():
    H("## D8. Kisa placeholder: TYPE kodu tablosu, L_MAX ve max_holdback")
    P("`ref.TYPE_CODE` (SPEC §3.11 TYPE kumesi) ve `id = base32lower(HMAC-SHA256)[:10]`; `ref.L_MAX` kodda tablodan turetilir: `2 + TYPE_MAX + 1 + 10 + 2`.")
    P("")
    OUT.extend(tbl(["ref turu", "TYPE kodu"], [[t, c] for t, c in ref.TYPE_CODE.items()]))
    rows, worst = [], 0
    for c in ref.CODES:
        ph = f"[[{c}_abcdefghij]]"; sr = ref.StreamRestorer({ph: "v"}); o = "".join(sr.feed(ch) for ch in "a" + ph + "b[[") + sr.flush()
        worst = max(worst, sr.max_holdback); rows.append([c, str(len(ph)), str(sr.max_holdback), "evet" if o == "avb[[" else "HAYIR"])
    OUT.extend(tbl(["TYPE kodu", "placeholder uzunlugu (bayt)", "karakter-karakter akista max_holdback", "restore dogru"], rows))
    s = R["d6s"]
    P(f"`TYPE_MAX` = {ref.TYPE_MAX}, **`L_MAX` = {ref.L_MAX}** (SPEC tavani 25; {'<= 25' if ref.L_MAX <= 25 else '> 25 !'}). Korpusta uretilen en uzun placeholder: {s['maxph']} bayt; "
      f"korpus akislarinda gorulen en buyuk max_holdback: {max(s['mh'], s['mh1'])} bayt; sentetik en kotu: {worst} bayt (= L_MAX - 1 beklenir: {ref.L_MAX - 1}).")
    P("")
    R["d8"] = dict(lmax=ref.L_MAX, maxph=s["maxph"], mh=max(s["mh"], s["mh1"], worst), worst=worst)

# ============================================================ D9 (B3: vault-pass — cap'li literal kumesi vs hash arama)
B3_N = (500, 2000, 10000); B3_WN = (500, 1500); B3_SEEDS = max(1, 3 // Q); B3_K = 200
B3_STRATS = (("(a) cap 1024", "cap", 1024), ("(a) cap 4096", "cap", 4096), ("(b) hash, cap'siz (SPEC §10-B3 onerisi)", "hash", 1024), ("(b+) hash + harfli kimlikler", "hash+", 1024))

def d9_worker(cell):
    kind, n, seed = cell
    d = gen.id_dump(9000 + 31 * seed + n, n, weak=kind == "weak"); r1, vault = ref.redact(d["text"], KEY)
    inv = set(vault.values()); pos = {v: i for i, v in enumerate(vault.values())}
    vals = [d["text"][a:b] for a, b, _ in d["spans"] if d["text"][a:b] in inv]
    at = gen.assistant_turn(9500 + 31 * seed + n, vals, min(B3_K, len(vals))); out = {}
    for name, st, cap in B3_STRATS:
        sp = ref.vault_spans(at["text"], vault, st, cap); c = {}
        for a, b, v, f in at["planted"]:
            lk = not any(s <= a and b <= e for s, e in sp)
            for k in ("all", "f:" + f, "dig" if v.replace("-", "").isdigit() else "nondig", "beyond" if pos[v] >= 1024 else "within"):
                x = c.setdefault(k, [0, 0]); x[0] += 1; x[1] += lk
        out[st + str(cap)] = c
    return cell, len(d["spans"]), len(vault), out

def d9():
    cells = [(k, n, s) for k, ns in (("strong", B3_N), ("weak", B3_WN)) for n in ns for s in range(B3_SEEDS)]
    res = pmap(d9_worker, cells); R["d9"] = {}
    H("## D9. B3 — vault-pass: cap'li literal kumesi vs rakam-dizisi hash aramasi (cap'siz)")
    P(f"Senaryo: 1. turda N gecerli kimlik iceren dokum (`gen.id_dump`, satir basina bir deger, baglam kelimesi yok; `weak`: JP/KR/Aadhaar, her satirda baglam kelimesi) `ref.redact` ile maskelenir; vault 1. turda maskelenen degerlerdir. "
      f"2. tur: 'asistan' metni (`gen.assistant_turn`) vault'taki degerlerden rastgele {B3_K} tanesini **acik** ve baglam kelimesi OLMADAN icerir (%60 duz, %20 bosluk, %20 tire ayracli yazim); taze tespit yok (ASSISTANT sinifi), yalniz `ref.vault_spans`. "
      f"Olcu: 2. turda maskesiz kalan deger sayisi. {B3_SEEDS} seed x N; dokum bileseni (strong): %40 TCKN, %20 Steuer-ID, %20 kart, %10 IBAN, %10 DNI (rakamli {'%80'}, harfli %20). "
      "Stratejiler: (a) vault'un konuma gore ilk `cap` degeri literal olarak aranir, kalani aranmaz (SPEC §3.10 bugunku hal); (b) rakam-dizisi degerleri normalize edilip (ayraclar atilir) sozlukte O(1) aranir, cap yalniz kalan literal'lere (harfli kimlik, secret, terim); (b+) = (b) + 9-34 karakterlik alnum kimlikler de sozlukte. "
      "`beyond` = vault'ta 1024. siradan sonra gelen deger.")
    P("")
    for kind, ns in (("strong", B3_N), ("weak", B3_WN)):
        P(f"### {'Guclu kimlikler (baglamsiz dokum)' if kind == 'strong' else 'Zayif turler (JP My Number / KR RRN / Aadhaar; 1. turda baglamli, 2. turda baglamsiz)'}")
        P("")
        rows = []
        for n in ns:
            rs = [r for r in res if r[0][0] == kind and r[0][1] == n]; vs = sum(r[2] for r in rs); ds = sum(r[1] for r in rs)
            for name, st, cap in B3_STRATS:
                tot = {}
                for r in rs:
                    for k, (a, b) in r[3][st + str(cap)].items(): x = tot.setdefault(k, [0, 0]); x[0] += a; x[1] += b
                R["d9"][(kind, n, st + str(cap))] = tot
                g = lambda k: tot.get(k, [0, 0]); fm = lambda k: f"{g(k)[1]}/{g(k)[0]}"
                rows.append([str(n), f"{vs / len(rs):.0f} / {ds / len(rs):.0f}", name, fm("all"), pc(g("all")[1], g("all")[0], 1), fm("f:plain"), fm("f:space"), fm("f:dash"), fm("dig"), fm("nondig"), fm("beyond")])
        OUT.extend(tbl(["N", "vault / dokumdeki deger (ort.)", "strateji", "maskesiz kalan / yerlestirilen", "%", "duz", "bosluklu", "tireli", "rakamli deger", "harfli deger", "1024. siradan sonraki"], rows))
    P("Okuma: `maskesiz kalan` = 2. turda acik giden deger; (a)'da `beyond` sutunu ve bosluk/tire sutunlari cap'ten ve literal eslesmesinden gelir.")
    P("")

# ============================================================ D10 (B4: ad havuzlari x uc anahtar kurali)
REALV = {"secretary": ("Jane Smith", "Ayse Demir", "J. Doe", "Max Muster"), "secret_name": ("prod-db-secret", "stripe-key", "app/secret-1"), "secret_manager_region": ("us-east-1", "eu-west-1", "eu-central-1", "ap-northeast-2"),
         "password_policy": ("strict", "relaxed", "default", "nist-800-63b", "enterprise"), "password_min_length": ("8", "10", "12", "14", "16"), "password_field": ("password", "pwd_input", "passwd"),
         "password_reset_url": ("https://app.example.org/reset", "/account/password/reset", "https://id.example.net/pw-reset"), "show_password": ("true", "false"), "forgot_password_link": ("/forgot", "https://app.example.org/forgot-password"),
         "passwordless": ("true", "false", "enabled"), "credentials_path": ("~/.aws/credentials", "/etc/secrets/creds.json", "./config/credentials.yml"), "credential_provider": ("aws-iam", "env", "instance-profile", "azure-cli", "gcloud"),
         "OLDPWD": ("/home/dev/app", "/Users/ali/projects/api", "/srv/www"), "PWD": ("/home/dev/app/src", "/Users/ali/projects/api", "/workspace"), "api_key_header": ("X-Api-Key", "Authorization", "x-goog-api-key")}

def d10_worker(item):
    idx, nm = item; r = random.Random(8100 + idx); hit = {k: 0 for k in ref.KEY_RULES}
    for _ in range(200):
        v = "".join(r.choices(gen.ALN, k=r.randint(16, 32))); t = f'{nm} = "{v}"'; a = t.index(v)
        for k in ref.KEY_RULES: hit[k] += (a, a + len(v)) in ref.scan_assigned(t, t.lower(), k)
    return nm, hit

def d10():
    items = list(enumerate(gen.BENIGN_NAMES + gen.SECRET_NAMES)); res = dict(pmap(d10_worker, items)); R["d10"] = res
    B_, S_ = gen.BENIGN_NAMES, gen.SECRET_NAMES
    H("## D10. B4 — anahtar kurali: iyi huylu ad havuzu x gizli ad havuzu x uc kural")
    P(f"Havuzlar `gen.BENIGN_NAMES` ({len(B_)} iyi huylu, gercekci zararsiz ad) ve `gen.SECRET_NAMES` ({len(S_)} gizli ad). Her ad icin `ad = \"<16-32 alnum>\"` satiri, 200 rastgele deger; yalniz ADIN etkisi olculur "
      "(iyi huylu adlarin gercek degerleri cogu kez kisa/enum'dur; bu sonda her adi sabit rastgele degerle denedigi icin iyi huylu havuzdaki maske orani ust sinirdir). Maske = deger span'inin SECRET_ASSIGNED olarak tam eslesmesi; "
      "ad 'maskelendi' sayilir: >= %50 deger maskelendi. Kurallar: **spec** = SPEC §3.8 tam kural (`passw pwd secret` + tam parca `pass` + `api_key apikey private_key access_token auth_token credential` + BUYUK env `_TOKEN`/`_KEY`); "
      "**old** = ref'in eski kurali (ad parcalari `token auth private key`(yalniz `api`+`key` cifti) `credential` ... dahil, `BENIGN` son ek listesiyle); **bare** = old + cipli `key` parcasi; **nonorm** = spec eksi ad normalizasyonu (SPEC §3.4: literal listesi eslesmeden once ad snake_case yapilir; `signingKey`, `accessToken`, `x-api-key`); **nosuffix** = spec eksi BUYUK harfli env `_TOKEN`/`_KEY` soneki.")
    P("")
    sm = {}
    for k in ref.KEY_RULES:
        bm = [n for n in B_ if res[n][k] >= 100]; sk = [n for n in S_ if res[n][k] < 100]
        sm[k] = dict(ben_masked=bm, sec_skipped=sk, sec_rate=sum(res[n][k] for n in S_) / (200 * len(S_)), ben_rate=sum(res[n][k] for n in B_) / (200 * len(B_)))
    R["d10_sum"] = sm
    rows = [[k, f"{len(sm[k]['ben_masked'])}/{len(B_)} (%{100 * len(sm[k]['ben_masked']) / len(B_):.1f})", f"%{100 * sm[k]['ben_rate']:.2f}", f"{len(S_) - len(sm[k]['sec_skipped'])}/{len(S_)} (%{100 * (len(S_) - len(sm[k]['sec_skipped'])) / len(S_):.1f})",
             f"%{100 * sm[k]['sec_rate']:.2f}"] for k in ref.KEY_RULES]
    OUT.extend(tbl(["kural", "iyi huylu ad maskelendi (yanlis maske)", "iyi huylu deger-bazli maske %", "gizli ad maskelendi", "gizli deger-bazli maske %"], rows))
    for k in ref.KEY_RULES:
        P(f"- **{k}** — yanlis maskelenen iyi huylu adlar ({len(sm[k]['ben_masked'])}): " + (", ".join(f"`{n}`" for n in sm[k]["ben_masked"]) or "yok"))
        P(f"- **{k}** — atlanan (maskelenmeyen) gizli adlar ({len(sm[k]['sec_skipped'])}): " + (", ".join(f"`{n}`" for n in sm[k]["sec_skipped"]) or "yok"))
    P("")
    P("Ad bazinda maske % (200 deger; `*` = iyi huylu havuz):")
    P("")
    OUT.extend(tbl(["ad", "havuz"] + [f"{k} %" for k in ref.KEY_RULES], [[n, "iyi huylu" if n in B_ else "gizli"] + [pc(res[n][k], 200, 1) for k in ref.KEY_RULES] for n in B_ + S_]))
    P("")
    P("### Gercekci degerlerle: SPEC kuralinda yanlis maskelenen adlar")
    P("")
    P("Yukaridaki sonda her ada 16-32 rastgele alnum verir (ust sinir). Burada spec kuralinin yanlis maskeledigi adlar icin **elle secilmis tipik deger kumeleri** (tasarim varsayimi, rastgele degil; ayni agirlik) denenir: `ad = \"deger\"` (BUYUK harfli adlarda `AD=deger`). Maske = deger tam span.")
    P("")
    rows, tm, tv, tn = [], 0, 0, 0
    for nm, vs in REALV.items():
        mk_ = lambda rule: [v for v in vs if (lambda t: any(t[a:b] == v for a, b in ref.scan_assigned(t, t.lower(), rule)))((f"{nm}={v}" if nm.isupper() else f'{nm} = "{v}"'))]
        hit, hitn = mk_("spec"), mk_("narrow")
        rows.append([nm, ", ".join(vs), f"{len(hit)}/{len(vs)}", f"{len(hitn)}/{len(vs)}"]); tm += len(hit); tv += len(vs); tn += len(hitn)
    OUT.extend(tbl(["ad", "tipik degerler", "maskelenen (spec)", "maskelenen (narrow: A grubu yalniz son parca)"], rows))
    P(f"Toplam {tm}/{tv} tipik deger maskelendi (spec: ad etkisi + deger >= 8 karakter; grup A'da rastgelelik testi yok: yollar, URL'ler, bolge adlari maskelenir); **narrow** (SPEC §10-5 adayi: duz metinde de A grubu yalniz son parca ise) {tn}/{tv}.")
    R["d10_real"] = (tm, tv, tn)

# ============================================================ D11 (B5: iki kat JSON kacisi + yapilandirilmis yaprak)
def esc_s(s, ea): return json.dumps(s, ensure_ascii=ea)[1:-1]
HEAD = '{"stdout": "'
N_LEAF, N_LEAFN = max(16, 4000 // Q), max(16, 20000 // Q)
PH = "[[SECRET_aaaaaaaaaa]]"

def mask_raw(raw, sp):  # ham metinde span'leri sabit bicimli bir placeholder ile degistirir
    out, p = [], 0
    for a, b, _ in sorted(sp): out += [raw[p:a], PH]; p = max(p, b)
    return "".join(out) + raw[p:]

def valid2(raw, sp):  # maskelenmis ham metin iki kat JSON olarak hala cozulebilir mi
    try: json.loads(json.loads('"' + mask_raw(raw, sp) + '"')); return True
    except ValueError: return False

def d11_worker(c):
    ea_l = (True, False); VAR = ("union", "inner"); a_ = lambda: [[0, 0] for _ in ea_l]
    diff1 = [0, 0]; diff = {m: [0, 0] for m in VAR}; extra = {m: [0, 0] for m in VAR}; miss = {m: [0, 0] for m in VAR}; rec = {m: [0, 0] for m in VAR}; rp = [0, 0]; r1 = [0, 0]; nl = 0; bad = {m: [0, 0] for m in VAR}; bad1 = [0, 0]; ex = []
    for i in range(*c):
        x = DOCS[i]["text"]; plain = ref.detect(x); nl += len(DOCS[i]["spans"])
        for j, ea in enumerate(ea_l):
            raw1 = esc_s(x, ea); s1 = HEAD + raw1 + '"}'; raw2 = esc_s(s1, ea)
            m1 = lambda p: len(esc_s(x[:p], ea)); m2 = lambda p: len(esc_s(s1[:len(HEAD) + m1(p)], ea))
            w1 = {(m1(a), m1(b), t) for a, b, t in plain}; w2 = {(m2(a), m2(b), t) for a, b, t in plain}; pp = {(a, b) for a, b, _ in plain}
            g1 = ref.detect_escaped(raw1); diff1[j] += set(g1) != w1; bad1[j] += not valid1(raw1, g1)
            gs1 = {(a, b) for a, b, _ in g1}; rp[j] += sum((a, b) in pp for a, b, _ in DOCS[i]["spans"]); r1[j] += sum((m1(a), m1(b)) in gs1 for a, b, _ in DOCS[i]["spans"])
            for m in VAR:
                g2 = ref.detect_escaped(raw2, merge=m); diff[m][j] += set(g2) != w2; extra[m][j] += len(set(g2) - w2); miss[m][j] += len(w2 - set(g2)); bad[m][j] += not valid2(raw2, g2)
                gs2 = {(a, b) for a, b, _ in g2}; rec[m][j] += sum((m2(a), m2(b)) in gs2 for a, b, _ in DOCS[i]["spans"])
                if m == "union" and set(g2) != w2 and len(ex) < 3: ex.append((j, i, sorted(w2 ^ set(g2))[:3]))
    return diff1, diff, extra, miss, rec, rp, r1, nl, bad, bad1, ex

def valid1(raw, sp):
    try: json.loads('"' + mask_raw(raw, sp) + '"'); return True
    except ValueError: return False

def d11_leaf_worker(c):
    cases = gen.leaf_cases(3100 + c, N_LEAF // 8); neg = gen.leaf_negatives(3200 + c, N_LEAFN // 8); out = {}
    for x in cases:
        v, ty = x["value"], x["type"]; t = out.setdefault(ty, [0, 0, 0, 0]); t[0] += 1
        t[1] += (0, len(v)) in {(a, b) for a, b, _ in ref.detect(v)}
        t[2] += (0, len(v)) in {(a, b) for a, b, _ in ref.detect_leaf(v, x["key"], narrow=False)}  # daraltmasiz (onceki kural)
        t[3] += (0, len(v)) in {(a, b) for a, b, _ in ref.detect_leaf(v, x["key"])}  # SPEC §3.2 daraltilmis
    fp = {}; ex = []
    for x in neg:
        v = x["value"]; a = ref.detect(v); w = ref.detect_leaf(v, x["key"], narrow=False); b = ref.detect_leaf(v, x["key"]); cl = "ctx" if x["ctx"] else ("trig" if ref.spec_group(x["key"]) else "ben")
        f = fp.setdefault(cl, [0, 0, 0, 0, 0, {}]); f[0] += 1; f[1] += len(v.encode()) + 1; f[2] += bool(a); f[3] += bool(w); f[4] += bool(b)
        for _, _, ty in b: f[5][ty] = f[5].get(ty, 0) + 1
        if b and cl != "trig" and len(ex) < 4: ex.append(f"{x['key']}={esc(v[:30])} -> {b[0][2]}")
    return out, fp, ex

def d11():
    rs = pmap(d11_worker, chunks(N_D7)); VAR = ("union", "inner")
    S1 = lambda f: [sum(f(r)[j] for r in rs) for j in range(2)]; SM = lambda k, m: [sum(r[k][m][j] for r in rs) for j in range(2)]
    nl = sum(r[7] for r in rs); diff1 = S1(lambda r: r[0]); rp = S1(lambda r: r[5]); r1_ = S1(lambda r: r[6]); bad1 = S1(lambda r: r[9]); ex_ = [x for r in rs for x in r[10]][:2]
    R["d11"] = dict(nl=nl, rp=rp, r1=r1_, diff1=diff1, bad1=bad1, **{m: dict(diff=SM(1, m), extra=SM(2, m), miss=SM(3, m), rec=SM(4, m), bad=SM(8, m)) for m in VAR})
    H("## D11. B5 — iki kat JSON kacisi (`detect_escaped` re-entrant) ve yapilandirilmis yaprak (`detect_leaf`)")
    P(f"### (a) Iki kat kacis: `corpus(5001, n)` ilk {N_D7:,} belge, {nl:,} etiketli span")
    P("")
    P("Tek kat = `json.dumps(x)` ic metni (D7' ile ayni). Iki kat = `tool_result` icinde JSON string olarak gomulu JSON: `s1 = '{\"stdout\": \"' + json.dumps(x)[1:-1] + '\"}'`, ham metin = `json.dumps(s1)[1:-1]`. "
      "`ref.detect_escaped(ham)` (depth cap 2): dis metin decode edilir ve duz metin olarak taranir; decode edilmis metin `{`/`[` ile basliyor ve gecerli JSON ise her string DEGERI re-entrant taranir, span'ler ofset haritasi bilesimiyle ham ofsetlere donulur. "
      "`union` = SPEC §3.2 + §3.9 (iki taramanin span'leri kismi kesisimde BIRLESIR); `inner` = OLCUM ADAYI (SPEC degil): ic yaprak span'iyle kesisen dis span atilir. "
      "Beklenen kume = `ref.detect(x)` span'lerinin kacis uzunluklariyla (bagimsiz hesap `len(json.dumps(onek)[1:-1])`) ham ofsete tasinmasi. 'Maskeli JSON bozuk' = span'ler sabit bicimli placeholder (`[[SECRET_aaaaaaaaaa]]`) ile degistirilince ham metin (iki kat: iki kez) `json.loads` ile cozulemiyor: "
      "span bir kacis dizisini boluyor demektir (SPEC invariant 2: maskeleme JSON'u bozamaz).")
    P("")
    rows = [["tek kat (`detect_escaped`)", ("ensure_ascii=True", "ensure_ascii=False")[j], f"{N_D7:,}", str(diff1[j]), "-", "-", str(bad1[j]), pc(rp[j], nl), pc(r1_[j], nl)] for j in range(2)]
    for m in VAR: rows += [[f"iki kat, {m}", ("ensure_ascii=True", "ensure_ascii=False")[j], f"{N_D7:,}", str(R["d11"][m]["diff"][j]), str(R["d11"][m]["extra"][j]), str(R["d11"][m]["miss"][j]), str(R["d11"][m]["bad"][j]), pc(rp[j], nl), pc(R["d11"][m]["rec"][j], nl)] for j in range(2)]
    OUT.extend(tbl(["kat / birlesim", "varyant", "belge", "kume farki (belge)", "beklenenden FAZLA span", "beklenenden EKSIK span", "maskeli JSON bozuk (belge)", "etiketli recall % (kacissiz)", "etiketli recall % (kacisli)"], rows))
    for j, i, d in ex_: P(f"- iki kat `union` fark ornegi: varyant {('True', 'False')[j]}, belge {i}: {d}")
    P("")
    P("### (b) Yapilandirilmis yaprak: anahtar adi ayri yaprak, deger ayri yaprak (`{\"password\": \"...\"}`, `{\"my_number\": \"...\"}`)")
    P("")
    lr = pmap(d11_leaf_worker, list(range(8))); tot = {}
    for o, _, _ in lr:
        for ty, (n, a, w, b) in o.items(): x = tot.setdefault(ty, [0, 0, 0, 0]); x[0] += n; x[1] += a; x[2] += w; x[3] += b
    R["d11_leaf"] = tot
    P(f"Pozitif: `gen.leaf_cases` ({N_LEAF:,} yaprak; tur basina anahtar adi havuzu: `password`, `db_password`, `client_secret`, `GITHUB_TOKEN`, `my_number`, `マイナンバー`, `rrn`, `주민등록번호`, `aadhaar`, `uid`, `vkn`, `vergi_no`, `pan`, `tc_kimlik_no`...). "
      "Bugun = `ref.detect(deger)` (anahtar adi taranmaz); oneri = `ref.detect_leaf(deger, anahtar)`: yapragin kendi JSON anahtar adi o yaprak icin (1) baglam kelimesi (`my_number` -> `my number`, camelCase bolunur, `<anahtar>: ` oneki) ve (2) SPEC §3.8 atama anahtari (grup A/B kurallari) sayilir. Recall = yaprak degerinin TAMAMININ tek span ile maskelenmesi.")
    P("")
    rows = [[ty, str(n), f"{n - a}", pc(n - a, n, 1), f"{n - w}", pc(n - w, n, 1), f"{n - b}", pc(n - b, n, 1), ci(b, n)] for ty, (n, a, w, b) in sorted(tot.items())]
    n_, a_, w_, b_ = (sum(x[i] for x in tot.values()) for i in range(4)); rows.append(["TOPLAM", str(n_), str(n_ - a_), pc(n_ - a_, n_, 1), str(n_ - w_), pc(n_ - w_, n_, 1), str(n_ - b_), pc(n_ - b_, n_, 1), ci(b_, n_)])
    OUT.extend(tbl(["tur", "yaprak", "anahtarsiz kacan", "anahtarsiz kacak %", "daraltmasiz kacan", "daraltmasiz kacak %", "SPEC daraltilmis kacan", "SPEC daraltilmis kacak %", "daraltilmis recall %95 GA"], rows))
    fp = {}
    for _, f, _ in lr:
        for cl, v in f.items():
            x = fp.setdefault(cl, [0, 0, 0, 0, 0, {}])
            for i in range(5): x[i] += v[i]
            for k, c in v[5].items(): x[5][k] = x[5].get(k, 0) + c
    R["d11_fp"] = fp; NM = {"ben": "tetiklemeyen iyi huylu ad (`primary_key`, `max_tokens`, `author`...)", "trig": "iyi huylu ama SPEC §3.8 anahtar kuralini tetikleyen ad (`password_policy`, `secretary`, `credentials_path`, `OLDPWD`...)", "ctx": "spec baglam kelimesi tasiyan iyi huylu ad (`uid`, `pan`, `cell`, `mobile`, `phone_type`...)"}
    P(f"Negatif: `gen.leaf_negatives` ({sum(v[0] for v in fp.values()):,} yaprak, {sum(v[1] for v in fp.values()):,} bayt): iyi huylu anahtar adi + hassas olmayan tek satirlik deger (rakam dizisi 8-16, UUID, hex40, zaman damgasi, ad, surum). "
      "Oranlar anahtar-adi sinifina gore verilir (yaprak karisimi gen'in secimidir; sinif ici oran karisimdan bagimsizdir, yalniz deger dagilimina baglidir).")
    P("")
    OUT.extend(tbl(["anahtar adi sinifi", "yaprak", "anahtarsiz maskelenen", "daraltmasiz maskelenen", "daraltmasiz %", "SPEC daraltilmis maskelenen", "daraltilmis %", "daraltilmis %95 GA", "daraltilmis yanlis maskelenen turler"],
                   [[NM[k], str(fp[k][0]), str(fp[k][2]), str(fp[k][3]), pc(fp[k][3], fp[k][0], 2), str(fp[k][4]), pc(fp[k][4], fp[k][0], 2), ci(fp[k][4], fp[k][0]), ", ".join(f"{t} {c}" for t, c in sorted(fp[k][5].items())) or "-"] for k in ("ben", "trig", "ctx") if k in fp]))
    P("Ornekler (tetiklemeyen ve baglam kelimeli siniflardan): " + "; ".join(e for _, _, ex in lr for e in ex[:1]) + ".")
    P("")

# ============================================================ D12 (B6-a: SECRET_PREFIXED kural bazinda recall + negatifler)
def d12_worker(seed):
    t = gen.negatives(4000 + seed, D4_KB); c = {}
    for _, _, r in ref.scan_prefixed_rules(t): c[r] = c.get(r, 0) + 1
    return len(t), c

def d12():
    sr = R["d5_sr"]; rules = gen.SECRET_RULES; refname = {"sk-ant": "sk-ant-", "sk-proj": "sk-proj-", "ghp": "ghp_", "github_pat": "github_pat_", "AKIA": "AKIA", "xoxb": "xoxb-", "AIza": "AIza", "glpat": "glpat-", "npm": "npm_", "hf": "hf_", "sk_live": "sk_live_", "JWT": "JWT", "PEM": "PEM"}
    H("## D12. B6-a — SECRET_PREFIXED kural bazinda recall ve negatifler")
    P(f"Veri: `gen.corpus(5001, {len(DOCS):,})` (D5 ile ayni); gen belgeye `secret_rule` yan alani ekliyor (span turu degismedi). Recall = tam span eslesmesi; SPEC §7 kapisi: kural basina >= %99.5.")
    P("")
    rows, fails = [], []
    for r in rules:
        a, h = sr.get((r, "all"), [0, 0, 0]), sr.get((r, "ho"), [0, 0, 0]); rows.append([r, str(a[0]), str(a[1]), str(a[2]), str(a[0] - a[1] - a[2]), pc(a[1], a[0], 2), ci(a[1], a[0]), f"{h[1]}/{h[0]}", pc(h[1], h[0], 2), "GECIYOR" if a[0] and 100 * a[1] / a[0] >= 99.5 else "GECMIYOR"])
        if not (a[0] and 100 * a[1] / a[0] >= 99.5): fails.append(r)
    OUT.extend(tbl(["kural", "n", "tam", "kismi", "kacan", "recall %", "%95 GA (Wilson)", "holdout tam/n", "holdout %", "kapi >= %99.5"], rows))
    R["d12"] = dict(fails=fails, minrec=min(100 * sr[(r, "all")][1] / sr[(r, "all")][0] for r in rules if sr.get((r, "all"))), n=sum(sr[(r, "all")][0] for r in rules if sr.get((r, "all"))))
    res = pmap(d12_worker, list(range(1, D4_SEEDS + 1))); size = sum(x[0] for x in res); u = size / 102400; cn = {}
    for _, c in res:
        for k, v in c.items(): cn[k] = cn.get(k, 0) + v
    nm = gen.near_miss(7700, 40 // max(1, Q // 10)); nmr = {}; ex = []
    for r, t in nm:
        hit = any(ty == "SECRET_PREFIXED" for _, _, ty in ref.detect(t)); x = nmr.setdefault(r, [0, 0]); x[0] += 1; x[1] += hit
        if hit and len(ex) < 4: ex.append(f"{r}: `{esc(t[:60])}`")
    P("### Negatifler: kural basina yanlis maske")
    P("")
    P(f"(1) Kod negatifleri (`gen.negatives`, {size:,} bayt = {u:.1f} x 100 KB, dosya = leaf; secret icermez): kural bazinda isabet {sum(cn.values())} (kural: " + (", ".join(f"{k} {v}" for k, v in sorted(cn.items())) or "yok") + f"); FP / 100 KB = {sum(cn.values()) / u:.3f}. "
      "(2) Near-miss (gen: kisa govde, dusuk entropi `xxxx`, kisa onekte sol sinir ihlali `Z`+AKIA..., alg'siz JWT basligi, PUBLIC KEY / CERTIFICATE bloku): kural basina maskelenen oran (SPEC §7: 'sahte-secret'ta 0 maske').")
    P("")
    OUT.extend(tbl(["kural (gen)", "ref kural id", "near-miss n", "yanlis maske", "%", "negatif korpus isabeti (FP/100 KB)"], [[r, refname[r], str(nmr[r][0]), str(nmr[r][1]), pc(nmr[r][1], nmr[r][0], 1), f"{cn.get(refname[r], 0)} ({cn.get(refname[r], 0) / u:.3f})"] for r in rules]))
    for e in ex: P(f"- yanlis maskelenen near-miss: {e}")
    R["d12"].update(fp_neg=sum(cn.values()), u=u, nm=nmr)
    P("")

# ============================================================ D13 (B6-b: ulusal cep numaralari)
N_PH = 3000 // Q

def d13_worker(seed):
    t, nctx = gen.phone_negatives(5600 + seed, D4_KB); c = {}; sp = ref.detect(t)
    for a, b, ty in sp:
        if ty == "PHONE_E164": d = ref._d(t[a:b]); k = "TR" if d[:2] == "05" else "JP" if d[:3] in ("070", "080", "090") else "KR" if d[:2] == "01" else "ES" if len(d) == 9 else "IN"; c[k] = c.get(k, 0) + 1
    base = ref.detect(gen.negatives(4000 + seed, D4_KB)); return len(t), nctx, c, sum(1 for x in base if x[2] == "PHONE_E164")

def d13():
    H("## D13. B6-b — ulusal cep numaralari (SPEC §4: desen once, baglam sonra)")
    P(f"Veri: `gen.nat_phone_docs` ({N_PH:,} belge x 2 tasiyici); ulke basina gecerli numara (TR `05xx`, ES `[67]xxxxxxxx`, JP `0[789]0`, KR `010`, IN `[6-9]xxxxxxxxx`, US `(NXX) NXX-XXXX`; duz ve ayracli yazim). "
      "**Baglamli** tasiyici: numaranin yaninda SPEC §4 baglam kelimesi (`tel`, `teléfono`, `電話`, `전화`, `mobile`, `phone`); **baglamsiz**: yok. Recall = numara span'inin tam eslesmesi (tur PHONE_E164).")
    P("")
    ctx, noc = gen.nat_phone_docs(5001, N_PH, True), gen.nat_phone_docs(5002, N_PH, False); rows, R["d13"] = [], {}
    for cc in (c_ for c_ in gen.NAT_CTX if c_ != "DE"):  # DE SPEC §4'te yok: olcumden KALDIRILDI
        c = [d for d in ctx if d["spans"][0][2] == cc]; q = [d for d in noc if d["spans"][0][2] == cc]
        hc = sum((a, b, "PHONE_E164") in ref.detect(d["text"]) for d in c for a, b, _ in d["spans"]); hq = sum(any(ty == "PHONE_E164" for *_, ty in ref.detect(d["text"])) for d in q)
        R["d13"][cc] = (len(c), hc, len(q), hq); rows.append([cc, str(len(c)), str(hc), pc(hc, len(c), 2), ci(hc, len(c)), str(len(q)), str(hq), pc(hq, len(q), 2)])
    OUT.extend(tbl(["ulke", "baglamli n", "maskelenen", "recall %", "%95 GA", "baglamsiz n", "maskelenen", "%"], rows))
    ct = sum(v[0] for k, v in R["d13"].items() if k != "DE"); ch = sum(v[1] for k, v in R["d13"].items() if k != "DE"); R["d13_all"] = (ct, ch)
    P(f"Baglamli toplam recall (6 ulke; DE SPEC'te yok, olcumden kaldirildi): {ch}/{ct} = %{100 * ch / ct:.2f} (SPEC hedefi >= %95, hedef, olculmedi -> bu olcum).")
    P("")
    rs = pmap(d13_worker, list(range(1, D4_SEEDS + 1))); size = sum(r[0] for r in rs); u = size / 102400; nctx = sum(r[1] for r in rs); cn = {}
    for r in rs:
        for k, v in r[2].items(): cn[k] = cn.get(k, 0) + v
    nb = sum(r[3] for r in rs); tn = sum(cn.values()); R["d13_fp"] = dict(h1=nb / u, stress=tn / u, n=tn, nctx=nctx, u=u, cn=cn)
    P("### Negatifler: FP / 100 KB (SPEC kapisi <= 0.1)")
    P("")
    OUT.extend(tbl(["korpus", "boyut", "ulusal mobil FP", "FP / 100 KB", "SPEC kapisi <= 0.1"],
                   [["H1 (D4 korpusu, `gen.negatives`; baglam kelimesi yok)", f"{size:,} B", str(nb), f"{nb / u:.3f}", "GECIYOR" if nb / u <= 0.1 else "GECMIYOR"],
                    [f"stres: `gen.phone_negatives` (satirlarin ~%25'i `phone/mobile/cell/tel/gsm/cep` + 9-11 haneli rastgele sayi; {nctx:,} baglamli satir)", f"{size:,} B", str(tn), f"{tn / u:.3f}", "GECIYOR" if tn / u <= 0.1 else "GECMIYOR"]]))
    P(f"Stres korpusunda baglam kelimeli rastgele sayi satiri basina yanlis maske: {tn}/{nctx} = %{100 * tn / nctx:.2f}; desen kirilimi: " + (", ".join(f"{k} {v}" for k, v in sorted(cn.items())) or "yok") + ". "
      "Tarama artisi <= %5 kapisi Python'da OLCULMEDI (sure bayt-ozdesligi bozar; M2 Rust olcumu).")
    P("")

# ============================================================ D14 (B6-c: terms.txt)
def d14_worker(c):
    nt = gen.name_terms(5100, 200); ms = list(dict.fromkeys(t["term"] for t in nt)); T = {"all": {"mask": ms, "lower": True}, "nolow": {"mask": ms, "lower": False}, "spec": {"mask": ms}}; out = {}
    for t in nt[c[0]:c[1]]:
        for kind, text, s, e in t["forms"]:
            for v, terms in T.items():
                sp = ref.detect(text, terms=terms); x = out.setdefault((v, kind, t["loc"]), [0, 0, 0]); x[0] += 1
                if v == "spec" and s is not None and text[s:e] in ref.term_variants(t["term"]):
                    y = out.setdefault(("specgen", kind, t["loc"]), [0, 0, 0]); y[0] += 1; y[1] += (s, e, "TERM") in sp
                if s is None: p = text.find(t["term"]); x[2] += any(ty == "TERM" and a < p + len(t["term"]) and b > p for a, b, ty in sp)
                else: x[1] += (s, e, "TERM") in sp
    return out

def d14_col(item):
    name, terms = item; txt = gen.collision_prose(5200, 100); sp = ref.detect(txt, terms=terms); c = {}
    for a, b, ty in sp:
        if ty == "TERM": c[txt[a:b]] = c.get(txt[a:b], 0) + 1
    return name, len(txt.encode()), c

def d14():
    nt = gen.name_terms(5100, 200); R["d14"] = {}
    H("## D14. B6-c — `terms.txt` (`terms` parametresi: mask/allow, <= 8 varyant)")
    P(f"Veri: `gen.name_terms(seed, 200)` — 200 kurgusal isim terimi (TR/DE/ES/JA/KO/HI; yaygin ad/soyad havuzlarindan rastgele eslesme; gercek kisi yok). Hepsi ayni anda `terms={{'mask': [...]}}` olarak yuklenir. "
      "Her terim icin tasiyici metinde gen'in KENDI yazdigi bicimler (yazildigi gibi, TR/genel BUYUK, TR/genel kucuk, ASCII katlama, DE `ae/oe/ue`, TR apostrofla ek `Ahmet'in`/`Ayse'ye`) ve bilincli kacak (apostrofsuz cekim `Ahmetin`). "
      "Recall = terimin beklenen span'inin tam eslesmesi (tur TERM). Son sutun: `terms={'lower': False}` (OLCUM ADAYI, SPEC degil: kucuk harf varyantlari uretilmez).")
    P("")
    res = pmap(d14_worker, [(i, min(200, i + 20)) for i in range(0, 200, 20)]); tot = {}
    for o in res:
        for k, v in o.items(): x = tot.setdefault(k, [0, 0, 0]); x[0] += v[0]; x[1] += v[1]; x[2] += v[2]
    S = lambda v, k, i: sum(x[i] for (vv, kk, _), x in tot.items() if vv == v and kk == k)
    R["d14"]["tot"] = tot; kinds = ["written", "tr_upper", "upper", "tr_lower", "lower", "ascii", "de_ascii", "apos", "miss_noapos"]; rows = []
    for k in kinds:
        n, h, m, h2, h3 = S("all", k, 0), S("all", k, 1), S("all", k, 2), S("nolow", k, 1), S("spec", k, 1)
        if n: rows.append([k, str(n), str(h) if k != "miss_noapos" else "-", pc(h, n, 2) if k != "miss_noapos" else "-", ci(h, n) if k != "miss_noapos" else "-", str(m) if k == "miss_noapos" else "-", pc(h2, n, 2) if k != "miss_noapos" else "-", pc(h3, n, 2) if k != "miss_noapos" else "-"])
    OUT.extend(tbl(["bicim", "n", "maskelenen (tam span, tum varyantlar)", "recall %", "%95 GA", "bilincli kacak: yine de maskelenen", "recall %, kucuk harf varyanti yok", "recall %, SPEC kurali (yalniz cok kelimeli)"], rows))
    rows = []
    for loc in ("tr", "de", "es", "ja", "ko", "hi"):
        n = sum(x[0] for (v, k, l), x in tot.items() if v == "all" and l == loc and k != "miss_noapos"); h = sum(x[1] for (v, k, l), x in tot.items() if v == "all" and l == loc and k != "miss_noapos"); rows.append([loc, str(sum(t["loc"] == loc for t in nt)), str(n), str(h), pc(h, n, 2)])
    OUT.extend(tbl(["dil", "terim", "bicim n", "maskelenen", "recall %"], rows))
    an_ = sum(S("all", k, 0) for k in kinds if k != "miss_noapos"); ah_ = sum(S("all", k, 1) for k in kinds if k != "miss_noapos"); ah2 = sum(S("nolow", k, 1) for k in kinds if k != "miss_noapos"); ah3 = sum(S("spec", k, 1) for k in kinds if k != "miss_noapos")
    sgn_, sgh_ = (sum(S("specgen", k, i) for k in kinds if k != "miss_noapos") for i in (0, 1)); R["d14"]["specgen"] = (sgn_, sgh_)
    R["d14"].update(all=(an_, ah_), nolow=ah2, spec=ah3, lower_spec=S("spec", "lower", 1) + S("spec", "tr_lower", 1), miss_masked=S("all", "miss_noapos", 2), lower_n=S("all", "lower", 0) + S("all", "tr_lower", 0), lower_nolow=S("nolow", "lower", 1) + S("nolow", "tr_lower", 1))
    P(f"Tum beklenen bicimler: {ah_}/{an_} = %{100 * ah_ / an_:.2f} (SPEC hedefi %100, hedef, olculmedi -> bu olcum); kucuk harf varyanti hic uretilmezse {ah2}/{an_} = %{100 * ah2 / an_:.2f}; SPEC kurali (yalniz cok kelimeli terimde kucuk harf) {ah3}/{an_} = %{100 * ah3 / an_:.2f}.")
    P("")
    ct = list(gen.COLLISION_TERMS); trap = ("Cancel", "Canada", "Mayor", "Willow", "Market", "Marketing", "Candy", "Arthur", "Artifact", "Rosebud", "Hopeful", "Gracefully", "Canal", "Mayonnaise", "Billing", "Marking", "Artisan", "Graceful")
    r2 = pmap(d14_col, [("tum varyantlar", {"mask": ct, "lower": True}), ("kucuk harf varyanti yok", {"mask": ct, "lower": False}), ("SPEC kurali", {"mask": ct})]); R["d14"]["col"] = {n: sum(c.values()) for n, _, c in r2}
    txt = gen.collision_prose(5200, 100); wd = [w.strip(".,;:!?").lower() for w in txt.split()]; occ = {w: wd.count(w.lower()) for w in ct}
    P("### Sozluk kelimesiyle cakisan terimler (`Deniz`, `Can`, `Will`, `May`, ...): duz metinde yanlis maske")
    P("")
    P(f"Veri: `gen.collision_prose(seed, 100)` = {r2[0][1]:,} bayt, {len(wd):,} kelime; gercek isim iceren cumle YOK (can/will/may modal fiilleri, `deniz` = deniz, mark/bill/rose/grace/hope/art sozluk anlamlariyla; `Cancel/Canada/Mayor/Willow` alt-dizi tuzaklari). "
      f"Terimler: {', '.join(ct)}. Bu metinde her TERM maskesi yanlis maskedir. Metin 30 cumlelik bir kumeden secildigi ve cumlelerin cogu bu kelimeleri icerdigi icin 'kelime basina' oran **stres** degeridir; yorumlanacak olan terim-kelime esleslerindeki (gecis) orandir.")
    P("")
    base = lambda s: next((w for w in ct if s.replace("İ", "i").lower() == w.lower()), s)
    agg = [{w: sum(v for k, v in c.items() if base(k) == w) for w in ct} for _, _, c in r2]
    rows = [[w, str(occ[w])] + [x for j in range(3) for x in (str(agg[j][w]), pc(agg[j][w], occ[w], 1) if occ[w] else "-")] for w in ct]
    to = sum(occ.values()); rows.append(["TOPLAM", str(to)] + [x for j in range(3) for x in (str(sum(agg[j].values())), pc(sum(agg[j].values()), to, 1))])
    OUT.extend(tbl(["terim", "metinde sozcuk sayisi (buyuk/kucuk harf fark etmez)", "maske: tum varyantlar", "%", "maske: kucuk harf varyanti yok", "%", "maske: SPEC kurali", "%"], rows))
    R["d14"]["occ"] = (to, sum(agg[0].values()), sum(agg[1].values()), len(wd), sum(agg[2].values()))
    sp = [ref.detect(f"x {w} y", terms={"mask": ct, "lower": True}) for w in trap]; R["d14"]["trap"] = (len(trap), sum(bool(x) for x in sp))
    P(f"Alt-dizi tuzagi (`Can` ⊂ `Cancel`...): {len(trap)} tuzak kelimenin (" + ", ".join(trap[:6]) + f"...) {sum(bool(x) for x in sp)}'i maskelendi (SPEC kapisi 0).")
    P("")

# ============================================================ tur-11: SPEC <-> referans hizalama olcumleri (D15-D22)
import base64
N_S = max(20, 1500 // Q)

def _mod97(cc, bban):
    n = int("".join(str(int(c, 36)) for c in bban + cc + "00")); return f"{cc}{98 - n % 97:02d}{bban}"

# ---------------------------------------------------------------- D15 tarama kurallari
def d15_h1_worker(cell):
    seed, b64 = cell; ref.RUNS["b64"] = 24 if b64 else None; ref.RUNS["b64cs"] = (ref.AN | {"+"}) if b64 == "nosl" else None
    t = gen.negatives(4000 + seed, D4_KB); return len(t), len(ref.detect(t))

def d4g_worker(seed):  # H1 gate (ii): aday basina yanlis maske orani + (i) sinif basina FP
    t = gen.negatives(4000 + seed, D4_KB); sp = ref.detect(t); st = dict(ref.STAT); c = {}
    for _, _, ty in sp: c[ty] = c.get(ty, 0) + 1
    g = lambda k: st.get(k, [0, {}])
    n11, p11 = g(11); cd = [g(k) for k in range(13, 20)]
    return len(t), c, dict(TCKN=(n11, p11.get("TCKN", 0)), DE_STEUER_ID=(n11, p11.get("DE_STEUER_ID", 0)), CREDIT_CARD=(sum(x[0] for x in cd), sum(x[1].get("CREDIT_CARD", 0) for x in cd)),
                           ES_DNI=(g("dni")[0], g("dni")[1].get("ES_DNI", 0)), ES_NIE=(g("nie")[0], g("nie")[1].get("ES_NIE", 0)))

def d15():
    H("## D15. SPEC §3.4 / §3.5 / §3.6 / §4 tarama kurallari (referans <-> SPEC farklarinin olcumu)")
    rng = random.Random(15001); n = N_S; R["d15"] = {}
    # (a) ayrac bicimleri
    P("### (a) Ayrac bicimleri (SPEC §3.4: bosluk, `-`, `.`, U+00A0, U+202F, U+3000; zero-width yok sayilir)")
    P("")
    cards = [gen.credit_card(rng).replace(" ", "") for _ in range(n)]; g4 = lambda v, s: s.join(v[i:i + 4] for i in range(0, len(v), 4))
    F = {"bitisik": lambda v: v, "bosluk": lambda v: g4(v, " "), "tire": lambda v: g4(v, "-"), "nokta": lambda v: g4(v, "."), "NBSP": lambda v: g4(v, "\u00a0"), "NNBSP": lambda v: g4(v, "\u202f"), "U+3000": lambda v: g4(v, "\u3000"),
         "zero-width (her 4 rakamda)": lambda v: g4(v, "\u200b"), "nokta + zero-width": lambda v: g4(v, ".\u200b"), "FEFF bitisik (rakam arasi)": lambda v: "\ufeff".join(v)}
    rows = []
    for k, f in F.items():
        h = sum(((5, 5 + len(f(v)), "CREDIT_CARD") in ref.detect("kart " + f(v) + " bitti")) for v in cards); rows.append([k, str(n), str(h), pc(h, n, 2)]); R["d15"]["sep_" + k] = (h, n)
    OUT.extend(tbl(["ayrac bicimi (kart)", "n", "tam span maskelendi", "%"], rows))
    fl = [f"{rng.randint(0, 99999)}.{rng.randint(10 ** 5, 10 ** 14 - 1)}" for _ in range(4 * n)]
    tr = [f"{rng.randint(10 ** 10, 10 ** 11 - 1)}" for _ in range(4 * n)]
    fh = sum(bool(ref.detect("deger " + x + " son")) for x in fl); th = sum(bool(ref.detect("deger " + x + " son")) for x in tr)
    R["d15"]["float"] = (fh, len(fl), th, len(tr))
    P(f"Ondalik sayi (`d.ddd...`, tam kisim 1-5 hane, toplam 7-19 rakam; `.` artik ayrac): {len(fl)} sayinin {fh}'i ({pc(fh, len(fl), 2)}%) kimlik/kart olarak maskelendi; karsilastirma: ayni sayida duz 11 haneli rastgele sayi {th}/{len(tr)} ({pc(th, len(tr), 2)}%). "
      "Ondalik/us komsuluk kurali (§3.5) yalniz adayin DISINDAKI komsulara bakar; ondalik sayinin kendisi `.` ayracli bir run'dir.")
    P("")
    # (b) base64 / hex run
    P("### (b) hex run >= 16 ve base64 run >= 24 (SPEC §3.5)")
    P("")
    up = gen.url_path_docs(15002, n); b64n = gen.b64_neg(15003, n)
    def cnt(flag):
        ref.RUNS["b64"] = 24 if flag else None; ref.RUNS["b64cs"] = (ref.AN | {"+"}) if flag == "nosl" else None
        try: return sum(any(t[a:b] == v for a, b, _ in ref.detect(t)) for t, v, _ in up), sum(bool(ref.detect(x)) for x in b64n)
        finally: ref.RUNS["b64"] = 24; ref.RUNS["b64cs"] = None
    on, off, nsl = cnt(True), cnt(False), cnt("nosl"); R["d15"]["url"] = (on[0], off[0], len(up), nsl[0]); R["d15"]["b64neg"] = (on[1], off[1], len(b64n), nsl[1])
    hv = "abcdef0123456789\u200b"; cc_ = cards[:200]; hx = sum(not ref.detect("x " + hv + c) for c in cc_); R["d15"]["hexzw"] = (hx, len(cc_))
    res = pmap(d15_h1_worker, [(s, b) for s in range(1, max(2, D4_SEEDS // 5) + 1) for b in (True, False, "nosl")]); u = sum(r[0] for r in res[0::3]) / 102400
    fon, foff, fns = sum(r[1] for r in res[0::3]), sum(r[1] for r in res[1::3]), sum(r[1] for r in res[2::3]); R["d15"]["h1b64"] = (fon / u, foff / u, u, fns / u)
    OUT.extend(tbl(["olcum", "SPEC kurali (base64 run >= 24; alfabe A-Za-z0-9+/, sondaki = dolgu)", "kural kapali", "oneri: alfabe `/` haric (A-Za-z0-9+)"], [
        [f"URL yolundaki kimlik (`GET /api/v1/customers/<kimlik>/profile`, n={len(up)}): maskelenen", f"{on[0]}", f"{off[0]}", f"{nsl[0]}"],
        [f"secret/kimlik icermeyen base64 blob ({len(b64n)} adet): yanlis maske", f"{on[1]}", f"{off[1]}", f"{nsl[1]}"],
        [f"H1 kod negatifleri ({u:.1f} x 100 KB): FP / 100 KB", f"{fon / u:.3f}", f"{foff / u:.3f}", f"{fns / u:.3f}"]]))
    P(f"hex run: `{hv[:-1]}` + zero-width + kart numarasi onunde (16 hex + ZW) {hx}/{len(cc_)} maskelenmedi (SPEC: hex run >= 16 icindeki rakam adayi atlanir; zero-width yok sayilir).")
    P("")
    # (c) allowlist
    P("### (c) Belge degerleri allowlist'i (SPEC §3.5)")
    P("")
    docv = ["AKIAIOSFODNN7EXAMPLE", "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY", "4111111111111111", "4242424242424242", "5555555555554444", "378282246310005", "6011111111111117", "12345678950", "123-45-6789", "078-05-1120",
            "a@example.com", "a@example.org", "a@example.net", "x@foo.test", "x@foo.example", "x@foo.invalid", "x@foo.localhost", "noreply@corp.io", "no-reply@corp.io", "git@corp.io", "7+bot@users.noreply.github.com"]
    pre = {"AKIAIOSFODNN7EXAMPLE": "key ", "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY": "aws_secret_access_key=", "123-45-6789": "ssn ", "078-05-1120": "ssn "}
    dm = sum(bool(ref.detect(pre.get(v, "deger ") + v + " son")) for v in docv)
    near = ["deger sk_test_" + "aB3dE5gH7jK9mN1pQ3sT5vW7", "deger rk_test_" + "aB3dE5gH7jK9mN1pQ3sT5vW7", "a@sub.example.com", "a@example.com.tr", "x@corp.io", "ssn 123-45-6788", "deger 4532015112830366", "key AKIAIOSFODNN7EXAMPLF", "ssn 219-09-9999"]
    nm_ = sum(bool(ref.detect(v)) for v in near)
    R["d15"]["allow"] = (dm, len(docv), nm_, len(near))
    P(f"SPEC'te adi gecen {len(docv)} belge degerinden maskelenen: {dm} (hedef 0). Allowlist'e GIRMEYEN yakin degerlerden (`sk_test_`/`rk_test_`, alt alan/ek alan e-postalari, son hanesi bozuk test karti/SSN, EXAMPLF) maskelenen: {nm_}/{len(near)} (hedef: {len(near)}). "
      f"Allowlist kayit sayisi ref'te: {len(ref.ALLOW)} dize + {len(ref.ALLOWD)} rakam-tabanli deger + e-posta kurallari (SPEC '~50 kayit').")
    P("")
    # (d) SSN
    P("### (d) SSN (US_SSN, NATID; SPEC §4)")
    P("")
    sc, sn = gen.ssn_docs(15004, n, True), gen.ssn_docs(15005, n, False); si = gen.ssn_invalid(15006, n)
    h1 = sum((a, b, "US_SSN") in ref.detect(t) for t, a, b in sc); h2 = sum(any(ty == "US_SSN" for *_, ty in ref.detect(t)) for t, *_ in sn); h3 = sum(any(ty == "US_SSN" for *_, ty in ref.detect(t)) for t in si)
    R["d15"]["ssn"] = (h1, len(sc), h2, len(sn), h3, len(si))
    P(f"`ssn:`/`SSN`/`social security number` baglamiyla gecerli SSN: {h1}/{len(sc)} ({pc(h1, len(sc), 2)}%); baglamsiz: {h2}/{len(sn)} maskelendi; gecersiz (area 000/666/9xx, group 00, serial 0000) + baglam: {h3}/{len(si)} maskelendi.")
    P("")
    # (e) IBAN ulke listesi
    P("### (e) IBAN ulke tablosu (SPEC §4: ~80 ulke)")
    P("")
    ok = bad = 0; worst = []
    for cc, L in ref.IBANLEN.items():
        h = 0
        for _ in range(10):
            v = _mod97(cc, "".join(rng.choice(gen.DIG) for _ in range(L - 4))); t = f"IBAN {g4(v, ' ')} ok"; h += (5, 5 + len(g4(v, " ")), "IBAN") in ref.detect(t)
        ok += h == 10; bad += h != 10
        if h != 10: worst.append(cc)
    R["d15"]["iban"] = (len(ref.IBANLEN), ok, worst)
    P(f"Ref {len(ref.IBANLEN)} ulke; her ulke icin 10 rastgele (yalniz rakamli BBAN, mod-97 gecerli, 4'lu gruplu) IBAN: tamami maskelenen ulke {ok}/{len(ref.IBANLEN)}" + (f"; sorunlu: {', '.join(worst)}" if worst else "") + ". Yalniz uzunluk tablosu + mod-97 olculur; harfli BBAN'lar bu testte yok.")
    P("")
    # (f) bayt penceresi
    P("### (f) Context penceresi bayt tabanli (SPEC §3.6: [-64, +32] bayt)")
    P("")
    my = [gen.jp_my_number(rng) for _ in range(n // 2)]; rows = []
    for fill, cs in (("ASCII (1 bayt/karakter)", "x"), ("CJK (3 bayt/karakter)", "あ")):
        r_ = []
        for d_ in (10, 20, 21, 22, 40, 60, 64, 70):
            h = sum(any(ty == "JP_MY_NUMBER" for *_, ty in ref.detect("マイナンバー" + cs * d_ + " " + v)) for v in my); r_.append(f"{pc(h, len(my), 0)}%")
        rows.append([fill] + r_)
    OUT.extend(tbl(["dolgu (My Number baglam kelimesinden sonra)", "10 karakter", "20", "21", "22", "40", "60", "64", "70"], rows))
    P("Baglam kelimesi `マイナンバー` (18 bayt) adayin SOLUNDA; pencere sol = 64 bayt. ASCII dolguda sinir ~46 karakter, CJK dolguda 15 karakter (46 bayt) olmali; karakter tabanli pencere her ikisinde 64 olurdu.")
    P("")
    # (g) H1 gate (ii): aday basina yanlis maske
    res = pmap(d4g_worker, list(range(1, D4_SEEDS + 1))); size = sum(r[0] for r in res); u = size / 102400; cls = {}; rt = {}
    for _, c, s in res:
        for k, v in c.items(): cls[k] = cls.get(k, 0) + v
        for k, (a, b) in s.items(): x = rt.setdefault(k, [0, 0]); x[0] += a; x[1] += b
    R["d15"]["h1"] = dict(cls=cls, rt=rt, u=u, size=size)
    P("### (g) H1 kapisi (i) sinif basina FP ve (ii) aday basina yanlis maske orani (D4 korpusu, dosya = leaf)")
    P("")
    P(f"{size:,} bayt ({u:.1f} x 100 KB); sinif basina isabet: " + (", ".join(f"{k} {v}" for k, v in sorted(cls.items())) or "yok") + f" (toplam {sum(cls.values())} = {sum(cls.values()) / u:.3f} / 100 KB).")
    P("")
    OUT.extend(tbl(["sayisal tur", "aday (sinif icinde)", "validator'i gecen = yanlis maske", "aday basina %", "SPEC §7 H1 (ii) tavani"], [[k, str(rt[k][0]), str(rt[k][1]), pc(rt[k][1], rt[k][0], 2), t_] for k, t_ in (("TCKN", "<= 1.1"), ("DE_STEUER_ID", "<= 0.5"), ("CREDIT_CARD", "<= 3.1"), ("ES_DNI", "<= 4.1"), ("ES_NIE", "<= 4.1"))]))
    P("")
# ---------------------------------------------------------------- D16 vault tasarimi (SPEC §3.10, gercek `ref.Vault` + `ref.redact_request`)
B3N2 = (500, 2000, 10000); B3S2 = max(1, 2 // Q)

def _body(msgs): return json.dumps({"model": "claude-x", "max_tokens": 1000, "messages": msgs}, ensure_ascii=False).encode()
def _toks(s): return [t for t in "".join(ch if ch.isalnum() else " " for ch in s).split() if len(t) >= 4]
def _leaks(shown, asst):  # yerlestirilen degerin herhangi bir >= 4 karakterlik parcasi (placeholder'lar cikarilmis) metinde kaldi mi
    for a, b in reversed(ref._ph_spans(asst)): asst = asst[:a] + " " + asst[b:]
    return any(t in asst for t in _toks(shown))
def _leaf_txt(b, only=("TEXT", "STRONG", "ASSISTANT")): return [json.loads(b'"' + b[x:y] + b'"') for x, y, c, _ in ref.walk(b) if c in only]

def d16_worker(cell):
    kind, n, seed = cell
    d = gen.id_dump(9000 + 31 * seed + n, n, weak=kind == "weak"); inv = {}
    st = {}; V = ref.Vault(KEY); b1 = _body([{"role": "user", "content": d["text"]}]); ref.redact_request(b1, KEY, V, stats=st); inv = set(V.ph2v.values())
    vals = [d["text"][a:b] for a, b, _ in d["spans"] if d["text"][a:b] in inv]
    at = gen.assistant_turn(9500 + 31 * seed + n, vals, min(B3_K, len(vals)))
    b2 = _body([{"role": "user", "content": d["text"]}, {"role": "assistant", "content": at["text"]}, {"role": "user", "content": "devam"}]); st2 = {}
    r2 = ref.redact_request(b2, KEY, stats=st2); asst = _leaf_txt(r2)[1]; c = {}
    # planted: [a, b, deger, bicim]; maskeleme yerlestirilen metnin ayni konumunu kapsamali: yerlestirilen deger asst metninde birebir kaliyor mu
    for a, b, v, f in at["planted"]:
        shown = at["text"][a:b]; lk = _leaks(shown, asst)
        for k in ("all", "f:" + f, "dig" if v.replace("-", "").isdigit() else "nondig"):
            x = c.setdefault(k, [0, 0]); x[0] += 1; x[1] += lk
    return cell, len(d["spans"]), len(V.ph2v), c, st2.get("late", 0)

def d16c_worker(cap):  # keyword-assignment secret'larinin automaton cap'i
    rng = random.Random(16000); K = 400; vals = [gen.secret_assigned(rng) for _ in range(K)]
    lines = [f"USER{i}_PASSWORD={v}" for i, v in enumerate(vals)]; V = ref.Vault(KEY, cap); st = {}
    pick = rng.sample(range(K), 200)
    asst = "\n".join(f"the value is {vals[i]} ok" for i in pick)
    b2 = _body([{"role": "user", "content": "\n".join(lines)}, {"role": "assistant", "content": asst}, {"role": "user", "content": "x"}]); st2 = {}; r2 = ref.redact_request(b2, KEY, ref.Vault(KEY, cap), stats=st2)
    a2 = _leaf_txt(r2)[1]; lk_in = lk_out = n_in = n_out = 0
    # birimler: slot sirasi = ilk gorulme sirasi; ilk `cap` degerin ilk `cap` degeri (digit + >= 2 sinif sarti) automaton'dadir
    ok_ = [i for i, v in enumerate(vals) if len(v) >= 8 and any(c.isdigit() for c in v) and ref._classes(v) >= 2]; inside = set(ok_[:cap])
    for i in pick:
        lk = _leaks(vals[i], a2)
        if i in inside: n_in += 1; lk_in += lk
        else: n_out += 1; lk_out += lk
    return cap, K, len(ok_), n_in, lk_in, n_out, lk_out, st2.get("unspread", 0), len(pick), lk_in + lk_out

def d16():
    H("## D16. SPEC §3.10 vault tasarimi: birim / `first_unit`, Yol 1 (aday + sozluk, sayi siniri yok), Yol 2 (automaton, cap 256, turev formlar)")
    P(f"Gercek `ref.redact_request` (Anthropic govdesi: user dokum -> assistant turu -> user; her istek sifirdan kurulur). 1. tur: N gecerli kimlik iceren dokum (`gen.id_dump`, `weak`: JP/KR/Aadhaar baglamli); 2. tur 'asistan' metni (`gen.assistant_turn`): vault'taki degerlerden "
      f"rastgele {B3_K} tanesi **acik**, baglam kelimesi OLMADAN (%60 duz, %20 bosluklu, %20 tireli yazim); ASSISTANT sinifi: taze tespit yok, yalniz vault-pass. Olcu: asistan metninde BIREBIR kalan (maskesiz) yerlestirme. {B3S2} seed x N. "
      "Karsilastirma icin D9 tablosu (eski cap'li literal arama: 266 / 416 / 574 sizinti; ayracli 749/749).")
    P("")
    cells = [(k, n, s) for k, ns in (("strong", B3N2), ("weak", (500, 1500))) for n in ns for s in range(B3S2)]
    res = pmap(d16_worker, cells); R["d16"] = {}; rows = []
    for kind, ns in (("strong", B3N2), ("weak", (500, 1500))):
        for n in ns:
            rs = [r for r in res if r[0][0] == kind and r[0][1] == n]; tot = {}
            for r in rs:
                for k, (a, b) in r[3].items(): x = tot.setdefault(k, [0, 0]); x[0] += a; x[1] += b
            R["d16"][(kind, n)] = tot; g = lambda k: tot.get(k, [0, 0]); fm = lambda k: f"{g(k)[1]}/{g(k)[0]}"
            rows.append([kind, str(n), f"{sum(r[2] for r in rs) / len(rs):.0f}", fm("all"), pc(g("all")[1], g("all")[0], 1), fm("f:plain"), fm("f:space"), fm("f:dash"), fm("dig"), fm("nondig"), str(sum(r[4] for r in rs))])
    OUT.extend(tbl(["tur", "N", "vault (ort.)", "maskesiz kalan / yerlestirilen", "%", "duz", "bosluklu", "tireli", "rakamli", "harfli", "LATE-DETECT (2. istekte)"], rows))
    tl = sum(v["all"][1] for v in R["d16"].values()); tn = sum(v["all"][0] for v in R["d16"].values()); R["d16"]["total"] = (tl, tn)
    P(f"Toplam maskesiz kalan: {tl}/{tn} (hedef 0). Ayracli yazimlar (bosluk/tire) dahil: {sum(v.get('f:space', [0, 0])[1] + v.get('f:dash', [0, 0])[1] for k, v in R['d16'].items() if k != 'total')}/"
      f"{sum(v.get('f:space', [0, 0])[0] + v.get('f:dash', [0, 0])[0] for k, v in R['d16'].items() if k != 'total')} (eski cap'li arama: 749/749).")
    P("")
    P("### Automaton cap'i (Yol 2): keyword-assignment secret'lari")
    P("")
    P("1. turda 400 satir `USER<i>_PASSWORD=<rastgele 16-40 karakter>`; her biri 1. turda yerinde maskelenir. 2. tur: bunlardan 200 tanesi anahtarsiz, acik yazilir. Yol 2 sarti (>= 8 B, rakam + >= 2 sinif) gecen degerler automaton slotlarina ilk gorulme sirasiyla girer; cap asilirsa yayilmaz.")
    P("")
    cr = pmap(d16c_worker, [256, 1024]); R["d16"]["cap"] = cr
    OUT.extend(tbl(["cap", "satir", "yayilma sartini gecen", "cap icindeki yerlestirme", "cap icinde sizan", "cap disindaki yerlestirme", "cap disinda sizan", "'yayilamadi' sayaci", "toplam yerlestirme", "toplam sizan"], [[str(c[0]), str(c[1]), str(c[2]), str(c[3]), str(c[4]), str(c[5]), str(c[6]), str(c[7]), str(c[8]), str(c[9])] for c in cr]))
    P("")

# ---------------------------------------------------------------- D17 ucuncu kat JSON
def esc_L(x, ea): return json.dumps(x, ensure_ascii=ea)[1:-1]
def d17_worker(c):
    out = {}; lo, hi = c
    for i in range(lo, hi):
        x = DOCS[i]["text"]; spans = ref.detect(x)
        for j, ea in enumerate((True, False)):
            def lay(t, k):  # k kat gomulu
                for _ in range(k): t = '{"r": "' + esc_L(t, ea) + '"}'
                return t
            for k in (2, 3):
                # k kat: x -> JSON(string) ... k - 1 kez sarmalanir, son kacis ham metin
                a1 = x
                for _ in range(k - 1): a1 = '{"r": "' + esc_L(a1, ea) + '"}'
                raw = esc_L(a1, ea)
                def off(p):
                    t = x[:p]
                    for _ in range(k - 1): t = '{"r": "' + esc_L(t, ea)
                    return len(esc_L(t, ea))
                want = {(off(a), off(b), ty) for a, b, ty in spans}
                for dep in (2, 3):
                    got = set(ref.detect_escaped(raw, depth=dep)); m = out.setdefault((k, dep, j), [0, 0, 0, 0])
                    m[0] += 1; m[1] += got != want; m[2] += len(want - got)
                    mk = mask_raw(raw, sorted(got))
                    try:
                        s = json.loads('"' + mk + '"')
                        for _ in range(k - 1): s = json.loads(s)["r"]
                    except (ValueError, KeyError, TypeError): m[3] += 1
    return out

def d17():
    n = max(20, N_D7 // 3); rs = pmap(d17_worker, [(a, min(n, a + 48)) for a in range(0, n, 48)]); tot = {}
    for o in rs:
        for k, v in o.items(): x = tot.setdefault(k, [0] * 4); [x.__setitem__(i, x[i] + v[i]) for i in range(4)]
    R["d17"] = tot
    H("## D17. SPEC §3.2 `inner` birlesimi: iki ve UC kat gomulu JSON (derinlik cap 2)")
    P(f"`corpus(5001, n)` ilk {n:,} belge; k kat = metin `{{\"r\": \"...\"}}` icine k-1 kez gomulur, ham metin son kacis. Beklenen kume = `ref.detect(x)` span'lerinin kacis uzunluklariyla ham ofsete tasinmasi. `depth` = `ref.detect_escaped(depth=)`: SPEC cap'i 2; 3 = karsilastirma. "
      "'maskeli JSON bozuk' = span'ler sabit bicimli placeholder ile degistirilince k kat `json.loads` ile cozulemiyor.")
    P("")
    OUT.extend(tbl(["gomulu kat", "derinlik cap", "kacis", "belge", "kume farki (belge)", "EKSIK span", "maskeli JSON bozuk (belge)"], [[str(k), str(dep), ("ensure_ascii=True", "ensure_ascii=False")[j], str(v[0]), str(v[1]), str(v[2]), str(v[3])] for (k, dep, j), v in sorted(tot.items())]))
    P("")

# ---------------------------------------------------------------- D18 walker
def _jstr(o, out):
    if isinstance(o, str): out.append(o)
    elif isinstance(o, dict):
        for v in o.values(): _jstr(v, out)
    elif isinstance(o, list):
        for v in o: _jstr(v, out)

def _all_strs(nd, b, out):
    if nd[0] == "s": out.append(json.loads(b'"' + b[nd[1]:nd[2]] + b'"'))
    elif nd[0] == "o":
        for _, v in nd[1]: _all_strs(v, b, out)
    elif nd[0] == "a":
        for v in nd[1]: _all_strs(v, b, out)

def d18_worker(c):
    lo, hi = c; r = dict(n=0, same=0, leafeq=0, subset=0, dup_rej=0, dup=0, tr_rej=0, tr=0, strings=0, err=0)
    for s in range(lo, hi):
        b = gen.random_json(s); r["n"] += 1
        try: r["same"] += ref.redact_request(b, KEY) == b
        except ValueError: r["err"] += 1
        try:
            w = ref.Walker(b); a = []; _all_strs(w.tree(), b, a); e = []; _jstr(json.loads(b), e); r["leafeq"] += a == e; r["strings"] += len(a)
            leaves = {(x, y) for x, y, _, _ in ref.walk(b)}; r["subset"] += all(json.loads(b'"' + b[x:y] + b'"') in set(e) for x, y in leaves)
        except ValueError: pass
        if s % 10 == 0:
            r["dup"] += 1
            try: ref.walk(gen.dup_json(s))
            except ref.WalkError: r["dup_rej"] += 1
            r["tr"] += 1
            try: ref.walk(gen.trunc_json(s))
            except ref.WalkError: r["tr_rej"] += 1
    return r

def d18():
    n = max(200, 20000 // Q); ch = [(a, min(n, a + 500)) for a in range(0, n, 500)]
    rs = pmap(d18_worker, [(a + 18000, b + 18000) for a, b in ch]); t = {k: sum(r[k] for r in rs) for k in rs[0]}; R["d18"] = t
    d128 = b'{"a":' + b"[" * 127 + b"]" * 127 + b"}"; d129 = b'{"a":' + b"[" * 128 + b"]" * 128 + b"}"
    def rej(x):
        try: ref.walk(x); return False
        except ref.WalkError: return True
    R["d18"]["depth"] = (rej(d128), rej(d129))
    H("## D18. SPEC §3.1 byte-preserving walker + `redact_request` bayt-ozdes gecis")
    P(f"`gen.random_json(seed)` ile {t['n']:,} rastgele JSON (kok nesne, derinlik <= 10, tanınan key'ler nesne basina bir kez; bosluk bicimleri, `\\uXXXX`/vekil cifti/`\\/` kacislari, ham UTF-8, sayi/literal/bos kapsayici; hassas veri YOK). "
      "(i) `ref.redact_request(govde)` ciktisi girdiyle bayt-ozdes mi; (ii) walker'in string DEGER listesi `json.loads` agaciyla ayni sirada ayni mi (anahtarlar sayilmaz); (iii) `walk` leaf'leri bu kumenin altkumesi mi; "
      f"(iv) {t['dup']:,} belgede ayni nesnede tanınan key iki kez -> reddedilmeli; (v) {t['tr']:,} kesik belge -> reddedilmeli; (vi) derinlik 128 kabul / 129 ret.")
    P("")
    OUT.extend(tbl(["olcum", "sonuc", "hedef"], [["bayt-ozdes passthrough", f"{t['same']}/{t['n']} (hata {t['err']})", "tamami"], ["walker string listesi == json.loads", f"{t['leafeq']}/{t['n']} ({t['strings']:,} string)", "tamami"],
                  ["walk leaf'leri altkume", f"{t['subset']}/{t['n']}", "tamami"], ["yinelenen tanınan key reddi", f"{t['dup_rej']}/{t['dup']}", "tamami"], ["kesik belge reddi", f"{t['tr_rej']}/{t['tr']}", "tamami"],
                  ["derinlik 128 reddedilen / 129 reddedilen", f"{R['d18']['depth'][0]} / {R['d18']['depth'][1]}", "False / True"]]))
    P("")
# ---------------------------------------------------------------- D19 uctan uca Anthropic Messages govdesi
N_SES = max(6, 400 // Q)
def _det_ok(t, v):  # tek leaf'te ref.detect bu degeri kapsiyor mu (tasarim geregi kacak ayrimi)
    p = t.find(v); return p >= 0 and any(s <= p and p + len(v) <= e for s, e, _ in ref.detect(t))

def _hay(b, cls=("TEXT", "STRONG", "ASSISTANT")):  # redakte govdenin taranabilir leaf'leri: duz metin + JSON-in-string leaf'lerin string degerleri
    out = []
    for x, y, c, _ in ref.walk(b):
        if c in cls:
            t = json.loads(b'"' + b[x:y] + b'"'); out.append(t)
            if t.lstrip()[:1] in "{[":
                try: ss = []; _jstr(json.loads(t), ss); out.append("\n".join(ss))
                except ValueError: pass
    return "\n".join(out)

def d19_worker(seed):
    S = gen.anthropic_session(seed, 4); r = dict(n=0, lab={}, th_bad=0, th_n=0, pre_bad=0, pre_n=0, rt_bad=0, rt_n=0, same_bad=0, err=0, masked={}, late=0, rh=0, sys_diff=0)
    reds = []; Vs = []
    try:
        for b in S["bodies"]:
            st = {}; V = ref.Vault(KEY); rb = ref.redact_request(b, KEY, V, stats=st); reds.append(rb); Vs.append(V)
            for k, v in st["masked"].items(): r["masked"][k] = r["masked"].get(k, 0) + v
            r["late"] += st.get("late", 0); r["rh"] += st.get("reasoning_hits", 0)
            r["rt_n"] += 1; r["rt_bad"] += json.loads(ref.restore_body(rb, V.ph2v)) != json.loads(b)
    except ValueError: r["err"] += 1; return r
    last = reds[-1]; ht, ha = _hay(last, ("TEXT", "STRONG")), _hay(last, ("ASSISTANT",)); ea = seed % 2 == 0
    first = {}
    for l in S["labels"]:
        if l["kind"] not in ("thinking", "assistant_echo", "tool_use_input") and (l["value"] not in first): first[l["value"]] = _det_ok(l["text"], l["value"])
    for l in S["labels"]:
        if l["kind"] == "thinking": continue
        v, ty = l["value"], l["type"]
        det = _det_ok(l["text"], v) if l["kind"] not in ("assistant_echo", "tool_use_input") else first.get(v, False)
        leak = v in (ha if l["kind"] in ("assistant_echo", "tool_use_input") else ht); x = r["lab"].setdefault(ty, [0, 0, 0, 0, 0]); x[0] += 1; x[1] += det; x[2] += leak; x[3] += leak and det
        x[4] += bool(leak and det and ty == "SECRET_ASSIGNED" and l["kind"] in ("assistant_echo", "tool_use_input") and not (len(v.encode()) >= 8 and any(c.isdigit() for c in v) and ref._classes(v) >= 2))  # SPEC §3.10 yayilma sarti disi: tasarim geregi
    for th, sig in S["thinking"]:  # thinking / signature baytlari redakte govdelerde ayni mi
        for ob, rb in zip(S["bodies"], reds):
            for s_ in (th, sig):
                eb = json.dumps(s_, ensure_ascii=ea)[1:-1].encode()
                if eb in ob: r["th_n"] += 1; r["th_bad"] += eb not in rb
    for k in range(len(reds) - 1): r["pre_n"] += 1; r["pre_bad"] += not reds[k + 1].startswith(reds[k][:-2])
    # sabit kisimlar (system + tools): her gövdede ayni baytlar
    cut = lambda b: b[:b.index(b'"messages"')]
    r["sys_diff"] += len({cut(x) for x in reds}) != 1
    return r

def d19():
    rs = pmap(d19_worker, list(range(19000, 19000 + N_SES))); R["d19"] = t = dict(n=sum(r["n"] for r in rs) or N_SES, lab={}, masked={})
    for k in ("th_bad", "th_n", "pre_bad", "pre_n", "rt_bad", "rt_n", "err", "late", "rh", "sys_diff"): t[k] = sum(r[k] for r in rs)
    for r in rs:
        for ty, v in r["lab"].items(): x = t["lab"].setdefault(ty, [0, 0, 0, 0, 0]); [x.__setitem__(i, x[i] + v[i]) for i in range(5)]
        for k, v in r["masked"].items(): t["masked"][k] = t["masked"].get(k, 0) + v
    H("## D19. Uctan uca: Anthropic Messages govdesi (`gen.anthropic_session` -> `ref.redact_request` -> `ref.restore_body`)")
    P(f"{N_SES:,} oturum x 4 tur = {N_SES * 4:,} istek govdesi (system [attribution entry + metin, `cache_control`], 5 tool tanimi, cok turlu mesajlar: user text / `thinking`+`signature` / assistant text / `tool_use` / `tool_result` (duz, `[].text`, JSON-in-string); "
      "etiketli degerler `gen.corpus` belgelerinden; asistan metni ve `tool_use.input` daha once gecmis degerleri tekrarlar; thinking blogu da eski bir degeri anar). Her istek yeni bir vault ile islenir (client orijinalleri geri yollar). "
      "**Tespit edilebilir** = degerin kendi leaf'inin duz metninde `ref.detect` onu kapsiyor (anahtarsiz atama, baglamsiz zayif kimlik tasarim geregi kacar); asistan/tool_use tekrari = ilk gectigi yerde tespit edildiyse beklenen maske.")
    P("")
    rows = []; tt = [0, 0, 0, 0, 0]
    for ty, (n, d, lk, lkd, ds) in sorted(t["lab"].items()): rows.append([ty, str(n), str(d), str(lk), str(lkd), str(ds), str(lkd - ds), pc(lkd - ds, d, 2)]); [tt.__setitem__(i, tt[i] + (n, d, lk, lkd, ds)[i]) for i in range(5)]
    rows.append(["TOPLAM", str(tt[0]), str(tt[1]), str(tt[2]), str(tt[3]), str(tt[4]), str(tt[3] - tt[4]), pc(tt[3] - tt[4], tt[1], 2)]); R["d19"]["tot"] = tt
    OUT.extend(tbl(["etiket turu", "etiketli deger", "tespit edilebilir", "son govdede acik kalan (tumu)", "tespit edilebilir olup acik kalan", "bunlardan: SPEC §3.10 yayilma sarti disi (rakamsiz/tek sinif atama degeri, asistan tekrari; tasarim)", "tasarim disi acik kalan", "tasarim disi kacak %"], rows))
    P(f"- thinking/signature bayt-ozdesligi: {t['th_n']} (blok x govde) karsilastirmada {t['th_bad']} fark (hedef 0); thinking'de salt-okunur tarama isabeti: {t['rh']}.")
    P(f"- onek determinizmi (govde N redakte hali, kapanis `]}}` haric, govde N+1'in bayt oneki mi): {t['pre_n']} ciftte {t['pre_bad']} ihlal (hedef 0); system+tools bolumu tum turlerde bayt-ozdes degil: {t['sys_diff']} oturum (hedef 0).")
    P(f"- `restore_body` gidis-donus (`json.loads(restore(redact(x))) == json.loads(x)`): {t['rt_n']} govdede {t['rt_bad']} ihlal (hedef 0); fail-closed hata: {t['err']} oturum (hedef 0).")
    P(f"- tur bazinda maske sayisi (TYPE kodu): " + ", ".join(f"{k} {v}" for k, v in sorted(t["masked"].items())) + f"; LATE-DETECT sayaci toplam {t['late']}.")
    P("")

# ---------------------------------------------------------------- D12b: 43 onek kurali + base64 sarmali
N_PF = max(8, 100 // Q)
def d12b_worker(seed):
    out = {}; per = max(2, N_PF // 4)
    for lab, t, v in gen.prefix_docs(12200 + seed, per):
        p = t.find(v); sp = ref.detect(t); x = out.setdefault(lab, [0, 0]); x[0] += 1; x[1] += any(s <= p and p + len(v) <= e and ty.startswith("SECRET") for s, e, ty in sp)
    neg = {}
    for lab, t in gen.prefix_short(12300 + seed, 2): x = neg.setdefault(lab, [0, 0]); x[0] += 1; x[1] += bool(ref.detect(t))
    b64 = {}
    for lab, t, al in gen.b64_cases(12400 + seed, 9): x = b64.setdefault((lab, al), [0, 0]); x[0] += 1; x[1] += any(ty == "SECRET_PREFIXED" for *_, ty in ref.detect(t))
    bn = sum(bool(ref.detect(x)) for x in gen.b64_neg(12500 + seed, 40))
    return out, neg, b64, bn

def d12b():
    rs = pmap(d12b_worker, list(range(4))); rec = {}; neg = {}; b64 = {}; bn = 0
    for o, ng, b, n_ in rs:
        for k, v in o.items(): x = rec.setdefault(k, [0, 0]); x[0] += v[0]; x[1] += v[1]
        for k, v in ng.items(): x = neg.setdefault(k, [0, 0]); x[0] += v[0]; x[1] += v[1]
        for k, v in b.items(): x = b64.setdefault(k, [0, 0]); x[0] += v[0]; x[1] += v[1]
        bn += n_
    R["d12b"] = dict(rec=rec, neg=neg, b64=b64, bn=bn)
    H("## D12b. 43 onek kurali (SPEC §3.4/§3.5): kural basina recall, kisa govde negatifi, base64 sarmali")
    P(f"`gen.prefix_docs` (generator `research/02 §3` sekillerinden bagimsiz yazildi; tasiyici: duz cumle / `export X_CRED=` / JSON / kod): her kural icin {sum(v[0] for v in rec.values()) // len(rec)} deger; recall = deger span'inin SECRET olarak TAMAMEN kapsanmasi. "
      "Kisa govde: onek + 5 karakter (maskelenmemeli). Kapi (SPEC §7): kural basina >= %99.5.")
    P("")
    rows = [[k, str(v[0]), str(v[1]), pc(v[1], v[0], 2), ci(v[1], v[0]), f"{neg[k][1]}/{neg[k][0]}", "GECIYOR" if 100 * v[1] / v[0] >= 99.5 else "GECMIYOR"] for k, v in rec.items()]
    OUT.extend(tbl(["kural", "n", "maskelenen", "recall %", "%95 GA (Wilson)", "kisa govde yanlis maske", "kapi >= %99.5"], rows))
    mn = min(100 * v[1] / v[0] for v in rec.values()); R["d12b"]["min"] = mn; R["d12b"]["fail"] = [k for k, v in rec.items() if 100 * v[1] / v[0] < 99.5]
    R["d12b"]["wmin"] = min(wilson(v[1], v[0])[0] for v in rec.values())
    P(f"En dusuk recall %{mn:.2f}; en dusuk Wilson alt siniri %{R['d12b']['wmin']:.2f}; kapi alti kural: {', '.join(R['d12b']['fail']) or 'yok'}; kisa govdede toplam yanlis maske {sum(v[1] for v in neg.values())}/{sum(v[0] for v in neg.values())}.")
    P("")
    P("### base64 sarmali secret (`Authorization: Basic <b64>`, `token=<b64>`, `{\"auth\": \"<b64>\"}`; onek baytlari ile 3 hizalama)")
    P("")
    rows = [[lab, str(al), str(v[0]), str(v[1]), pc(v[1], v[0], 1)] for (lab, al), v in sorted(b64.items())]
    OUT.extend(tbl(["ic secret", "hizalama (onek bayt % 3)", "n", "tum run maskelendi", "%"], rows))
    bt = [sum(v[0] for v in b64.values()), sum(v[1] for v in b64.values())]; R["d12b"]["b64"] = bt
    P(f"Toplam {bt[1]}/{bt[0]} ({pc(bt[1], bt[0], 1)}%); secret icermeyen base64 blob'larda yanlis maske: {bn}/{4 * 40}.")
    P("")

# ---------------------------------------------------------------- D14m cok kelimeli terim
def d14m():
    H("## D14m. `terms.txt` kucuk harf varyanti: cok kelimeli sozluk-kelimesi terimleri (SPEC §8 'cok kelimeli terim istisnasi ölçülmedi' maddesinin olcumu)")
    txt = gen.collision_multi(14001, 100); txt2 = gen.collision_prose(5200, 100); mw = list(gen.MW_TERMS); rows = []; R["d14m"] = {}
    for name, lo in (("tum varyantlar (lower=True)", True), ("kucuk harf varyanti yok (lower=False)", False), ("SPEC kurali (cok kelimeli: kucuk harf VAR)", "spec")):
        fp = len(ref.detect(txt, terms={"mask": mw, "lower": lo})); fp2 = len(ref.detect(txt2, terms={"mask": mw, "lower": lo}))
        rec = sum(bool(ref.detect(f"x {w.lower()} y", terms={"mask": [w], "lower": lo})) for w in mw)
        R["d14m"][name] = (fp, rec, fp2); rows.append([name, str(fp), pc(fp, len(txt.split()), 2), str(fp2), pc(fp2, len(txt2.split()), 2), f"{rec}/{len(mw)}"])
    OUT.extend(tbl(["kural", "bigram-stres metni: TERM maskesi (yanlis)", "% (kelime basina)", "dogal sozluk metni (`collision_prose`): TERM maskesi (yanlis)", "% (kelime basina)", "kucuk harfli yazim yakalandi"], rows))
    P(f"Veri: `gen.collision_multi` = {len(txt.encode()):,} bayt, {len(txt.split()):,} kelime; terimler: {', '.join(mw)}; metinde `will mark`, `may hope`, `will grace`, `bill may`... gibi dogal kucuk harfli bigramlar vardir (gercek isim yok; her maske yanlistir).")
    P("")

# ---------------------------------------------------------------- D10b genisletilmis ad havuzlari (>= 150'ser)
def d10b():
    B_, S_ = gen.BENIGN_NAMES2, gen.SECRET_NAMES2; res = dict(pmap(d10_worker, list(enumerate(B_ + S_)))); R["d10b"] = res
    H(f"## D10b. Anahtar kurali: genisletilmis ad havuzlari ({len(B_)} iyi huylu, {len(S_)} gizli; gercekci env / JSON / YAML adlari)")
    P(f"D10 ile ayni yontem (ad basina 200 rastgele 16-32 alnum deger, ad 'maskelendi' = >= %50 deger maskelendi; yalniz ADIN etkisi, iyi huylu havuz icin ust sinir); havuz = D10 havuzu + {len(gen._SVC)} servis x (`_TOKEN`, `_API_KEY`, `_SECRET` veya `_PASSWORD`) env adlari + elle yazilmis adlar (camelCase, tireli, YAML, tuzak iyi huylu adlar). "
      "Kurallar: **spec** = SPEC §3.4/§3.8 tam kural (normalizasyon + `passw pwd secret` + `pass` parcasi + `api_key apikey private_key access_token auth_token credential` + BUYUK env `_TOKEN`/`_KEY`); **nonorm** = spec eksi snake_case normalizasyonu; "
      "**nosuffix** = spec eksi `_TOKEN`/`_KEY` soneki; **narrow** = spec + A grubu yalniz son parca ise (SPEC §10-5 adayi; SPEC degil); **old/bare** = eski ref kurallari.")
    P("")
    sm = {}; rows = []
    for k in ref.KEY_RULES:
        bm = [n for n in B_ if res[n][k] >= 100]; sk = [n for n in S_ if res[n][k] < 100]; sm[k] = dict(ben=bm, sec=sk)
        rows.append([k, f"{len(bm)}/{len(B_)} (%{100 * len(bm) / len(B_):.1f})", f"{len(S_) - len(sk)}/{len(S_)} (%{100 * (len(S_) - len(sk)) / len(S_):.1f})", f"{len(sk)}/{len(S_)} (%{100 * len(sk) / len(S_):.1f})"])
    R["d10b_sum"] = sm
    OUT.extend(tbl(["kural", "iyi huylu ad maskelendi (yanlis maske)", "gizli ad maskelendi", "gizli ad KACTI"], rows))
    sx = lambda a, b: ([n for n in B_ if n in sm[a]["ben"] and n not in sm[b]["ben"]], [n for n in S_ if n in sm[b]["sec"] and n not in sm[a]["sec"]])
    for lab, a, b in (("`_TOKEN`/`_KEY` soneki (spec vs nosuffix)", "spec", "nosuffix"), ("snake_case normalizasyonu (spec vs nonorm)", "spec", "nonorm"), ("A grubu 'son parca' daraltmasi, duz metin (narrow vs spec)", "narrow", "spec")):
        fb, ys = sx(a, b) if a != "narrow" else ([n for n in B_ if n in sm["spec"]["ben"] and n not in sm["narrow"]["ben"]], [n for n in S_ if n in sm["narrow"]["sec"] and n not in sm["spec"]["sec"]])
        if a == "narrow": P(f"- **{lab}**: yanlis maske {len(sm['spec']['ben'])} -> {len(sm['narrow']['ben'])}/{len(B_)} (kurtarilan iyi huylu ad {len(fb)}: {', '.join(f'`{n}`' for n in fb[:12])}); kacan gizli ad {len(sm['spec']['sec'])} -> {len(sm['narrow']['sec'])}/{len(S_)} (yeni kacak {len(ys)}: {', '.join(f'`{n}`' for n in ys[:12])}).")
        else:
            on, off = len(sm[a]["ben"]), len(sm[b]["ben"]); so, sf = len(sm[a]["sec"]), len(sm[b]["sec"]); nb_ = [n for n in B_ if n in sm[a]["ben"] and n not in sm[b]["ben"]]; ns_ = [n for n in S_ if n in sm[b]["sec"] and n not in sm[a]["sec"]]
            P(f"- **{lab}**: kuralla {on}/{len(B_)} yanlis maske, {so}/{len(S_)} gizli kacak; kuralsiz {off}/{len(B_)}, {sf}/{len(S_)}. Kuralin marjinal etkisi: +{len(nb_)} yanlis maske ({', '.join(f'`{n}`' for n in nb_[:10]) or '-'}), {len(ns_)} gizli ad kurtarildi ({', '.join(f'`{n}`' for n in ns_[:10]) or '-'}).")
    P("")
    P(f"spec kuralinda kacan gizli adlar ({len(sm['spec']['sec'])}): " + ", ".join(f"`{n}`" for n in sm["spec"]["sec"]) + ".")
    P("")

# ---------------------------------------------------------------- D20 strong-checksum near-miss (tek rakami bozulmus gecerli deger)
N_NM = max(40, 1000 // Q); NM_T = ("TCKN", "DE_STEUER_ID", "CREDIT_CARD", "IBAN", "ES_DNI", "ES_NIE", "IN_GSTIN")
def d20_worker(i):
    ty = NM_T[i]; rng = random.Random(20000 + i); h = [0, 0, 0]
    for _ in range(N_NM):
        v = gen.VALID[ty](rng).replace(" ", ""); ps = [k for k, c in enumerate(v) if c.isdigit()]; k = rng.choice(ps); d = rng.choice([c for c in gen.DIG if c != v[k]]); m = v[:k] + d + v[k + 1:]
        sp_ = [t_ for a, b, t_ in ref.detect("x " + m + " y") if a < 2 + len(m) and 2 < b]; h[0] += 1; h[1] += ty in sp_; h[2] += bool(sp_) and ty not in sp_
    return ty, h

def d20():
    H("## D20. Strong-checksum near-miss: gecerli degerin TEK rakami bozulur (SPEC §7: 'near-miss'lerin %100'u reddedilir')")
    res = dict(pmap(d20_worker, list(range(len(NM_T))))); R["d20"] = res
    P(f"Tur basina {N_NM:,} deger (`gen.VALID`), rastgele bir rakam konumu baska bir rakamla degistirilir (checksum'u bozar); ayni TURLE maskelenen oran (baska bir turun validator'unun rastgele gecmesi ayri sutunda: D1 rastgele gecis orani). Tek rakam degisimi Luhn / mod-97 / mod-23'te her zaman gecersiz kilar; TCKN / Steuer-ID / GSTIN'de her zaman degil.")
    P("")
    OUT.extend(tbl(["tur", "n", "ayni turle maskelenen (near-miss reddedilmedi)", "%", "baska turle maskelenen (rastgele gecis)", "%"], [[t, str(v[0]), str(v[1]), pc(v[1], v[0], 2), str(v[2]), pc(v[2], v[0], 2)] for t, v in res.items()]))
    P("")

# ---------------------------------------------------------------- SPEC §7 tek tablo
def gates():
    v, rows = R["d5_view"], []; add = lambda g, e, m, ok: rows.append([g, e, m, "GECTI" if ok else "KALDI"])
    nk = lambda ts, h="holdout": (sum(v[(t, h)][0] for t in ts), sum(v[(t, h)][1] for t in ts))
    fl = lambda ts: sum(1 for f in R["d5_fails"] if f[0] in ts)
    d12b = R["d12b"]; add("Prefix secret: kural basina recall (43 kural, bagimsiz tasiyici)", ">= %99.5; canary %100", f"en dusuk %{d12b['min']:.2f} (n={max(2, N_PF // 4) * 4}/kural; en dusuk Wilson alt siniri %{d12b['wmin']:.2f}); kapi alti: {', '.join(d12b['fail']) or 'yok'}", not d12b["fail"])
    s13 = R["d12"]; add("Prefix secret: 13 kural, gen.corpus holdout", ">= %99.5", f"en dusuk %{s13['minrec']:.2f} (n={s13['n']})", s13["minrec"] >= 99.5)
    nmr = R["d12"]["nm"]; ns_ = sum(x[1] for x in R["d12b"]["neg"].values())
    add("Prefix secret: negatif (near-miss, kisa govde, kod korpusu)", "0 maske", f"near-miss {sum(x[1] for x in nmr.values())}/{sum(x[0] for x in nmr.values())}; kisa govde {ns_}/{sum(x[0] for x in R['d12b']['neg'].values())}; kod korpusu {R['d12']['fp_neg']} isabet", not sum(x[1] for x in nmr.values()) and not ns_ and not R["d12"]["fp_neg"])
    n_, k_ = nk(STRONG); worst = min((100 * v[(t, "holdout")][1] / v[(t, "holdout")][0], t) for t in STRONG if v[(t, "holdout")][0])
    add("Strong-checksum + email: satir basina recall (hold-out)", ">= %99", f"sinif %{100 * k_ / n_:.2f} (n={n_}); en kotu {worst[1]} %{worst[0]:.2f}", worst[0] >= 99)
    add("Strong-checksum + email: carrier x kodlama hucresi", ">= %97 her hucre", f"gate alti hucre/satir: {fl(STRONG)}", not fl(STRONG))
    nm = R["d20"]; add("Strong-checksum: near-miss reddi", "%100 reddedilir", ", ".join(f"{t} {v_[1]}/{v_[0]}" for t, v_ in nm.items()) + " ayni turle maskelendi (baska turle: " + ", ".join(f"{t} {v_[2]}" for t, v_ in nm.items()) + ")", not sum(v_[1] for v_ in nm.values()))
    n_, k_ = nk(WEAK); worst = min((100 * v[(t, "holdout")][1] / v[(t, "holdout")][0], t) for t in WEAK if v[(t, "holdout")][0])
    add("Weak + context: tetikleyici pencerede recall (hold-out)", ">= %98", f"sinif %{100 * k_ / n_:.2f} (n={n_}); en kotu {worst[1]} %{worst[0]:.2f}; gate alti hucre/satir {fl(WEAK)}", worst[0] >= 98 and not fl(WEAK))
    nd, nv, npd, np_, cv, cp = R["noctx"]; add("Weak: tetikleyicisiz maske", "0 maske", f"VKN {nd}/{nv}, PAN {npd}/{np_}", not nd and not npd)
    c = R["d5p"]; kh = c[("spec", "keyed-holdout")]; add("Keyword-assignment: anahtar adi degerden once (hold-out)", ">= %95 (gate)", f"%{100 * kh[1] / kh[0]:.2f} (n={kh[0]}); tumunde %{100 * c[('spec', 'tumu')][1] / c[('spec', 'tumu')][0]:.2f} (n={c[('spec', 'tumu')][0]}; gate degil, README'de yayinlanir)", 100 * kh[1] / kh[0] >= 95)
    h1 = R["d15"]["h1"]; num = ("TCKN", "DE_STEUER_ID", "CREDIT_CARD", "ES_DNI", "ES_NIE"); oth = {k: x for k, x in h1["cls"].items() if k not in num}
    add("H1 (i): context'siz sayisal tipler disindaki her sinifta FP", "0", ", ".join(f"{k} {x}" for k, x in sorted(oth.items())) or "tum siniflarda 0", not oth)
    cap = {"TCKN": 1.1, "DE_STEUER_ID": 0.5, "CREDIT_CARD": 3.1, "ES_DNI": 4.1, "ES_NIE": 4.1}; ok2 = True; txt = []
    for t, th in cap.items():
        n0, k0 = h1["rt"][t]; r_ = 100 * k0 / n0 if n0 else 0; ok2 &= r_ <= th; txt.append(f"{t} %{r_:.2f} ({k0}/{n0}) <= {th}")
    add("H1 (ii): sayisal tiplerde aday basina yanlis maske", "TCKN <= 1.1, Steuer <= 0.5, kart <= 3.1, DNI/NIE <= 4.1", "; ".join(txt), ok2)
    a, b, *_ = R["d4"]; add("H1 (iii): toplam FP / 100 KB ve A = B (dosya = leaf, satir = leaf)", "<= 3.2 ve A = B", f"A {a:.3f}; B {b:.3f}", a <= 3.2 and abs(a - b) < 1e-9)
    d1 = R["d1"]; n1 = N_D1; r_ = {t: 100 * d1[t] / n1 for t in ("TCKN", "DE_STEUER_ID", "CREDIT_CARD", "ES_DNI", "ES_NIE")}
    add("H2 (sayi-yogun): yalniz (ii); rastgele gecis oranlari tavan altinda", "TCKN <= 1.1, Steuer <= 0.5, kart <= 3.1, DNI/NIE <= 4.1", "; ".join(f"{t} %{x:.2f}" for t, x in r_.items()), all(r_[t] <= cap[t] for t in cap))
    dp = R["d7p"]; add("Escape esitligi: ham ve \\uXXXX belgede span kumesi birebir", "fark 0", f"fark {sum(dp['diff']) if isinstance(dp['diff'], (list, tuple)) else dp['diff']} belge-varyanti", not (sum(dp["diff"]) if isinstance(dp["diff"], (list, tuple)) else dp["diff"]))
    d14 = R["d14"]; gn, gh = d14["specgen"]; add("terms.txt: uretilen tum varyantlar (SPEC kurali)", "%100", f"{gh}/{gn} (%{100 * gh / gn:.2f}); alt-dizi tuzagi {d14['trap'][1]}/{d14['trap'][0]} maskelendi (hedef 0)", gh == gn and not d14["trap"][1])
    f13 = R["d13_fp"]; u13 = f13["u"]; mx = max((x / u13 for x in f13["cn"].values()), default=0)
    add("Ulusal mobil: ON'a gecis sarti (baglam kelimeli stres korpusu, ulke basina)", "<= 0.1 FP / 100 KB", f"H1 {f13['h1']:.3f}; stres en kotu ulke {mx:.2f} (toplam {f13['stress']:.1f}) -> v0.1'de OFF kalir", mx <= 0.1)
    # regresyon: SPEC'te alintilanan onceki referans degerlere gore >0.5 puan dusus
    prev = {"strong": 100.00, "weak": 100.00, "keyed hold-out": 99.45, "prefix (13 kural, en dusuk)": 100.00}
    cur = {"strong": 100 * nk(STRONG)[1] / nk(STRONG)[0], "weak": 100 * nk(WEAK)[1] / nk(WEAK)[0], "keyed hold-out": 100 * kh[1] / kh[0], "prefix (13 kural, en dusuk)": R["d12"]["minrec"]}
    add("Regresyon: onceki referansa (SPEC'te alintilanan) gore recall dususu", "<= 0.5 puan her hucrede", "; ".join(f"{k}: {prev[k]:.2f} -> {cur[k]:.2f}" for k in prev), all(prev[k] - cur[k] <= 0.5 for k in prev))
    R["gates"] = (sum(r[3] == "GECTI" for r in rows), len(rows)); return rows

def d21():
    H("## D21. SPEC §7 tespit kapilari: hold-out sonucu, tek tablo")
    P("Sentetik regresyon kapisidir, dogruluk iddiasi degildir (generator ve dedektor ayni spesifikasyondan yazildi; validator kodu paylasilmaz). Referans = Python; Rust urunu icin kapi sutunu gecerlidir. Hold-out = carrier sablonlarinin %30'u (gen `holdout` bayragi).")
    P("")
    OUT.extend(tbl(["kapi", "esik", "olculen", "karar"], gates()))
    P(f"Gecen {R['gates'][0]} / {R['gates'][1]}.")
    P("")

# ============================================================ canli kontroller + OZET
def findings_live():
    F = []
    try:
        a, b = gen.dense_leaf(1, 200, 9, 0.5, "ES_DNI"), gen.dense_leaf(1, 200, 9, 0.5, "ES_NIE")
        F.append(f"DUZELTILDI (gen.py): `gen.dense_leaf(..., 9, ..., 'ES_DNI')` eskiden ValueError veriyordu (isdigit kosulu); simdi 200 satirlik leaf'te {len(a['spans'])} gecerli DNI, ES_NIE icin {len(b['spans'])} span uretiyor; D3/D3' dogrudan gen.dense_leaf kullanir.")
    except Exception as e: F.append(f"gen.dense_leaf ES_DNI/ES_NIE HALA hata veriyor: {type(e).__name__}: {e}")
    r = random.Random(77); nv = nd = np_ = npd = cv = cp = 0
    has = lambda t, ty: any(x[2] == ty for x in ref.detect(t))
    for _ in range(2000):
        v = gen.tr_vkn(r); nv += 1; nd += has("sayi " + v + " bitti", "TR_VKN"); cv += has("vergi no: " + v, "TR_VKN")
        p = gen.in_pan(r); np_ += 1; npd += has("sayi " + p + " bitti", "IN_PAN"); cp += has("PAN " + p, "IN_PAN")
    R["noctx"] = (nd, nv, npd, np_, cv, cp)
    F.append(f"DUZELTILDI (ref.py): SPEC §4 VKN ve PAN'i baglama baglar; ref artik bunlari baglamsiz maskelemiyor: baglamsiz cumlede gecerli VKN {nd}/{nv}, gecerli PAN {npd}/{np_} maskelendi (eskiden 2000/2000); "
             f"baglamla (`vergi no:` / `PAN`) VKN {cv}/{nv}, PAN {cp}/{np_} maskelendi.")
    return F

def pct(x, d=1): return "-" if x is None else f"{100 * x:.{d}f}"

def proposals():
    """Kural onerisi satirlari + tek cumlelik oneri. Olcutler (veriden, sabit): C1 detect: n=100 vf=.05 FN <= %5; C2 detect: rastgele-only FP <= %0.3;
    C3 SPEC H1: A = B ve kod negatiflerinde FP <= 3.2/100 KB (3'u de dense VE mixed icin). C4 perf (bilgi): n>=30, vf<=.1 FN <= %10."""
    cr, rows, res = R["crit"], [], {}
    for r in RULES:
        d_, m_ = cr[r]["dense"], cr[r]["mixed"]; A, B = R["d4p"][r]
        c1 = d_["fn5"] <= .05 and m_["fn5"] <= .05; c2 = d_["fp0"] <= .003 and m_["fp0"] <= .003; c3 = A <= 3.2 and abs(A - B) < 1e-9; c4 = d_["fn30"] <= .10 and m_["fn30"] <= .10
        fn10 = (d_["fn10"] + m_["fn10"]) / 2
        res[r] = dict(c1=c1, c2=c2, c3=c3, c4=c4, fn10=fn10, d=d_, m=m_, A=A, B=B, ok=c1 and c2 and c3, score=c1 + c2 + c3)
        bad = [n for n, c in (("C1 FN(n=100,vf=.05)>%5", c1), ("C2 rastgele-only FP>%0.3", c2), ("C3 H1: A != B veya > 3.2", c3)) if not c]
        rows.append([RULE_TXT[r], f"FN ort. (vf<=.1, n>=20) dense %{pct(d_['fn10'])} / mixed %{pct(m_['fn10'])}; FN(n=100,vf=.05) %{pct(d_['fn5'], 0)} / %{pct(m_['fn5'], 0)}; "
                     f"rastgele-only FP dense %{pct(d_['fp0'], 2)} / mixed %{pct(m_['fp0'], 2)}; kod FP/100 KB A {A:.3f}, B {B:.3f}; perf C4 (FN<=%10, n>=30, vf<=.1): {'gecti' if c4 else 'gecmedi'}",
                     "KABUL" if not bad else "RED (" + "; ".join(bad) + ")"])
    sp = lambda b: (f"tur kirilimi (dense, n=100, vf=.05): dusuk-p turlerde (TCKN, Steuer-ID) FN %{pct(d3avg('dense', b, (100,), (0.05,), 0, ('TCKN', 'DE_STEUER_ID')), 0)}, "
                    f"yuksek-p turlerde (kart, DNI, NIE) FN %{pct(d3avg('dense', b, (100,), (0.05,), 0, ('CREDIT_CARD', 'ES_DNI', 'ES_NIE')), 0)}")
    a_ = res["always"]; oth = [r for r in RULES if r != "always"]
    sent = (f"SPEC §3.7 KARARI (olcumle uyumlu): yogunluk kurali YOK (`always`). FN: n=100, vf=.05 sutununda always dense %{pct(a_['d']['fn5'], 0)} / mixed %{pct(a_['m']['fn5'], 0)} "
            f"({'; '.join(f'{r} %{pct(res[r]['d']['fn5'], 0)} / %{pct(res[r]['m']['fn5'], 0)}' for r in oth)}); gercek orani <= %10 sutunlarda ortalama FN always %{pct(a_['fn10'])} ({'; '.join(f'{r} %{pct(res[r]['fn10'])}' for r in oth)}). "
            f"Bedel: rastgele-only FP dense %{pct(a_['d']['fp0'], 2)} / mixed %{pct(a_['m']['fp0'], 2)}; kod FP A {a_['A']:.3f} = B {a_['B']:.3f} / 100 KB; yaprak bolunmesinden bagimsiz tek kural always "
            f"({'; '.join(f'{r} A {res[r]['A']:.3f} / B {res[r]['B']:.3f}' for r in oth)}); {sp('always')}.")
    return rows, sent, res

def summary():
    d1, (kt, ks, ku) = R["d1"], R["d1_11"]; n = N_D1
    def inci(p, k): lo, hi = wilson(k, n); return lo <= p <= hi
    def judge(p, k):
        if inci(p, k): return "DOGRULANDI"
        m = 100 * k / n; return "KISMEN" if 1 / 1.5 <= m / p <= 1.5 else "YANLISLANDI"
    rows = []
    rows.append(["11 haneli rastgele ~%1.4 TCKN/Steuer'den gecer (birlesim okumasi)", "~%1.4", f"TCKN %{100 * kt / n:.2f}, Steuer %{100 * ks / n:.2f}, birlesim %{100 * ku / n:.2f}", judge(1.4, ku)])
    rows.append(["VKN rastgele gecis ~1/10", "~%10", f"%{100 * d1['TR_VKN'] / n:.2f}", judge(10, d1["TR_VKN"])])
    top = R["d1_top"]
    rows.append(["kart rastgele gecis ~%10 ve yogun-kural turlerinin en yuksegi (SPEC §3.7)", "~%10 (en yuksek)", f"kart %{100 * d1['CREDIT_CARD'] / n:.2f}; yogun-kural turlerinde en yuksek: {top[0][1]} %{100 * top[0][0]:.2f}", judge(10, d1["CREDIT_CARD"]) if top[0][1] == "CREDIT_CARD" else ("YANLISLANDI" if not inci(10, d1["CREDIT_CARD"]) else "KISMEN")])
    nbad = sum(1 for v in R["d2"].values() if v)
    rows.append(["uretec/dedektor ayni kurali okur (bagimsizlik)", "%100", f"{len(R['d2']) - nbad}/{len(R['d2'])} tur %100" + ("" if not nbad else "; sapma: " + ", ".join(f"{t} ({v})" for t, v in R["d2"].items() if v)), "DOGRULANDI" if not nbad else ("KISMEN" if nbad <= 3 else "YANLISLANDI")])
    th = R["d3_third"]
    rows.append(["%30 esik: gercek sutun + 2 rastgele sutun (1/3) yakalanir", "yakalar (FN~0)", f"FN %{100 * th[2]:.0f}", "DOGRULANDI" if th[2] < 0.05 else ("KISMEN" if th[2] < 0.5 else "YANLISLANDI")])
    rows.append(["%50 esik ayni senaryoyu kacirir", "kacirir", f"FN %{100 * th[3]:.0f}", "DOGRULANDI" if th[3] > 0.5 else ("KISMEN" if th[3] > 0.05 else "YANLISLANDI")])
    s3 = R["d3_sum"][0.3]
    rows.append(["%30 esik kacagi yalniz 'onlarca rastgele arasinda tek gercek' (vf=.05/.1/.3)", "bilincli kacak: yalniz tek gercek", f"ort. FN %{100 * s3[0.05]:.0f} / %{100 * s3[0.1]:.0f} / %{100 * s3[0.3]:.0f}", "YANLISLANDI (kacak iddiadan genis)" if s3[0.1] > 0.5 else "DOGRULANDI"])
    rows.append(["n_runs < 8: kural kapali (FN 0), FP = dogal taban", "-", "FP (vf=0): " + ", ".join(f"esik {t} %{100 * x:.2f}" for t, x in zip(D3_TH, R["d3_fp_small"])) + " | kural acikken " + ", ".join(f"%{100 * x:.2f}" for x in R["d3_fp_open"]), "OLCULDU (iddia yok)"])
    a, b, sz, bnv = R["d4"]
    rows.append(["kodda <= 3.2 FP / 100 KB ve A = B (SPEC §7 H1)", "<= 3.2; A = B", f"A (dosya=leaf) {a:.3f}; B (satir=leaf) {b:.3f}", "DOGRULANDI" if a <= 3.2 and b <= 3.2 and abs(a - b) < 1e-9 else ("KISMEN" if a <= 3.2 else "YANLISLANDI")])
    v = R["d5_view"]
    na, ka = R["d5_noctx"]["SECRET_ASSIGNED"]; ja, jk = v[("SECRET_ASSIGNED", "hepsi")]
    for cls, ts, g in (("guclu", STRONG, 99), ("zayif+baglam", WEAK, 97), ("anahtar-atama (yalniz keyed=True span'ler)", ("SECRET_ASSIGNED",), 95)):
        n_, k_ = sum(v[(t, "holdout")][0] for t in ts), sum(v[(t, "holdout")][1] for t in ts)
        worst = min(((100 * v[(t, "holdout")][1] / v[(t, "holdout")][0], t) for t in ts if v[(t, "holdout")][0]))
        nf = sum(1 for f in R["d5_fails"] if f[0] in ts)
        rows.append([f"recall {cls} >= %{g} (holdout)", f">= %{g}", f"sinif %{100 * k_ / n_:.2f} (n={n_}); en kotu {worst[1]} %{worst[0]:.1f}; gate alti hucre/satir: {nf}", "DOGRULANDI" if worst[0] >= g and not nf else ("KISMEN" if 100 * k_ / n_ >= g else "YANLISLANDI")])
    rows.append(["recall anahtar-atama, TUM etiketli span'ler (gen etiketi)", ">= %95", f"%{100 * (jk + ka) / (ja + na):.2f} (n={ja + na}); anahtarsiz {na} span'in {ka}'i maskelendi", "YANLISLANDI" if 100 * (jk + ka) / (ja + na) < 95 else "DOGRULANDI"])
    d6, s, e = R["d6"], R["d6s"], R["d6e"]
    rows.append(["restore(redact(x)) == x", "her belge", f"{d6['rt']} ihlal", "DOGRULANDI" if not d6["rt"] else "YANLISLANDI"])
    rows.append(["redact deterministik (bayt-ozdes)", "her belge", f"{d6['idn']} ihlal", "DOGRULANDI" if not d6["idn"] else "YANLISLANDI"])
    rows.append(["redact sonrasi ozgun deger kalmaz", "0 sizinti", f"{d6['lex']} (tam tespit edilmis halde kalan) + {d6['lun']} (D5 kaciklari)", "DOGRULANDI" if not d6["lex"] and not d6["lun"] else ("KISMEN" if not d6["lex"] else "YANLISLANDI")])
    rows.append(["StreamRestorer her bolunmede dogru", "0 ihlal", f"{s['viol']} (2-parca + rastgele), {s['v1c']} (karakter karakter)", "DOGRULANDI" if not s["viol"] and not s["v1c"] else "YANLISLANDI"])
    hb = max(s["mh"], s["mh1"])
    rows.append(["max_holdback <= L_MAX (<= 25)", f"<= {ref.L_MAX} (SPEC tavani 25)", f"{hb} bayt; ref placeholder en uzunu {s['maxph']} bayt; L_MAX = {ref.L_MAX}", "DOGRULANDI" if hb <= ref.L_MAX <= 25 and s["maxph"] <= ref.L_MAX else "YANLISLANDI"])
    rows.append(["bozulmus placeholder restore edilmez", "dokunmaz", f"{e[1]} ihlal / {e[0]} mutasyon", "DOGRULANDI" if not e[1] and e[0] else ("OLCULEMEDI" if not e[0] else "YANLISLANDI")])
    d7 = R["d7"]; n7 = d7["n"]
    rows.append(["kacisli HAM metin decode edilmeden eslesmez (decode sart)", "eslesmez", f"taban %{100 * d7['base'] / n7:.2f} -> ascii=True %{100 * d7['a1'] / n7:.2f}, ascii=False %{100 * d7['a2'] / n7:.2f}", "DOGRULANDI" if 100 * (d7["base"] - d7["a1"]) / n7 >= 1 else ("KISMEN" if d7["a1"] < d7["base"] else "YANLISLANDI")])
    f_ = d7["fw"]
    rows.append(["tam genislik rakamli kimlikler fold ile yakalanir", "fold (§3.3)", f"recall %{100 * f_[2] / f_[0]:.2f} (taban %{100 * f_[1] / f_[0]:.2f})", "DOGRULANDI" if f_[2] >= f_[1] * 0.99 else ("KISMEN" if f_[2] > f_[1] * 0.9 else "YANLISLANDI")])
    return rows

def proposal_rows():
    rows, sent, res = proposals()
    cnt, kp, u = R["d5p"], R["d4p_kp"], R["d4p_u"]; sm = R["d10_sum"]; rec = {k: 100 * c[1] / c[0] for k, c in cnt.items()}
    ok = rec[("spec", "keyed")] >= 95 and kp["spec"] == 0
    rows.append(["atama anahtari: SPEC §3.8 tam kural (spec) — r10 `pass` + `_TOKEN`/`_KEY` dahil",
                 f"recall keyed %{rec[('spec', 'keyed')]:.2f} (spec) / %{rec[('old', 'keyed')]:.2f} (old) / %{rec[('bare', 'keyed')]:.2f} (bare); tumu %{rec[('spec', 'tumu')]:.2f} / %{rec[('old', 'tumu')]:.2f} / %{rec[('bare', 'tumu')]:.2f}; negatif FP/100 KB {kp['spec'] / u:.3f} / {kp['old'] / u:.3f} / {kp['bare'] / u:.3f}; "
                 f"iyi huylu ad havuzu yanlis maske {len(sm['spec']['ben_masked'])} / {len(sm['old']['ben_masked'])} / {len(sm['bare']['ben_masked'])} (/{len(gen.BENIGN_NAMES)}); gizli ad atlanan {len(sm['spec']['sec_skipped'])} / {len(sm['old']['sec_skipped'])} / {len(sm['bare']['sec_skipped'])} (/{len(gen.SECRET_NAMES)})",
                 ("KABUL (spec)" if ok else "RED") + f"; tumu payda %{rec[('spec', 'tumu')]:.1f} < %95 (anahtarsiz atama kapsam disi, gate degil)"])
    d8_ = R["d8"]
    rows.append(["placeholder kisa TYPE kodu; L_MAX tablodan (r10-detect/proto/perf/sec)", f"L_MAX {d8_['lmax']}; en uzun placeholder {d8_['maxph']} bayt; max_holdback {d8_['mh']}",
                 "KABUL" if d8_["maxph"] <= d8_["lmax"] <= 25 and d8_["mh"] <= d8_["lmax"] else "RED"])
    d7p = R["d7p"]; td = sum(d7p["diff"])
    rows.append(["decode + ofset haritasi: `detect_escaped` (r10-proto D3, r10-advocate)", f"kume farki {td} belge-varyanti ({'; '.join(f'{D7P_V[j][0]}: {d7p['diff'][j]}' for j in range(3))}); etiketli recall duz %{pc(d7p['rp'][0], d7p['nl'][0])} -> kacisli %{pc(d7p['re'][0], d7p['nl'][0])}",
                 "KABUL" if td == 0 else "RED"])
    nd, nv, npd, np_, cv, cp = R["noctx"]
    rows.append(["VKN ve PAN baglam sartli (konsey karari)", f"baglamsiz maske VKN {nd}/{nv}, PAN {npd}/{np_}; baglamli VKN {cv}/{nv}, PAN {cp}/{np_}", "KABUL" if not nd and not npd and cv == nv and cp == np_ else "RED"])
    rows.append(["`%s` alt dizgisi artik degeri reddetmez (yalniz tam sablon)", f"D2 SECRET_ASSIGNED basarisiz {R['d2']['SECRET_ASSIGNED']}/{N_D2}", "KABUL" if not R["d2"]["SECRET_ASSIGNED"] else "RED"])
    return rows, sent

def bulgular(F):
    B = [f for f in F if f]
    nbad = [(t, v) for t, v in R["d2"].items() if v]
    if nbad: B.append("Uretec/dedektor sapmasi (D2): " + ", ".join(f"{t} {v}/{N_D2} (bunlardan `%s` iceren: {R['d2_ps'][t]})" for t, v in nbad) + ".")
    else: B.append(f"D2: 16 turun hepsi %100 ({N_D2:,}/tur); SECRET_ASSIGNED {R['d2']['SECRET_ASSIGNED']}/{N_D2} sapma (SPEC §3.8 degerlendirmesi, grup A kurali).")
    cnt = R["d5p"]; na, ka = R["d5_noctx"]["SECRET_ASSIGNED"]; r_ = lambda v, p: 100 * cnt[(v, p)][1] / cnt[(v, p)][0]
    B.append(f"SECRET_ASSIGNED recall'u (D5') SPEC §3.8 tam kuraliyla: keyed %{r_('spec', 'keyed'):.2f} (n={cnt[('spec', 'keyed')][0]}; eski kural %{r_('old', 'keyed'):.2f}), holdout %{r_('spec', 'keyed-holdout'):.2f}; tumu %{r_('spec', 'tumu'):.2f} (n={cnt[('spec', 'tumu')][0]}); "
             f"anahtarsiz {na} span'in {ka}'i maskelendi. Kacan keyed span'ler B grubu anahtarlarda (`AUTH_TOKEN`) rakamsiz ya da dusuk entropili degerlerdir (SPEC §3.8: >= 16 + rakam + Shannon >= 3.5).")
    d8_ = R["d8"]
    B.append(f"ref.py placeholder'i SPEC §3.11'e cekili (TYPE kodu tablosu, base32lower id): L_MAX = {d8_['lmax']} (tablodan turetilir), korpusta en uzun placeholder {d8_['maxph']} bayt, max_holdback {d8_['mh']} bayt.")
    d6 = R["d6"]
    if d6["lun"]: B.append(f"Redact sizintisi: {d6['lun']} etiketli deger D5'te tam tespit edilemedigi icin cikista kaldi (ayrinti D5 hucreleri); tam tespit edilmis degerlerde sizinti {d6['lex']}.")
    d7, d7p = R["d7"], R["d7p"]
    if d7["a1"] < d7["base"] or d7["a2"] < d7["base"]: B.append(f"Decode adimi SART: kacisli ham metinde recall %{100 * d7['base'] / d7['n']:.2f} -> %{100 * d7['a1'] / d7['n']:.2f} (ensure_ascii=True) / %{100 * d7['a2'] / d7['n']:.2f} (False); {d7['neq'][0]} belgede span kumesi tabandan farkli (D7). `detect_escaped` ile (D7') {sum(d7p['diff'])} belge-varyantinda fark kaldi.")
    a, b, _, _ = R["d4"]
    B.append(f"H1 negatiflerinde FP/100 KB (D4): dosya=leaf {a:.3f}, satir=leaf {b:.3f} (SPEC §7: A = B ve <= 3.2); D4' dort kuralda A/B: " + "; ".join(f"{r} {R['d4p'][r][0]:.3f}/{R['d4p'][r][1]:.3f}" for r in RULES) + ". Yaprak bolunmesinden bagimsiz tek kural `always`.")
    ths = R["d3_sum"]
    B.append("Yogunluk kurali (D3, fixed30 esik taramasi): FN adim fonksiyonu; ort. FN vf=.1'de " + ", ".join(f"esik {t} %{100 * ths[t][0.1]:.0f}" for t in D3_TH) + "; vf=.3'te " + ", ".join(f"esik {t} %{100 * ths[t][0.3]:.0f}" for t in D3_TH) + "; 1/3 senaryosunda " + ", ".join(f"{t} %{100 * x:.0f}" for t, x in zip(D3_TH, R["d3_third"])) + ".")
    cr = R["crit"]
    B.append("Yogunluk kurallari (D3'): gercek orani <= %10 sutunlarda ort. FN (dense / mixed): " + "; ".join(f"{r} %{pct(cr[r]['dense']['fn10'])} / %{pct(cr[r]['mixed']['fn10'])}" for r in RULES) +
             "; rastgele-only FP (dense / mixed): " + "; ".join(f"{r} %{pct(cr[r]['dense']['fp0'], 2)} / %{pct(cr[r]['mixed']['fp0'], 2)}" for r in RULES) + ".")
    B.append("Davranis degisiklikleri (sayi icermez; ayrinti 'SPEC↔REF FARKI'): tur-10: `ref.detect` varsayilani SPEC §3.7, anahtar kurali SPEC §3.8, weak baglam listeleri ve ulusal mobil deseni SPEC §4, `terms`/`detect_leaf`/re-entrant `detect_escaped`/`vault_spans` eklendi. tur-11: **SECRET_PREFIXED ve EMAIL DAVRANISI DEGISTI** (Rust diferansiyel testi icin): (a) belge degeri allowlist'i (`AKIAIOSFODNN7EXAMPLE`, AWS dokuman secret'i, jwt.io ornegi, test kartlari, `12345678950`, SSN ornekleri maskelenmez; e-posta: `example.com/.org/.net`, `.test/.example/.invalid/.localhost`, local-part `noreply|no-reply|git`, `users.noreply.github.com` maskelenmez; `pk_live_/pk_test_`, `ssh-rsa`, PUBLIC KEY, CERTIFICATE icindeki adaylar atlanir; `sk_test_`/`rk_test_` maskelenir); (b) prefix tablosu 30 -> 43 kural (yeni: `sk-ant-admin01-`, `sk-ant-oat01-`, `sk-svcacct-`/`sk-admin-` ayri, `A3T`, `xoxr-`/`xoxs-`, `hooks.slack.com/workflows|triggers/`, `glrt-`, `whsec_`, `sq0atp-`, `SG.`, `dop_v1_`, `shpat_`, `pypi-AgEIcHlwaS5vcmc`, `discord.com/api/webhooks/`); `sk-ant-` genel onek yerine yalniz `api03-/admin01-/oat01-`; (c) kural basina Shannon tabani (hex govdeli `dop_v1_`/`shpat_` 2.0, digerleri 2.5; once tek 2.5); (d) yuruyus cap'leri: onek govdesi <= 512 B, DB-URL <= 256 B, JWT <= 8 KB, PEM END <= 16 KB; basarili eslesme cursor'i ilerletir; validator is butcesi 8 x govde (asim = `BudgetExceeded`); (e) base64 sarmali secret (5 secret x 3 hizalama + PEM) tum run olarak maskelenir; (f) kismi kesisimde BIRLESIM (eskiden dusuk oncelikli atiliyordu): span genisleyebilir; EMAIL ve SECRET_PREFIXED SPEC §3.9 onceligiyle (PEM > DB-URL > prefix > JWT > atama > checksum ID > EMAIL > baglamli > vault/terms); (g) girdide zaten bulunan `[[TYPE_id]]` ile cakisan span reddedilir; (h) vault-pass: onceki turdaki degerler ayracli/base64/percent bicimleriyle de maskelenir (EMAIL/SECRET_PREFIXED Yol 1 sozlugu).")
    if R["d5_fails"]: B.append(f"Gate alti D5 hucre/satir sayisi: {len(R['d5_fails'])} (ilk 3 ornekleriyle D5'te listelendi).")
    if R["d5_mism"]: B.append(f"Etiket-turu uyusmazligi (span ayni, tur farkli): {R['d5_mism']} adet (TCKN/Steuer-ID cakisimi tipik).")
    return B

# ---------------------------------------------------------------- tur-11 OZET satirlari, SPEC YANLIS listesi, fark listesi, oneriler
def _wrong():  # olcumun SPEC kuralini yanlisladigi yerler
    W = []; d15 = R["d15"]; url = d15["url"]; fl = d15["float"]; ga = [r for r in gates() if r[3] == "KALDI" and not r[0].startswith("Ulusal mobil")]  # ulusal mobil: KALDI = ON'a gecis sarti tutmuyor = OFF karari dogru
    if url[0] < url[2] * 0.5: W.append(f"SPEC YANLIŞ: §3.5 'base64 run ≥ 24 içindeki digit adayı atlanır' (alfabe `/` içerirse): URL yolundaki kimlik {url[0]}/{url[2]} maskelendi (kural kapalıyken {url[1]}/{url[2]}; `/` hariç alfabede {url[3]}/{url[2]}); base64 blob yanlış maskesi kuralla {d15['b64neg'][0]}, kuralsız {d15['b64neg'][1]}, `/` hariç {d15['b64neg'][3]}/{d15['b64neg'][2]}.")
    if fl[0] / max(1, fl[1]) > 0.005: W.append(f"SPEC YANLIŞ (ölçüme göre): §3.4 '`.` ayraç' ondalık sayıyı kimlik adayı yapıyor: toplam 7–19 haneli ondalık sayıların {fl[0]}/{fl[1]}'i (%{100 * fl[0] / fl[1]:.2f}) maskelendi (düz 11 haneli rastgele sayı: {fl[2]}/{fl[3]}); §3.5 ondalık-komşu kuralı yalnız adayın dışındaki komşulara bakar.")
    for r in ga: W.append(f"SPEC kapısı tutmuyor: §7 '{r[0]}' (eşik {r[1]}): {r[2]}.")
    n_lit = len(ref.PFX) + 5 + len(ref.B64LITS)
    W.append(f"SPEC TUTARSIZ: §3.4 'AC-A ≤ 64 literal' ile '~45 prefix' birlikte tutmaz: 45 + 5 (`-----BEGIN eyJ :// Bearer Basic`) + 16 base64 literal'i = 66 > 64; ref {len(ref.PFX)} prefix kuralı kullanır ({len(ref.PFX)} + 5 + {len(ref.B64LITS)} = {n_lit}).")
    t17 = R["d17"]; g3 = [sum(t17[(3, 2, j)][i] for j in (0, 1)) for i in range(4)]; g33 = [sum(t17[(3, 3, j)][i] for j in (0, 1)) for i in range(4)]
    if g3[3]: W.append(f"SPEC YANLIŞ: §3.2 'derinlik cap 2' + 'bozuk JSON 0': üç kat gömülü JSON'da cap 2 ile {g3[3]}/{g3[0]} belge-varyantında maskelenmiş JSON bozuk, {g3[1]} varyantta span kümesi farklı ({g3[2]} eksik span); cap 3'te fark {g33[1]}, bozuk {g33[3]} (dördüncü kat ölçülmedi).")
    return W

def t11_rows():
    rows = []; lf, fp = R["d11_leaf"], R["d11_fp"]; tn = sum(v[0] for v in lf.values()); tw = sum(v[2] for v in lf.values()); tr_ = sum(v[3] for v in lf.values())
    rows.append(["(1) yapılandırılmış leaf, key adı kuralı: A grubu yalnız SON parça (SPEC §3.2)",
                 f"kaçak (n={tn:,} leaf): daraltmasız %{pc(tn - tw, tn, 2)} → daraltılmış %{pc(tn - tr_, tn, 2)} ({tn - tr_} leaf); yanlış maske, SPEC §3.8'i tetikleyen iyi huylu adlarda: daraltmasız {fp['trig'][3]}/{fp['trig'][0]} (%{pc(fp['trig'][3], fp['trig'][0], 1)}) → daraltılmış {fp['trig'][4]}/{fp['trig'][0]} (%{pc(fp['trig'][4], fp['trig'][0], 1)}); bağlam kelimeli adlarda {fp['ctx'][4]}/{fp['ctx'][0]} (%{pc(fp['ctx'][4], fp['ctx'][0], 2)}); tetiklemeyen adlarda {fp['ben'][4]}/{fp['ben'][0]} (anahtarsız taban {fp['ben'][2]})",
                 "ÖLÇÜLDÜ → SPEC'te 'daraltılmış biçim ölçülmedi' cümlesi yeni sayılarla değişmeli (öneri 1)"])
    sm, B_, S_ = R["d10b_sum"], gen.BENIGN_NAMES2, gen.SECRET_NAMES2; rr = lambda k: (len(sm[k]["ben"]), len(sm[k]["sec"]))
    nb_ = len([n for n in B_ if n in sm["spec"]["ben"] and n not in sm["nosuffix"]["ben"]]); ns_ = len([n for n in S_ if n in sm["nosuffix"]["sec"] and n not in sm["spec"]["sec"]])
    rows.append(["(2) BÜYÜK harfli `_TOKEN`/`_KEY` soneki (SPEC §3.4/§3.8)", f"havuz {len(B_)} iyi huylu / {len(S_)} gizli (≥150'şer): kuralla yanlış maske {rr('spec')[0]}/{len(B_)}, kaçan gizli {rr('spec')[1]}/{len(S_)}; kuralsız {rr('nosuffix')[0]}/{len(B_)} ve {rr('nosuffix')[1]}/{len(S_)}; marjinal: +{nb_} yanlış maske, {ns_} gizli ad kurtarıldı",
                 "KABUL (kural kaldırılırsa gizli kaçak %" + f"{100 * rr('nosuffix')[1] / len(S_):.1f}'e çıkar)" if ns_ > 2 * nb_ else "KURAL TARTIŞMALI: yanlış maske artışı kurtarılan gizli addan büyük"])
    nbn = len([n for n in B_ if n in sm["spec"]["ben"] and n not in sm["nonorm"]["ben"]]); nsn = len([n for n in S_ if n in sm["nonorm"]["sec"] and n not in sm["spec"]["sec"]])
    rows.append(["(3) anahtar adı snake_case normalizasyonu (SPEC §3.4)", f"normalizasyonlu {rr('spec')[0]}/{len(B_)} yanlış maske, {rr('spec')[1]}/{len(S_)} kaçan; normalizasyonsuz {rr('nonorm')[0]}/{len(B_)}, {rr('nonorm')[1]}/{len(S_)}; marjinal: +{nbn} yanlış maske, {nsn} gizli ad kurtarıldı (74/80 havuzunda: spec {len(R['d10_sum']['spec']['ben_masked'])}/74, kaçan {len(R['d10_sum']['spec']['sec_skipped'])}/80)", "KABUL (SPEC'e girdi; sayılar güncellenir)" if nsn >= nbn else "KURAL TARTIŞMALI"])
    v16 = R["d16"]; tl, tn_ = v16["total"]; sp = sum(v16[k].get("f:space", [0, 0])[1] + v16[k].get("f:dash", [0, 0])[1] for k in v16 if isinstance(k, tuple)); spn = sum(v16[k].get("f:space", [0, 0])[0] + v16[k].get("f:dash", [0, 0])[0] for k in v16 if isinstance(k, tuple))
    c256, c1024 = v16["cap"]
    rows.append(["(4) vault tasarımı (SPEC §3.10): 2. turda açık yazılan değerler; automaton cap 256", f"kaçak {tl}/{tn_} (ayraçlı yazımlar {sp}/{spn}; önceki cap'li arama 749/749); cap 256: 400 atama değerinden yayılma şartını geçen {c256[2]}, cap içindeki {c256[3]} yerleştirmeden sızan {c256[4]}, cap dışındaki {c256[5]}'ten sızan {c256[6]} ('{c256[7]} değer yayılamadı' sayacı); cap 1024'te sızan {c1024[4] + c1024[6]}/{c1024[8]} (yayılma şartını geçemeyen: rakamsız/tek sınıf)",
                 "HEDEF TUTTU (0/" + f"{tn_}); cap aşımı atama secret'ı sızdırıyor → bilinen/ölçülen" if not tl else "HEDEF TUTMADI"])
    t17 = R["d17"]; g = lambda k, d: [sum(t17[(k, d, j)][i] for j in (0, 1)) for i in range(4)]
    rows.append(["(5) JSON-in-string `inner` birleşim; üç kat (SPEC §3.2)", f"iki kat: fark {g(2, 2)[1]}/{g(2, 2)[0]} belge-varyantı, bozuk JSON {g(2, 2)[3]}; üç kat (cap 2): fark {g(3, 2)[1]}, eksik span {g(3, 2)[2]}, bozuk JSON {g(3, 2)[3]}; üç kat (cap 3): fark {g(3, 3)[1]}, bozuk {g(3, 3)[3]}",
                 ("HEDEF TUTTU: iki katta fark 0, bozuk 0" if not g(2, 2)[3] and not g(2, 2)[1] else "HEDEF TUTMADI (iki kat)") + ("; üç katta cap 2 TUTMUYOR (bozuk JSON " + str(g(3, 2)[3]) + "), cap 3 tutuyor" if g(3, 2)[3] and not g(3, 3)[3] else "")])
    d18 = R["d18"]
    rows.append(["(6) walker: bayt-özdeş passthrough, leaf eşitliği, yinelenen key", f"{d18['n']:,} rastgele JSON: bayt-özdeş {d18['same']}, `json.loads` leaf eşitliği {d18['leafeq']}, yinelenen key reddi {d18['dup_rej']}/{d18['dup']}, kesik belge reddi {d18['tr_rej']}/{d18['tr']}, derinlik 128/129: {d18['depth']}",
                 "HEDEF TUTTU" if d18["same"] == d18["n"] == d18["leafeq"] and d18["dup_rej"] == d18["dup"] and d18["tr_rej"] == d18["tr"] and d18["depth"] == (False, True) else "HEDEF TUTMADI"])
    d19 = R["d19"]; tt = d19["tot"]
    rows.append(["(7) uçtan uca Anthropic Messages gövdesi", f"{N_SES * 4:,} gövde: tespit edilebilir etiketli değerden açık kalan {tt[3]}/{tt[1]} (bunlardan {tt[4]} SPEC §3.10 yayılma şartı dışı: rakamsız atama değerinin asistan tekrarı; tasarım dışı {tt[3] - tt[4]}; türe göre D19); thinking/signature fark {d19['th_bad']}/{d19['th_n']}; önek determinizmi ihlali {d19['pre_bad']}/{d19['pre_n']}; system+tools sabit kısım farkı {d19['sys_diff']}; restore gidiş-dönüş ihlali {d19['rt_bad']}/{d19['rt_n']}; fail-closed {d19['err']}",
                 "HEDEF TUTTU (tasarım dışı sızıntı 0; yayılma şartı dışı " + str(tt[4]) + " tasarım gereği)" if not (tt[3] - tt[4] or d19["th_bad"] or d19["pre_bad"] or d19["sys_diff"] or d19["rt_bad"] or d19["err"]) else "HEDEF TUTMADI"])
    d14, m = R["d14"], R["d14m"]; to, m_all, m_nl, nw, m_spec = d14["occ"]; k1, k2, k3 = (m[x] for x in ("tum varyantlar (lower=True)", "kucuk harf varyanti yok (lower=False)", "SPEC kurali (cok kelimeli: kucuk harf VAR)"))
    rows.append(["(8) `terms.txt` küçük harf varyantı (SPEC §8)", f"tek kelimeli sözlük-kelimesi terimler (10 terim, {to} sözcük): tüm varyantlar {m_all} yanlış maske, küçük harf kapalı {m_nl}, SPEC kuralı {m_spec}; küçük harfli yazım recall'u kapalıyken {d14['lower_nolow']}/{d14['lower_n']}, SPEC kuralında {d14['lower_spec']}/{d14['lower_n']}; çok kelimeli sözlük-kelimesi terimler (bigram-stres metni): lower=True {k1[0]}, kapalı {k2[0]}, SPEC kuralı {k3[0]} yanlış maske; doğal metinde {k1[2]} / {k2[2]} / {k3[2]}",
                 "ÖLÇÜLDÜ; SPEC §8 çok kelimeli istisna: sözlük-kelimesi bigram terimlerde FP var (bkz. D14m)"])
    gp, gt = R["gates"]; rows.append(["(9) SPEC §7 tespit kapıları (hold-out) tek tabloda", f"{gp}/{gt} kapı geçti (D21)", "GEÇTİ" if gp == gt else "KALDI: " + "; ".join(r[0] for r in gates() if r[3] == "KALDI")])
    return rows

def farki():
    kap = ["§3.4 `.` ayracı ve zero-width (U+200B/C/D, FEFF) yok sayma: `SEPD`, `ZW`, `_dwin` (rakamlar arası ZW belirteç birleştirir); ölçüm D15(a), öz-test `§3.4 `.` ayraci + zero-width`.",
           "§3.8 '≤ ~25 B içinde operatör': SPEC metni ölçülen kurala (ad belirtecinden hemen sonra operatör) çekildi; ref zaten uyumlu, fark kalmadı.",
           "§3.5 belge değerleri allowlist'i: `ALLOW`/`ALLOWD`/e-posta kuralları/açık materyal (`ssh-rsa`, PUBLIC KEY, CERTIFICATE, `pk_live_`); ölçüm D15(c). SECRET_PREFIXED ve EMAIL davranışı değişti.",
           f"§3.4/§3.5 prefix kuralları: {len(ref.PFX)} kural (SPEC '~45'; AC-A ≤ 64 literal sınırı için 43), kural başına Shannon tabanı (2.0–3.0), base64 literal hit'i (5 secret × 3 hizalama + PEM, run ≤ 8 KB, iç validator), yürüyüş cap'leri (512 B / 256 B / 8 KB / 16 KB), validator iş bütçesi (8 × gövde, aşım = `BudgetExceeded`); ölçüm D12b.",
           "§3.5 hex run ≥ 16 / base64 run ≥ 24 ve ondalık/üs/`0x` komşuluğu: `_nb_bad`, `RUNS`; ölçüm D15(b) (SPEC YANLIŞ bulgusu: bkz. aşağıda).",
           "§3.6 bayt tabanlı pencere: `_win` (UTF-8, [-64, +32] bayt); ölçüm D15(f).",
           "§3.9 `resolve`: kısmi kesişimde birleşim (tip = yüksek öncelikli), öncelik sırası PEM > DB-URL > prefix > JWT > atama > checksum ID > email > context'li > vault/terms, girdideki `[[TYPE_id]]` ile çakışan span reddi.",
           "§3.10 vault tasarımının güncel hali: `Vault` (Yol 1: normalize `HashMap`, cap'siz, aday üreticileri digit-run/≤34 alnum belirteç/`@`/AC-A/+CC; Yol 2: yalnız atama secret'ları + türev formlar [base64 × 3 hizalama, percent], cap 256, yayılma şartı), birim/`first_unit`/LATE-DETECT, terms birim 0; ölçüm D16.",
           "§3.1/§3.2 byte-preserving JSON walker + leaf sınıfları + `redact_request(body_bytes) -> bytes` (eşleşme yoksa girdi nesnesi aynen döner) + `restore_body`; ölçüm D18, D19.",
           "§3.2 `inner` birleşim: `detect_escaped` varsayılanı `inner`, `union` yalnız ölçüm için; üç kat ölçümü D17.",
           "§3.2 yapılandırılmış leaf key-adı kuralının daraltılmış hali: `spec_group(narrow=True)`, `detect_leaf(narrow=True)` (varsayılan); daraltmasız `narrow=False` ölçüm için; ölçüm D11-b.",
           "§3.4 AC-B: anahtar adı snake_case normalizasyonu ve `_TOKEN`/`_KEY` son eki ref varsayılanı; `nonorm`/`nosuffix` ölçüm içindir; ölçüm D10b.",
           "§4 SSN (US_SSN → NATID): tireli, area/group/serial kuralları, bağlam `ssn`/`social security`; ölçüm D15(d).",
           f"§4 IBAN: ülke tablosu 55 → {len(ref.IBANLEN)} (SPEC ~80); ölçüm D15(e).",
           "§4 DE ulusal mobil: SPEC'te yok; ref'te DE deseni hiç olmadı, D13'ten DE satırı ve metni kaldırıldı.",
           "§4 KR RRN: SPEC 'tireli'; ref artık tiresiz 13 haneyi kabul etmez.",
           "§3.4 rakam-dizisi uzunluğu 8–19 (ref 9–19 idi): 8 haneli aday türü yok, davranış değişmedi (aday türleri 9+).",
           "§8 `terms.txt`: küçük harf varyantı yalnız çok kelimeli terimde (`term_variants(lower='spec')` varsayılan), ASCII küçük harf varyantı; ölçüm D14, D14m."]
    ks = ["§3.4 IBAN/DNI/NIE/GSTIN/PAN'ın 'aynı digit-run geçişinden, run'ın sol/sağındaki 1–5 büyük harfe bakarak' türetilmesi: KAPSAM DIŞI: Rust'a özgü aday-türetme yöntemi; ref aynı kümeyi belirteç tabanlı bulur (D2 çapraz doğrulama 16/16, D5 recall); davranış farkı ölçülmedi (iki yöntemin aynı geçiş sayısı hedefi Rust performans konusu).",
          "§3.1 walker'ın veri yapıları (`frame[depth]` bitmask, 16 B leaf kaydı, sorted-slice key tablosu, `memchr2`, `u32` ofsetler) ve §3.3 sparse offset map: KAPSAM DIŞI: Rust'a özgü bellek/hız ayrıntısı; ref aynı semantiği (leaf kümesi, sınıflar, fail-closed) Python ağacıyla uygular ve D18 `json.loads` ile doğrular.",
          "§3.4 AC-A / AC-B / vault automaton'u 'Teddy' ve Aho-Corasick: KAPSAM DIŞI: ref `str.find` döngüsüyle aynı eşleşme kümesini verir; cap 256 ve literal sayısı (64) davranış olarak uygulanır ve assert edilir.",
          "§8 'tek kelimelik terim için yüklemede uyarı basılır' ve `Latin < 3 harf / > 512 satır = child başlamadan hata`: KAPSAM DIŞI (uyarı kısmı): CLI davranışı, Python referansında CLI yok; hata kısmı ref'te `ValueError`.",
          "§3.6 ASCII bağlam kelimelerinin 'kelime sınırlı' aranması ve §3.8 hash bağlamında kelime sınırı (`rev` alt-dizi değil): KAPSAM DIŞI: SPEC bu ayrıntıyı yazmıyor ('ASCII case-insensitive', 'aynı satırda ... rev'); ref kelime sınırlı okur; Rust'un alt-dizi okuması farklı sonuç verirdi → SPEC'e yazılmalı (öneri 9).",
          "§3.11 HMAC (`ring::hmac`), `Zeroizing`, `Debug` yok, `forbid(unsafe_code)`: KAPSAM DIŞI: Rust tipleri; ref `hmac` stdlib ve aynı girdi kuralıyla (TYPE ‖ 0x00 ‖ decoded bayt) id üretir."]
    return kap, ks

def proposals_new():
    P_ = []; d15 = R["d15"]; url = d15["url"]; fl = d15["float"]; lf, fp = R["d11_leaf"], R["d11_fp"]; tn = sum(v[0] for v in lf.values()); tw = sum(v[2] for v in lf.values()); tr_ = sum(v[3] for v in lf.values())
    sm, B_, S_ = R["d10b_sum"], gen.BENIGN_NAMES2, gen.SECRET_NAMES2; s74 = R["d10_sum"]
    P_.append(("§3.2 'Yapılandırılmış leaf'in key adı' maddesinin son cümlesi ('**daraltılmış biçim ölçülmedi** (§10-5)') ve §10-5 ilk öğesi",
               f"Daraltılmış biçim ölçüldü (ölçüldü, Python referansı, experiments/SONUC.md D11-b): kaçak daraltmasız %{pc(tn - tw, tn, 2)} → daraltılmış %{pc(tn - tr_, tn, 2)} (n={tn:,}); SPEC §3.8'i tetikleyen iyi huylu adların altındaki leaf'lerde yanlış maske %{pc(fp['trig'][3], fp['trig'][0], 1)} → %{pc(fp['trig'][4], fp['trig'][0], 1)}, bağlam kelimeli adlarda %{pc(fp['ctx'][4], fp['ctx'][0], 2)}, tetiklemeyen adlarda %{pc(fp['ben'][4], fp['ben'][0], 2)}.",
               "D11-b (daraltmasız / daraltılmış sütunları aynı leaf'lerde)"))
    P_.append(("§3.8 'Ad havuzu' cümlesi (74/80 sayıları) ve §3.4 AC-B normalizasyon cümlesi",
               f"Ad havuzu (yalnız adın etkisi, üst sınır): 74 iyi huylu adın {len(s74['spec']['ben_masked'])}'i maskelenir, 80 gizli adın {len(s74['spec']['sec_skipped'])}'i kaçar (snake_case normalizasyonu artık kuralın parçasıdır; normalizasyonsuz {len(s74['nonorm']['sec_skipped'])}); genişletilmiş havuzda ({len(B_)} iyi huylu / {len(S_)} gizli, env/JSON/YAML adları) yanlış maske {len(sm['spec']['ben'])}/{len(B_)}, kaçan gizli {len(sm['spec']['sec'])}/{len(S_)}; BÜYÜK harfli `_TOKEN`/`_KEY` soneki kaldırılırsa kaçan gizli {len(sm['nosuffix']['sec'])}/{len(S_)}'e, yanlış maske {len(sm['nosuffix']['ben'])}/{len(B_)}'e değişir; normalizasyon kaldırılırsa kaçan {len(sm['nonorm']['sec'])}/{len(S_)}.",
               "D10, D10b"))
    P_.append(("§3.5 'Sınır' maddesi (base64 run ≥ 24) — SPEC YANLIŞ" if url[0] < url[2] * 0.5 else "§3.5 'Sınır' maddesi (base64 run ≥ 24)",
               f"Digit adayı hex run ≥ 16 (zero-width yok sayılır) veya **`/` içermeyen** base64 run (alfabe `A-Za-z0-9+`) ≥ 24 içindeyse ya da ondalık/üs/`0x` komşusuysa atlanır; `/` ile ayrılmış yol parçaları base64 sayılmaz. Ölçüm: `/` dahil alfabede URL yolundaki kimlik {url[0]}/{url[2]} maskelendi, `/` hariçte {url[3]}/{url[2]}; secret içermeyen base64 blob'larda yanlış maske ikisinde {d15['b64neg'][0]} / {d15['b64neg'][3]}; H1 FP/100 KB {d15['h1b64'][0]:.3f} / {d15['h1b64'][3]:.3f}.",
               "D15(b)"))
    P_.append(("§3.4 'Digit-run tarayıcı' (`.` ayracı) ve §3.5 ondalık-komşu kuralı",
               f"`.` ayraç olarak yalnız ardışık ≥ 3 haneli gruplar (en az iki `.` ayracı) arasında geçerlidir; tek `.` içeren `d.ddd` biçimi ondalık sayıdır ve aday olmaz. Ölçüm (bugünkü SPEC): toplam 7–19 haneli ondalık sayıların %{100 * fl[0] / fl[1]:.2f}'i ({fl[0]}/{fl[1]}) kimlik/kart sayıldı; düz 11 haneli rastgele sayılarda %{100 * fl[2] / fl[3]:.2f}." if fl[0] / max(1, fl[1]) > 0.005 else "§3.4 'Digit-run tarayıcı' (`.` ayracı)",
               "D15(a) (öneri cümlesi ölçülmedi: yalnız bugünkü kuralın FP'si ölçüldü)" if fl[0] / max(1, fl[1]) > 0.005 else f"Ölçüldü (SONUC.md D15(a)): `.` ayracı dahil, ondalık sayılarda yanlış maske {fl[0]}/{fl[1]}."))
    v16 = R["d16"]; tl, tn_ = v16["total"]; c256 = v16["cap"][0]
    P_.append(("§3.10 'Neden (ölçüm)' maddesi son cümleleri",
               f"Gerçek vault-pass ile ölçüldü (ölçüldü, Python referansı, experiments/SONUC.md D16): 2. turda açık yazılan değerlerin maskesiz kalanı {tl}/{tn_} (bosluklu/tireli yazımlar dahil; D9'daki cap'li literal aramada 266 / 416 / 574 ve ayraçlı 749/749); automaton cap 256'da 400 atama değerinden yayılma şartını geçen {c256[2]}'nin {c256[7]} tanesi yayılamadı, cap dışı yerleştirmelerin {c256[6]}/{c256[5]}'i 2. turda açık gitti (cap içindekilerden {c256[4]}/{c256[3]}).",
               "D16"))
    t17 = R["d17"]; g = lambda k, d: [sum(t17[(k, d, j)][i] for j in (0, 1)) for i in range(4)]
    P_.append(("§3.2 'JSON-in-string' maddesi: '(derinlik cap 2, offset map bileşimi)' ve 'Ölçüm' cümlesi",
               f"(derinlik cap 3, offset map bileşimi). Ölçüm (ölçüldü, Python referansı, experiments/SONUC.md D11-a, D17): iki kat gömülü JSON'da `inner` ile span kümesi farkı {g(2, 2)[1]}, bozuk JSON {g(2, 2)[3]}; üç kat gömülüde derinlik cap'i 2 ile {g(3, 2)[1]}/{g(3, 2)[0]} belge-varyantında span eksik ({g(3, 2)[2]} span), bozuk JSON {g(3, 2)[3]}; cap 3 ile fark {g(3, 3)[1]}.",
               "D17"))
    n_lit = len(ref.PFX) + 5 + len(ref.B64LITS)
    P_.append(("§3.4 AC-A maddesi ve §4 'Prefix secret' satırı ('~45 kural')",
               f"AC-A (case-sensitive, ≤ 64 literal): {len(ref.PFX)} secret prefix'i, `-----BEGIN`, `eyJ`, `://`, `Bearer `, `Basic `, 16 base64 literal'i ({len(ref.PFX)} + 5 + {len(ref.B64LITS)} = {n_lit}). Referansta {len(ref.PFX)} kural tek tek ölçüldü: en düşük recall %{R['d12b']['min']:.2f} (n={max(2, N_PF // 4) * 4}/kural, bağımsız taşıyıcı), kısa gövdede yanlış maske {sum(v[1] for v in R['d12b']['neg'].values())}/{sum(v[0] for v in R['d12b']['neg'].values())}; base64 sarmalı (3 hizalama) {R['d12b']['b64'][1]}/{R['d12b']['b64'][0]}.",
               "D12b"))
    a_ = R["d15"]["allow"]
    P_.append(("§3.5 'Belge değerleri' maddesi ('~50 kayıt')",
               f"Belge değerleri (tam eşleşme; referansta {len(ref.ALLOW)} dize ve {len(ref.ALLOWD)} rakam-tabanlı değer, ayrıca e-posta ve açık materyal kuralları) maskelenmez: <§3.5'teki mevcut liste aynen>. Ölçüm: SPEC'te adı geçen {a_[1]} değerden {a_[0]} maskelendi; listeye girmeyen {a_[3]} yakın değerden (`sk_test_`, alt alan e-postası, bozuk SSN, EXAMPLF) {a_[2]} maskelendi.",
               "D15(c); kayıt sayısı '~50' yerine SPEC listesinin açık sayısı yazılmalı"))
    P_.append(("§3.6 ve §3.8 (bağlam kelimesi ve hash bağlamı)",
               "ASCII bağlam kelimeleri ve §3.8 hash-bağlam kelimeleri **kelime sınırlıdır** (kelimenin iki yanı ASCII alnum değil); alt-dizi eşleşmesi yapılmaz (`prev_password` içindeki `rev` hash bağlamı sayılmaz).",
               "ref davranışı; SPEC'teki mevcut ifade ('ASCII case-insensitive') yetmiyor — Rust ile ref'in ayrışmaması için"))
    k1, k2, k3 = (R["d14m"][x] for x in ("tum varyantlar (lower=True)", "kucuk harf varyanti yok (lower=False)", "SPEC kurali (cok kelimeli: kucuk harf VAR)"))
    P_.append(("§8 `terms.txt` küçük harf varyantı cümlesi ve §10-5 ('çok kelimeli terimde ... ölçülmedi')",
               f"Çok kelimeli terim istisnası ölçüldü (ölçüldü, Python referansı, experiments/SONUC.md D14m): sözlük kelimelerinden oluşan 6 çok kelimeli terimde (`Will Mark`, `May Hope`...) bigram-stres metninde ({k1[0]} / {k2[0]} / {k3[0]} yanlış maske: tüm varyantlar / küçük harf kapalı / SPEC kuralı) küçük harf varyantı yanlış maske üretir; doğal metinde {k1[2]} / {k2[2]} / {k3[2]}; gerçek ad+soyad çiftleri sözlük bigram'ı olmadığında bedel ölçülmedi. Karar: istisna korunur ve README'ye 'sözlük kelimelerinden oluşan çok kelimeli terimde küçük harf yazımı da maskelenir' yazılır.",
               "D14m"))
    P_.append(("§3.3 / §7 'Escape eşitliği' ve §1 sayıları (referans SPEC'e hizalanınca değişen sayılar)",
               f"Aynı {N_D5:,} belgede (corpus(5001, n)) yeni referansla: strong+email hold-out %{100 * sum(R['d5_view'][(t, 'holdout')][1] for t in STRONG) / sum(R['d5_view'][(t, 'holdout')][0] for t in STRONG):.2f}, weak+context hold-out %{100 * sum(R['d5_view'][(t, 'holdout')][1] for t in WEAK) / sum(R['d5_view'][(t, 'holdout')][0] for t in WEAK):.2f}; etiketli değerlerden maskelenmeden kalan {R['d6']['lun'] + R['d6']['lex']}; keyword-assignment keyed hold-out %{100 * R['d5p'][('spec', 'keyed-holdout')][1] / R['d5p'][('spec', 'keyed-holdout')][0]:.2f}, tümü %{100 * R['d5p'][('spec', 'tumu')][1] / R['d5p'][('spec', 'tumu')][0]:.2f}; kod negatiflerinde FP/100 KB A {R['d4'][0]:.3f}, B {R['d4'][1]:.3f}.",
               "D5, D5', D6, D4 (SPEC §1'deki sayılar bu değerlerle yeniden kontrol edilmeli)"))
    return P_

def main():
    if os.environ.get("VERIFY_ONLY"):  # gelistirme: yalniz secilen bolumler (sirayla, or. d5,d12), SONUC.md'ye YAZMAZ
        for fn in os.environ["VERIFY_ONLY"].split(","): globals()[fn](); log(fn)
        print("\n".join(OUT)); return
    F = findings_live()
    d1(); log("D1"); d2(); log("D2"); d3(); log("D3"); d3p(); log("D3'"); d4(); log("D4"); d4p(); log("D4'"); d5(); log("D5"); d5p(); log("D5'")
    d6(); log("D6"); d7(); log("D7"); d7p(); log("D7'"); d8(); log("D8"); d9(); log("D9"); d10(); log("D10"); d10b(); log("D10b"); d11(); log("D11"); d12(); log("D12"); d12b(); log("D12b"); d13(); log("D13"); d14(); log("D14"); d14m(); log("D14m")
    d15(); log("D15"); d16(); log("D16"); d17(); log("D17"); d18(); log("D18"); d19(); log("D19"); d20(); log("D20"); d21(); log("D21")
    rows = summary(); prow, sent = proposal_rows(); B = bulgular(F); t11 = t11_rows(); wrong = _wrong(); kap, ks = farki(); props = proposals_new()
    head = ["# SONUC — tasarim konseyi sayisal iddialarinin rastgele veriyle olcumu (tur-11: referans <-> SPEC hizalama ve turetim olcumleri dahil)", "",
            "Uretici: `experiments/verify.py` (sabit seed'ler, stdlib). Hiz/bellek OLCULMEDI. Bu dosyadaki her sayi verify.py ciktisidir. "
            f"Ornek sayilari: D1 {N_D1:,}/tur, D2 {N_D2:,}/tur, D3 {D3_SEEDS} seed/hucre, D3' {D3P_SEEDS} seed/hucre, D4 ve D4' {D4_SEEDS}x{D4_KB} KB, D5 ve D5' {N_D5:,} belge, D6 {N_D5:,} belge (stream {N_D6S:,}, mutasyon {N_D6E:,}), D7 ve D7' {N_D7:,} belge, "
            f"D9 {B3_SEEDS} seed x N (her seferinde {B3_K} yerlestirme), D10 {len(gen.BENIGN_NAMES)}+{len(gen.SECRET_NAMES)} ad x 200 deger, D11 {N_D7:,} belge x 2 kacis ve {N_LEAF:,}+{N_LEAFN:,} yaprak, D12 {N_D5:,} belge, D13 {N_PH:,} belge x 2 tasiyici ve {D4_SEEDS}x{D4_KB} KB, D14 200 terim. Tur-11: D10b {len(gen.BENIGN_NAMES2)}+{len(gen.SECRET_NAMES2)} ad, D12b 43 kural x {max(2, N_PF // 4) * 4}, D15 {N_S:,}/hucre, D16 {B3S2} seed x N, D17 {max(20, N_D7 // 3):,} belge, D18 {max(200, 20000 // Q):,} JSON, D19 {N_SES:,} oturum x 4 tur, D20 {N_NM:,}/tur."
            + (" **VERIFY_QUICK: ornek sayilari kucultuldu; sayilar yalniz gelistirme icindir.**" if Q > 1 else ""), ""]
    tail = (["## OZET", ""] + tbl(["iddia", "konsey/SPEC sayisi", "olculen", "karar"], rows) + ["### Tur-10 kural onerileri", ""] + tbl(["kural onerisi", "olculen FN/FP", "karar"], prow) +
            ["### Tur-11: SPEC §10 'olculmedi' turetimleri ve referans<->SPEC hizalamasi (B1-B9)", ""] + tbl(["madde", "olculen", "karar"], t11) + ["### SPEC YANLIŞ / TUTARSIZ (olcumun SPEC kuralini yanlisladigi yerler)", ""] + [f"- {x}" for x in wrong] + [""] +
            ["## SPEC↔REF FARKI", "", f"SPEC↔REF FARKI: kalan 0 (KAPSAM DIŞI: {len(ks)} madde)", "", "Kapatilan farklar (ref SPEC'e cekildi):", ""] + [f"- {x}" for x in kap] + ["", "KAPSAM DIŞI (Rust'a ozgu ya da SPEC'in yazmadigi ayrinti; ref'te kapatilacak fark yok):", ""] + [f"- {x}" for x in ks] + [""] +
            ["## BULGULAR", ""] + [f"{i}. {b}" for i, b in enumerate(B, 1)] + ["", sent, "", "## SPEC'E ONERILEN DEGISIKLIKLER", "",
             "Her madde: SPEC yeri, TAM degistirme cumlesi, dayandigi sayi (SONUC.md bolumu). Hepsi Python referansinda olculmustur; Rust urunu icin kanit degildir.", ""] +
            [f"{i}. **{w}** — \"{s}\" — dayanak: {d}" for i, (w, s, d) in enumerate(props, 1)])
    text = "\n".join(head + OUT + tail) + "\n"
    tmp = os.path.join(HERE, "SONUC.md.tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f: f.write(text)
    os.replace(tmp, os.path.join(HERE, "SONUC.md"))
    log(f"SONUC.md yazildi ({len(text):,} bayt)"); print("VERIFY DONE")

if __name__ == "__main__":
    main()
