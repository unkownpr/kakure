"""NLP tier spike: measure one candidate (or the rule baseline) on eval.jsonl.
usage: eval.py <privaite|kiji|scnsoft|tamarillo|rules>  -> results/<key>.json
       eval.py report                                    -> markdown tables from results/*.json
CPU only, 2 intra-op threads, spinning off (SPEC §5).
"""
import json, os, re, sys, time, random, glob

MODELS = {
 "privaite":  dict(repo="crp4222/privaite-pii-minilm", onnx="onnx/model_int8.onnx", tok="tokenizer.json", cfg="config.json", person={"PERSON"}, addr={"ADDRESS"}),
 "kiji":      dict(repo="DataikuNLP/kiji-pii-model-onnx", onnx="model_quantized.onnx", tok="tokenizer.json", cfg="label_mappings.json", person={"FIRSTNAME", "SURNAME"}, addr={"STREET", "BUILDINGNUM"}),
 "scnsoft":   dict(repo="ScienceSoft/scnsoft-pii-encoder-small", onnx="onnx/model_quantized.onnx", tok="tokenizer.json", cfg="config.json", person={"PERSON"}, addr={"ADDRESS"}),
 "tamarillo": dict(repo="Tamarillo/pii-secrets-guard-small", onnx="onnx/model_quantized.onnx", tok="onnx/tokenizer.json", cfg="onnx/config.json", person={"PERSON"}, addr={"STREET_ADDRESS"}),
}
WINDOW = 510  # ponytail: non-overlapping 510-token windows; a span cut at a window edge is lost. Add stride if long docs matter.

def status(key):  # kB from /proc/self/status
    for line in open("/proc/self/status"):
        if line.startswith(key + ":"): return int(line.split()[1]) / 1024
def pct(xs, p): xs = sorted(xs); return xs[min(len(xs) - 1, int(len(xs) * p))]

# ---------------- rule baseline: triggers + honorifics, no gazetteer ----------------
CAP = r"[A-ZÇĞİÖŞÜÁÉÍÓÚÑÄ][a-zçğıöşüáéíóúñäßâ]+"
NAME = rf"{CAP}(?: {CAP}){{0,2}}"
DEV = r"[ऀ-ॣ०-ॿ]+"  # Devanagari without danda
RULES = [re.compile(p) for p in [
    rf"(?:[Mm]y name is|I am|I'm|[Aa]dım|[Bb]enim adım|[Bb]en|[Ii]ch heiße|[Ii]ch bin|[Mm]ein Name ist|[Mm]e llamo|[Mm]i nombre es|[Ss]oy) ({NAME})",
    rf"(?:Herr|Frau|Sr\.|Sra\.|Mr\.|Mrs\.|Ms\.|Dr\.) ({NAME})",
    rf"({NAME}) (?:Bey|Hanım)\b",
    r"私は([一-龯々ぁ-んァ-ヶ]{2,8}?)(?:です|と申します)",
    r"([一-龯々]{1,6})(?:さん|様)",  # ponytail: kanji run only; kana given names (さくら) and particle boundaries are not handled
    r"제 이름은 ?([가-힣]{2,4}?)(?:입니다|이에요|예요)",
    r"([가-힣]{2,4}) ?(?:님|씨)(?![가-힣])",
    rf"मेरा नाम ({DEV}(?: {DEV})?) है",
    rf"(?:श्रीमती|श्री) ({DEV}(?: {DEV})?)",
    rf"({DEV}) जी(?![ऀ-ॿ])",
]]
def rule_spans(text):
    out = {}
    for rx in RULES:
        for m in rx.finditer(text): out[m.span(1)] = (m.start(1), m.end(1), "PERSON", 1.0, 2)
    return sorted(out.values())

