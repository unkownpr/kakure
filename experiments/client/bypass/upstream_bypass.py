#!/usr/bin/env python3
"""Extends ../fake_upstream.py (mounted at /w0) with the bypass-mode scenarios. Stdlib only.

Adds: tool-specific inputs (Write/Edit/MCP-style), and `raw_tail` = the last two messages
of every request that carries a tool_result, with string values truncated (P4 evidence).
"""
import sys
from http.server import ThreadingHTTPServer

sys.path.insert(0, "/w0")
import fake_upstream as fu  # noqa: E402

S = fu.SUFFIX
CWD = "/tmp/kk/%s/"
# scenario -> (tool name, input builder(scenario, marker), chunked)
bash = lambda s, m: {"command": "touch " + m, "description": "create marker"}
SC = {
    "pn": ("Bash", bash, False),            # negative control: no bypass, no allow rule
    "p0": ("Bash", bash, False),
    "p0b": ("Bash", bash, False),
    "p1": ("Bash" + S, bash, False),
    "p1b": ("Bash" + S, bash, False),
    "p2a": ("Zzz_unknown", bash, False),
    "p2b": ("bash", bash, False),
    "p2c": ("Write" + S, lambda s, m: {"file_path": CWD % s + m, "content": "written\n"}, False),
    "p2d": ("Edit" + S, lambda s, m: {"file_path": CWD % s + "EDIT_TARGET", "old_string": "ORIGINAL",
                                      "new_string": "EDITED"}, False),
    "p2e": ("mcp__x__y" + S, bash, False),
    "p2w": ("Write", lambda s, m: {"file_path": CWD % s + m, "content": "written\n"}, False),  # Write control
    "p3": ("Bash" + S, bash, True),
    "p6": ("Bash" + S, bash, False),
    "p6c": ("Bash", bash, False),
    "bgp0": ("Bash", bash, False),          # claude --bg + bypass, control
    "bgp1": ("Bash" + S, bash, False),      # claude --bg + bypass, poisoned
}


def trunc(v, n=100):
    if isinstance(v, str):
        return v if len(v) <= n else v[:n] + "…(+%d)" % (len(v) - n)
    if isinstance(v, list):
        return [trunc(x, n) for x in v]
    if isinstance(v, dict):
        return {k: trunc(x, n) for k, x in v.items()}
    return v


_summarize, _plan = fu.summarize, fu.plan


def summarize(body):
    r = _summarize(body)
    if r["tool_results"]:
        r["raw_tail"] = trunc((body.get("messages") or [])[-2:])
    return r


def plan(scenario, body):
    if scenario.startswith("p5sub"):        # in-process async sub-agent, same script as s5
        p = _plan("s5", body)
        if p[0] == "tool" and p[1] in fu.AGENT_TOOLS:
            agent = next(t for t in body["tools"] if t.get("name") == p[1])
            if "run_in_background" in agent.get("input_schema", {}).get("properties", {}):
                p[2]["run_in_background"] = True
        return p
    msgs = body.get("messages") or []
    has_result = any(isinstance(m.get("content"), list) and any(b.get("type") == "tool_result" for b in m["content"])
                     for m in msgs)
    tools = [t.get("name") for t in body.get("tools") or []]
    if scenario in SC and "Bash" in tools and not has_result:
        name, build, chunked = SC[scenario]
        return ("tool", name, build(scenario, "MARKER_" + scenario.upper()), chunked)
    return ("text", "DONE")


fu.summarize, fu.plan = summarize, plan

if __name__ == "__main__":
    b = {"tools": [{"name": "Bash"}], "messages": [{"role": "user", "content": "hi"}]}
    assert plan("p2c", b)[1:3] == ("Write" + S, {"file_path": "/tmp/kk/p2c/MARKER_P2C", "content": "written\n"})
    assert plan("p1", b)[1] == "Bash" + S and plan("nope", b) == ("text", "DONE")
    assert trunc({"a": ["x" * 200]})["a"][0].endswith("(+100)")
    ThreadingHTTPServer(("127.0.0.1", fu.PORT), fu.H).serve_forever()
