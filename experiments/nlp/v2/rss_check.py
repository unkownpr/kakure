"""RSS after load and after long texts, one 510-token window per run (K2_BATCH1=1). usage: rss_check.py <model>"""
import os, sys, random
os.environ["K2_BATCH1"] = "1"
import k2
R = random.Random(7); pool = [r["text"] for r in k2.load("dev")]
def build(n):
    t = ""
    while len(t) < n: t += R.choice(pool) + "\n"
    return t[:n]
m = k2.Model(sys.argv[1]); loaded = k2.status("VmRSS")
for _ in range(int(os.environ.get("N", 12))): m.probs([build(4000)])
print(f"{sys.argv[1]}: disk {m.disk_mb}, load {m.load_ms:.0f} ms, RSS before load {m.rss_before:.0f} MB, loaded+warm {loaded:.0f} MB, after 12 x 4000-char texts {k2.status('VmRSS'):.0f} MB, peak {k2.status('VmHWM'):.0f} MB, loadavg {k2.loadavg()}", flush=True)
