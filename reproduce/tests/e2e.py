"""Offline test of the end check and the guards of this entry: the real hermes program, a scripted model in place of
Gemini, and a sandbox (bwrap) in place of the task container. No network, no paid call. Every case states what must happen.
usage: HV=<venv with hermes v0.22.2> $HV/bin/python reproduce/tests/e2e.py [case ...]      (see reproduce/README.md)"""
import asyncio, base64, json, os, pathlib, shutil, subprocess, sys, tempfile, threading, zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import websockets
ENTRY = pathlib.Path(os.environ.get("ENTRY") or pathlib.Path(__file__).resolve().parents[2])  # the root of this repository
HV = os.environ["HV"]; PORT = 4996; MODEL_PORT = 4997
INSTR = "Work in `/app`. Read limits.txt. Write your deliverable to `/app/output/submission.zip`. It holds plan.json and register.csv. One command per step."
REG = "requirement,value\\na,1\\nb,2\\nc,3\\n"; HELD = "requirement,value\\na,per clause\\nb,per clause\\nc,per clause\\nd,TBD\\n"
def zipcmd(plan, reg=REG): return (f"mkdir -p /app/output && cd /app/output && printf '%s' '{plan}' > plan.json && printf '{reg}' > register.csv"
                                   " && rm -f submission.zip && python3 -m zipfile -c submission.zip plan.json register.csv")
OK, CUT, NOPUMP = '{"flow": 2.0, "head": 9.0, "pump": 1}', '{"flow": 2.0,', '{"flow": 2.0, "head": 9.0}'
T = lambda c: ("terminal", {"command": c})
GOOD = [T(zipcmd(OK))]
# case: first / repair = tool calls of each session in order (then a text answer); want = checks on the outcome
C = {
 "clean": dict(want=dict(sessions=["first"], log="findings {}", rules=1)),
 "broken_json": dict(first=[T(zipcmd(CUT))], repair=GOOD, want=dict(sessions=["first", "repair"], log='findings {"unreadable": 2}', after=0, prefix=1, opens=1)),
 "placeholder": dict(first=[T(zipcmd(OK, HELD))], repair=GOOD, want=dict(sessions=["first", "repair"], log='findings {"placeholder": 2}', after=0, opens=1)),
 "template": dict(first=[T(zipcmd(NOPUMP))], repair=GOOD, want=dict(sessions=["first", "repair"], log='findings {"template": 2}', after=0, seen_note="pump")),
 "not_repaired": dict(first=[T(zipcmd(CUT))], repair=[T("echo nothing")], want=dict(sessions=["first", "repair"], after=2)),
 "repair_cap": dict(first=[T(zipcmd(CUT))], repair=[T(f"echo r{i}") for i in range(40)], want=dict(sessions=["first", "repair"], after=2, turns=("repair", 13))),
 "off": dict(env={"END_CHECK": "0"}, first=[T(zipcmd(CUT))], want=dict(sessions=["first"], nolog="end check")),
 "mcp": dict(mcp=1, first=[T(zipcmd(CUT))], want=dict(sessions=["first"], nolog="end check")),
 "scratch_ignored": dict(first=[T("printf '{bad' > /app/work.json; printf '' > /app/empty.csv"), T(zipcmd(OK))], want=dict(sessions=["first"], log="end check: 3 files opened, 1 templates, findings {}")),
 "short_time": dict(tlim=880, first=[T(zipcmd(CUT))], want=dict(sessions=["first"], nolog="end check")),
}
class Model:
    def __init__(s, case):
        s.case, s.n, s.reqs, s.seen = case, {}, [], []
        m = s
        class H(BaseHTTPRequestHandler):
            def log_message(h, *a): pass
            def send(h, code, body):
                h.send_response(code); h.send_header("Content-Type", "application/json"); h.send_header("Content-Length", str(len(body))); h.end_headers(); h.wfile.write(body)
            def do_GET(h): h.send(200, b'{"object":"list","data":[{"id":"gemini-4-neon","object":"model"}]}')
            def do_POST(h):
                raw = h.rfile.read(int(h.headers["Content-Length"])); q = json.loads(raw)
                if "messages" not in q: return h.send(404, b"{}")
                users = " ".join(str(x.get("content")) for x in q["messages"] if x["role"] == "user")
                who = "repair" if "a delivered file has a fault" in users else "first"
                k = m.n.get(who, 0); m.n[who] = k + 1; m.reqs.append((who, q)); m.seen += [str(x.get("content")) for x in q["messages"] if x["role"] == "tool"]
                steps = m.case.get(who, GOOD if who == "first" else []); act = steps[k] if k < len(steps) else None
                if "maximum number of tool" in str(q["messages"][-1].get("content")): act = None  # hermes's request for a summary at the turn limit
                if act == "HTTP400": return h.send(400, b'{"error":{"message":"bad request","code":400}}')
                delta = {"role": "assistant", "content": f"answer of {who}"}; fin = "stop"
                if act: delta = {"role": "assistant", "content": "", "tool_calls": [{"index": 0, "id": f"c_{who}{k}", "type": "function", "function": {"name": act[0], "arguments": json.dumps(act[1])}}]}; fin = "tool_calls"
                use = {"prompt_tokens": 1000, "completion_tokens": 50, "total_tokens": 1050}
                base = {"id": "g", "created": 1, "model": "gemini-4-neon"}
                if not q.get("stream"):
                    msg = {k2: v for k2, v in delta.items()}
                    return h.send(200, json.dumps({**base, "object": "chat.completion", "choices": [{"index": 0, "message": msg, "finish_reason": fin}], "usage": use}).encode())
                h.send_response(200); h.send_header("Content-Type", "text/event-stream"); h.end_headers()
                for d, f in ((delta, None), ({}, fin)):
                    h.wfile.write(b"data: " + json.dumps({**base, "object": "chat.completion.chunk", "choices": [{"index": 0, "delta": d, "finish_reason": f}], **({"usage": use} if f else {})}).encode() + b"\n\n")
                h.wfile.write(b"data: [DONE]\n\n")
        ThreadingHTTPServer.allow_reuse_address = True
        s.srv = ThreadingHTTPServer(("127.0.0.1", MODEL_PORT), H); threading.Thread(target=s.srv.serve_forever, daemon=True).start()
