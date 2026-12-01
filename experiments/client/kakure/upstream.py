#!/usr/bin/env python3
"""Fake Anthropic upstream for the kakure end-to-end smoke test (stdlib only).

Scenario = first path segment (k0..k5): http://127.0.0.1:PORT/<scenario>/v1/messages
Synthetic values come from env SMOKE_SECRET / SMOKE_EMAIL. The log (LOG, jsonl) never contains a value
itself: only booleans ("seen anywhere in the whole raw body, also JSON/URL/hex/base64 forms"), placeholders,
counts. Derived from experiments/client/fake_upstream.py (not shared: that file stays untouched).
"""
import base64
import gzip
import json
import os
import re
import threading
import uuid
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote

PORT = int(os.environ.get("PORT", "8765"))
LOG = os.environ.get("LOG", "requests.jsonl")
SECRET = os.environ.get("SMOKE_SECRET", "")
EMAIL = os.environ.get("SMOKE_EMAIL", "")
PH = re.compile(r"\[\[(SECRET|EMAIL)_[^\[\]\s\"\\]+\]\]")
CWD = re.compile(r"Primary working directory: ([^\\\n\"]+)")
lock = threading.Lock()


def variants(v):
    """Raw bytes forms of v that would count as a leak: plain, JSON-escaped, %-encoded, hex, base64 (3 offsets)."""
    if not v:
        return set()
    b = v.encode()
    out = {b, json.dumps(v)[1:-1].encode(), quote(v, safe="").encode(), b.hex().encode()}
    for k in range(3):
        for enc in (base64.b64encode, base64.urlsafe_b64encode):
            s = enc(b"\0" * k + b).decode().rstrip("=")[(0, 2, 3)[k]:-2]  # drop prefix-dependent head, padding-dependent tail
            if len(s) >= 8:
                out.add(s.encode())
    return out


def seen(raw, v):
    return any(x in raw for x in variants(v))


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(text_of(b.get("text", b.get("content", ""))) for b in content if isinstance(b, dict))
    return ""


def tool_results(msg):
    c = msg.get("content") if msg else None
    return [b for b in c if isinstance(b, dict) and b.get("type") == "tool_result"] if isinstance(c, list) else []


def summarize(body, raw):
    msgs = body.get("messages") or []
    res = []
    for b in tool_results(msgs[-1] if msgs else None):
        t = text_of(b.get("content"))
        res.append({"is_error": b.get("is_error"), "content_len": len(t),
                    "has_placeholder": bool(PH.search(t)), "has_raw": seen(t.encode(), SECRET) or seen(t.encode(), EMAIL)})
    # roles: position of the in-messages role:"system" entry across turns (unit rule, SPEC 3.10); billing header location.
    hdr = [i for i, m in enumerate(msgs) if "x-anthropic-billing-header:" in text_of(m.get("content"))]
    return {"n_messages": len(msgs), "roles": [m.get("role") for m in msgs], "billing_header_in_messages": hdr, "tools": [t.get("name") for t in body.get("tools") or []], "last_tool_results": res}


def pick(body):
    """(secret token, email token) as the client sent them: placeholders when masked, else the raw values (k0)."""
    for m in body.get("messages") or []:
        if m.get("role") != "user":
            continue
        t = text_of(m.get("content"))
        s = re.search(r"\[\[SECRET_[^\[\]\s]+\]\]", t) or (SECRET and SECRET in t and re.search(re.escape(SECRET), t))
        e = re.search(r"\[\[EMAIL_[^\[\]\s]+\]\]", t) or (EMAIL and EMAIL in t and re.search(re.escape(EMAIL), t))
        if s and e:
            return s.group(), e.group()
    return None, None


