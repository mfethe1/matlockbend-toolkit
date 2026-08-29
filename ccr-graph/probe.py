#!/usr/bin/env python3
"""CCR /v1/messages matrix probe — qtoken-only registry.
Tests: text, streaming order, tool_use, tool-result continuation,
5-sequential-tool turns, malformed-tool-call recovery.
Writes results to /tmp/ccr-matrix/results.json (append-safe)."""
import json, sqlite3, sys, time, urllib.request, urllib.error, os

BASE = "http://127.0.0.1:3456"
OUT_DIR = "/tmp/ccr-matrix"
os.makedirs(OUT_DIR, exist_ok=True)
RESULTS = os.path.join(OUT_DIR, "results.json")

def get_key():
    con = sqlite3.connect(os.path.expanduser("~/.claude-code-router/config.sqlite"))
    row = con.execute("SELECT encrypted_key FROM api_keys WHERE id='local-gateway'").fetchone()
    con.close()
    if not row:
        raise SystemExit("no local-gateway key in api_keys")
    return row[0]

KEY = get_key()

def post(model, messages, tools=None, stream=False, max_tokens=1024, timeout=240):
    body = {"model": model, "max_tokens": max_tokens, "messages": messages, "stream": stream}
    if tools:
        body["tools"] = tools
    req = urllib.request.Request(
        BASE + "/v1/messages",
        data=json.dumps(body).encode(),
        headers={
            "content-type": "application/json",
            "anthropic-version": "2023-06-01",
            "x-api-key": KEY,
            "authorization": f"Bearer {KEY}",
        },
        method="POST",
    )
    t0 = time.time()
    if not stream:
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read().decode()
                return {"ok": True, "status": r.status, "body": json.loads(raw) if raw.strip().startswith("{") else raw, "secs": round(time.time()-t0, 2)}
        except urllib.error.HTTPError as e:
            raw = e.read().decode()
            try: raw = json.loads(raw)
            except Exception: pass
            return {"ok": False, "status": e.code, "body": raw, "secs": round(time.time()-t0, 2)}
        except Exception as e:
            return {"ok": False, "status": None, "error": f"{type(e).__name__}: {e}", "secs": round(time.time()-t0, 2)}
    # streaming: parse SSE
    events, errs = [], []
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            if r.status != 200:
                return {"ok": False, "status": r.status, "body": r.read().decode()[:2000], "secs": round(time.time()-t0, 2)}
            buf = ""
            for line in r:
                buf += line.decode()
                while "\n\n" in buf:
                    chunk, buf = buf.split("\n\n", 1)
                    ev = {"type": None, "data": None}
                    for cl in chunk.splitlines():
                        if cl.startswith("event:"): ev["type"] = cl[6:].strip()
                        elif cl.startswith("data:"): ev["data"] = cl[5:].strip()
                    events.append(ev)
    except Exception as e:
        errs.append(f"{type(e).__name__}: {e}")
    return {"ok": not errs, "status": 200, "events": events, "errors": errs, "secs": round(time.time()-t0, 2)}

CALC_TOOLS = [{
    "name": "calculator",
    "description": "Evaluate an arithmetic expression. Returns the numeric result.",
    "input_schema": {"type": "object", "properties": {"expression": {"type": "string", "description": "e.g. 2+2*5"}}, "required": ["expression"]},
}]

def summarize_body(b):
    """Extract content block types + text from an Anthropic-style response."""
    if not isinstance(b, dict):
        return {"types": [], "text": str(b)[:300], "tool_uses": []}
    types, text, tus = [], "", []
    for blk in b.get("content", []):
        t = blk.get("type")
        types.append(t)
        if t == "text": text += blk.get("text", "")
        elif t == "tool_use": tus.append({"name": blk.get("name"), "input": blk.get("input")})
    return {"types": types, "text": text[:400], "tool_uses": tus,
            "stop_reason": b.get("stop_reason"), "usage": b.get("usage")}

