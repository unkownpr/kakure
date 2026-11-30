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
    return [{kr: ref.detect(DOCS[i]["text"], key_rule=kr) for kr in ("old", "bare", "specn")} if any(t == "SECRET_ASSIGNED" for *_, t in DOCS[i]["spans"]) else None for i in range(*c)]

def d5p():
    global DET2
    DET2 = [x for part in pmap(d5p_worker, chunks(len(DOCS))) for x in part]
    cnt = {}; miss = {k: [] for k in ref.KEY_RULES}; leak = {k: {} for k in ref.KEY_RULES}
    for i, d in enumerate(DOCS):
        if DET2[i] is None: continue
        ak = iter(d["assigned_keyed"]); S = {"spec": {(s, e) for s, e, _ in DET[i]}, "old": {(s, e) for s, e, _ in DET2[i]["old"]}, "bare": {(s, e) for s, e, _ in DET2[i]["bare"]}, "specn": {(s, e) for s, e, _ in DET2[i]["specn"]}}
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
      "Kurallar: **spec** = SPEC §3.8 tam kural (ref varsayilani); **old** = eski ref kurali (ad parcalari `pass passwd password pwd secret token key(yalniz api+key) apikey auth credential(s) private`, BENIGN son ekleri); **bare** = old + cipli `key` parcasi; **specn** = spec + ad normalizasyonu (OLCUM ADAYI, SPEC degil): literal listesi eslesmeden once ad snake_case yapilir (`-` `.` -> `_`, camelCase siniri -> `_`: `signingKey`, `accessToken`, `x-api-key`).")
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
      "**old** = ref'in eski kurali (ad parcalari `token auth private key`(yalniz `api`+`key` cifti) `credential` ... dahil, `BENIGN` son ek listesiyle); **bare** = old + cipli `key` parcasi; **specn** = spec + ad normalizasyonu (OLCUM ADAYI, SPEC degil): literal listesi eslesmeden once ad snake_case yapilir (`-` `.` -> `_`, camelCase siniri -> `_`: `signingKey`, `accessToken`, `x-api-key`).")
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
    rows, tm, tv = [], 0, 0
    for nm, vs in REALV.items():
        hit = [v for v in vs if (lambda t: any(t[a:b] == v for a, b in ref.scan_assigned(t, t.lower(), "spec")))((f"{nm}={v}" if nm.isupper() else f'{nm} = "{v}"'))]
        rows.append([nm, ", ".join(vs), f"{len(hit)}/{len(vs)}"]); tm += len(hit); tv += len(vs)
    OUT.extend(tbl(["ad", "tipik degerler", "maskelenen"], rows))
    P(f"Toplam {tm}/{tv} tipik deger maskelendi (ad etkisi + deger >= 8 karakter; grup A'da rastgelelik testi yok: yollar, URL'ler, bolge adlari maskelenir).")
    R["d10_real"] = (tm, tv)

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
        v, ty = x["value"], x["type"]; t = out.setdefault(ty, [0, 0, 0]); t[0] += 1
        t[1] += (0, len(v)) in {(a, b) for a, b, _ in ref.detect(v)}
        t[2] += (0, len(v)) in {(a, b) for a, b, _ in ref.detect_leaf(v, x["key"])}
    fp = {}; ex = []
    for x in neg:
        v = x["value"]; a = ref.detect(v); b = ref.detect_leaf(v, x["key"]); cl = "ctx" if x["ctx"] else ("trig" if ref.spec_group(x["key"]) else "ben")
        f = fp.setdefault(cl, [0, 0, 0, 0, {}]); f[0] += 1; f[1] += len(v.encode()) + 1; f[2] += bool(a); f[3] += bool(b)
        for _, _, ty in b: f[4][ty] = f[4].get(ty, 0) + 1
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
        for ty, (n, a, b) in o.items(): x = tot.setdefault(ty, [0, 0, 0]); x[0] += n; x[1] += a; x[2] += b
    R["d11_leaf"] = tot
    P(f"Pozitif: `gen.leaf_cases` ({N_LEAF:,} yaprak; tur basina anahtar adi havuzu: `password`, `db_password`, `client_secret`, `GITHUB_TOKEN`, `my_number`, `マイナンバー`, `rrn`, `주민등록번호`, `aadhaar`, `uid`, `vkn`, `vergi_no`, `pan`, `tc_kimlik_no`...). "
      "Bugun = `ref.detect(deger)` (anahtar adi taranmaz); oneri = `ref.detect_leaf(deger, anahtar)`: yapragin kendi JSON anahtar adi o yaprak icin (1) baglam kelimesi (`my_number` -> `my number`, camelCase bolunur, `<anahtar>: ` oneki) ve (2) SPEC §3.8 atama anahtari (grup A/B kurallari) sayilir. Recall = yaprak degerinin TAMAMININ tek span ile maskelenmesi.")
    P("")
    rows = [[ty, str(n), f"{n - a}", pc(n - a, n, 1), f"{n - b}", pc(n - b, n, 1), ci(b, n)] for ty, (n, a, b) in sorted(tot.items())]
    n_, a_, b_ = (sum(x[i] for x in tot.values()) for i in range(3)); rows.append(["TOPLAM", str(n_), str(n_ - a_), pc(n_ - a_, n_, 1), str(n_ - b_), pc(n_ - b_, n_, 1), ci(b_, n_)])
    OUT.extend(tbl(["tur", "yaprak", "bugun kacan", "bugun kacak %", "oneriyle kacan", "oneriyle kacak %", "oneri recall %95 GA"], rows))
    fp = {}
    for _, f, _ in lr:
        for cl, v in f.items():
            x = fp.setdefault(cl, [0, 0, 0, 0, {}])
            for i in range(4): x[i] += v[i]
            for k, c in v[4].items(): x[4][k] = x[4].get(k, 0) + c
    R["d11_fp"] = fp; NM = {"ben": "tetiklemeyen iyi huylu ad (`primary_key`, `max_tokens`, `author`...)", "trig": "iyi huylu ama SPEC §3.8 anahtar kuralini tetikleyen ad (`password_policy`, `secretary`, `credentials_path`, `OLDPWD`...)", "ctx": "spec baglam kelimesi tasiyan iyi huylu ad (`uid`, `pan`, `cell`, `mobile`, `phone_type`...)"}
    P(f"Negatif: `gen.leaf_negatives` ({sum(v[0] for v in fp.values()):,} yaprak, {sum(v[1] for v in fp.values()):,} bayt): iyi huylu anahtar adi + hassas olmayan tek satirlik deger (rakam dizisi 8-16, UUID, hex40, zaman damgasi, ad, surum). "
      "Oranlar anahtar-adi sinifina gore verilir (yaprak karisimi gen'in secimidir; sinif ici oran karisimdan bagimsizdir, yalniz deger dagilimina baglidir).")
    P("")
    OUT.extend(tbl(["anahtar adi sinifi", "yaprak", "bugun maskelenen", "oneriyle maskelenen", "oneri %", "oneri %95 GA", "oneriyle yanlis maskelenen turler"],
                   [[NM[k], str(fp[k][0]), str(fp[k][2]), str(fp[k][3]), pc(fp[k][3], fp[k][0], 2), ci(fp[k][3], fp[k][0]), ", ".join(f"{t} {c}" for t, c in sorted(fp[k][4].items())) or "-"] for k in ("ben", "trig", "ctx") if k in fp]))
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
    P(f"Veri: `gen.nat_phone_docs` ({N_PH:,} belge x 2 tasiyici); ulke basina gecerli numara (TR `05xx`, DE `01[567]x`, ES `[67]xxxxxxxx`, JP `0[789]0`, KR `010`, IN `[6-9]xxxxxxxxx`, US `(NXX) NXX-XXXX`; duz ve ayracli yazim). "
      "**Baglamli** tasiyici: numaranin yaninda SPEC §4 baglam kelimesi (`tel`, `teléfono`, `電話`, `전화`, `mobile`, `phone`); **baglamsiz**: yok. Recall = numara span'inin tam eslesmesi (tur PHONE_E164). DE SPEC §4'te yoktur; gorev geregi olculur.")
    P("")
    ctx, noc = gen.nat_phone_docs(5001, N_PH, True), gen.nat_phone_docs(5002, N_PH, False); rows, R["d13"] = [], {}
    for cc in gen.NAT_CTX:
        c = [d for d in ctx if d["spans"][0][2] == cc]; q = [d for d in noc if d["spans"][0][2] == cc]
        hc = sum((a, b, "PHONE_E164") in ref.detect(d["text"]) for d in c for a, b, _ in d["spans"]); hq = sum(any(ty == "PHONE_E164" for *_, ty in ref.detect(d["text"])) for d in q)
        R["d13"][cc] = (len(c), hc, len(q), hq); rows.append([cc, str(len(c)), str(hc), pc(hc, len(c), 2), ci(hc, len(c)), str(len(q)), str(hq), pc(hq, len(q), 2)])
    OUT.extend(tbl(["ulke", "baglamli n", "maskelenen", "recall %", "%95 GA", "baglamsiz n", "maskelenen", "%"], rows))
    ct = sum(v[0] for k, v in R["d13"].items() if k != "DE"); ch = sum(v[1] for k, v in R["d13"].items() if k != "DE"); R["d13_all"] = (ct, ch)
    P(f"DE haric baglamli toplam recall: {ch}/{ct} = %{100 * ch / ct:.2f} (SPEC hedefi >= %95, hedef, olculmedi -> bu olcum).")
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
    nt = gen.name_terms(5100, 200); ms = list(dict.fromkeys(t["term"] for t in nt)); T = {"all": {"mask": ms}, "nolow": {"mask": ms, "lower": False}}; out = {}
    for t in nt[c[0]:c[1]]:
        for kind, text, s, e in t["forms"]:
            for v, terms in T.items():
                sp = ref.detect(text, terms=terms); x = out.setdefault((v, kind, t["loc"]), [0, 0, 0]); x[0] += 1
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
        n, h, m, h2 = S("all", k, 0), S("all", k, 1), S("all", k, 2), S("nolow", k, 1)
        if n: rows.append([k, str(n), str(h) if k != "miss_noapos" else "-", pc(h, n, 2) if k != "miss_noapos" else "-", ci(h, n) if k != "miss_noapos" else "-", str(m) if k == "miss_noapos" else "-", pc(h2, n, 2) if k != "miss_noapos" else "-"])
    OUT.extend(tbl(["bicim", "n", "maskelenen (tam span)", "recall %", "%95 GA", "bilincli kacak: yine de maskelenen", "recall %, kucuk harf varyanti yok"], rows))
    rows = []
    for loc in ("tr", "de", "es", "ja", "ko", "hi"):
        n = sum(x[0] for (v, k, l), x in tot.items() if v == "all" and l == loc and k != "miss_noapos"); h = sum(x[1] for (v, k, l), x in tot.items() if v == "all" and l == loc and k != "miss_noapos"); rows.append([loc, str(sum(t["loc"] == loc for t in nt)), str(n), str(h), pc(h, n, 2)])
    OUT.extend(tbl(["dil", "terim", "bicim n", "maskelenen", "recall %"], rows))
    an_ = sum(S("all", k, 0) for k in kinds if k != "miss_noapos"); ah_ = sum(S("all", k, 1) for k in kinds if k != "miss_noapos"); ah2 = sum(S("nolow", k, 1) for k in kinds if k != "miss_noapos")
    R["d14"].update(all=(an_, ah_), nolow=ah2, miss_masked=S("all", "miss_noapos", 2), lower_n=S("all", "lower", 0) + S("all", "tr_lower", 0), lower_nolow=S("nolow", "lower", 1) + S("nolow", "tr_lower", 1))
    P(f"Tum beklenen bicimler: {ah_}/{an_} = %{100 * ah_ / an_:.2f} (SPEC hedefi %100, hedef, olculmedi -> bu olcum); kucuk harf varyanti uretilmezse {ah2}/{an_} = %{100 * ah2 / an_:.2f}.")
    P("")
    ct = list(gen.COLLISION_TERMS); trap = ("Cancel", "Canada", "Mayor", "Willow", "Market", "Marketing", "Candy", "Arthur", "Artifact", "Rosebud", "Hopeful", "Gracefully", "Canal", "Mayonnaise", "Billing", "Marking", "Artisan", "Graceful")
    r2 = pmap(d14_col, [("tum varyantlar", {"mask": ct}), ("kucuk harf varyanti yok", {"mask": ct, "lower": False})]); R["d14"]["col"] = {n: sum(c.values()) for n, _, c in r2}
    txt = gen.collision_prose(5200, 100); wd = [w.strip(".,;:!?").lower() for w in txt.split()]; occ = {w: wd.count(w.lower()) for w in ct}
    P("### Sozluk kelimesiyle cakisan terimler (`Deniz`, `Can`, `Will`, `May`, ...): duz metinde yanlis maske")
    P("")
    P(f"Veri: `gen.collision_prose(seed, 100)` = {r2[0][1]:,} bayt, {len(wd):,} kelime; gercek isim iceren cumle YOK (can/will/may modal fiilleri, `deniz` = deniz, mark/bill/rose/grace/hope/art sozluk anlamlariyla; `Cancel/Canada/Mayor/Willow` alt-dizi tuzaklari). "
      f"Terimler: {', '.join(ct)}. Bu metinde her TERM maskesi yanlis maskedir. Metin 30 cumlelik bir kumeden secildigi ve cumlelerin cogu bu kelimeleri icerdigi icin 'kelime basina' oran **stres** degeridir; yorumlanacak olan terim-kelime esleslerindeki (gecis) orandir.")
    P("")
    base = lambda s: next((w for w in ct if s.replace("İ", "i").lower() == w.lower()), s)
    agg = [{w: sum(v for k, v in c.items() if base(k) == w) for w in ct} for _, _, c in r2]
    rows = [[w, str(occ[w]), str(agg[0][w]), pc(agg[0][w], occ[w], 1) if occ[w] else "-", str(agg[1][w]), pc(agg[1][w], occ[w], 1) if occ[w] else "-"] for w in ct]
    to = sum(occ.values()); rows.append(["TOPLAM", str(to), str(sum(agg[0].values())), pc(sum(agg[0].values()), to, 1), str(sum(agg[1].values())), pc(sum(agg[1].values()), to, 1)])
    OUT.extend(tbl(["terim", "metinde sozcuk sayisi (buyuk/kucuk harf fark etmez)", "maske: tum varyantlar", "%", "maske: kucuk harf varyanti yok", "%"], rows))
    R["d14"]["occ"] = (to, sum(agg[0].values()), sum(agg[1].values()), len(wd))
    sp = [ref.detect(f"x {w} y", terms={"mask": ct}) for w in trap]; R["d14"]["trap"] = (len(trap), sum(bool(x) for x in sp))
    P(f"Alt-dizi tuzagi (`Can` ⊂ `Cancel`...): {len(trap)} tuzak kelimenin (" + ", ".join(trap[:6]) + f"...) {sum(bool(x) for x in sp)}'i maskelendi (SPEC kapisi 0).")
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

