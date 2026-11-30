"""v2 harness (CPU only, ONNX Runtime, 2 intra-op threads).
  k2.py infer <model> <set>...            token probabilities -> $DATA/probs/<model>.<set>.pkl   (sets: dev test test2 rdev rtest)
  k2.py tune  <model> <R1|R2>             tune decoding on dev + rdev ONLY -> configs/<model>.<route>.json
  k2.py score <model> <route> <synth> <real>   frozen config -> results/<model>.<route>.<synth>.json
  k2.py lat   <model> [route]             disk / RSS / latency -> results/<model>.lat.json
  k2.py report                            markdown tables from results/*.json
Routes: R1 = decoding only (aggregation, per-script thresholds, snapping). R2 = R1 + code-line filter, public stoplist, shape rule, trigger/honorific rules.
"""
import glob, json, os, pickle, re, statistics, sys, time
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
import eval as E1  # spike-1 rule baseline (RULES) is reused

DATA = os.environ.get("DATA", "/root/.cache/kakure-v2")
SETS = {"dev": f"{HERE}/data/dev.jsonl", "test": f"{HERE}/data/test.jsonl", "test2": f"{HERE}/data/test2.jsonl", "rdev": f"{DATA}/real/dev.jsonl", "rtest": f"{DATA}/real/test.jsonl"}
LOCS = ["TR", "EN", "DE", "ES", "JA", "KO", "HI"]
MODELS = {  # hub models; anything else is a local dir $DATA/models/<key>/{model_int8.onnx,tokenizer.json,config.json}
 "privaite": dict(repo="crp4222/privaite-pii-minilm", rev="e5f6a01d465c9a2489a74a95ff1151359b759213", onnx="onnx/model_int8.onnx", tok="tokenizer.json", cfg="config.json"),
 "scnsoft": dict(repo="ScienceSoft/scnsoft-pii-encoder-small", rev="973ba6fe855ec170fe13dd79447e2ea96381494a", onnx="onnx/model_quantized.onnx", tok="tokenizer.json", cfg="config.json"),
}
FAM = {"PERSON": "P", "PER": "P", "ADDRESS": "A", "STREET_ADDRESS": "A", "LOCATION": "L", "LOC": "L"}
WINDOW, STRIDE = 510, 384  # sliding window with 126 tokens of overlap; each token keeps the prediction from the window where it is farthest from an edge

def load(name): return [json.loads(l) for l in open(SETS[name], encoding="utf-8")]
def status(key):
    for line in open("/proc/self/status"):
        if line.startswith(key + ":"): return int(line.split()[1]) / 1024
loadavg = lambda: open("/proc/loadavg").read().split()[0]

