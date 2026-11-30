# Diagnostic: token density of the eval texts, and latency on plain English prose (sanity check vs model-card numbers).
import json, os, sys, time, statistics as st
os.environ.setdefault("PHASE", "lat")
import eval as E
key = sys.argv[1] if len(sys.argv) > 1 else "privaite"
m = E.Model(key); recs = [json.loads(l) for l in open("eval.jsonl", encoding="utf-8")]
ntok = lambda t: len(m.tok.encode(t).ids)
for name, texts in E.latency_sets(recs).items():
    if texts: print(key, name, "tokens per 1K chars: %.0f" % (1000 * sum(map(ntok, texts)) / sum(map(len, texts))))
for loc in ["TR", "EN", "DE", "ES", "JA", "KO", "HI"]:
    ts = [r["text"] for r in recs if r["loc"] == loc]; print(key, loc, "tokens per 1K chars: %.0f" % (1000 * sum(map(ntok, ts)) / sum(map(len, ts))))
if os.environ.get("TIMING"):
    prose = ("Yesterday the team met to discuss the deployment plan for the billing service. The migration was postponed because the staging database was not ready, and the review of the open pull requests will continue tomorrow morning. " * 6)[:1000]
    for n in (200, 1000):
        t = prose[:n]; xs = []
        for _ in range(25):
            t0 = time.perf_counter(); m.spans(t); xs.append((time.perf_counter() - t0) * 1000)
        print(key, "EN prose %d chars (%d tokens): p50 %.1f ms, min %.1f ms -> %.1f ms/1K chars (p50), %.2f ms/token; loadavg %s" % (n, ntok(t), st.median(xs), min(xs), st.median(xs) / n * 1000, st.median(xs) / ntok(t), open("/proc/loadavg").read().split()[0]))
