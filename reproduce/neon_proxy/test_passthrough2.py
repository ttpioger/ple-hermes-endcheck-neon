"""Offline test of passthrough2.py (mock upstream, no paid call, standard library only).

Run: python3 reproduce/neon_proxy/test_passthrough2.py
"""
import base64
import http.client
import importlib.util
import json
import os
import pathlib
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PROXY_PATH = pathlib.Path(__file__).resolve().parent / "passthrough2.py"
DETAILS = [{"type": "reasoning.encrypted", "data": "sig-blob-123"}]


def _load_proxy(upstream_port, max_usd=0.5):
    os.environ["OPENROUTER_API_KEY"] = "test-up-key"
    os.environ["MODEL_PROXY_KEY"] = "test-local-key"
    os.environ["PROXY_UPSTREAM"] = f"http://127.0.0.1:{upstream_port}/api/v1"
    os.environ["PROXY_MAX_USD"] = str(max_usd)
    spec = importlib.util.spec_from_file_location("passthrough2", PROXY_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _make_upstream(seen):
    class Up(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            seen.append(body)
            if body.get("stream"):
                # Deliberately omit space after "data:" and include tool_calls + finish_reason in one chunk.
                chunks = [
                    {
                        "choices": [{
                            "delta": {
                                "reasoning_details": DETAILS,
                                "tool_calls": [{"index": 0, "id": "call_1", "function": {"name": "bash", "arguments": "{}"}}],
                            },
                            "finish_reason": "tool_calls",
                        }],
                    },
                    {
                        "choices": [],
                        "usage": {"prompt_tokens": 100, "completion_tokens": 20, "cost": 0.6,
                                  "prompt_tokens_details": {"cached_tokens": 50}},
                    },
                ]
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                for ch in chunks:
                    self.wfile.write(b"data:" + json.dumps(ch).encode() + b"\n\n")
                self.wfile.write(b"data:[DONE]\n\n")
                self.wfile.flush()
            else:
                out = {
                    "choices": [{
                        "message": {
                            "role": "assistant",
                            "content": None,
                            "reasoning_details": DETAILS,
                            "tool_calls": [{"id": "call_1", "type": "function", "function": {"name": "bash", "arguments": "{}"}}],
                        },
                        "finish_reason": "tool_calls",
                    }],
                    "usage": {"prompt_tokens": 10, "completion_tokens": 5, "cost": 0.01},
                }
                data = json.dumps(out).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

    return Up


def _post(port, path, raw_body, auth="Bearer test-local-key", headers=None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    hdrs = {"Authorization": auth, "Content-Type": "application/json", **(headers or {})}
    conn.request("POST", path, raw_body, hdrs)
    resp = conn.getresponse()
    data = resp.read()
    conn.close()
    return resp.status, data


def test_unit_helpers(mod):
    assert mod.unpack(None) is None
    assert mod.unpack("not-a-dict") is None
    assert mod.unpack({"google": {"thought_signature": "ORD1:%%%invalid%%%"}}) is None
    bad_json = "ORD1:" + base64.b64encode(b"{not json").decode()
    assert mod.unpack({"google": {"thought_signature": bad_json}}) is None

    packed = mod.pack(DETAILS)
    assert mod.unpack(packed) == DETAILS

    # Merging into existing tool_call delta instead of appending a duplicate index-0 entry.
    delta = {"tool_calls": [{"index": 0, "id": "c1", "function": {"name": "f"}}]}
    mod.add_signature(delta, DETAILS, {0})
    assert len(delta["tool_calls"]) == 1, delta["tool_calls"]
    assert delta["tool_calls"][0]["extra_content"] == packed

    # Corrupt ORD1 signature in inbound() must not raise and must be popped cleanly.
    req = {
        "messages": [{
            "role": "assistant",
            "content": "hi",
            "extra_content": {"google": {"thought_signature": "ORD1:bad!"}},
        }]
    }
    mod.inbound(req)
    assert "extra_content" not in req["messages"][0]
    assert "reasoning_details" not in req["messages"][0]


def test_end_to_end(mod, proxy_port, seen):
    # 1. Malformed JSON -> HTTP 400 (instead of dropped connection).
    st, _ = _post(proxy_port, "/v1/chat/completions", b"{broken")
    assert st == 400, st

    # 2. Non-object JSON -> HTTP 400.
    st, _ = _post(proxy_port, "/v1/chat/completions", b"[]")
    assert st == 400, st

    # 3. Invalid Content-Length -> HTTP 400.
    st, _ = _post(proxy_port, "/v1/chat/completions", b"{}", headers={"Content-Length": "-1"})
    assert st == 400, st

    # 4. Streaming SSE without space after "data:" must still inject thought_signature (no duplicate
    #    tool_call delta) AND track usage cost so the next request hits HTTP 402.
    st, raw = _post(proxy_port, "/v1/chat/completions", json.dumps({
        "stream": True,
        "messages": [{"role": "user", "content": "hi"}],
    }).encode())
    assert st == 200, st
    events = [
        json.loads(line[5:].lstrip())
        for line in raw.splitlines()
        if line.startswith(b"data:") and line[5:].lstrip().startswith(b"{")
    ]
    assert len(events) == 2, events
    tcs = events[0]["choices"][0]["delta"]["tool_calls"]
    assert len(tcs) == 1, tcs
    assert mod.unpack(tcs[0]["extra_content"]) == DETAILS

    # Upstream reported cost 0.6 > MAX_USD 0.5 -> next call must be rejected with 402.
    st, _ = _post(proxy_port, "/v1/chat/completions", json.dumps({
        "stream": False,
        "messages": [{"role": "user", "content": "again"}],
    }).encode())
    assert st == 402, st
    assert len(seen) == 1, len(seen)

    # 5. Reset cost and verify non-streaming round-trip + inbound unpack with corrupt signature.
    with mod.lock:
        mod.total[0] = 0.0
    st, raw = _post(proxy_port, "/v1/chat/completions", json.dumps({
        "stream": False,
        "messages": [
            {"role": "user", "content": "hi"},
            {"role": "assistant", "content": None, "tool_calls": [{
                "id": "call_1", "type": "function", "function": {"name": "bash", "arguments": "{}"},
                "extra_content": mod.pack(DETAILS),
            }]},
            {"role": "assistant", "content": "fallback", "extra_content": {"google": {"thought_signature": "ORD1:%%%"}}},
        ],
    }).encode())
    assert st == 200, st
    body = json.loads(raw)
    assert mod.unpack(body["choices"][0]["message"]["tool_calls"][0]["extra_content"]) == DETAILS
    assert seen[-1]["messages"][1]["reasoning_details"] == DETAILS
    assert "reasoning_details" not in seen[-1]["messages"][2]
    assert seen[-1]["model"] == mod.MODEL
    assert seen[-1]["provider"] == mod.ROUTE


def main():
    seen = []
    up = ThreadingHTTPServer(("127.0.0.1", 0), _make_upstream(seen))
    up_thread = threading.Thread(target=up.serve_forever, daemon=True)
    up_thread.start()
    mod = _load_proxy(up.server_address[1], max_usd=0.5)
    proxy = ThreadingHTTPServer(("127.0.0.1", 0), mod.Handler)
    proxy_thread = threading.Thread(target=proxy.serve_forever, daemon=True)
    proxy_thread.start()
    try:
        test_unit_helpers(mod)
        test_end_to_end(mod, proxy.server_address[1], seen)
        print("OK: all passthrough2 tests passed (unit + SSE no-space + signature merge + cost cap 402 + malformed 400 + round-trip).")
    finally:
        proxy.shutdown()
        proxy.server_close()
        up.shutdown()
        up.server_close()


if __name__ == "__main__":
    main()