class Model:
    def __init__(self, key, threads=2):
        import numpy as np, onnxruntime as ort
        from tokenizers import Tokenizer
        self.np = np; m = MODELS.get(key)
        if m:
            from huggingface_hub import hf_hub_download
            p = {k: hf_hub_download(m["repo"], m[k], revision=m["rev"]) for k in ("onnx", "tok", "cfg")}
        else:
            d = f"{DATA}/models/{key}"; p = dict(onnx=f"{d}/model_int8.onnx", tok=f"{d}/tokenizer.json", cfg=f"{d}/config.json")
        self.disk_mb = {k: os.path.getsize(os.path.realpath(p[k])) / 1e6 for k in ("onnx", "tok")}
        cfg = json.load(open(p["cfg"])); self.id2label = {int(k): v for k, v in cfg["id2label"].items()}
        self.fam = [FAM.get(self.id2label[i].split("-", 1)[-1], "O") for i in range(len(self.id2label))]
        self.rss_before = status("VmRSS"); t0 = time.perf_counter()
        so = ort.SessionOptions(); so.intra_op_num_threads = threads; so.inter_op_num_threads = 1
        so.add_session_config_entry("session.intra_op.allow_spinning", "0")
        self.sess = ort.InferenceSession(p["onnx"], so, providers=["CPUExecutionProvider"])
        self.tok = Tokenizer.from_file(p["tok"]); self.tok.no_truncation(); self.tok.no_padding()
        self.pad = next((self.tok.token_to_id(t) for t in ("<pad>", "[PAD]") if self.tok.token_to_id(t) is not None), 0)
        self.inputs = [i.name for i in self.sess.get_inputs()]
        self.batch1 = self.sess.get_inputs()[0].shape[0] == 1  # some exports (privaite) fix the batch dimension to 1
        self.load_ms = (time.perf_counter() - t0) * 1000
        self.probs(["warm up"]); self.rss_loaded = status("VmRSS")

    def probs(self, texts, batch=16):
        """-> per text (offsets [n,2] int32, probs [n,L] float16) for non-special tokens; long texts use overlapping windows."""
        np = self.np; items, res = [], []
        for ti, text in enumerate(texts):
            enc = self.tok.encode(text); inner = [i for i, s in enumerate(enc.special_tokens_mask) if not s]
            head, tail = (enc.ids[:inner[0]], enc.ids[inner[-1] + 1:]) if inner else ([], [])
            res.append([np.array([enc.offsets[i] for i in inner], dtype=np.int32).reshape(-1, 2), None, np.full(len(inner), -1)])
            starts = [0] if len(inner) <= WINDOW else list(range(0, len(inner) - WINDOW + STRIDE, STRIDE))
            for w in starts:
                seg = inner[w:w + WINDOW]
                if seg: items.append((ti, w, head, [enc.ids[i] for i in seg], tail))
        order = sorted(range(len(items)), key=lambda i: len(items[i][3]))
        if self.batch1 or os.environ.get("K2_BATCH1"): batch = 1  # K2_BATCH1=1: one window per run (what a sidecar would do; keeps the ORT arena small)
        for b in range(0, len(order), batch):
            chunk = [items[i] for i in order[b:b + batch]]; L = max(len(h) + len(x) + len(t) for _, _, h, x, t in chunk)
            ids = np.full((len(chunk), L), self.pad, dtype=np.int64); att = np.zeros_like(ids)
            for r, (_, _, h, x, t) in enumerate(chunk): row = h + x + t; ids[r, :len(row)] = row; att[r, :len(row)] = 1
            feed = {"input_ids": ids, "attention_mask": att, "token_type_ids": np.zeros_like(ids)}
            logits = self.sess.run(None, {k: feed[k] for k in self.inputs})[0]
            for r, (ti, w, h, x, _) in enumerate(chunk):
                lg = logits[r, len(h):len(h) + len(x)].astype(np.float32); e = np.exp(lg - lg.max(-1, keepdims=True)); p = (e / e.sum(-1, keepdims=True)).astype(np.float16)
                if res[ti][1] is None: res[ti][1] = np.zeros((len(res[ti][0]), p.shape[1]), dtype=np.float16)
                dist = np.minimum(np.arange(len(x)), len(x) - 1 - np.arange(len(x))); cur = res[ti][2][w:w + len(x)]; better = dist > cur
                res[ti][1][w:w + len(x)][better] = p[better]; cur[better] = dist[better]
        return [(o, p if p is not None else np.zeros((0, len(self.fam)), dtype=np.float16)) for o, p, _ in res]

# ---------------- decoding (this part is what a Rust sidecar re-implements) ----------------
def script(ch):
    o = ord(ch)
    if 0x3040 <= o <= 0x30ff or 0x4e00 <= o <= 0x9fff or o == 0x3005: return "cjk"
    if 0xac00 <= o <= 0xd7a3: return "hangul"
    if 0x900 <= o <= 0x97f: return "deva"
    return "latin" if ch.isalpha() else None
def wordch(c): return (c.isalnum() and script(c) != "cjk") or 0x900 <= ord(c) <= 0x963  # Devanagari matras are not isalnum()
def span_script(s):
    c = Counter(filter(None, map(script, s))); return c.most_common(1)[0][0] if c else "latin"