async def run(name, case):
    top = pathlib.Path(tempfile.mkdtemp(prefix=f"e2e_{name}_")); W, TMP = top / "app", top / "tmp"; W.mkdir(); TMP.mkdir()
    (W / "limits.txt").write_text("1. flow at most 3\n"); (W / "templates").mkdir(); (W / "templates" / "plan.json").write_text('{"flow": 0, "head": 0, "pump": 0}'); entry = top / "entry"
    for f in (W / "limits.txt", W / "templates" / "plan.json"): os.utime(f, (1.7e9, 1.7e9))  # input files are old, as in a task image
    shutil.copytree(ENTRY, entry, ignore=shutil.ignore_patterns(".git", "__pycache__", "artifacts", "reproduce")); await asyncio.sleep(2.2)  # the input files are older than the start
    def sh(c, t):
        try:
            p = subprocess.run(["bwrap", "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin", "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib", "/lib64", "--ro-bind", "/etc", "/etc", "--dev", "/dev", "--proc", "/proc",
                                "--bind", str(TMP), "/tmp", "--bind", str(W), "/app", "--unshare-net", "--die-with-parent", "--chdir", "/app", "bash", "-c", c], capture_output=True, text=True, timeout=t)
            return p.returncode, p.stdout + p.stderr, False
        except subprocess.TimeoutExpired: return 124, "", True
    real = lambda p: TMP / p[5:] if p.startswith("/tmp/") else W / p.removeprefix("/app/")
    model = Model(case)
    env = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG")} | dict(PYTHONDONTWRITEBYTECODE="1", PORT=str(PORT), MODEL_NAME="gemini-4-neon", MODEL_BASE_URL=f"http://127.0.0.1:{MODEL_PORT}/v1", MODEL_API_KEY="loc", REASONING_EFFORT="high",
        SECOND_PASS="0", RESTART_ON_ERROR="1", RESTART_ON_EMPTY="1", RESTART_ON_MISSING="1", PASS_SNAPSHOT="0", VISION="1", FIRST_RULES="1", END_CHECK="1") | case.get("env", {})
    log = open(top / "serve.log", "wb")
    srv = subprocess.Popen([HV + "/bin/python", "-c", f"import sys; sys.path.insert(0,'.'); import serve,taskbridge; serve.HERMES='{HV}/bin/hermes'; taskbridge.run(serve.solve)"], cwd=entry, env=env, stdout=log, stderr=log)
    logs, final, kind = [], None, None
    try:
        for _ in range(80):
            try: ws = await websockets.connect(f"ws://127.0.0.1:{PORT}", max_size=2**24); break
            except OSError: await asyncio.sleep(.25)
        await ws.send(json.dumps({"type": "task", "protocol": 1, "session": "t", "instruction": INSTR, "workdir": "/app", "limits": {"agent_timeout_sec": case.get("tlim", 7200), "exec_timeout_sec": 60, "max_output_bytes": 100000, "max_write_bytes": 10000000},
            "mcp_servers": [{"name": "apps", "url": "http://127.0.0.1:8000/mcp/", "transport": "streamable-http"}] if case.get("mcp") else []}))
        async def answer(d):
            k = d["type"]; r = {}
            if k == "exec": code, text, late = await asyncio.to_thread(sh, d["command"], d.get("timeout_sec", 120)); r = {"exit_code": code, "output": text, "truncated": False, "timed_out": late}
            elif k == "read_file": f = real(d["path"]); r = {"ok": True, "content_b64": base64.b64encode(f.read_bytes()).decode(), "size": f.stat().st_size, "truncated": False} if f.is_file() else {"ok": False, "error": "missing"}
            elif k == "write_file":
                f = real(d["path"]); f.parent.mkdir(parents=True, exist_ok=True)
                with open(f, "ab" if d.get("append") else "wb") as g: g.write(base64.b64decode(d["content_b64"]))
                r = {"ok": True, "size": f.stat().st_size}
            elif k == "http": r = {"ok": True, "status": 200, "headers": {"content-type": "application/json"}, "body_b64": base64.b64encode(app(base64.b64decode(d["body_b64"]))).decode(), "truncated": False}
            await ws.send(json.dumps({"type": "result", "id": d["id"], **r}))
        async with asyncio.timeout(280):
            async for m in ws:
                d = json.loads(m)
                if d["type"] == "log": logs.append(d["text"])
                elif d["type"] in ("done", "error"): kind, final = d["type"], d.get("final_message"); break
                elif "id" in d: asyncio.create_task(answer(d))
    finally: srv.kill(); srv.wait(); model.srv.shutdown(); model.srv.server_close()
    w, bad = case["want"], []
    text = "\n".join(logs); elog = [l for l in logs if l.startswith("end check")]
    who = list(dict.fromkeys(x for x, _ in model.reqs))
    def need(ok, what): bad.append(what) if not ok else None
    need(kind == "done" and final == "answer of first", f"final {kind} {final!r}")
    if "sessions" in w: need(who == w["sessions"], f"sessions {who}")
    if "log" in w: need(w["log"] in text, f"log lacks {w['log']!r}")
    if "nolog" in w: need(w["nolog"] not in text, f"log has {w['nolog']!r}")
    if "after" in w: need(f"findings after {w['after']}" in text, f"no 'findings after {w['after']}'")
    if "turns" in w: need(model.n.get(w["turns"][0]) == w["turns"][1], f"calls {model.n}")
    first_user = str(model.reqs[0][1]["messages"][-1].get("content")) if model.reqs else ""
    if "rules" in w: need(("Work rules from the harness" in first_user) == (bool(w["rules"]) and (ENTRY / "first.md").exists()) and INSTR in first_user, "work rules in the first query")
    users = lambda q: [str(x.get("content")) for x in q["messages"] if x["role"] == "user"]
    if "seen_note" in w: need(any(w["seen_note"] in u for x, q in model.reqs if x == "repair" for u in users(q)), "the note lacks the detail")
    if "opens" in w:
        try: z = zipfile.ZipFile(W / "output/submission.zip"); json.loads(z.read("plan.json")); need(b"per clause" not in z.read("register.csv"), "placeholder stays")
        except Exception as e: need(False, f"zip {e!r}")
    if "prefix" in w and "repair" in who:
        a = [q for x, q in model.reqs if x == "first"][-1]; b = [q for x, q in model.reqs if x == "repair"][0]
        need(json.dumps(a["tools"]) == json.dumps(b["tools"]), "tools differ")
        for i in range(len(a["messages"])):
            if json.dumps(a["messages"][i]) != json.dumps(b["messages"][i]): need(False, f"message {i} differs"); break
    need(not any(INSTR[:20] in l or "pump" in l or "plan.json" in l for l in logs if l.startswith("end check")), "task content in the log")
    print(("PASS " if not bad else "FAIL ") + name, "| calls", model.n, "|", "; ".join(bad) or (elog[-1][:110] if elog else "no end check"), flush=True)
    if bad: print("   logs:", *logs[-12:], "| dir", top, sep="\n   ")
    else: shutil.rmtree(top)
    return not bad
def app(body):
    if not body: return b""
    q = json.loads(body); m = q.get("method")
    r = {"protocolVersion": q["params"]["protocolVersion"], "capabilities": {"tools": {}}, "serverInfo": {"name": "a", "version": "1"}} if m == "initialize" else {"tools": []} if m == "tools/list" else {}
    return json.dumps({"jsonrpc": "2.0", "id": q.get("id"), "result": r}).encode()
async def main():
    names = sys.argv[1:] or list(C); ok = 0
    for n in names: ok += await run(n, C[n])
    print(f"{ok} of {len(names)} pass"); return ok == len(names)
sys.exit(0 if asyncio.run(main()) else 1)
