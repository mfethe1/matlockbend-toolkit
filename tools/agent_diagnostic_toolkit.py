#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import socket
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path.home() / ".openclaw"
LOG_DIR = ROOT / "logs"
CRON_DIR = ROOT / "cron"
RUNS_DIR = CRON_DIR / "runs"
JOBS_FILE = CRON_DIR / "jobs.json"
STATE_FILE = Path("/Users/mfethe/openclaw-shared/workspace/artifacts/diagnostics/alert_state.json")


def now_ms() -> int:
    return int(dt.datetime.now(dt.timezone.utc).timestamp() * 1000)


def iso(ts_ms: int) -> str:
    return dt.datetime.fromtimestamp(ts_ms / 1000, tz=dt.timezone.utc).isoformat()


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2), encoding="utf-8")


def _tail(path: Path, n: int = 2000) -> list[str]:
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    return lines[-n:]


def _process_running() -> bool:
    try:
        out = subprocess.check_output(["pgrep", "-fl", "openclaw|gateway|node"], text=True)
        return bool(out.strip())
    except Exception:
        return False


def _port_reachable(port: int, host: str = "127.0.0.1", timeout: float = 1.5) -> bool:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect((host, port))
        return True
    except Exception:
        return False
    finally:
        s.close()


def _load_cron_events(hours: int = 6) -> list[dict[str, Any]]:
    cutoff = now_ms() - hours * 3600 * 1000
    events: list[dict[str, Any]] = []
    if not RUNS_DIR.exists():
        return events
    for f in RUNS_DIR.glob("*.jsonl"):
        for line in f.read_text(encoding="utf-8", errors="ignore").splitlines():
            try:
                obj = json.loads(line)
            except Exception:
                continue
            ts = int(obj.get("ts", 0) or 0)
            if ts >= cutoff:
                events.append(obj)
    return events


def _error_counts() -> dict[str, int]:
    patt = re.compile(r"\b(error|exception|failed|traceback)\b", re.I)
    out = {}
    for name in ["gateway.log", "gateway.err.log", "node.log", "node.err.log"]:
        lines = _tail(LOG_DIR / name, n=4000)
        out[name] = sum(1 for ln in lines if patt.search(ln))
    return out


def _structured_recent_errors(hours: int = 6) -> int:
    cutoff = now_ms() - hours * 3600 * 1000
    n = 0
    for f in [LOG_DIR / "config-audit.jsonl", LOG_DIR / "health.log"]:
        if not f.exists():
            continue
        for ln in f.read_text(encoding="utf-8", errors="ignore").splitlines():
            if '"error"' in ln.lower() or '"level":"error"' in ln.lower() or "failed" in ln.lower():
                # best effort timestamp parse
                m = re.search(r'"ts"\s*:\s*(\d+)', ln)
                ts = int(m.group(1)) if m else now_ms()
                if ts >= cutoff:
                    n += 1
    return n


def _llm_failure_rate(hours: int = 6) -> dict[str, Any]:
    ev = _load_cron_events(hours)
    finished = [e for e in ev if e.get("action") == "finished"]
    if not finished:
        return {"window_hours": hours, "total": 0, "errors": 0, "failure_rate": 0.0}
    errors = [e for e in finished if e.get("status") == "error"]
    return {
        "window_hours": hours,
        "total": len(finished),
        "errors": len(errors),
        "failure_rate": round(len(errors) / len(finished), 4),
    }


def _backoff_should_alert(fingerprint: str, failing: bool) -> tuple[bool, dict[str, Any]]:
    state = _read_json(STATE_FILE, {})
    ent = state.get(fingerprint, {"fail_count": 0, "next_alert_at": 0})
    now = now_ms()
    if not failing:
        state[fingerprint] = {"fail_count": 0, "next_alert_at": 0}
        _write_json(STATE_FILE, state)
        return False, state[fingerprint]

    fail_count = int(ent.get("fail_count", 0)) + 1
    backoff_min = min(480, 15 * (2 ** max(0, fail_count - 1)))
    next_alert_at = int(ent.get("next_alert_at", 0))
    should = now >= next_alert_at
    if should:
        next_alert_at = now + backoff_min * 60 * 1000
    state[fingerprint] = {"fail_count": fail_count, "next_alert_at": next_alert_at}
    _write_json(STATE_FILE, state)
    return should, state[fingerprint]