HEXRUN = re.compile(r"[0-9a-fA-F-]{16,}|[A-Za-z0-9+/=_-]{32,}")
IDENT = re.compile(r"[a-z0-9]+[A-Z]\w*$|\w*[a-z]_[a-z]\w*$")
def is_code(line):
    """Character-class heuristic: hex/UUID/base64-dense, minified, or identifier-dense line -> the model is not consulted."""
    s = line.strip(); L = len(s)
    if L < 12: return False
    if sum(len(m.group()) for m in HEXRUN.finditer(s)) / L >= 0.3: return True
    if L >= 40 and sum(c in "();=&^|<>!+*[]{}" for c in s) / L >= 0.2 and sum(c.isspace() for c in s) / L < 0.06: return True
    toks = s.split(); ident = sum(bool(IDENT.search(t.strip("\"'`,.:;()[]{}"))) or any(c in t for c in "();=") for t in toks)
    return len(toks) >= 3 and ident / len(toks) >= 0.4
def code_mask(text):
    out, pos = [], 0
    for line in text.split("\n"):
        if is_code(line): out.append((pos, pos + len(line)))
        pos += len(line) + 1
    return out

CAP = r"[A-ZÇĞİÖŞÜÁÉÍÓÚÑÄ][a-zçğıöşüáéíóúñäßâ]+"; NAME = rf"{CAP}(?: {CAP}){{0,2}}"; DEV = r"[ऀ-ॣ०-ॿ]+"
RULES = E1.RULES + [re.compile(p) for p in [  # extra triggers/honorifics; written from general knowledge + train/dev templates, never from test
    rf"(?:[Tt]his is|[Nn]ame's|[Ii]smim|[Hh]ier ist|[Aa]quí|[Mm]era naam|[Mm]ain) ({NAME})",
    rf"(?:Mrs\.|Prof\.|Don|Doña|Shri|Smt\.) ({NAME})", rf"({CAP}) ji\b",
    r"([一-龯々]{1,6})(?:くん|先生|氏)", r"(?:こんにちは、|です。|ます。|^)([一-龯々ぁ-んァ-ヶ]{2,8}?)(?:と申します|と言います)",
    r"저는 ?([가-힣]{2,4}?)(?:입니다|이라고 합니다|라고 합니다)", rf"मैं ({DEV}(?: {DEV})?) (?:हूँ|बोल रहा हूँ|बोल रही हूँ)",
]]
def rule_spans(text):
    out = {}
    for rx in RULES:
        for m in rx.finditer(text): out[m.span(1)] = (m.start(1), m.end(1))
    return sorted(out.values())

_stop = None
def stoplist():
    global _stop
    if _stop is None: _stop = set(open(f"{HERE}/stoplist.txt", encoding="utf-8").read().split()) if os.path.exists(f"{HERE}/stoplist.txt") else set()
    return _stop