# ---------------- model ----------------
class Model:
    def __init__(self, key):
        import numpy as np, onnxruntime as ort
        from tokenizers import Tokenizer
        from huggingface_hub import hf_hub_download
        self.np, m = np, MODELS[key]
        paths = {k: hf_hub_download(m["repo"], m[k]) for k in ("onnx", "tok", "cfg")}  # lands in the named cache volume
        self.disk_mb = {k: os.path.getsize(os.path.realpath(paths[k])) / 1e6 for k in ("onnx", "tok")}
        cfg = json.load(open(paths["cfg"])); cfg = cfg.get("pii", cfg)
        self.id2label = {int(k): v for k, v in cfg["id2label"].items() if int(k) >= 0}
        def fam(lab):
            base = lab.split("-", 1)[-1]
            return "PERSON" if base in m["person"] else "ADDRESS" if base in m["addr"] else None
        self.fam = [fam(self.id2label[i]) for i in range(len(self.id2label))]
        self.rss_before = status("VmRSS"); t0 = time.perf_counter()
        so = ort.SessionOptions(); so.intra_op_num_threads = int(os.environ.get("ORT_THREADS", 2)); so.inter_op_num_threads = 1
        so.add_session_config_entry("session.intra_op.allow_spinning", os.environ.get("ORT_SPIN", "0"))  # SPEC §5 wants 0
        self.sess = ort.InferenceSession(paths["onnx"], so, providers=["CPUExecutionProvider"])
        self.tok = Tokenizer.from_file(paths["tok"]); self.tok.no_truncation(); self.tok.no_padding()
        self.load_ms = (time.perf_counter() - t0) * 1000
        self.inputs = [i.name for i in self.sess.get_inputs()]
        self.out = next(i for i, o in enumerate(self.sess.get_outputs()) if o.shape[-1] == len(self.id2label))
        t0 = time.perf_counter(); self.spans("warm up"); self.first_ms = (time.perf_counter() - t0) * 1000
        self.rss_loaded = status("VmRSS")

    def spans(self, text):
        np, enc = self.np, self.tok.encode(text)
        inner = [i for i, s in enumerate(enc.special_tokens_mask) if not s]
        if not inner: return []
        head, tail = enc.ids[:inner[0]], enc.ids[inner[-1] + 1:]
        labs, probs = [], []
        for w in range(0, len(inner), WINDOW):
            ids = np.array([head + [enc.ids[i] for i in inner[w:w + WINDOW]] + tail], dtype=np.int64)
            feed = {"input_ids": ids, "attention_mask": np.ones_like(ids), "token_type_ids": np.zeros_like(ids)}
            logits = self.sess.run(None, {k: feed[k] for k in self.inputs})[self.out][0][len(head):ids.shape[1] - len(tail)]
            e = np.exp(logits - logits.max(-1, keepdims=True)); p = e / e.sum(-1, keepdims=True)
            labs += p.argmax(-1).tolist(); probs += p.max(-1).tolist()
        out, cur = [], None  # merge adjacent tokens of the same family (PERSON / ADDRESS) separated by whitespace only
        for i, lab, pr in zip(inner, labs, probs):
            f, (s, e) = self.fam[lab], enc.offsets[i]
            if f is None or s == e: continue
            if cur and cur[2] == f and text[cur[1]:s].strip() == "": cur[1] = e; cur[3].append(pr)
            else:
                cur = [s, e, f, [pr]]; out.append(cur)
        res = []
        for s, e, f, pr in out:
            while s < e and text[s].isspace(): s += 1
            while e > s and text[e - 1].isspace(): e -= 1
            if s < e: res.append((s, e, f, sum(pr) / len(pr), len(pr)))
        return res

def spec_filter(sp, text):  # SPEC §5 acceptance: PERSON >= 0.90 mean prob and (>= 2 tokens or >= 5 letters); ADDRESS >= 0.85
    return [x for x in sp if (x[2] == "PERSON" and x[3] >= 0.90 and (x[4] >= 2 or sum(c.isalpha() for c in text[x[0]:x[1]]) >= 5)) or (x[2] == "ADDRESS" and x[3] >= 0.85)]

# ---------------- metrics ----------------
def ov(a, b): return a[0] < b[1] and b[0] < a[1]
def prf(tp_p, n_p, tp_g, n_g):
    p = tp_p / n_p if n_p else None; r = tp_g / n_g if n_g else None
    f = 2 * p * r / (p + r) if p and r else 0.0
    return dict(p=p, r=r, f1=f, tp_pred=tp_p, n_pred=n_p, tp_gold=tp_g, n_gold=n_g)

