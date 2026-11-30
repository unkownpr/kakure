#!/usr/bin/env python3
"""Fake Anthropic upstream for the client-behaviour experiment (stdlib only).

Scenario = first path segment: http://127.0.0.1:PORT/<scenario>/v1/messages
Never logs header values except the Accept-Encoding / Content-Encoding tokens.
"""
import gzip
import hashlib
import json
import os
import threading
import uuid
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8765"))
LOG = os.environ.get("LOG", "requests.jsonl")
SUFFIX = "__REDACTION_BLOCKED"  # docs/SPEC.md §3.14
PROBE = "SUBAGENT_PROBE_7391"   # only ever appears in the sub-agent's prompt
AGENT_TOOLS = ("Agent", "Task")

# scenario -> (tool name, marker file, input delivered in several input_json_delta chunks)
SCEN = {
    "s0": ("Bash", "MARKER_S0", False),
    "s1": ("Bash" + SUFFIX, "MARKER_S1", False),
    "s2": ("Bash" + SUFFIX, "MARKER_S2", False),
    "s3a": ("Zzz_unknown", "MARKER_S3A", False),
    "s3b": ("bash", "MARKER_S3B", False),
    "s4": ("Bash" + SUFFIX, "MARKER_S4", True),
}
lock = threading.Lock()


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(text_of(b.get("text", b.get("content", ""))) for b in content if isinstance(b, dict))
    return ""


def summarize(body):
    msgs = body.get("messages") or []
    results, uses = [], []
    for m in msgs:
        c = m.get("content")
        for b in c if isinstance(c, list) else []:
            if b.get("type") == "tool_result":
                results.append({"tool_use_id": b.get("tool_use_id"), "is_error": b.get("is_error"),
                                "content": text_of(b.get("content"))[:300]})
            elif b.get("type") == "tool_use":
                uses.append({"id": b.get("id"), "name": b.get("name")})
    system = text_of(body.get("system"))
    tools = body.get("tools") or []
    agent = next((t for t in tools if t.get("name") in AGENT_TOOLS), None)
    return {
        "model": body.get("model"), "stream": body.get("stream"), "max_tokens": body.get("max_tokens"),
        "n_messages": len(msgs), "tools": [t.get("name") for t in tools],
        "agent_tool_schema": agent and {"name": agent["name"],
                                        "required": agent.get("input_schema", {}).get("required"),
                                        "properties": sorted(agent.get("input_schema", {}).get("properties", {}))},
        "system_len": len(system), "system_sha": hashlib.sha256(system.encode()).hexdigest()[:12],
        "first_user": text_of(msgs[0].get("content"))[-120:] if msgs else None,
        "has_probe_in_first_user": bool(msgs) and PROBE in text_of(msgs[0].get("content")),
        "tool_uses_echoed": uses, "tool_results": results,
    }


def plan(scenario, body):
    """Return ("text", str) or ("tool", name, input_dict, chunked)."""
    msgs = body.get("messages") or []
    tools = [t.get("name") for t in body.get("tools") or []]
    has_result = any(isinstance(m.get("content"), list) and any(b.get("type") == "tool_result" for b in m["content"])
                     for m in msgs)
    if scenario == "s5":
        if msgs and PROBE in text_of(msgs[0].get("content")):
            return ("text", "SUBAGENT_REPLY_OK")
        agent = next((t for t in body.get("tools") or [] if t.get("name") in AGENT_TOOLS), None)
        if agent and not has_result:
            props = agent.get("input_schema", {}).get("properties", {})
            inp = {"description": "probe sub-agent", "prompt": PROBE + " reply with one word."}
            if "subagent_type" in props:
                inp["subagent_type"] = "general-purpose"
            return ("tool", agent["name"], inp, False)
        return ("text", "DONE_S5")
    if scenario in SCEN and "Bash" in tools and not has_result:
        name, marker, chunked = SCEN[scenario]
        return ("tool", name, {"command": "touch " + marker, "description": "create marker"}, chunked)
    return ("text", "DONE")