def health_check(port: int, window_hours: int) -> dict[str, Any]:
    running = _process_running()
    reachable = _port_reachable(port)
    llm = _llm_failure_rate(window_hours)
    structured_err = _structured_recent_errors(window_hours)
    log_errs = _error_counts()

    failed_checks = []
    if not running:
        failed_checks.append("gateway_process_not_running")
    if not reachable:
        failed_checks.append(f"port_{port}_not_reachable")
    if llm["failure_rate"] >= 0.2 and llm["total"] >= 5:
        failed_checks.append("high_llm_failure_rate")
    if structured_err > 0:
        failed_checks.append("structured_errors_detected")
    if (log_errs.get("gateway.err.log", 0) + log_errs.get("node.err.log", 0)) > 0:
        failed_checks.append("error_log_activity_detected")

    status = "PASS" if not failed_checks else "FAIL"
    fp = f"health:{'|'.join(sorted(failed_checks)) or 'ok'}"
    should_alert, backoff = _backoff_should_alert(fp, status == "FAIL")

    return {
        "status": status,
        "failed_checks": failed_checks,
        "details": {
            "process_running": running,
            "port_reachable": reachable,
            "llm_failure_rate": llm,
            "structured_recent_errors": structured_err,
            "error_log_counts": log_errs,
        },
        "alert": {"should_alert": should_alert, "backoff_state": backoff},
    }


def cron_query(job: str, status: str, start: str, end: str, limit: int) -> list[dict[str, Any]]:
    start_ms = int(dt.datetime.fromisoformat(start).timestamp() * 1000) if start else 0
    end_ms = int(dt.datetime.fromisoformat(end).timestamp() * 1000) if end else 2**63 - 1
    out: list[dict[str, Any]] = []
    for e in _load_cron_events(hours=24 * 30):
        if e.get("action") != "finished":
            continue
        if job and e.get("jobId") != job:
            continue
        if status and e.get("status") != status:
            continue
        ts = int(e.get("ts", 0))
        if not (start_ms <= ts <= end_ms):
            continue
        out.append(e)
    out.sort(key=lambda x: x.get("ts", 0), reverse=True)
    return out[:limit]


def persistent_failures(window_hours: int, threshold: int) -> list[dict[str, Any]]:
    events = [e for e in _load_cron_events(window_hours) if e.get("action") == "finished" and e.get("status") == "error"]
    by_job: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for e in events:
        by_job[e.get("jobId", "unknown")].append(e)
    out = []
    for job, arr in by_job.items():
        if len(arr) >= threshold:
            out.append({"job": job, "failures": len(arr), "window_hours": window_hours, "latest": iso(max(int(x.get("ts", 0)) for x in arr))})
    out.sort(key=lambda x: x["failures"], reverse=True)
    return out


def clean_stale_running(max_running_hours: int = 2, apply: bool = False) -> dict[str, Any]:
    jobs = _read_json(JOBS_FILE, {"jobs": []})
    now = now_ms()
    stale = []
    for j in jobs.get("jobs", []):
        state = j.get("state", {})
        if state.get("lastRunStatus") == "running":
            last = int(state.get("lastRunAtMs", 0) or 0)
            if last and now - last > max_running_hours * 3600 * 1000:
                stale.append({"id": j.get("id"), "name": j.get("name"), "lastRunAtMs": last})
                if apply:
                    state["lastRunStatus"] = "error"
                    state["lastStatus"] = "error"
                    state["consecutiveErrors"] = int(state.get("consecutiveErrors", 0)) + 1
                    state["lastError"] = f"Auto-marked stale running >{max_running_hours}h"
                    j["state"] = state
    if apply and stale:
        backup = JOBS_FILE.with_suffix(".json.bak.staleclean")
        backup.write_text(json.dumps(jobs, indent=2), encoding="utf-8")
        JOBS_FILE.write_text(json.dumps(jobs, indent=2), encoding="utf-8")
    return {"stale_found": len(stale), "stale_jobs": stale, "applied": apply}