def score(recs, preds):
    out = {}
    for loc in sorted({r["loc"] for r in recs}):
        c = dict(g=0, g_ex=0, g_pa=0, g_cov=0, p_all=0, p_ex=0, p_pa=0, p_pos=0, gh=0, gh_pa=0, gs=0, gs_pa=0,
                 ag=0, ag_any=0, a_cov=0.0, ap=0, ap_tp=0, neg=0, neg_fp=0, neg_sent=0, neg_afp=0, amb=0, amb_fp=0, code=0, code_spans=0)
        for r, sp in zip(recs, preds):
            if r["loc"] != loc: continue
            pp = [x for x in sp if x[2] == "PERSON"]; ap = [x for x in sp if x[2] == "ADDRESS"]
            gp = [g for g in r["spans"] if g[2] == "PERSON"]; ga = [g for g in r["spans"] if g[2] == "ADDRESS"]
            c["p_all"] += len(pp); c["ap"] += len(ap)
            c["p_ex"] += sum(any(x[0] == g[0] and x[1] == g[1] for g in gp) for x in pp)
            c["p_pa"] += sum(any(ov(x, g) for g in gp) for x in pp)
            c["ap_tp"] += sum(any(ov(x, g) for g in ga) for x in ap)
            if r["kind"] == "person": c["p_pos"] += len(pp)
            for g in gp:
                ex = any(x[0] == g[0] and x[1] == g[1] for x in pp); pa = any(ov(x, g) for x in pp)
                cov = all(any(x[0] <= i < x[1] for x in pp) for i in range(g[0], g[1]))
                c["g"] += 1; c["g_ex"] += ex; c["g_pa"] += pa; c["g_cov"] += cov
                k = "gh" if r["held"] else "gs"; c[k] += 1; c[k + "_pa"] += pa
            for g in ga:
                c["ag"] += 1; c["ag_any"] += any(ov(x, g) for x in ap)
                c["a_cov"] += sum(any(x[0] <= i < x[1] for x in ap) for i in range(g[0], g[1])) / (g[1] - g[0])
            if r["kind"] == "neg":
                c["neg"] += 1; c["neg_fp"] += len(pp); c["neg_sent"] += bool(pp); c["neg_afp"] += len(ap)
                if r["carrier"] == "ambig": c["amb"] += 1; c["amb_fp"] += len(pp)
            if r["kind"] == "code": c["code"] += 1; c["code_spans"] += len(sp)
        out[loc] = dict(counts=c,
            person_exact=prf(c["p_ex"], c["p_all"], c["g_ex"], c["g"]),
            person_partial=prf(c["p_pa"], c["p_all"], c["g_pa"], c["g"]),
            person_cover_recall=c["g_cov"] / c["g"] if c["g"] else None,
            person_precision_pos_only=(c["p_pa"] / c["p_pos"]) if c["p_pos"] else None,
            held_recall=c["gh_pa"] / c["gh"] if c["gh"] else None, seen_recall=c["gs_pa"] / c["gs"] if c["gs"] else None,
            addr_recall=c["ag_any"] / c["ag"] if c["ag"] else None, addr_char_cov=c["a_cov"] / c["ag"] if c["ag"] else None,
            addr_precision=c["ap_tp"] / c["ap"] if c["ap"] else None,
            neg_fp_per100=100 * c["neg_fp"] / c["neg"] if c["neg"] else None)
    return out

def latency_sets(recs):
    R = random.Random(7); pool = [r["text"] for r in recs if r["loc"] != "CODE"]
    def build(target):
        t = ""
        while len(t) < target: t += R.choice(pool) + "\n"
        return t[:target]
    n_long = int(os.environ.get("N_LONG", 200))  # run.sh lowers this to stay inside the spike's wall-clock cap
    return {"short200": [build(200) for _ in range(int(os.environ.get("N_SHORT", 200)))], "msg500": [build(500) for _ in range(int(os.environ.get("N_MSG", 100)))], "long4000": [build(4000) for _ in range(n_long)]}

