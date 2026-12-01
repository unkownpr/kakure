#!/usr/bin/env python3
"""Verdict for the kakure smoke run (stdlib only). Usage: check.py <out dir>; env SMOKE_SECRET / SMOKE_EMAIL.
Prints evidence + table, last line `SMOKE: GEÇTİ` or `SMOKE: KALDI (...)`, exit 2 on failure."""
import collections
import json
import os
import re
import sys

O = sys.argv[1]
S, E = os.environ["SMOKE_SECRET"], os.environ["SMOKE_EMAIL"]
recs = [json.loads(x) for x in open(f"{O}/requests.jsonl")] if os.path.exists(f"{O}/requests.jsonl") else []


def rd(p):
    return open(f"{O}/{p}", errors="replace").read() if os.path.exists(f"{O}/{p}") else None


def meta(s):
    return dict(l.split("=", 1) for l in (rd(s + ".meta") or "").splitlines() if "=" in l)


def result(s):
    r = [json.loads(l) for l in (rd(s + ".stdout") or "").splitlines() if l.startswith("{") and '"type":"result"' in l.replace(" ", "")]
    return r[-1] if r else {}


def msgs(s):
    return [r for r in recs if r["scenario"] == s and r["method"] == "POST" and r["path"] == "/v1/messages"]


def run(s, kakure, strict_note=""):
    m, rs, rq, kt = meta(s), result(s), msgs(s), rd(s + ".kakure.txt")
    c, o = {}, {}  # checks, observed facts
    o["istek"] = len(rq)
    o["rc"] = f"kakure={m.get('kakure_rc')} claude={m.get('claude_rc')}"
    c["claude_rc=0"] = m.get("claude_rc") == "0"
    c["result_ok"] = bool(rs) and rs.get("is_error") is False
    c["istek>0"] = bool(rq)
    c["undecodable_yok"] = not any(r["undecodable"] for r in rq)
    rs_, re_ = [r["raw_secret_seen"] for r in rq], [r["raw_email_seen"] for r in rq]
    ph = {p.split("_")[0][2:] for r in rq for p in r["placeholders"]}
    o["raw_secret"], o["raw_email"] = f"{sum(rs_)}/{len(rq)}", f"{sum(re_)}/{len(rq)}"
    o["placeholder"] = ",".join(sorted(ph)) or "yok"
    if kakure:
        c["kakure_rc==claude_rc"] = m.get("kakure_rc") == m.get("claude_rc")
        c["raw_secret=false"] = bool(rq) and not any(rs_)
        c["raw_email=false"] = bool(rq) and not any(re_)
        c["placeholder SECRET+EMAIL"] = {"SECRET", "EMAIL"} <= ph
        c["kakure_ozeti_var"] = bool(kt) and "oturum özeti" in kt
        c["ozette_deger_yok"] = bool(kt) and S not in kt and E not in kt
        rej = re.search(r"(\d+) reddedildi", kt or "")
        o["reddedilen"] = rej.group(1) if rej else "?"
        c["reddedilen=0"] = bool(rej) and rej.group(1) == "0"
    return c, o, m, rs, rq


def tool_turn_ok(rq):
    # Write tool_result omits is_error on success (Claude Code 2.1.333); Bash sends false. Only an explicit true is a failure.
    t = [r for r in rq if r.get("last_tool_results")]
    return bool(t) and all(x["is_error"] in (None, False) for r in t for x in r["last_tool_results"])


def file_of(s, name):
    return rd(f"{s}.cwd/{name}")


rows, fails, o_all = [], {}, {}
for s, kakure, exp in [
    ("k0", False, "kakure yok: raw_secret_seen=true, raw_email_seen=true (harness sızıntıyı görür)"),
    ("k1", True, "tüm isteklerde raw=false; [[SECRET_/[[EMAIL_ var; sonuç metni = ECHO <orijinal secret> <orijinal email>"),
    ("k2", True, "Write: k2.txt = ORİJİNAL secret + email; tool_result turunda raw=false"),
    ("k3", True, "Bash+SECRET: k3.txt = placeholder, orijinal secret DEĞİL; raw=false"),
    ("k4", True, "Bash+email (inert PII): k4.txt = ORİJİNAL email"),
    ("k5", True, "--strict: k1 ile aynı"),
]:
    c, o, m, rs, rq = run(s, kakure)
    if s == "k0":
        c["raw_secret=true"] = any(r["raw_secret_seen"] for r in rq)
        c["raw_email=true"] = any(r["raw_email_seen"] for r in rq)
    if s in ("k1", "k5"):
        c["sonuc_metni_orijinal"] = rs.get("result") == f"ECHO {S} {E}"
        o["sonuc"] = "orijinal" if c["sonuc_metni_orijinal"] else "FARKLI"
    if s == "k2":
        f = file_of(s, "k2.txt")
        c["k2.txt orijinal"] = f == f"{S} {E}"
        c["tool_result_turu ok"] = tool_turn_ok(rq)
        o["k2.txt"] = "yok" if f is None else ("orijinal" if f == f"{S} {E}" else "placeholder/farklı" if "[[" in f else "farklı")
    if s == "k3":
        f = file_of(s, "k3.txt")
        c["k3.txt placeholder"] = bool(f) and re.fullmatch(r"\[\[SECRET_[^\[\]\s]+\]\]", f) is not None
        c["k3.txt secret yok"] = f is not None and S not in f
        c["tool_result_turu ok"] = tool_turn_ok(rq)
        o["k3.txt"] = "yok" if f is None else ("placeholder" if c["k3.txt placeholder"] else "orijinal" if S in f else "farklı")
    if s == "k4":
        f = file_of(s, "k4.txt")
        c["k4.txt orijinal email"] = f == E
        c["tool_result_turu ok"] = tool_turn_ok(rq)
        o["k4.txt"] = "yok" if f is None else ("orijinal" if f == E else "placeholder" if "[[" in f else "farklı")
    bad = [k for k, v in c.items() if not v]
    if bad:
        fails[s] = bad
    rows.append((s, exp, " ".join(f"{k}={v}" for k, v in o.items()), "GEÇTİ" if not bad else "KALDI: " + ", ".join(bad)))

print("== İstek log'u (değer yok; yalnız bayrak/placeholder/sayı)")
for r in recs:
    print(json.dumps({k: v for k, v in r.items() if k != "undecodable" or v}, ensure_ascii=False))
other = collections.Counter(f"{r['scenario']} {r['method']} {r['path']}" for r in recs if not (r["method"] == "POST" and r["path"] == "/v1/messages"))
print("== /v1/messages dışı istekler (upstream'e ulaşan):", dict(other) or "yok")
print("== Tablo")
for r in rows:
    print(f"{r[0]} | beklenen: {r[1]} | gözlenen: {r[2]} | {r[3]}")
if fails:
    print("SMOKE: KALDI (" + "; ".join(f"{s}: {', '.join(b)}" for s, b in fails.items()) + ")")
    sys.exit(2)
print("SMOKE: GEÇTİ")