def unified_logs(event: str, level: str, contains: str, hours: int, limit: int, alias: str) -> list[dict[str, Any]]:
    if alias == "errors-last-hour":
        level = "error"
        hours = 1
    cutoff = now_ms() - hours * 3600 * 1000
    files = [LOG_DIR / "gateway.log", LOG_DIR / "gateway.err.log", LOG_DIR / "node.log", LOG_DIR / "node.err.log"]
    out = []
    for f in files:
        if not f.exists():
            continue
        for ln in f.read_text(encoding="utf-8", errors="ignore").splitlines()[-20000:]:
            l = ln.lower()
            if level and level.lower() not in l:
                continue
            if contains and contains.lower() not in l:
                continue
            if event and event.lower() not in l:
                continue
            ts = now_ms()
            m = re.search(r"(\d{4}-\d{2}-\d{2}[^\s]*)", ln)
            if m:
                try:
                    ts = int(dt.datetime.fromisoformat(m.group(1).replace("Z", "+00:00")).timestamp() * 1000)
                except Exception:
                    pass
            if ts < cutoff:
                continue
            out.append({"file": str(f), "line": ln})
    return out[-limit:]


def model_status() -> dict[str, Any]:
    cfg = _read_json(Path.home() / ".openclaw" / "openclaw.json", {})
    primary = cfg.get("agents", {}).get("defaults", {}).get("model", {}).get("primary")
    fallbacks = cfg.get("agents", {}).get("defaults", {}).get("model", {}).get("fallbacks", [])
    plugins = cfg.get("plugins", {}).get("entries", {})
    active_plugins = [k for k, v in plugins.items() if isinstance(v, dict) and v.get("enabled")]

    status_out = ""
    try:
        status_out = subprocess.check_output(["openclaw", "status", "--deep"], text=True, stderr=subprocess.STDOUT, timeout=20)
    except Exception as e:
        status_out = f"status_unavailable: {e}"

    latest_runs = _load_cron_events(hours=24)
    providers = Counter([e.get("provider") for e in latest_runs if e.get("provider")])
    models = Counter([e.get("model") for e in latest_runs if e.get("model")])

    return {
        "configured_primary": primary,
        "configured_fallbacks": fallbacks,
        "plugins_enabled": active_plugins,
        "recent_provider_counts": providers,
        "recent_model_counts": models,
        "status_snippet": status_out[:2000],
    }


def canary(expected_provider: str, expected_model_substr: str) -> dict[str, Any]:
    # Validate from recent run metadata (catches fallback/auth issues in practice)
    runs = [e for e in _load_cron_events(hours=6) if e.get("action") == "finished" and e.get("status") == "ok"]
    if not runs:
        return {"ok": False, "error": "No recent successful runs to validate"}
    latest = sorted(runs, key=lambda x: x.get("ts", 0), reverse=True)[0]
    provider = str(latest.get("provider", ""))
    model = str(latest.get("model", ""))
    ok = (expected_provider in provider) and (expected_model_substr.lower() in model.lower())
    return {
        "ok": ok,
        "expected_provider": expected_provider,
        "expected_model_substr": expected_model_substr,
        "observed_provider": provider,
        "observed_model": model,
        "run_ts": latest.get("ts"),
        "note": "Mismatch usually means auth/config issue triggered fallback provider/model." if not ok else "Canary passed.",
    }