def run(key):
    recs = [json.loads(l) for l in open("eval.jsonl", encoding="utf-8")]
    stride = int(os.environ.get("EVAL_STRIDE", 1)); acc_recs = recs[::stride]  # stride>1 = subsample for candidates too slow for the time cap
    res = dict(key=key, n_records=len(recs))
    if key == "rules":
        fn = rule_spans; res.update(repo="(trigger+honorific regex, ~15 lines)", rss_loaded_mb=status("VmRSS"))
    else:
        m = Model(key); fn = m.spans
        import onnxruntime, tokenizers
        dsz = lambda mod: sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(os.path.dirname(mod.__file__)) for f in fs) / 1e6
        lib = max(glob.glob(os.path.join(os.path.dirname(onnxruntime.__file__), "capi", "*.so*")), key=os.path.getsize)
        res.update(repo=MODELS[key]["repo"], onnx_file=MODELS[key]["onnx"], disk_mb=m.disk_mb, id2label=m.id2label,
                   person_labels=sorted(MODELS[key]["person"]), addr_labels=sorted(MODELS[key]["addr"]),
                   load_ms=m.load_ms, first_infer_ms=m.first_ms, rss_before_load_mb=m.rss_before, rss_loaded_mb=m.rss_loaded,
                   runtime=dict(onnxruntime_version=onnxruntime.__version__, onnxruntime_pkg_mb=dsz(onnxruntime), onnxruntime_lib_mb=os.path.getsize(lib) / 1e6, tokenizers_pkg_mb=dsz(tokenizers)))
        print(key, "id2label used:", json.dumps(m.id2label, ensure_ascii=False)); print("PERSON <-", MODELS[key]["person"], "ADDRESS <-", MODELS[key]["addr"])
    phase = os.environ.get("PHASE", "all")  # lat = latency/RSS only, acc = accuracy only (may run in parallel containers)
    os.makedirs("results", exist_ok=True); res["latency"] = {}
    for name, texts in ({} if phase == "acc" else latency_sets(recs)).items():
        cpu0 = sum(os.times()[:2]); per1k, absms = [], []
        for t in texts:
            t0 = time.perf_counter(); fn(t); dt = (time.perf_counter() - t0) * 1000
            absms.append(dt); per1k.append(dt / len(t) * 1000)
        if not texts: continue
        cpu = sum(os.times()[:2]) - cpu0; chars = sum(map(len, texts))
        res["latency"][name] = dict(n=len(texts), chars=chars, ms_per_1k_p50=pct(per1k, .5), ms_per_1k_p95=pct(per1k, .95), ms_abs_p50=pct(absms, .5), ms_abs_p95=pct(absms, .95), cpu_ms_per_1k=cpu * 1e6 / chars)
        print(key, name, res["latency"][name], flush=True)
    res["rss_end_mb"], res["rss_peak_mb"] = status("VmRSS"), status("VmHWM")
    if phase != "acc": json.dump(res, open(f"results/{key}.lat.json", "w"), ensure_ascii=False, indent=1)
    if phase == "lat": return
    t0 = time.perf_counter(); recs = acc_recs; preds = [fn(r["text"]) for r in recs]; res = dict(key=key, eval_stride=stride, n_eval=len(recs), accuracy_pass_s=time.perf_counter() - t0)
    res["raw"] = score(recs, preds)
    res["spec_thr"] = score(recs, [spec_filter(p, r["text"]) for r, p in zip(recs, preds)])
    res["examples_fp"] = [[r["loc"], r["text"][:90], [r["text"][x[0]:x[1]] for x in p if x[2] == "PERSON"]] for r, p in zip(recs, preds) if r["kind"] == "neg" and any(x[2] == "PERSON" for x in p)][:400:25]
    res["examples_miss"] = [[r["loc"], r["text"][:90], [r["text"][x[0]:x[1]] for x in p]] for r, p in zip(recs, preds) if r["kind"] == "person" and not any(ov(x, r["spans"][0]) for x in p if x[2] == "PERSON")][:400:25]
    json.dump(res, open(f"results/{key}.acc.json", "w"), ensure_ascii=False, indent=1)
    print(key, "accuracy done in %.0f s" % res["accuracy_pass_s"])