def candidates(text, offs, P, fam, cfg):
    """-> (person candidates [(s, e, score, script)], address spans [(s, e)], rule spans) before thresholding."""
    import numpy as np
    P = P.astype(np.float32); pi = [i for i, f in enumerate(fam) if f == "P"]; ai = [i for i, f in enumerate(fam) if f == "A" or (cfg.get("addr_loc") and f == "L")]
    pp = P[:, pi].sum(1) if len(P) else np.zeros(0); pa = P[:, ai].sum(1) if len(P) and ai else np.zeros(len(P))
    is_p = (pp >= cfg["t_tok"]) if cfg.get("t_tok") else np.isin(P.argmax(1), pi) if len(P) else pp > 1
    def groups(mask, joiners):
        out, cur = [], None
        for i, (s, e) in enumerate(offs):
            if s == e: continue
            if mask[i]:
                if cur and all(c.isspace() or c in joiners for c in text[cur[1]:s]): cur[1] = e; cur[2].append(i)
                else: cur = [s, e, [i]]; out.append(cur)
            elif text[s:e].strip(): cur = None if not cur or cur[1] <= s else cur
        return out
    codes = code_mask(text) if cfg.get("code_filter") else []
    in_code = lambda s: any(a <= s < b for a, b in codes)
    stop = stoplist() if cfg.get("stoplist") else set()
    rules = [r for r in rule_spans(text) if not in_code(r[0])] if cfg.get("rules") else []
    pers = []
    for s, e, idx in groups(is_p, cfg.get("join", "")):
        while s < e and text[s].isspace(): s += 1
        while e > s and text[e - 1].isspace(): e -= 1
        if s >= e: continue
        sc = span_script(text[s:e])
        if cfg.get("snap") and sc != "cjk":  # snap to word boundaries (letters/digits); stops at apostrophes, so Turkish suffixes stay outside
            while s > 0 and wordch(text[s - 1]): s -= 1
            while e < len(text) and wordch(text[e]): e += 1
        v = pp[idx]; score = float(v.mean() if cfg["agg"] == "mean" else v.max() if cfg["agg"] == "max" else v[0])
        span = text[s:e]; letters = sum(c.isalpha() for c in span)
        if letters < cfg.get("minlet", 2) or in_code(s): continue
        protected = any(a < e and s < b for a, b in rules)
        if not protected:
            words = re.findall(r"[^\W\d_ऀ-ॣ]+|[ऀ-ॣ]+", span.lower())
            if stop and cfg.get("stop_mixed"):
                lat = re.findall(r"[a-zà-ÿıİğşçöü]+", span.lower()); rest = sum(script(c) not in (None, "latin") for c in span)
                if lat and rest <= 3: words = lat
            if stop and words and all(w in stop for w in words): continue
            if cfg.get("shape") and sc == "latin" and not any(w[:1].isupper() for w in span.split()): continue
        pers.append((s, e, score, sc))
    addr = [(s, e) for s, e, idx in groups(pa >= cfg.get("addr_thr", 0.5), ",") if not in_code(s)]
    return pers, addr, rules

def finalize(c, cfg):
    pers, addr, rules = c
    out = [(s, e, "PERSON") for s, e, score, sc in pers if score >= cfg["thr"][sc]]
    out += [(a, b, "PERSON") for a, b in rules if not any(a < e and s < b for s, e, _ in out)]
    return out + [(s, e, "ADDRESS") for s, e in addr]

def ov(a, b): return a[0] < b[1] and b[0] < a[1]
def score(recs, preds):
    out = {}
    for loc in sorted({r["loc"] for r in recs}):
        c = Counter()
        for r, sp in zip(recs, preds):
            if r["loc"] != loc: continue
            pp = [x for x in sp if x[2] == "PERSON"]; ap = [x for x in sp if x[2] == "ADDRESS"]
            gp = [g for g in r["spans"] if g[2] == "PERSON"]; ga = [g for g in r["spans"] if g[2] == "ADDRESS"]
            c["n_pred"] += len(pp); c["tp_pred"] += sum(any(ov(x, g) for g in gp) for x in pp)
            c["n_gold"] += len(gp); c["tp_gold"] += sum(any(ov(x, g) for x in pp) for g in gp)
            c["ex"] += sum(any(x[0] == g[0] and x[1] == g[1] for x in pp) for g in gp)  # strict (exact-boundary) matches
            for g in gp: c["g:" + r["carrier"]] += 1; c["hit:" + r["carrier"]] += any(ov(x, g) for x in pp)
            c["a_gold"] += len(ga); c["a_hit"] += sum(any(ov(x, g) for x in ap) for g in ga)
            c["a_cov"] += sum(sum(any(x[0] <= i < x[1] for x in ap) for i in range(g[0], g[1])) / (g[1] - g[0]) for g in ga)
            if r["kind"] == "neg": c["neg"] += 1; c["neg_fp"] += len(pp)
            if r["kind"] == "code": c["code"] += 1; c["code_person"] += len(pp); c["code_addr"] += len(ap)
        p = c["tp_pred"] / c["n_pred"] if c["n_pred"] else 0.0; r_ = c["tp_gold"] / c["n_gold"] if c["n_gold"] else 0.0
        out[loc] = dict(p=p, r=r_, f1=2 * p * r_ / (p + r_) if p + r_ else 0.0, exact_f1=2 * c["ex"] / (c["n_pred"] + c["n_gold"]) if c["n_pred"] + c["n_gold"] else 0.0, addr_r=c["a_hit"] / c["a_gold"] if c["a_gold"] else None,
                        addr_cov=c["a_cov"] / c["a_gold"] if c["a_gold"] else None, counts=dict(c))
    return out