def _dir_size(path: Path) -> int:
    if not path.exists():
        return 0
    total = 0
    for p in path.rglob("*"):
        if p.is_file():
            total += p.stat().st_size
    return total


def dashboard() -> dict[str, Any]:
    ev = _load_cron_events(hours=24)
    finished = [e for e in ev if e.get("action") == "finished"]
    ok = [e for e in finished if e.get("status") == "ok"]
    err = [e for e in finished if e.get("status") == "error"]

    input_tokens = 0
    output_tokens = 0
    for e in finished:
        u = e.get("usage") or {}
        input_tokens += int(u.get("input_tokens", 0) or 0)
        output_tokens += int(u.get("output_tokens", 0) or 0)

    return {
        "cron_reliability_24h": {
            "total_finished": len(finished),
            "ok": len(ok),
            "error": len(err),
            "failure_rate": round((len(err) / len(finished)), 4) if finished else 0,
        },
        "model_usage_24h": {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
            "estimated_cost": "n/a (provider pricing table not locally configured)",
        },
        "storage_sizes_bytes": {
            "openclaw_logs": _dir_size(LOG_DIR),
            "cron_runs": _dir_size(RUNS_DIR),
            "workspace_artifacts": _dir_size(Path("/Users/mfethe/openclaw-shared/workspace/artifacts")),
        },
        "api_call_proxy": {
            "cron_finished_events_24h": len(finished),
            "provider_counts": Counter([e.get("provider") for e in finished if e.get("provider")]),
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Agent Diagnostic Toolkit")
    sub = ap.add_subparsers(dest="cmd", required=True)

    hc = sub.add_parser("health-check")
    hc.add_argument("--port", type=int, default=18789)
    hc.add_argument("--window-hours", type=int, default=6)

    cq = sub.add_parser("cron-query")
    cq.add_argument("--job", default="")
    cq.add_argument("--status", default="")
    cq.add_argument("--start", default="")
    cq.add_argument("--end", default="")
    cq.add_argument("--limit", type=int, default=50)

    pf = sub.add_parser("cron-persistent-failures")
    pf.add_argument("--window-hours", type=int, default=6)
    pf.add_argument("--threshold", type=int, default=3)

    sc = sub.add_parser("cron-clean-stale")
    sc.add_argument("--max-running-hours", type=int, default=2)
    sc.add_argument("--apply", action="store_true")

    lv = sub.add_parser("logs")
    lv.add_argument("--event", default="")
    lv.add_argument("--level", default="")
    lv.add_argument("--contains", default="")
    lv.add_argument("--hours", type=int, default=1)
    lv.add_argument("--limit", type=int, default=200)
    lv.add_argument("--alias", default="")
    lv.add_argument("--json", action="store_true")

    sub.add_parser("model-status")

    cn = sub.add_parser("canary")
    cn.add_argument("--expected-provider", required=True)
    cn.add_argument("--expected-model", required=True)

    sub.add_parser("dashboard")

    args = ap.parse_args()

    if args.cmd == "health-check":
        out = health_check(args.port, args.window_hours)
    elif args.cmd == "cron-query":
        out = cron_query(args.job, args.status, args.start, args.end, args.limit)
    elif args.cmd == "cron-persistent-failures":
        out = persistent_failures(args.window_hours, args.threshold)
    elif args.cmd == "cron-clean-stale":
        out = clean_stale_running(args.max_running_hours, args.apply)
    elif args.cmd == "logs":
        out = unified_logs(args.event, args.level, args.contains, args.hours, args.limit, args.alias)
    elif args.cmd == "model-status":
        out = model_status()
    elif args.cmd == "canary":
        out = canary(args.expected_provider, args.expected_model)
    elif args.cmd == "dashboard":
        out = dashboard()
    else:
        out = {"error": "unknown command"}

    print(json.dumps(out, indent=2, default=lambda x: dict(x) if isinstance(x, Counter) else str(x)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