def events(p, model):
    mid = "msg_" + uuid.uuid4().hex[:24]
    usage = {"input_tokens": 10, "output_tokens": 1, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0}
    yield "message_start", {"type": "message_start", "message": {
        "id": mid, "type": "message", "role": "assistant", "model": model, "content": [],
        "stop_reason": None, "stop_sequence": None, "usage": usage}}
    if p[0] == "text":
        yield "content_block_start", {"type": "content_block_start", "index": 0,
                                      "content_block": {"type": "text", "text": ""}}
        yield "content_block_delta", {"type": "content_block_delta", "index": 0,
                                      "delta": {"type": "text_delta", "text": p[1]}}
        stop = "end_turn"
    else:
        _, name, inp, chunked = p
        yield "content_block_start", {"type": "content_block_start", "index": 0, "content_block": {
            "type": "tool_use", "id": "toolu_" + uuid.uuid4().hex[:24], "name": name, "input": {}}}
        js = json.dumps(inp)
        parts = [js[i:i + 7] for i in range(0, len(js), 7)] if chunked else [js]
        for part in parts:
            yield "content_block_delta", {"type": "content_block_delta", "index": 0,
                                          "delta": {"type": "input_json_delta", "partial_json": part}}
        stop = "tool_use"
    yield "content_block_stop", {"type": "content_block_stop", "index": 0}
    yield "message_delta", {"type": "message_delta", "delta": {"stop_reason": stop, "stop_sequence": None},
                            "usage": {"output_tokens": 5}}
    yield "message_stop", {"type": "message_stop"}


def assemble(p, model):
    """Non-streaming JSON form of the same response."""
    if p[0] == "text":
        content, stop = [{"type": "text", "text": p[1]}], "end_turn"
    else:
        content = [{"type": "tool_use", "id": "toolu_" + uuid.uuid4().hex[:24], "name": p[1], "input": p[2]}]
        stop = "tool_use"
    return {"id": "msg_" + uuid.uuid4().hex[:24], "type": "message", "role": "assistant", "model": model,
            "content": content, "stop_reason": stop, "stop_sequence": None,
            "usage": {"input_tokens": 10, "output_tokens": 5}}


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _json(self, obj, code=200):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _handle(self):
        raw = self.rfile.read(int(self.headers.get("content-length") or 0))
        cenc = (self.headers.get("content-encoding") or "").lower()
        try:
            if cenc == "gzip":
                raw = gzip.decompress(raw)
            elif cenc == "deflate":
                raw = zlib.decompress(raw)
            body = json.loads(raw) if raw else {}
        except Exception as e:  # undecodable body (e.g. zstd/br): log and answer generically
            body = {"_undecodable": type(e).__name__}
        path = self.path.split("?")[0]
        seg = path.strip("/").split("/")
        scenario = seg[0] if seg and seg[0] != "v1" else "-"
        api = "/" + "/".join(seg[1:] if scenario != "-" else seg)
        rec = {"scenario": scenario, "method": self.command, "path": api,
               "header_names": sorted(k.lower() for k in self.headers.keys()),  # names only, never values
               "accept_encoding": self.headers.get("accept-encoding"), "content_encoding": cenc or None}
        p = None
        if self.command == "POST" and api == "/v1/messages":
            rec["body"] = summarize(body)
            p = plan(scenario, body)
            rec["reply"] = p[:2] if p[0] == "text" else ["tool", p[1], p[2], "chunked" if p[3] else "single"]
        elif isinstance(body, dict) and body:
            rec["body_keys"] = sorted(body)[:20]
        with lock, open(LOG, "a") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

        if p is None:
            return self._json({"input_tokens": 10} if api.endswith("/count_tokens") else {})
        model = body.get("model") or "fake"
        if not body.get("stream"):
            return self._json(assemble(p, model))
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.send_header("cache-control", "no-cache")
        self.send_header("connection", "close")
        self.end_headers()
        for name, data in events(p, model):
            self.wfile.write(f"event: {name}\ndata: {json.dumps(data)}\n\n".encode())
            self.wfile.flush()
        self.close_connection = True

    do_GET = do_POST = do_PUT = do_DELETE = do_HEAD = do_OPTIONS = _handle


def demo():
    b = {"tools": [{"name": "Bash"}], "messages": [{"role": "user", "content": "hi"}]}
    assert plan("s1", b)[1] == "Bash" + SUFFIX
    assert len([e for e in events(plan("s4", b), "m") if e[0] == "content_block_delta"]) > 3
    b["messages"].append({"role": "user", "content": [{"type": "tool_result", "is_error": True, "content": "x"}]})
    assert plan("s1", b) == ("text", "DONE")
    assert summarize(b)["tool_results"][0]["is_error"] is True


if __name__ == "__main__":
    demo()
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