def cached(model, name):
    return pickle.load(open(f"{DATA}/probs/{model}.{name}.pkl", "rb"))
def run_set(model, name, cfg, fam):
    recs = load(name); return recs, [candidates(r["text"], o, P, fam, cfg) for r, (o, P) in zip(recs, cached(model, name))]
def model_fam(model): return json.load(open(f"{DATA}/probs/{model}.fam.json"))

GRID = [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.75, 0.8, 0.85, 0.9, 0.93, 0.95, 0.97, 0.99]
SCRIPT_LOCS = {"latin": ["TR", "EN", "DE", "ES"], "cjk": ["JA"], "hangul": ["KO"], "deva": ["HI"]}
def objective(s_syn, s_real, locs):  # dev-only objective: synthetic min(P,R) + 0.5 * real F1, summed over the script's locales
    return sum(min(s_syn[l]["p"], s_syn[l]["r"]) + 0.5 * s_real[l]["f1"] for l in locs)

def tune(model, route):
    fam = model_fam(model); best = None
    flags = [dict(code_filter=False, stoplist=False, shape=False, rules=False)] if route == "R1" else \
            [dict(code_filter=True, stoplist=st, shape=sh, rules=True, stop_mixed=(route == "R2m")) for st in (False, True) for sh in (False, True)]  # R2m = R2 + mixed-script stoplist match
    if os.environ.get("TUNE_FIX"):  # e.g. TUNE_FIX="stoplist=1,shape=0": keep filter flags already chosen on dev for a sibling checkpoint, re-tune aggregation + thresholds only
        fix = {k: v == "1" for k, v in (x.split("=") for x in os.environ["TUNE_FIX"].split(","))}; flags = [f for f in flags if all(f[k] == v for k, v in fix.items())]
    for fl in flags:
        for agg in ("mean", "max", "first"):
            for t_tok in (None, 0.2, 0.35, 0.5):
                for snap in (True,):
                    cfg = dict(agg=agg, t_tok=t_tok, snap=snap, minlet=2, join="", addr_thr=0.5, thr={k: 0.0 for k in SCRIPT_LOCS}, **fl)
                    dv, rd = run_set(model, "dev", cfg, fam), run_set(model, "rdev", cfg, fam); total = 0
                    for sc, locs in SCRIPT_LOCS.items():  # thresholds are independent per script (HI romanised spans follow the latin threshold)
                        cand = []
                        for t in GRID:
                            cfg["thr"][sc] = t
                            o = objective(score(dv[0], [finalize(c, cfg) for c in dv[1]]), score(rd[0], [finalize(c, cfg) for c in rd[1]]), locs)
                            cand.append((o, t))
                        o, cfg["thr"][sc] = max(cand); total += o
                    print(f"tune {model} {route} {fl} agg={agg} t_tok={t_tok} thr={cfg['thr']} obj={total:.3f}", flush=True)
                    if best is None or total > best[0]: best = (total, json.loads(json.dumps(cfg)))
    os.makedirs(f"{HERE}/configs", exist_ok=True)
    json.dump(dict(model=model, route=route, dev_objective=best[0], cfg=best[1]), open(f"{HERE}/configs/{model}.{route}.json", "w"), indent=1)
    print("BEST", best)