def run(model):
    r = {"model": model, "tests": {}}

    # T1: plain text, non-streaming
    out = post(model, [{"role": "user", "content": "Reply with exactly the word READY and nothing else."}], max_tokens=64)
    r["tests"]["text"] = {"http": out.get("status"), "secs": out["secs"],
                          "detail": summarize_body(out["body"]) if out["ok"] else out.get("body") or out.get("error")}

    # T2: streaming — verify event order
    out = post(model, [{"role": "user", "content": "Count from 1 to 5, one number per line."}], stream=True, max_tokens=128)
    if out["ok"]:
        order = [e["type"] for e in out["events"] if e["type"]]
        types_seen = []
        for t in order:
            if t not in types_seen: types_seen.append(t)
        delta_n = sum(1 for e in out["events"] if e["type"] == "content_block_delta")
        first = order[0] if order else None
        last = order[-1] if order else None
        ok = (first == "message_start" and last == "message_stop" and delta_n > 0)
        r["tests"]["streaming_order"] = {"pass": ok, "secs": out["secs"],
            "detail": {"unique_event_types": types_seen, "delta_count": delta_n, "first": first, "last": last}}
    else:
        r["tests"]["streaming_order"] = {"pass": False, "detail": out.get("errors") or out.get("body")}

    # T3: tool_use — model must request calculator(17*23)
    out = post(model, [{"role": "user", "content": "Use the calculator tool to compute 17*23. Do not answer yourself; call the tool."}], tools=CALC_TOOLS, max_tokens=512)
    t3 = {"http": out.get("status"), "secs": out["secs"]}
    if out["ok"]:
        s = summarize_body(out["body"])
        t3["detail"] = s
        t3["pass"] = any(tu["name"] == "calculator" for tu in s["tool_uses"]) and out["body"].get("stop_reason") == "tool_use"
    else:
        t3["detail"] = out.get("body") or out.get("error"); t3["pass"] = False
    r["tests"]["tool_use"] = t3

    # T4: tool-result continuation — feed calculator result back, expect 391 in final text
    if out["ok"] and t3.get("pass"):
        resp = out["body"]
        msgs = [
            {"role": "user", "content": "Use the calculator tool to compute 17*23. Do not answer yourself; call the tool."},
            {"role": "assistant", "content": resp["content"]},
            {"role": "user", "content": [{"type": "tool_result", "tool_use_id": [b for b in resp["content"] if b.get("type")=="tool_use"][0]["id"], "content": "391"}]},
        ]
        out2 = post(model, msgs, tools=CALC_TOOLS, max_tokens=256)
        t4 = {"http": out2.get("status"), "secs": out2["secs"]}
        if out2["ok"]:
            s2 = summarize_body(out2["body"])
            t4["detail"] = s2
            t4["pass"] = "391" in s2["text"]
        else:
            t4["detail"] = out2.get("body") or out2.get("error"); t4["pass"] = False
        r["tests"]["tool_result_continuation"] = t4
    else:
        r["tests"]["tool_result_continuation"] = {"pass": False, "detail": "skipped: tool_use failed"}

    # T5: 5 sequential tool calls (multi-turn loop with calculator)
    seq_ok, seq_log = True, []
    exprs = [("2+3", "5"), ("5*7", "35"), ("35-11", "24"), ("24/4", "6"), ("6**3", "216")]
    msgs = [{"role": "user", "content": "We will do a chain of calculator calls. Always use the calculator tool for each expression I give. Never compute mentally."}]
    for expr, expect in exprs:
        msgs.append({"role": "user", "content": f"Now compute: {expr}"})
        out = post(model, msgs, tools=CALC_TOOLS, max_tokens=512)
        if not out["ok"]:
            seq_ok = False; seq_log.append(f"{expr}: HTTP fail {out.get('status')}")
            break
        b = out["body"]
        tu = [x for x in b.get("content", []) if x.get("type") == "tool_use"]
        if not tu:
            # model answered in text instead of calling tool
            s = summarize_body(b)
            seq_ok = False; seq_log.append(f"{expr}: no tool_use, text={s['text'][:80]}")
            break
        seq_log.append(f"{expr}: called calculator({json.dumps(tu[0].get('input'))})")
        msgs.append({"role": "assistant", "content": b.get("content")})
        msgs.append({"role": "user", "content": [{"type": "tool_result", "tool_use_id": tu[0]["id"], "content": expect}]})
    r["tests"]["sequential_tools_5"] = {"pass": seq_ok, "turns": len(seq_log), "detail": seq_log}

    # T6: malformed tool call recovery — we send a tool_result with a bogus tool_use_id
    msgs = [
        {"role": "user", "content": "What is 2+2? You may use the calculator tool."},
        {"role": "assistant", "content": [{"type": "tool_use", "id": "toolu_bogus_123", "name": "calculator", "input": {"expression": "2+2"}}]},
        {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "toolu_DOES_NOT_MATCH", "content": "4"}]},
    ]
    out = post(model, msgs, tools=CALC_TOOLS, max_tokens=256)
    t6 = {"http": out.get("status"), "secs": out["secs"]}
    if out["ok"]:
        s = summarize_body(out["body"])
        t6["detail"] = s
        t6["pass"] = True  # any sane completion = recovered; HTTP 400 = endpoint rejects (also fine, but not 'recovery')
    else:
        t6["detail"] = out.get("body") or out.get("error")
        t6["pass"] = False
        t6["note"] = "endpoint rejected malformed continuation"
    r["tests"]["malformed_tool_recovery"] = t6

    return r

def main():
    models = ["qtoken,qwen3.8-max", "qtoken,deepseek-v4-pro-0813"]
    if len(sys.argv) > 1:
        models = sys.argv[1:]
    all_results = []
    if os.path.exists(RESULTS):
        try: all_results = json.load(open(RESULTS))
        except Exception: all_results = []
    for m in models:
        print(f"=== {m} ===", flush=True)
        res = run(m)
        print(json.dumps(res["tests"], indent=1, default=str)[:3000], flush=True)
        all_results = [r for r in all_results if r.get("model") != m]
        all_results.append(res)
        json.dump(all_results, open(RESULTS, "w"), indent=1, default=str)
    print("DONE", flush=True)

if __name__ == "__main__":
    main()