def b_rows():
    """OZET satirlari (B3-B6) ve 'SPEC'E ONERILEN DEGISIKLIKLER' listesi: her sayi R'den (olculmus) gelir."""
    rows, props = [], []
    g = lambda k, n, s: R["d9"][(k, n, s)]["all"]; f3 = lambda k, ns, s: " / ".join(f"{g(k, n, s)[1]}/{g(k, n, s)[0]}" for n in ns)
    b_left = any(g("strong", n, "hash1024")[1] for n in B3_N); bp_ok = not any(g("strong", n, "hash+1024")[1] for n in B3_N) and not any(g("weak", n, "hash1024")[1] for n in B3_WN)
    sep_a = sum(R["d9"][("strong", n, "cap1024")].get("f:space", [0, 0])[1] + R["d9"][("strong", n, "cap1024")].get("f:dash", [0, 0])[1] for n in B3_N); sep_n = sum(R["d9"][("strong", n, "cap1024")].get("f:space", [0, 0])[0] + R["d9"][("strong", n, "cap1024")].get("f:dash", [0, 0])[0] for n in B3_N)
    nd = lambda n, s: R["d9"][("strong", n, s)].get("nondig", [0, 0])
    m3 = (f"2. turda maskesiz kalan / yerlestirilen (guclu kimlikler, N={'/'.join(map(str, B3_N))}): (a) cap 1024 {f3('strong', B3_N, 'cap1024')}; (a) cap 4096 {f3('strong', B3_N, 'cap4096')}; (b) hash {f3('strong', B3_N, 'hash1024')} "
          f"(kalanin tamami harfli kimlik: IBAN/DNI, N=10000'de {nd(10000, 'hash1024')[1]}/{nd(10000, 'hash1024')[0]}); (b+) {f3('strong', B3_N, 'hash+1024')}. Bosluk/tire ayracli yazim (a)'da cap'ten bagimsiz {sep_a}/{sep_n} sizdi. "
          f"Zayif turler vault'taysa (N={'/'.join(map(str, B3_WN))}): (a) 1024 {f3('weak', B3_WN, 'cap1024')}, (b) {f3('weak', B3_WN, 'hash1024')} -> baglamsiz yakalaniyor (yalniz cap/literal engeli).")
    d3 = ("KURAL DEĞİŞMELİ: §10-B3 önerisi (b) tek başına yetmez: rakam-dizisi sızıntısı 0 ama harfli kimlikler (IBAN/DNI/NIE) AC literal'i kalıp cap sonrası sızıyor; alnum kimlikler de HashMap'e alınınca (b+) tüm N'de 0"
          if b_left and bp_ok else ("SPEC'E GİRSİN: (b) yeterli (sızıntı 0)" if not b_left else "KURAL DEĞİŞMELİ: (b+) da sızdırıyor, sonuç tablosuna bak"))
    rows.append(["B3 vault-pass, cap sonrası sızıntı (SPEC §10-B3: 'ölçülmedi')", m3, d3])
    props.append(("§3.10 (yayılım cap'i cümlesi, B3)", "Yayılan değer cap'i (1024) yalnız Aho-Corasick'e giren secret ve terim literal'leri içindir; rakamlı ve harfli (alnum, ≤ 34 karakter) strong-checksum kimlik değerleri ve context'li kimlik değerleri vault'ta normalize edilmiş biçimleriyle (ayraç ve fold atılmış) bir `HashMap`'te tutulur, leaf'teki aday run'ları bu sözlükte O(1) aranır ve sayıca sınırlanmaz (serve vault cap'i 65 536 geçerli kalır).",
                  f"D9: (a) cap 1024 N=2000/10000'de {g('strong', 2000, 'cap1024')[1]}/{g('strong', 2000, 'cap1024')[0]} ve {g('strong', 10000, 'cap1024')[1]}/{g('strong', 10000, 'cap1024')[0]} sızar, cap 4096 {g('strong', 2000, 'cap4096')[1]}/{g('strong', 2000, 'cap4096')[0]} ve {g('strong', 10000, 'cap4096')[1]}/{g('strong', 10000, 'cap4096')[0]}; yalnız rakam-dizisi hash'i (b) {g('strong', 10000, 'hash1024')[1]}/{g('strong', 10000, 'hash1024')[0]} (hepsi harfli kimlik), alnum hash (b+) her N'de 0/{g('strong', 500, 'hash+1024')[0]}; ayraçlı yazımda (a) cap'siz bile {sep_a}/{sep_n} sızar"))
    props.append(("§10-B3 son cümlesi ('Ölçülmedi.')", f"Ölçüldü (SONUC.md D9): cap 1024 ile N=2000 geçerli kimlikli dökümde 2. turda açık yazılan 600 değerin {g('strong', 2000, 'cap1024')[1]}'ü, N=10000'de {g('strong', 10000, 'cap1024')[1]}'ü maskesiz gider; zayıf türlerde (JP/KR/Aadhaar) vault'taysa bağlamsız yakalanır, cap'ten sonra yakalanmaz; karar: hash araması alnum kimlikleri de kapsar (§3.10).", f"D9 zayıf türler N=1500: (a) {g('weak', 1500, 'cap1024')[1]}/{g('weak', 1500, 'cap1024')[0]}, (b) {g('weak', 1500, 'hash1024')[1]}/{g('weak', 1500, 'hash1024')[0]}"))
    # ---- B4
    sm, c5, kp, u = R["d10_sum"], R["d5p"], R["d4p_kp"], R["d4p_u"]; rc = lambda r, p: 100 * c5[(r, p)][1] / c5[(r, p)][0]; nb, ns = len(gen.BENIGN_NAMES), len(gen.SECRET_NAMES)
    OB = ("cache_key", "primary_key", "sort_key", "partition_key", "pageToken", "nextPageToken", "csrfToken", "auth_mode", "max_tokens", "tokenizer", "monkey"); OS = ("SMTP_PASS", "dbPassword", "AWS_SECRET_ACCESS_KEY", "GITHUB_TOKEN", "STRIPE_API_KEY", "ENCRYPTION_KEY", "SIGNING_KEY", "license_key")
    ob_m = [n for n in OB if n in sm["spec"]["ben_masked"]]; os_s = [n for n in OS if n in sm["spec"]["sec_skipped"]]
    m4 = (f"ad havuzu ({nb} iyi huylu / {ns} gizli; yalniz ad etkisi): spec yanlis maske {len(sm['spec']['ben_masked'])}/{nb}, atlanan gizli {len(sm['spec']['sec_skipped'])}/{ns}; old {len(sm['old']['ben_masked'])}/{nb}, {len(sm['old']['sec_skipped'])}/{ns}; bare {len(sm['bare']['ben_masked'])}/{nb}, {len(sm['bare']['sec_skipped'])}/{ns}; "
          f"specn(aday) {len(sm['specn']['ben_masked'])}/{nb}, {len(sm['specn']['sec_skipped'])}/{ns}. Etiketli korpus recall keyed (n={c5[('spec', 'keyed')][0]}) spec %{rc('spec', 'keyed'):.2f} (holdout %{rc('spec', 'keyed-holdout'):.2f}), old %{rc('old', 'keyed'):.2f}, bare %{rc('bare', 'keyed'):.2f}; tumu spec %{rc('spec', 'tumu'):.2f}; "
          f"negatif FP/100 KB spec {kp['spec'] / u:.3f}, old {kp['old'] / u:.3f}, bare {kp['bare'] / u:.3f}. SPEC'in turetimi (§3.8 'iyi huylu 0/14, kacan yalniz license_key'): havuzdaki 11 eski iyi huylu adin {len(ob_m)}'i, 8 eski gizli adin kacani: {', '.join(os_s) or 'yok'}.")
    ok4 = rc("spec", "keyed") >= 95 and kp["spec"] == 0
    dn = len(sm["spec"]["sec_skipped"]) - len(sm["specn"]["sec_skipped"])
    d4 = (("SPEC'E GİRSİN (kapı tutuyor: keyed ≥ %95, negatif 0)" if ok4 else "KURAL DEĞİŞMELİ: gate tutmuyor") +
          f"; SPEC SAYILARI DÜZELTİLMELİ (keyed %100 → %{rc('spec', 'keyed'):.2f}; iyi huylu havuzda {len(sm['spec']['ben_masked'])}/{nb} yanlış maske, hepsi `passw`/`pwd`/`secret`/`credential`/`api_key` alt dizisinden); KURAL DEĞİŞMELİ (küçük): ad snake_case normalizasyonu {dn} gizli adı daha yakalıyor, yeni yanlış maske {len(sm['specn']['ben_masked']) - len(sm['spec']['ben_masked'])}")
    rows.append(["B4 anahtar listesi: SPEC §3.8 tam kural (ölçülmedi)", m4, d4])
    ben = ", ".join(f"`{n}`" for n in sm["spec"]["ben_masked"]); skp = ", ".join(f"`{n}`" for n in sm["spec"]["sec_skipped"])
    props.append(("§3.8 (son iki cümle: 'Ölçüm (...D5')...' ve 'Ad sondası: ...')", f"Ölçüm (ölçüldü, Python referansı, experiments/SONUC.md D5', D10): anahtar adı değerden önce gelen span'lerde recall %{rc('spec', 'keyed'):.2f} (n={c5[('spec', 'keyed')][0]}; hold-out %{rc('spec', 'keyed-holdout'):.2f}, n={c5[('spec', 'keyed-holdout')][0]}; kaçanlar `AUTH_TOKEN` gibi B grubu adlarda rakamsız ya da düşük entropili değerler); tüm etiketli atanmış secret'larda %{rc('spec', 'tumu'):.2f} (n={c5[('spec', 'tumu')][0]}); negatif korpusta FP {kp['spec'] / u:.3f} / 100 KB. Ad havuzu: {nb} iyi huylu adın {len(sm['spec']['ben_masked'])}'i maskelenir ({ben}); {ns} gizli adın {len(sm['spec']['sec_skipped'])}'ı atlanır ({skp}). Çıplak `key`/`token`/`auth` alınırsa iyi huylu {len(sm['bare']['ben_masked'])}/{nb} maskelenir, eski `token`/`auth`/`private` parçalarıyla {len(sm['old']['ben_masked'])}/{nb}.",
                  f"D5', D10 (spec/old/bare, aynı havuzlar)"))
    props.append(("§3.4 AC-B ve §3.8 (anahtar adı eşleşmesi)", f"AC-B eşleşmesinden önce anahtar adı küçük harfli snake_case'e normalize edilir (`-` ve `.` → `_`, camelCase sınırı → `_`): `privateKey`, `accessToken`, `authToken`, `x-api-key` tetikler; `passw`/`pwd`/`secret` ve büyük harfli env `_TOKEN`/`_KEY` kuralları değişmez.",
                  f"D10: atlanan gizli ad {len(sm['spec']['sec_skipped'])} → {len(sm['specn']['sec_skipped'])}/{ns}, yanlış maske {len(sm['spec']['ben_masked'])} → {len(sm['specn']['ben_masked'])}/{nb}; D5' keyed recall %{rc('spec', 'keyed'):.2f} → %{rc('specn', 'keyed'):.2f}; negatif FP {kp['specn'] / u:.3f}"))
    # ---- B5
    d11, lf, fp = R["d11"], R["d11_leaf"], R["d11_fp"]; U, I = d11["union"], d11["inner"]; nl = d11["nl"]
    tn = sum(v[0] for v in lf.values()); tl = sum(v[1] for v in lf.values()); tr_ = sum(v[2] for v in lf.values())
    weak_t = [t for t in lf if t != "TCKN"]; wl = sum(lf[t][0] - lf[t][1] for t in weak_t); wn = sum(lf[t][0] for t in weak_t); wr = sum(lf[t][0] - lf[t][2] for t in weak_t)
    m5 = (f"(a) iki kat JSON (5000 belge x 2 kacis): tek kat span kumesi farki {sum(d11['diff1'])}; iki kat `union` {sum(U['diff'])} belge-varyantinda fark, {sum(U['bad'])}'inde maskeli JSON bozuk, kacisli recall %{pc(U['rec'][0], nl)} (kacissiz %{pc(d11['rp'][0], nl)}); `inner` {sum(I['diff'])} fark, {sum(I['bad'])} bozuk, recall %{pc(I['rec'][0], nl)}. "
          f"(b) yapilandirilmis yaprak ({tn:,} pozitif): bugun kacan {tn - tl} (%{pc(tn - tl, tn, 1)}; zayif turler+atama {wl}/{wn}), oneriyle {tn - tr_} (%{pc(tn - tr_, tn, 2)}); negatif: tetiklemeyen ad {fp['ben'][3]}/{fp['ben'][0]} (bugun {fp['ben'][2]}), baglam kelimeli ad {fp['ctx'][3]}/{fp['ctx'][0]} (%{pc(fp['ctx'][3], fp['ctx'][0], 2)}), SPEC §3.8'i tetikleyen iyi huylu ad {fp['trig'][3]}/{fp['trig'][0]} (%{pc(fp['trig'][3], fp['trig'][0], 1)}).")
    d5_ = ("KURAL DEĞİŞMELİ: (a) §3.2 birleşimi `union` JSON'u bozuyor → iç span'le kesişen dış span atılmalı (`inner`: 0 fark, 0 bozuk); " if sum(U["bad"]) and not sum(I["bad"]) else "(a) SPEC'E GİRSİN; ") + \
          ("(b) SPEC'E GİRSİN (kaçak %" + pc(tn - tl, tn, 1) + " → %" + pc(tn - tr_, tn, 2) + "); bedel B4 ile aynı: anahtar adı §3.8'i tetikleyen iyi huylu yaprakların %" + pc(fp["trig"][3], fp["trig"][0], 0) + "'ı, baglam kelimeli adlarda %" + pc(fp["ctx"][3], fp["ctx"][0], 2) + " maskelenir")
    rows.append(["B5 iki kat JSON + yapılandırılmış yaprak (SPEC §10-B5: 'ölçülmedi')", m5, d5_])
    props.append(("§3.2 (JSON-in-string maddesi; 'İkinci kat çözme ölçülmedi' ve 'span'leri §3.9 ile birleşir')", f"İç JSON metnindeki her string value'nun taranması re-entrant sürer (derinlik cap 2); iç taramanın span'iyle kesişen dış (düz metin) taraması span'i atılır, kesişmeyen dış span'ler korunur, birleşim (§3.9) yalnız iç span'ler arasında kalır. İkinci kat çözme ölçüldü: iki kat gömülü JSON'da recall tek katla aynıdır.",
                  f"D11: 5000 belge x ensure_ascii True/False; `union` (SPEC bugün) {sum(U['diff'])}/10000 belge-varyantında span kümesi farkı, {sum(U['bad'])}'inde maskelenmiş JSON bozuk (kaçış dizisi bölünüyor), recall %{pc(d11['rp'][0], nl)} → %{pc(U['rec'][0], nl)}; `inner` {sum(I['diff'])} fark, {sum(I['bad'])} bozuk, recall %{pc(I['rec'][0], nl)}"))
    props.append(("§3.2 / §3.6 / §3.8 (yapılandırılmış leaf; §10-B5 önerisinin hükmü)", "Bir string value'nun kendi JSON key adı o leaf için atama anahtarı (§3.8 kuralı: `passw`/`pwd`/`secret`/`pass` değer ≥ 8; diğer anahtarlar ≥ 16 + rakam + Shannon) ve bağlam kelimesi (§3.6: key adında `_`, `-`, `.` ve camelCase sınırı boşluğa çevrilir) sayılır; key adı başka bir leaf'e taşınmaz. Gemini'de zorunlu, diğer dialect'lerde `tool_use.input` / `function.arguments` için geçerlidir.",
                  f"D11 (b): bugün kaçak %{pc(tn - tl, tn, 1)} (zayıf türler ve atama %100, TCKN %0) → %{pc(tn - tr_, tn, 2)}; bedel: §3.8'i tetikleyen iyi huylu key adlarında %{pc(fp['trig'][3], fp['trig'][0], 1)} (B4 ile aynı ad kümesi), baglam kelimeli adlarda (`uid`, `pan`, `cell`, `mobile`...) %{pc(fp['ctx'][3], fp['ctx'][0], 2)} (PHONE {fp['ctx'][4].get('PHONE_E164', 0)}, Aadhaar {fp['ctx'][4].get('IN_AADHAAR', 0)}), diğer iyi huylu adlarda sayı tabanı %{pc(fp['ben'][3], fp['ben'][0], 2)}"))
    # ---- B6 a
    d12 = R["d12"]; nmr = d12["nm"]; nmn, nmh = sum(v[0] for v in nmr.values()), sum(v[1] for v in nmr.values()); sr = R["d5_sr"]; nmin = min(sr[(r, "all")][0] for r in gen.SECRET_RULES)
    m6a = (f"13 kural, n={nmin}-{max(sr[(r, 'all')][0] for r in gen.SECRET_RULES)}/kural, en dusuk recall %{d12['minrec']:.2f} (gate >= %99.5; gate alti kural: {', '.join(d12['fails']) or 'yok'}); near-miss {nmh}/{nmn} maskelendi; negatif korpus {d12['fp_neg']} isabet ({d12['fp_neg'] / d12['u']:.3f} / 100 KB)")
    rows.append(["B6-a SECRET_PREFIXED kural bazında recall (SPEC §7/§10-B6: tek sınıf ölçüldü)", m6a, "SPEC'E GİRSİN (kural başına kapı tutuyor)" if not d12["fails"] and not nmh and not d12["fp_neg"] else "KURAL DEĞİŞMELİ: gate altı kural: " + ", ".join(d12["fails"])])
    props.append(("§7 tespit gate tablosu, 'Prefix secret' satırı, Referans ve Negatif sütunları", f"Referans: kural başına %100 (13 kural, n={nmin}–{max(sr[(r, 'all')][0] for r in gen.SECRET_RULES)}, en düşük Wilson alt sınırı %{min(wilson(sr[(r, "all")][1], sr[(r, "all")][0])[0] for r in gen.SECRET_RULES):.2f}); Negatif gate'i: sahte-secret'ta 0 maske (referans {nmh}/{nmn} near-miss, kod korpusunda {d12['fp_neg']} isabet).",
                  f"D12: sk-ant, sk-proj, ghp, github_pat, AKIA, xoxb, AIza, glpat, npm, hf, sk_live, JWT, PEM; kısa gövde, düşük entropi, sol sınır ihlali, alg'siz JWT, PUBLIC KEY/CERTIFICATE"))
    # ---- B6 b
    d13, ct = R["d13"], R["d13_all"]; f13 = R["d13_fp"]; u13 = f13["u"]; per = {k: v / u13 for k, v in f13["cn"].items()}
    m6b = (f"baglamli recall (DE haric 6 ulke): {ct[1]}/{ct[0]} = %{100 * ct[1] / ct[0]:.2f} (ulke basina n>={min(v[0] for k, v in d13.items())}); DE (SPEC'te desen yok) %{100 * d13['DE'][1] / d13['DE'][0]:.1f} (yalniz 11 haneli `015x`, KO deseninden); baglamsiz maske {sum(v[3] for v in d13.values())}/{sum(v[2] for v in d13.values())}. "
           f"FP/100 KB: H1 {f13['h1']:.3f} (kapi <= 0.1: gecer, ama H1'de baglam kelimesi yok = bos gecis); baglam kelimeli rastgele-sayi stres korpusu {f13['stress']:.1f} (ulke: " + ", ".join(f"{k} {v:.2f}" for k, v in sorted(per.items())) + f"); baglam kelimeli rastgele sayi satirinda yanlis maske %{100 * f13['n'] / f13['nctx']:.1f}")
    rows.append(["B6-b ulusal cep numaraları, kapı ≤ 0.1 FP/100 KB (SPEC §4/§7: 'gate'e bağlı')", m6b, ("KURAL DEĞİŞMELİ (kapı tanımı): H1'de geçiyor ama boş; bağlam kelimeli negatiflerle hiçbir ülke ≤ 0.1 tutmuyor → kapı kuralıyla v0.1'de OFF; recall bağlamlı %" + f"{100 * ct[1] / ct[0]:.0f}" + " (karar sahibi: OFF mu, bağlam-kelimesi yakınlığı sıkılaştırması mı)") if f13["stress"] > 0.1 else "SPEC'E GİRSİN"])
    props.append(("§7 tespit gate tablosu, 'Ulusal mobil' satırı (Negatif gate'i) ve §4 'Ulusal mobil' Default sütunu", f"Negatif gate'i: H1 **ve** bağlam kelimesi (`tel`, `phone`, `mobile`, `cell`, `gsm`, `cep`...) taşıyan 9–11 haneli rastgele sayı satırları içeren korpusta ülke başına ≤ 0.1 FP / 100 KB; H1 tek başına yeterli değildir (bağlam kelimesi içermediği için boş geçer). Referans: bağlamlı recall %{100 * ct[1] / ct[0]:.1f} (TR/ES/JA/KO/IN/US); stres korpusunda ülke başına FP/100 KB {', '.join(f'{k} {v:.2f}' for k, v in sorted(per.items()))} (hepsi > 0.1) → Default: v0.1'de OFF.",
                  f"D13: H1 {f13['h1']:.3f}; stres {f13['stress']:.1f}/100 KB ({f13['n']}/{f13['nctx']} bağlamlı satır); tarama artışı ≤ %5 Python'da ölçülmedi"))
    # ---- B6 c
    d14 = R["d14"]; an_, ah_ = d14["all"]; to, m_all, m_nl, nw = d14["occ"]; tn_, tm_ = d14["trap"]
    m6c = (f"200 terim x TR/DE/ES/JA/KO/HI, {an_} beklenen bicim: recall {ah_}/{an_} = %{100 * ah_ / an_:.2f}; apostrofsuz cekim (bilincli kacak) {d14['miss_masked']} maskelendi; alt-dizi tuzagi {tm_}/{tn_} maskelendi. "
           f"Sozluk kelimesiyle cakisan 10 terimde ({to} sozcuk / {nw:,} kelime) duz metinde yanlis maske: tum varyantlar {m_all} (%{pc(m_all, to, 1)} sozcuk), kucuk harf varyanti yok {m_nl} (%{pc(m_nl, to, 1)}); kucuk harf varyantsiz recall %{100 * d14['nolow'] / an_:.2f} (kucuk harf bicimleri {d14['lower_nolow']}/{d14['lower_n']})")
    rows.append(["B6-c terms.txt varyantları (SPEC §7: 'hedef, ölçülmedi')", m6c, ("SPEC'E GİRSİN (varyant recall %" + f"{100 * ah_ / an_:.0f}" + ", tuzak 0); KURAL DEĞİŞMELİ: sözlük kelimesi terimlerde küçük harf varyantı") if ah_ == an_ and not tm_ else "KURAL DEĞİŞMELİ: varyant recall < %100"])
    props.append(("§8 `terms.txt` (varyant cümlesi)", "Yüklemede literal başına ≤ 8 deterministik varyant: yazıldığı gibi; BÜYÜK harf (TR ve genel kuralla: `Deniz` → `DENİZ`, `DENIZ`); ASCII katlama (`Ayse Yilmaz`; DE için `Mueller`). Büyük harfle başlayan Latin terim için küçük harf varyantı üretilmez (`Deniz` → `deniz` yok); küçük harfli yazımı da isteyen kullanıcı terimi küçük harfle ayrı satır olarak yazar.",
                  f"D14: sözlük kelimesi çakışmasında yanlış maske {m_all} → {m_nl} ({to} sözcükte; %{pc(m_all, to, 1)} → %{pc(m_nl, to, 1)}); bedel: küçük harf biçimlerinin recall'u {d14['lower_n']}/{d14['lower_n']} → {d14['lower_nolow']}/{d14['lower_n']}, diğer tüm biçimler %100 kalır; ölçülmedi: gerçek metinde sözlük kelimesi olmayan adların küçük harf yazımı"))
    props.append(("§7 tespit gate tablosu, `terms.txt` satırı (Referans sütunu)", f"Referans: üretilen tüm varyantlarda %{100 * ah_ / an_:.0f} ({ah_}/{an_}; 200 terim, TR/DE/ES/JA/KO/HI, apostrofla ek dahil); apostrofsuz çekim bilinçli kaçak ({d14['miss_masked']}/35 maskelendi); alt-dizi tuzağında 0 maske ({tm_}/{tn_}).", "D14"))
    d6, d7 = R["d6"], R["d7"]; nsp = sum(len(d["spans"]) for d in DOCS); lt = dict(d6["lt"]); na_, ka_ = R["d5_noctx"]["SECRET_ASSIGNED"]; kl = na_ - ka_; lt["SECRET_ASSIGNED"] = lt.get("SECRET_ASSIGNED", 0) - kl; nm_ = {"SECRET_ASSIGNED": "§3.8 B grubu değer kuralıyla (≥ 16 + rakam + Shannon) kaçan anahtarlı atanmış secret", "JP_MY_NUMBER": "yanında tetikleyici olmayan My Number", "KR_RRN": "RRN", "IN_PAN": "PAN", "TR_VKN": "VKN", "IN_AADHAAR": "Aadhaar"}
    oth = {k: v for k, v in lt.items() if k not in nm_}
    props.append(("§1 ('Tanımadığını gizleyemez' paragrafı), §3.3 ve §11 sayıları (ref SPEC'e hizalanınca değişti)",
                  f"Aynı {N_D5:,} belgede {nsp:,} etiketli değerin {d6['lun'] + d6['lex']}'i maskelenmeden kaldı; tam tespit edilmiş değerlerde sızıntı {d6['lex']}. Kalanlar: anahtar adı olmayan atanmış secret {kl}, " + ", ".join(f"{nm_[k]} {lt[k]}" for k in nm_ if k in lt) + (", diğer: " + ", ".join(f"{k} {v}" for k, v in sorted(oth.items())) if oth else "") +
                  f". Decode edilmeden taranınca recall %{100 * d7['base'] / d7['n']:.2f} → %{100 * d7['a1'] / d7['n']:.2f} (`ensure_ascii=True`). Keyword-assignment: anahtarlıda %{rc('spec', 'keyed'):.2f} (n={c5[('spec', 'keyed')][0]}), tümünde %{rc('spec', 'tumu'):.2f} (n={c5[('spec', 'tumu')][0]}).",
                  "D5, D6-c, D7, D5' (aynı korpus corpus(5001, 20000); eski değerler: 4525, %92.50 → %77.70, %100 / %73.4)"))
    return rows, props