def do_score(model, route, syn, real):
    cfg = json.load(open(f"{HERE}/configs/{model}.{route}.json"))["cfg"]; fam = model_fam(model); res = dict(model=model, route=route, cfg=cfg, synth_set=syn, real_set=real)
    for key, name in (("synth", syn), ("real", real)):
        recs, cands = run_set(model, name, cfg, fam); preds = [finalize(c, cfg) for c in cands]; res[key] = score(recs, preds)
        if name in ("dev", "rdev"):  # error examples are only ever printed for dev sets
            res[key + "_fp"] = [[r["loc"], r["text"][:80], [r["text"][x[0]:x[1]] for x in p if x[2] == "PERSON" and not any(ov(x, g) for g in r["spans"] if g[2] == "PERSON")]] for r, p in zip(recs, preds)]
            res[key + "_fp"] = [x for x in res[key + "_fp"] if x[2]][::max(1, len([x for x in res[key + "_fp"] if x[2]]) // 60)]
            res[key + "_miss"] = [[r["loc"], r["text"][:80], [r["text"][g[0]:g[1]] for g in r["spans"] if g[2] == "PERSON" and not any(ov(x, g) for x in p if x[2] == "PERSON")]] for r, p in zip(recs, preds)]
            res[key + "_miss"] = [x for x in res[key + "_miss"] if x[2]][::max(1, len([x for x in res[key + "_miss"] if x[2]]) // 60)]
        if key == "synth" and not cfg.get("addr_loc"):  # ADDRESS ∪ LOCATION variant, reported next to ADDRESS-only
            c2 = dict(cfg, addr_loc=True); res["synth_addr_loc"] = {l: dict(addr_r=v["addr_r"], addr_cov=v["addr_cov"]) for l, v in score(recs, [finalize(candidates(r["text"], o, P, fam, c2), c2) for r, (o, P) in zip(recs, cached(model, name))]).items()}
    os.makedirs(f"{HERE}/results", exist_ok=True); json.dump(res, open(f"{HERE}/results/{model}.{route}.{syn}.json", "w"), ensure_ascii=False, indent=1)
    row(res)

def row(res):
    f = lambda d: f"{d['p']:.2f} ({d['counts'].get('tp_pred',0)}/{d['counts'].get('n_pred',0)}) / {d['r']:.2f} ({d['counts'].get('tp_gold',0)}/{d['counts'].get('n_gold',0)}) / {d['f1']:.2f}"
    print(f"\n### {res['model']} {res['route']}  synth={res['synth_set']} real={res['real_set']}\n| loc | synth P / R / F1 | real P / R / F1 | ADDR R (cov) | ADDR+LOC R (cov) | neg FP/n |\n|---|---|---|---|---|---|")
    for l in LOCS:
        s, r = res["synth"][l], res["real"][l]; a2 = res.get("synth_addr_loc", {}).get(l, {})
        print(f"| {l} | {f(s)} | {f(r)} | {s['addr_r']:.2f} ({s['addr_cov']:.2f}) | " + (f"{a2['addr_r']:.2f} ({a2['addr_cov']:.2f})" if a2 else "-") + f" | {s['counts'].get('neg_fp',0)}/{s['counts'].get('neg',0)} |")
    print("exact-boundary F1 synth/real: " + ", ".join(f"{l} {res['synth'][l].get('exact_f1', 0):.2f}/{res['real'][l].get('exact_f1', 0):.2f}" for l in LOCS))
    c = res["synth"]["CODE"]["counts"]; ok_s = all(res["synth"][l]["p"] >= .9 and res["synth"][l]["r"] >= .9 for l in LOCS); ok_r = all(res["real"][l]["p"] >= .9 and res["real"][l]["r"] >= .9 for l in LOCS)
    print(f"code lines: PERSON spans {c.get('code_person',0)}, ADDRESS spans {c.get('code_addr',0)} on {c.get('code',0)} lines | synth P>=0.90 & R>=0.90 all locales: {ok_s} | real: {ok_r} | real F1>=0.85 all: {all(res['real'][l]['f1'] >= .85 for l in LOCS)}")

def lat(model, route=None):
    import random
    cfgp = f"{HERE}/configs/{model}.{route}.json"; cfg = json.load(open(cfgp))["cfg"] if route and os.path.exists(cfgp) else dict(agg="mean", t_tok=None, snap=True, thr={k: 0.9 for k in SCRIPT_LOCS})
    R = random.Random(7); pool = [r["text"] for r in load("dev")]  # dev-set texts, all locales + code lines
    def build(n):
        t = ""
        while len(t) < n: t += R.choice(pool) + "\n"
        return t[:n]
    sets = {"short200": [build(200) for _ in range(int(os.environ.get("N_SHORT", 200)))], "long4000": [build(4000) for _ in range(int(os.environ.get("N_LONG", 100)))]}
    la0 = loadavg(); m = Model(model); reps = int(os.environ.get("REPS", 5)); res = dict(model=model, route=route, disk_mb=m.disk_mb, load_ms=m.load_ms, rss_before_mb=m.rss_before, rss_loaded_mb=m.rss_loaded, threads=2, reps=reps, lat={})
    def once(t):
        t0 = time.perf_counter()
        if cfg.get("code_filter") and all(is_code(l) or not l.strip() for l in t.split("\n")): return (time.perf_counter() - t0) * 1000  # whole text is code-like: model skipped
        (o, P), = m.probs([t]); finalize(candidates(t, o, P, m.fam, cfg), cfg); return (time.perf_counter() - t0) * 1000
    for name, texts in sets.items():
        la = loadavg(); runs = [[once(t) / len(t) * 1000 for t in texts] for _ in range(reps)]  # ms per 1K chars
        best = sorted(min(r[i] for r in runs) for i in range(len(texts))); med = sorted(statistics.median(r[i] for r in runs) for i in range(len(texts)))
        q = lambda xs, p: xs[min(len(xs) - 1, int(len(xs) * p))]
        res["lat"][name] = dict(n=len(texts), min_of_reps_p50=q(best, .5), min_of_reps_p95=q(best, .95), median_of_reps_p50=q(med, .5), median_of_reps_p95=q(med, .95), loadavg_start=la, loadavg_end=loadavg())
        print(model, name, res["lat"][name], flush=True)
    res.update(rss_end_mb=status("VmRSS"), rss_peak_mb=status("VmHWM"), loadavg_first=la0, batch1=bool(m.batch1 or os.environ.get("K2_BATCH1")))
    json.dump(res, open(f"{HERE}/results/{model}.lat.json", "w"), indent=1); print(json.dumps({k: v for k, v in res.items() if k != "lat"}))

def report():
    for p in sorted(glob.glob(f"{HERE}/results/*.json")):
        r = json.load(open(p))
        if "synth" in r: row(r)
    print("\n### cost\n| model | onnx MB | tokenizer MB | RSS loaded / peak MB | load ms | short200 ms/1K p50/p95 (min of reps) | (median of reps) | long4000 p50/p95 (min) | (median) | loadavg |\n|---|---|---|---|---|---|---|---|---|---|")
    for p in sorted(glob.glob(f"{HERE}/results/*.lat.json")):
        r = json.load(open(p)); s, l = r["lat"]["short200"], r["lat"]["long4000"]; g = lambda d, k: f"{d[k+'_p50']:.0f}/{d[k+'_p95']:.0f}"
        print(f"| {r['model']} | {r['disk_mb']['onnx']:.1f} | {r['disk_mb']['tok']:.1f} | {r['rss_loaded_mb']:.0f} / {r['rss_peak_mb']:.0f} | {r['load_ms']:.0f} | {g(s,'min_of_reps')} (n={s['n']}) | {g(s,'median_of_reps')} | {g(l,'min_of_reps')} (n={l['n']}) | {g(l,'median_of_reps')} | {s['loadavg_start']}-{l['loadavg_end']} |")

def errors(model, route, name, n=5):
    n = int(n)
    """FP / FN examples per locale. Run only after every config is frozen (looking at test errors forbids further tuning)."""
    cfg = json.load(open(f"{HERE}/configs/{model}.{route}.json"))["cfg"]; fam = model_fam(model); recs, cands = run_set(model, name, cfg, fam); import random
    for loc in LOCS:
        fp, fn = [], []
        for r, c in zip(recs, cands):
            if r["loc"] != loc: continue
            p = [x for x in finalize(c, cfg) if x[2] == "PERSON"]; g = [x for x in r["spans"] if x[2] == "PERSON"]
            fp += [(r["text"][x[0]:x[1]], r["text"][:110]) for x in p if not any(ov(x, y) for y in g)]; fn += [(r["text"][y[0]:y[1]], r["text"][:110]) for y in g if not any(ov(x, y) for x in p)]
        R = random.Random(loc); R.shuffle(fp); R.shuffle(fn)
        print(f"\n{loc} {name}: FP {len(fp)}, FN {len(fn)}"); [print("  FP", json.dumps(x, ensure_ascii=False)) for x in fp[:n]]; [print("  FN", json.dumps(x, ensure_ascii=False)) for x in fn[:n]]

def sweep(model, route):
    """DEV-only threshold curves per script (synthetic dev P/R, real dev P/R) for the frozen flags of a config."""
    cfg = json.load(open(f"{HERE}/configs/{model}.{route}.json"))["cfg"]; fam = model_fam(model); dv, rd = run_set(model, "dev", cfg, fam), run_set(model, "rdev", cfg, fam)
    for sc, locs in SCRIPT_LOCS.items():
        for t in GRID:
            c = json.loads(json.dumps(cfg)); c["thr"][sc] = t; a = score(dv[0], [finalize(x, c) for x in dv[1]]); b = score(rd[0], [finalize(x, c) for x in rd[1]])
            print(sc, t, " ".join(f"{l} synth P{a[l]['p']:.3f} R{a[l]['r']:.3f} | real P{b[l]['p']:.3f} R{b[l]['r']:.3f}" for l in locs), flush=True)

def selfcheck():
    assert is_code("lodash==1.2.3 --hash=sha256:" + "ab" * 32) and is_code("request_id=ac4fd053-e95f-e12d-385c-aa7887999718 trace=6ad118e2-0989-2192-ebe7-e3b04542ca93")
    assert not is_code("# TODO: Ali Acar will rewrite this function") and not is_code('{"level":"info","msg":"profile updated","customer_name":"Ali Acar","id":5591}')
    assert rule_spans("Hi, my name is John Smith and") == [(15, 25)] and rule_spans("田中さんに聞いて") == [(0, 2)]
    s = score([dict(loc="X", kind="person", carrier="c", text="ab John cd", spans=[[3, 7, "PERSON"]])], [[(3, 7, "PERSON"), (8, 10, "PERSON")]])["X"]
    assert s["p"] == 0.5 and s["r"] == 1.0

if __name__ == "__main__":
    selfcheck(); cmd, a = sys.argv[1], sys.argv[2:]
    if cmd == "infer":
        m = Model(a[0]); os.makedirs(f"{DATA}/probs", exist_ok=True); json.dump(m.fam, open(f"{DATA}/probs/{a[0]}.fam.json", "w"))
        for name in a[1:]:
            t0 = time.time(); out = m.probs([r["text"] for r in load(name)]); pickle.dump(out, open(f"{DATA}/probs/{a[0]}.{name}.pkl", "wb"))
            print(f"infer {a[0]} {name}: {len(out)} texts in {time.time() - t0:.0f} s, loadavg {loadavg()}", flush=True)
    elif cmd == "tune": tune(*a)
    elif cmd == "score": do_score(*a)
    elif cmd == "lat": lat(*a)
    elif cmd == "report": report()
    elif cmd == "errors": errors(*a)
    elif cmd == "sweep": sweep(*a)
