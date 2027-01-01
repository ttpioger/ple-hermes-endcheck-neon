"""Local pass-through to OpenRouter for Gemini 4 Neon (flex tier only), version 2.

Version 1 (passthrough.py) passes `reasoning_details`, the encrypted reasoning
that Gemini needs back with each tool call. Version 2 also gives it in Google's
OpenAI-compatible form, `extra_content.google.thought_signature` on the first
tool call (or on the message of a text turn), and turns it back on the way in.
Harnesses that only know Google's form (Hermes) then keep the reasoning too.
Logs numbers only, never content.
"""
import base64, binascii, hmac, http.client, json, os, threading, time, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KEY, LOCAL = os.environ["OPENROUTER_API_KEY"], os.environ["MODEL_PROXY_KEY"]
UP = urllib.parse.urlsplit(os.environ.get("PROXY_UPSTREAM", "https://openrouter.ai/api/v1"))
PORT = int(os.environ.get("PROXY_PORT", "4011"))
HOST = os.environ.get("PROXY_HOST", "172.17.0.1")
MODEL = "google/gemini-4-neon"
ROUTE = {"order": ["google-ai-studio/flex"], "allow_fallbacks": False}
MAX_USD = float(os.environ.get("PROXY_MAX_USD", "14.5"))  # spending limit of this process, in USD
MARK = "ORD1:"
total, lock = [0.0], threading.Lock()


def pack(details):
    return {"google": {"thought_signature": MARK + base64.b64encode(json.dumps(details).encode()).decode()}}


def unpack(extra):
    if not isinstance(extra, dict):
        return None
    google = extra.get("google")
    holder = google if isinstance(google, dict) else extra
    sig = holder.get("thought_signature")
    if isinstance(sig, str) and sig.startswith(MARK):
        try:
            return json.loads(base64.b64decode(sig[len(MARK):]))
        except (ValueError, binascii.Error):
            return None
    return None


def inbound(req):
    """Messages from the harness: Google's form back to `reasoning_details`."""
    for m in req.get("messages", []):
        if m.get("role") != "assistant":
            continue
        found = unpack(m.pop("extra_content", None))
        for call in m.get("tool_calls") or []:
            found = unpack(call.pop("extra_content", None)) or found
        if not m.get("reasoning_details") and found:
            m["reasoning_details"] = found
        if m.get("reasoning_details"):
            m.pop("reasoning_content", None)  # the same text twice


def add_signature(delta, details, calls):
    if not details or not any(d.get("type") == "reasoning.encrypted" for d in details):
        return
    if calls:
        target = min(calls)
        packed = pack(details)
        for existing in delta.get("tool_calls") or []:
            if existing.get("index", 0) == target:
                existing["extra_content"] = packed
                return
        delta.setdefault("tool_calls", []).append({"index": target, "extra_content": packed})
    else:
        delta["extra_content"] = pack(details)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def answer(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        if hmac.compare_digest(self.headers.get("Authorization", ""), "Bearer " + LOCAL):
            return True
        self.answer(401, {"error": {"message": "wrong key"}})
        return False

    def do_GET(self):
        if self.path.startswith("/health"):
            return self.answer(200, "ok")
        if self.allowed():
            self.answer(200, {"object": "list", "data": [{"id": "gemini-4-neon", "object": "model"}]})

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length < 0:
                raise ValueError("negative Content-Length")
            body = self.rfile.read(length)
        except ValueError:
            return self.answer(400, {"error": {"message": "invalid Content-Length"}})
        if not self.allowed():
            return
        if not self.path.endswith("/chat/completions"):
            return self.answer(404, {"error": {"message": "only chat/completions"}})
        with lock:
            over_limit = total[0] >= MAX_USD
        if over_limit:
            return self.answer(402, {"error": {"message": "local cost limit reached"}})
        try:
            req = json.loads(body)
        except ValueError:
            return self.answer(400, {"error": {"message": "invalid JSON body"}})
        if not isinstance(req, dict):
            return self.answer(400, {"error": {"message": "JSON body must be an object"}})
        req.update(model=MODEL, provider=ROUTE)
        inbound(req)
        start, usage, status = time.time(), {}, 0
        conn = http.client.HTTPSConnection if UP.scheme == "https" else http.client.HTTPConnection
        up = conn(UP.netloc, timeout=900)
        try:
            up.request("POST", UP.path + "/chat/completions", json.dumps(req),
                       {"Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
            r = up.getresponse()
            status = r.status
            if not req.get("stream") or status != 200:
                data = r.read()
                if status == 200:
                    whole = json.loads(data)
                    usage = whole.get("usage") or {}
                    for choice in whole.get("choices", []):
                        m = choice.get("message") or {}
                        calls = {i: 1 for i, _ in enumerate(m.get("tool_calls") or [])}
                        extra = {}
                        add_signature(extra, m.get("reasoning_details"), calls)
                        if extra.get("extra_content"):
                            m["extra_content"] = extra["extra_content"]
                        for piece in extra.get("tool_calls", []):
                            m["tool_calls"][piece["index"]]["extra_content"] = piece["extra_content"]
                    data = json.dumps(whole).encode()
                self.send_response(status)
                self.send_header("Content-Type", r.getheader("Content-Type", "application/json"))
                if r.getheader("Retry-After"):
                    self.send_header("Retry-After", r.getheader("Retry-After"))
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            self.send_response(200)
            self.send_header("Content-Type", r.getheader("Content-Type", "text/event-stream"))
            self.send_header("Connection", "close")
            self.end_headers()
            details, calls, signed = [], set(), False
            while line := r.readline():
                if line.startswith(b"data:"):
                    payload = line[5:].lstrip()
                    if payload.startswith(b"{"):
                        try:
                            event = json.loads(payload)
                        except ValueError:
                            event = None
                        if event is not None:
                            usage = event.get("usage") or usage
                            for choice in event.get("choices") or []:
                                delta = choice.get("delta") or {}
                                details += delta.get("reasoning_details") or []
                                calls |= {c.get("index", 0) for c in delta.get("tool_calls") or []}
                                if choice.get("finish_reason") and not signed:
                                    signed = True
                                    add_signature(delta, details, calls)
                                    choice["delta"] = delta
                                    line = b"data: " + json.dumps(event).encode() + b"\n"
                self.wfile.write(line)
                self.wfile.flush()
        except Exception as exc:  # the client sees a cut stream and tries again
            print("error", type(exc).__name__, flush=True)
            if not status:
                self.answer(502, {"error": {"message": "upstream not reachable"}})
        finally:
            up.close()
            self.close_connection = True
            with lock:
                total[0] += usage.get("cost") or 0
                d = usage.get("prompt_tokens_details") or {}
                print(time.strftime("%H:%M:%S"), status, f"{time.time() - start:.1f}s", "in", usage.get("prompt_tokens"),
                      "cached", d.get("cached_tokens"), "out", usage.get("completion_tokens"), "usd", usage.get("cost"),
                      "sum", round(total[0], 4), "effort", req.get("reasoning_effort"),
                      "think", (usage.get("completion_tokens_details") or {}).get("reasoning_tokens"), flush=True)


if __name__ == "__main__":
    print("listening", PORT, "limit", MAX_USD, flush=True)
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
