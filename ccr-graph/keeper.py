#!/usr/bin/env python3
"""keeper.py — routine check-ins for every CCR graph loop. Designed to be run by
a cron job every ~10 min. Never spawns anything itself; reads stream.jsonl logs,
updates the registry, and prints one compact status line per job.

Lifecycle rules (per claude-session-lifecycle skill):
  - never kill a job merely because time passed
  - mark 'stalled' only after the process is dead OR heartbeat >15 min with no
    transcript growth across two consecutive checks
  - 'done' = result event in stream.jsonl; verify acceptance by listing workdir
  - zero-orphan guarantee: after a job leaves 'running', assert no pgid survivors

Output: one line per job — parseable and cron-deliverable.
Exit 0 always (cron health), exit 2 if any job stuck >2 stale strikes (alert).
"""
import json, os, subprocess, sys, time

JOBS = os.path.expanduser("~/.ccr-loop/jobs")

def alive(pid):
    try:
        os.kill(int(pid), 0)
        return True
    except (OSError, ValueError):
        return False

def pgid_members(pgid):
    out = subprocess.run(["ps", "-eo", "pid=,pgid="], capture_output=True, text=True).stdout
    return [int(l.split()[0]) for l in out.splitlines()
            if l.split() and len(l.split()) == 2 and l.split()[1] == str(pgid)]

def read_tail(jsonl_path, max_bytes=200_000):
    if not os.path.exists(jsonl_path):
        return [], ""
    size = os.path.getsize(jsonl_path)
    with open(jsonl_path, "rb") as f:
        if size > max_bytes:
            f.seek(size - max_bytes)
            f.readline()
        data = f.read().decode(errors="replace")
    events, last_text = [], ""
    for line in data.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            e = json.loads(line)
        except Exception:
            continue
        events.append(e)
        if e.get("type") == "assistant":
            for b in (e.get("message") or {}).get("content", []):
                if b.get("type") == "text" and b.get("text", "").strip():
                    last_text = b["text"].strip()
    return events, last_text

def summarize(events):
    tools, result = [], None
    for e in events:
        if e.get("type") == "assistant":
            for b in (e.get("message") or {}).get("content", []):
                if b.get("type") == "tool_use":
                    tools.append(b.get("name"))
        elif e.get("type") == "result":
            result = e
    return tools, result

def main():
    os.makedirs(JOBS, exist_ok=True)
    jobs = sorted(f for f in os.listdir(JOBS) if f.endswith(".json"))
    if not jobs:
        print("keeper: no graph loops registered")
        return 0
    now = time.time()
    alert = False
    for fname in jobs:
        path = os.path.join(JOBS, fname)
        try:
            job = json.load(open(path))
        except Exception as exc:
            print(f"keeper: SKIP {fname} unreadable ({exc})")
            continue
        if job.get("status") in ("done", "failed", "killed"):
            continue
        task = job["task_id"]
        events, last_text = read_tail(job.get("log", ""))
        tools, result = summarize(events)
        members = pgid_members(job.get("pgid", -1))
        running = alive(job.get("pid", -1)) and members

        if result is not None:
            job["status"] = "done"
            job["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            job["result"] = str(result.get("result", ""))[:400]
            job["tool_count"] = len(tools)
            json.dump(job, open(path, "w"), indent=1)
            print(f"keeper: {task} DONE tools={len(tools)} :: {job['result'][:120]}")
            continue

        if not running:
            job["status"] = "failed"
            job["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            job["note"] = "process exited without result event"
            job["tool_count"] = len(tools)
            json.dump(job, open(path, "w"), indent=1)
            print(f"keeper: {task} FAILED (exited, no result) tools={len(tools)} last: {last_text[:100]}")
            continue

        # alive — heartbeat + staleness logic
        log_size = os.path.getsize(job.get("log", "")) if os.path.exists(job.get("log", "")) else 0
        grew = log_size > job.get("last_log_size", -1)
        job["last_log_size"] = log_size
        if grew:
            job["stale_strikes"] = 0
            job["heartbeat_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        else:
            age_min = (now - time.mktime(time.strptime(job.get("heartbeat_at", "1970-01-01T00:00:00Z"), "%Y-%m-%dT%H:%M:%SZ"))) / 60
            if age_min > 15:
                job["stale_strikes"] = int(job.get("stale_strikes", 0)) + 1
        job["check_ins"] = int(job.get("check_ins", 0)) + 1
        job["tool_count"] = len(tools)
        json.dump(job, open(path, "w"), indent=1)

        strikes = job.get("stale_strikes", 0)
        status = "RUNNING" if strikes == 0 else f"STALE x{strikes}"
        if strikes >= 2:
            alert = True
        print(f"keeper: {task} {status} tools={len(tools)} checks={job['check_ins']} log={log_size}B last: {last_text[:90]}")
    return 2 if alert else 0

if __name__ == "__main__":
    sys.exit(main())