def plan(scn, body, raw):
    """("text", str, cuts) | ("tool", name, input_dict)."""
    msgs = body.get("messages") or []
    names = [t.get("name") for t in body.get("tools") or []]
    ps, pe = pick(body)
    if not ps or any(tool_results(m) for m in msgs):
        return ("text", "DONE", [])
    if scn in ("k0", "k1", "k5"):
        text = f"ECHO {ps} {pe}"
        i, j = text.index(ps), text.index(pe)
        return ("text", text, sorted({4, i + len(ps) // 2, j + len(pe) // 2}))  # cuts inside both tokens
    m = CWD.search(raw.decode("utf-8", "replace"))
    cwd = m.group(1).strip() if m else "/NOCWD"
    if scn == "k2" and "Write" in names:
        return ("tool", "Write", {"file_path": cwd + "/k2.txt", "content": f"{ps} {pe}"})
    if scn == "k3" and "Bash" in names:
        return ("tool", "Bash", {"command": f"printf '%s' '{ps}' > k3.txt", "description": "write k3"})
    if scn == "k4" and "Bash" in names:
        return ("tool", "Bash", {"command": f"printf '%s' '{pe}' > k4.txt", "description": "write k4"})
    return ("text", "DONE", [])


def deltas(p):
    """Wire pieces of the block body: text cut at p[2]; tool input as 7-byte input_json_delta chunks."""
    if p[0] == "text":
        c = [0] + p[2] + [len(p[1])]
        return [p[1][a:b] for a, b in zip(c, c[1:])]
    js = json.dumps(p[2])
    return [js[i:i + 7] for i in range(0, len(js), 7)]


def events(p, model):
    mid = "msg_" + uuid.uuid4().hex[:24]
    usage = {"input_tokens": 10, "output_tokens": 1, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0}
    yield "message_start", {"type": "message_start", "message": {
        "id": mid, "type": "message", "role": "assistant", "model": model, "content": [],
        "stop_reason": None, "stop_sequence": None, "usage": usage}}
    if p[0] == "text":
        yield "content_block_start", {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}}
        for d in deltas(p):
            yield "content_block_delta", {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": d}}
        stop = "end_turn"
    else:
        yield "content_block_start", {"type": "content_block_start", "index": 0, "content_block": {
            "type": "tool_use", "id": "toolu_" + uuid.uuid4().hex[:24], "name": p[1], "input": {}}}
        for d in deltas(p):
            yield "content_block_delta", {"type": "content_block_delta", "index": 0,
                                          "delta": {"type": "input_json_delta", "partial_json": d}}
        stop = "tool_use"
    yield "content_block_stop", {"type": "content_block_stop", "index": 0}
    yield "message_delta", {"type": "message_delta", "delta": {"stop_reason": stop, "stop_sequence": None},
                            "usage": {"output_tokens": 5}}
    yield "message_stop", {"type": "message_stop"}


def assemble(p, model):
    if p[0] == "text":
        content, stop = [{"type": "text", "text": p[1]}], "end_turn"
    else:
        content = [{"type": "tool_use", "id": "toolu_" + uuid.uuid4().hex[:24], "name": p[1], "input": p[2]}]
        stop = "tool_use"
    return {"id": "msg_" + uuid.uuid4().hex[:24], "type": "message", "role": "assistant", "model": model,
            "content": content, "stop_reason": stop, "stop_sequence": None, "usage": {"input_tokens": 10, "output_tokens": 5}}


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
        if self.command != "HEAD":
            self.wfile.write(data)

    def _handle(self):
        raw = self.rfile.read(int(self.headers.get("content-length") or 0))
        cenc = (self.headers.get("content-encoding") or "").lower()
        undecodable = False
        try:
            if cenc == "gzip":
                raw = gzip.decompress(raw)
            elif cenc == "deflate":
                raw = zlib.decompress(raw)
            elif cenc:
                undecodable = True
            body = json.loads(raw) if raw and not undecodable else {}
        except Exception:
            body, undecodable = {}, True
        seg = self.path.split("?")[0].strip("/").split("/")
        scn = seg[0] if re.fullmatch(r"k\d", seg[0]) else "-"
        api = "/" + "/".join(seg[1:] if scn != "-" else seg)
        rec = {"scenario": scn, "method": self.command, "path": api, "body_bytes": len(raw), "undecodable": undecodable,
               "raw_secret_seen": seen(raw, SECRET), "raw_email_seen": seen(raw, EMAIL),
               "placeholders": sorted(set(m.group() for m in PH.finditer(raw.decode("utf-8", "replace"))))}
        p = None
        if self.command == "POST" and api == "/v1/messages":
            rec.update(summarize(body, raw))
            p = plan(scn, body, raw)
            rec["reply"] = {"kind": p[0], "name": p[1] if p[0] == "tool" else None, "n_deltas": len(deltas(p))}
        with lock, open(LOG, "a") as f:
            f.write(json.dumps(rec) + "\n")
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
    global SECRET, EMAIL
    SECRET, EMAIL = "ghp_Ab3dEf", "smoke.x@corp-internal.io"
    b = {"messages": [{"role": "user", "content": "t [[SECRET_ABCDEFGHIJ]] e [[EMAIL_KLMNOPQRST]]"}], "tools": [{"name": "Write"}]}
    raw = json.dumps(b).encode()
    assert not seen(raw, SECRET) and not seen(raw, EMAIL)
    assert seen(base64.b64encode(b"xx" + SECRET.encode() + b"yy"), SECRET)  # leak in another alignment is caught
    assert seen(json.dumps({"a": EMAIL}).encode(), EMAIL)
    p = plan("k1", b, raw)
    assert "".join(deltas(p)) == p[1] and len(deltas(p)) >= 4
    assert not any(x.startswith("]]") or x.endswith("[[SECRET") for x in deltas(p)[:1])
    assert plan("k2", b, raw)[1] == "Write"
    b["messages"].append({"role": "user", "content": [{"type": "tool_result", "content": "x"}]})
    assert plan("k2", b, raw) == ("text", "DONE", [])


if __name__ == "__main__":
    demo()
    SECRET, EMAIL = os.environ.get("SMOKE_SECRET", ""), os.environ.get("SMOKE_EMAIL", "")
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