def report():
    f = lambda x, d=2: "-" if x is None else f"{x:.{d}f}"
    ld = lambda p: json.load(open(p)) if os.path.exists(p) else {}
    rs = [{**ld(p.replace(".lat.", ".acc.")), **ld(p)} for p in sorted(glob.glob("results/*.lat.json"))]
    g = lambda L, n, k: L.get(n, {}).get(k)
    print("| key | repo | onnx MB | tok MB | load ms | 1st infer ms | RSS before/loaded/peak MB | ms/1K short p50/p95 | ms/1K long p50/p95 | 500ch abs p50/p95 ms | cpu-ms/1K short / long |\n|---|---|---|---|---|---|---|---|---|---|---|")
    for r in rs:
        L = r["latency"]; d = r.get("disk_mb", {})
        print(f"| {r['key']} | {r['repo']} | {f(d.get('onnx'),1)} | {f(d.get('tok'),1)} | {f(r.get('load_ms'),0)} | {f(r.get('first_infer_ms'),0)} | {f(r.get('rss_before_load_mb'),0)}/{f(r.get('rss_loaded_mb'),0)}/{f(r.get('rss_peak_mb'),0)} | {f(g(L,'short200','ms_per_1k_p50'),1)}/{f(g(L,'short200','ms_per_1k_p95'),1)} (n={g(L,'short200','n')}) | {f(g(L,'long4000','ms_per_1k_p50'),1)}/{f(g(L,'long4000','ms_per_1k_p95'),1)} (n={g(L,'long4000','n')}) | {f(g(L,'msg500','ms_abs_p50'),1)}/{f(g(L,'msg500','ms_abs_p95'),1)} (n={g(L,'msg500','n')}) | {f(g(L,'short200','cpu_ms_per_1k'),1)} / {f(g(L,'long4000','cpu_ms_per_1k'),1)} |")
    for r in rs:
        if "runtime" in r: print("\nruntime:", r["runtime"]); break
    for mode in ("raw", "spec_thr"):
        print(f"\n### mode={mode}\n| key | loc | P exact | R exact | F1 exact | P partial (tp/pred) | R partial (tp/gold) | F1 partial | R full-cover | R held/seen | ADDR R (n) | ADDR char-cov | ADDR P (tp/pred) | PERSON FP/100 neg (fp/n) | ambig FP (fp/n) |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for r in rs:
            if mode not in r: print(f"| {r['key']} | - | accuracy pass timed out (TIMEOUT_S) |||||||||||||"); continue
            for loc, s in r[mode].items():
                c, e, p = s["counts"], s["person_exact"], s["person_partial"]
                if loc == "CODE": print(f"| {r['key']} | CODE | spans on lockfile/minified/UUID lines: {c['code_spans']} / {c['code']} lines |||||||||||||"); continue
                print(f"| {r['key']} | {loc} | {f(e['p'])} | {f(e['r'])} | {f(e['f1'])} | {f(p['p'])} ({c['p_pa']}/{c['p_all']}) | {f(p['r'])} ({c['g_pa']}/{c['g']}) | {f(p['f1'])} | {f(s['person_cover_recall'])} | {f(s['held_recall'])}/{f(s['seen_recall'])} | {f(s['addr_recall'])} ({c['ag_any']}/{c['ag']}) | {f(s['addr_char_cov'])} | {f(s['addr_precision'])} ({c['ap_tp']}/{c['ap']}) | {f(s['neg_fp_per100'],1)} ({c['neg_fp']}/{c['neg']}) | {c['amb_fp']}/{c['amb']} |")

def selfcheck():  # smallest check that fails if the span/metric logic breaks
    assert [t[:2] for t in rule_spans("Hi, my name is John Smith and")] == [(15, 25)]
    assert [t[:2] for t in rule_spans("田中さんに聞いて")] == [(0, 2)]
    s = score([dict(loc="X", kind="person", carrier="c", held=False, text="ab John cd", spans=[[3, 7, "PERSON"]])], [[(3, 7, "PERSON", 1, 1), (8, 10, "PERSON", 1, 1)]])["X"]
    assert s["person_exact"]["p"] == 0.5 and s["person_exact"]["r"] == 1.0

if __name__ == "__main__":
    selfcheck()
    report() if sys.argv[1] == "report" else run(sys.argv[1])