def farki():
    """SPEC<->REF FARKI: (a) bu gorevde kapatilanlar, (b) kalanlar (nedeniyle)."""
    kap = ["§3.7: `ref.detect` varsayilani yogunluk kurali YOK (`always`); `fixed30/excess/binom` yalniz `density_rule=` ile, verify.py karsilastirmasi icin.",
           "§3.8 anahtar kurali: AC-B altdizileri (`passw pwd secret` | `api_key apikey private_key access_token auth_token credential`), tam parca `pass` (`_ - .` ve camelCase siniri, rakam siniri bolmez), BUYUK harfli env `_TOKEN`/`_KEY` soneki; cipli `token`/`key`/`auth`/`private` parcalari ve `BENIGN` son ek listesi (`id name url hash ...`) kalkti. Eski kurallar `key_rule='old'|'bare'` ile durur.",
           "§3.8 deger kurali: grup A (`passw|pwd|secret|pass`) >= 8, rastgelelik yok; grup B >= 16 + rakam + Shannon >= 3.5 (yalniz-hex 3.0); <= 150; 5 tam-bicim sablon + `process.env.`/`os.environ[`; tek-karakter tekrari, ardisik dizi, `changeme`/`password`/`example`, UUID; hash baglami (satirda `integrity checksum digest hash commit rev etag nonce resolved`, `sha1-/sha256-/sha512-`, kelime sinirli). Spec kuralindan kalkan ref-only korumalar (old/bare kuralinda duruyor): `(` `)` `]` ile biten deger, `://` iceren (`@`'siz) deger, `null none undefined true false redacted xxx *** your_ change_me getenv`, 40/64 hex'in her zaman reddi, `%s` sablonu.",
           "§3.5 onek secret'lar: uzun (>= 6 karakter) onekte sol sinir aranmaz; `sk_live_` ailesi ve `github_pat_` icin min govde 20.",
           "§3.3 fold: U+FF01-FF5E tamami ASCII'ye (eskiden yalniz rakam ve U+FF0D); `ー ‐ ‑ –` -> `-`.", "§3.4 rakam-dizisi ayraclari: U+00A0, U+202F, U+3000 eklendi (eskiden yalniz bosluk ve tire).",
           "§4 zayif turlerin baglam listeleri (VKN, PAN, JP, KR, Aadhaar, ulusal mobil) SPEC listeleriyle birebir (ref'te genisti: `kimlik`, `identity`, `whatsapp`...).",
           "§4 ulusal mobil: desen once (TR `05xx`, ES `[67]x`, JA `0[789]0`, KO `01x`, IN `[6-9]x`, US `(NXX) NXX-XXXX`), baglam sonra; eskiden 10-11 haneli her sayi + baglam; `+CC` telefon alt siniri 8 -> 7 hane.",
           "§8 `terms`: `mask`/`allow`, <= 8 varyant (`term_variants`), Latin icin alnum-olmayan sinir, Han/Kana/Hangul/Devanagari sinirsiz >= 2, Latin < 3 harf ve > 512 satir hatasi.",
           "§3.2/§3.9: `detect_escaped` re-entrant (derinlik cap 2, ofset haritasi bilesimi, birlesim)."]
    kal = ["§3.4 `.` rakam ayraci ve zero-width (U+200B/C/D, FEFF) yoksayma ref'te YOK. Neden: `.` ondalik/us komsuluk kuralina (§3.5) cakisir ve oncelik belirsiz; zero-width ofset haritasini degistirir. Etkisi olculmedi.",
           "§3.8 '<= ~25 byte icinde operator': ref ad belirtecinin hemen ardindan operator ister (araya kelime girmez). Neden: 25 byte penceresi duz yazida `secretary of state: ...` gibi eslesir; olculmedi. SPEC'e 'AC-B hit'ini iceren ad belirtecinden hemen sonra' yazilmasi onerilir (olculmeden).",
           "§3.8 hash baglami iki cumlesi tek kural (baglam = listedeki kelimeler, kelime sinirli); `rev` alt-dizi degil kelime olarak aranir (`prev_password` reddedilmez). SPEC belirsiz; yorum.",
           "§3.5 belge degerleri allowlist'i (~50 kayit) ref'te YOK: `AKIAIOSFODNN7EXAMPLE`, `12345678950` maskelenir ve ref oz-testleri bu vektorlere dayanir. Neden: rastgele veride tetiklenmez; eklemek test vektorlerini kirar.",
           f"§3.5 ~45 prefix kurali / Shannon tabani kural basina 2.0-3.0: ref {len(ref.PFX)} onek literal'i + JWT/PEM/DB-URL/Bearer, tek Shannon tabani 2.5; base64 literal hit'i, yuruyus cap'leri (512 B / 256 B / 8 KB / 16 KB) ve validator is butcesi (8 x) yok.",
           "§3.5 sinir: hex run >= 16, base64 run >= 24 ve us/`0x` komsulugu ref'te yok (ref: 40/64 hex, UUID, `sha*-` ve ondalik komsulugu). H1 kapisini etkilemedi (D4: 135 isabet, A = B).",
           "§3.6 pencere ref'te karakter (spec: byte); ASCII baglam kelimeleri kelime-sinirli (spec yalniz 'case-insensitive' der).",
           "§3.4 rakam-dizisi uzunlugu 8-19 / ref 9-19 (9 yalniz ES mobil icin); IBAN/DNI/NIE/GSTIN/PAN spec'te run'in sol/sag 1-5 buyuk harfine bakilarak, ref'te belirtec tabanli (`iban_end`, 9 karakterlik DNI/NIE belirteci).",
           "§3.9 overlap: `ref.resolve` kismi kesisimde dusuk oncelikliyi atar (spec: birlesim); birlesim yalniz `merge_spans` ile (`detect_leaf`, `detect_escaped`).",
           "§3.10 vault-pass: `ref.redact` her vault degerini tam eslestirir; birim/`first_unit`, yayilim sarti (>= 8 byte, SECRET icin rakam + 2 sinif), cap 1024, turev formlar (base64/percent) ref'te yok. B3 olcumu `ref.vault_spans` (cap'li / hash) ile ayri yapilir.",
           "§3.1-§3.2 walker ve leaf siniflari: ref tek duz metin tarar; JSON key'leri ref'te duz metindir (spec: key taranmaz). `detect_leaf` spec onerisini (B5) olcer, spec metni degil.",
           f"§4 IBAN ~80 ulke / ref {len(ref.IBANLEN)} ulke uzunluk tablosu; SSN (NATID) ref'te YOK; KR RRN spec'te 'tireli', ref tiresiz 13 haneyi de baglamla kabul eder; DE ulusal mobil spec'te yok (D13 olcer: yalniz KO desenine uyan 11 haneliler)."]
    return kap, kal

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
    B.append("Davranis degisiklikleri (sayi icermez): `ref.detect` varsayilani SPEC §3.7 (yogunluk kurali yok); anahtar kurali SPEC §3.8 tam kural (`key_rule`); weak baglam listeleri ve ulusal mobil deseni SPEC §4; `terms`, `detect_leaf`, re-entrant `detect_escaped`, `vault_spans` eklendi; ayrinti 'SPEC↔REF FARKI' bolumunde.")
    if R["d5_fails"]: B.append(f"Gate alti D5 hucre/satir sayisi: {len(R['d5_fails'])} (ilk 3 ornekleriyle D5'te listelendi).")
    if R["d5_mism"]: B.append(f"Etiket-turu uyusmazligi (span ayni, tur farkli): {R['d5_mism']} adet (TCKN/Steuer-ID cakisimi tipik).")
    return B

def main():
    if os.environ.get("VERIFY_ONLY"):  # gelistirme: yalniz secilen bolumler (sirayla, or. d5,d12), SONUC.md'ye YAZMAZ
        for fn in os.environ["VERIFY_ONLY"].split(","): globals()[fn](); log(fn)
        print("\n".join(OUT)); return
    F = findings_live()
    d1(); log("D1"); d2(); log("D2"); d3(); log("D3"); d3p(); log("D3'"); d4(); log("D4"); d4p(); log("D4'"); d5(); log("D5"); d5p(); log("D5'")
    d6(); log("D6"); d7(); log("D7"); d7p(); log("D7'"); d8(); log("D8"); d9(); log("D9"); d10(); log("D10"); d11(); log("D11"); d12(); log("D12"); d13(); log("D13"); d14(); log("D14")
    rows = summary(); prow, sent = proposal_rows(); B = bulgular(F); brow, props = b_rows(); kap, kal = farki()
    head = ["# SONUC — tasarim konseyi sayisal iddialarinin rastgele veriyle olcumu (tur-10 degisiklikleri, B3-B6 olcumleri dahil)", "",
            "Uretici: `experiments/verify.py` (sabit seed'ler, stdlib). Hiz/bellek OLCULMEDI. Bu dosyadaki her sayi verify.py ciktisidir. "
            f"Ornek sayilari: D1 {N_D1:,}/tur, D2 {N_D2:,}/tur, D3 {D3_SEEDS} seed/hucre, D3' {D3P_SEEDS} seed/hucre, D4 ve D4' {D4_SEEDS}x{D4_KB} KB, D5 ve D5' {N_D5:,} belge, D6 {N_D5:,} belge (stream {N_D6S:,}, mutasyon {N_D6E:,}), D7 ve D7' {N_D7:,} belge, "
            f"D9 {B3_SEEDS} seed x N (her seferinde {B3_K} yerlestirme), D10 {len(gen.BENIGN_NAMES)}+{len(gen.SECRET_NAMES)} ad x 200 deger, D11 {N_D7:,} belge x 2 kacis ve {N_LEAF:,}+{N_LEAFN:,} yaprak, D12 {N_D5:,} belge, D13 {N_PH:,} belge x 2 tasiyici ve {D4_SEEDS}x{D4_KB} KB, D14 200 terim."
            + (" **VERIFY_QUICK: ornek sayilari kucultuldu; sayilar yalniz gelistirme icindir.**" if Q > 1 else ""), ""]
    tail = (["## OZET", ""] + tbl(["iddia", "konsey/SPEC sayisi", "olculen", "karar"], rows) + ["### Tur-10 kural onerileri", ""] + tbl(["kural onerisi", "olculen FN/FP", "karar"], prow) +
            ["### B3-B6: SPEC §10'da 'olculmedi' kalan maddeler", ""] + tbl(["madde", "olculen", "karar"], brow) +
            ["## SPEC↔REF FARKI", "", "Kapatilan farklar (ref SPEC'e cekildi):", ""] + [f"- {x}" for x in kap] + ["", "KALAN farklar (neden ile; kapatilmadi):", ""] + [f"- {x}" for x in kal] + [""] +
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
