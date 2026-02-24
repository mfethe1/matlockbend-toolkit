#!/usr/bin/env python3
"""Guardian health check for cron + memU + backend + gateway logs.

Fails fast (non-zero exit) when critical checks fail.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen
from urllib.error import URLError, HTTPError

ROOT = Path(__file__).resolve().parents[1]
GATEWAY_ERR_LOG = Path.home() / ".openclaw" / "logs" / "gateway.err.log"
READY_URL = "https://api-production-86f5.up.railway.app/ready"
STATE_PATH = ROOT / "memory" / "lenny_guard_state.json"


def run_json(cmd: list[str], cwd: Path | None = None) -> dict:
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\n{proc.stderr.strip()}")
    out = proc.stdout
    start = out.find("{")
    if start < 0:
        raise RuntimeError(f"No JSON output from {' '.join(cmd)}")
    return json.loads(out[start:])


def check_cron(overdue_grace_minutes: int = 20) -> list[str]:
    data = run_json(["cron", "list", "--json"])
    now_ms = int(time.time() * 1000)
    failures: list[str] = []
    for job in data.get("jobs", []):
        state = job.get("state", {})
        name = job.get("name", job.get("id", "unknown"))
        errors = int(state.get("consecutiveErrors", 0) or 0)
        if errors > 0:
            failures.append(f"cron:{name}:consecutiveErrors={errors}")

        if not job.get("enabled", True):
            continue

        # Stale means scheduler expected this job to run already and it is overdue,
        # not simply that the last run was hours/days ago for low-frequency jobs.
        next_run = state.get("nextRunAtMs")
        running_at = state.get("runningAtMs")
        if isinstance(next_run, int) and not isinstance(running_at, int):
            overdue_min = (now_ms - next_run) / 60000
            if overdue_min > overdue_grace_minutes:
                failures.append(f"cron:{name}:overdue={overdue_min:.0f}m")
    return failures


def _load_state() -> dict:
    if not STATE_PATH.exists():
        return {}
    try:
        return json.loads(STATE_PATH.read_text())
    except Exception:
        return {}


def _save_state(data: dict) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(data, indent=2) + "\n")


def check_ready(worker_degraded_fail_after: int = 12) -> tuple[list[str], list[str]]:
    try:
        with urlopen(READY_URL, timeout=15) as resp:
            body = resp.read().decode("utf-8", errors="replace")
        data = json.loads(body)
    except HTTPError as e:
        return [f"ready:http_{e.code}"], []
    except (URLError, TimeoutError, json.JSONDecodeError) as e:
        return [f"ready:unreachable:{type(e).__name__}"], []
    failures: list[str] = []
    warnings: list[str] = []
    if data.get("status") != "ready":
        failures.append("ready:status_not_ready")
    checks = data.get("checks", {})
    for dep in ("database", "redis", "jira"):
        if checks.get(dep) != "healthy":
            failures.append(f"ready:{dep}={checks.get(dep)}")

    state = _load_state()
    worker_state = checks.get("worker")
    streak = int(state.get("worker_degraded_streak", 0) or 0)
    if worker_state == "degraded":
        streak += 1
        warnings.append(f"ready:worker=degraded(streak={streak})")
    else:
        streak = 0
    if streak >= worker_degraded_fail_after:
        failures.append(f"ready:worker_persistently_degraded(streak={streak})")
    state["worker_degraded_streak"] = streak
    state["last_ready_checks"] = checks
    state["last_checked_at"] = datetime.now(timezone.utc).isoformat()
    _save_state(state)

    return failures, warnings


def check_memu(max_attempts: int = 3) -> tuple[list[str], list[str]]:
    failures: list[str] = []
    warnings: list[str] = []

    for attempt in range(1, max_attempts + 1):
        env = dict(**subprocess.os.environ)
        env["MEMU_DIAG_SKIP_ADD"] = "0"
        proc = subprocess.run(
            [sys.executable, str(ROOT / "tools" / "memu_auth_diagnostics.py")],
            capture_output=True,
            text=True,
            env=env,
            cwd=str(ROOT),
        )
        if proc.returncode != 0:
            failures = ["memu:diag_failed"]
            continue

        data = json.loads(proc.stdout)

        codes = {r.get("endpoint"): r.get("code") for r in data.get("results", []) if not r.get("skipped")}
        snippets = {r.get("endpoint"): (r.get("snippet") or "") for r in data.get("results", []) if not r.get("skipped")}
        rate_limited = bool(data.get("rate_limited_hits", 0))

        # Known production regression: /search-text can throw asyncpg type inference
        # error while /search and /add remain healthy. Treat as degraded, not hard-fail,
        # so the guardian catches true outages without flapping on this known issue.
        st_code = codes.get("search-text")
        st_snippet = (snippets.get("search-text") or "").lower()
        known_search_text_regression = (
            st_code == 500
            and "indeterminatedatatypeerror" in st_snippet
            and codes.get("search") == 200
            and codes.get("add") in (200, 201)
        )

        failures = []
        for endpoint in ("search", "search-text", "add"):
            code = codes.get(endpoint)
            if code in (200, 201):
                continue
            if endpoint == "search-text" and known_search_text_regression:
                warnings.append("memu:search-text=known_sql_type_regression_degraded")
                continue
            if code == 429 and rate_limited and attempt < max_attempts:
                failures.append(f"memu:{endpoint}=429_retrying")
            elif code == 429 and rate_limited:
                warnings.append(f"memu:{endpoint}=429_rate_limited")
            else:
                failures.append(f"memu:{endpoint}={code}")

        # If diagnostics reports !ok solely due to known search-text regression,
        # do not fail the whole guardian run.
        if not data.get("ok") and not known_search_text_regression:
            failures.append("memu:ok_false")

        if not failures or all(x.endswith("_retrying") for x in failures):
            if not failures:
                return [], warnings
            time.sleep(1.5 * attempt)
            continue
        return failures, warnings

    # Exhausted retries; convert retry markers into concrete failures.
    failures = [f.replace("_retrying", "") for f in failures]
    return failures, warnings


def scan_gateway_errors() -> tuple[list[str], list[str]]:
    """Return only *new* gateway signals since last check.

    - warnings: noisy/transient issues to watch
    - failures: actionable config/runtime breakages to fix now
    """
    if not GATEWAY_ERR_LOG.exists():
        return [], []

    state = _load_state()
    last_size = int(state.get("gateway_err_last_size", 0) or 0)
    current_size = GATEWAY_ERR_LOG.stat().st_size

    # Handle truncation/rotation by starting from beginning.
    start = 0 if current_size < last_size else last_size
    with GATEWAY_ERR_LOG.open("r", errors="ignore") as f:
        f.seek(start)
        new_text = f.read().lower()

    warning_markers = ["chat not found", "group chat was upgraded", "insufficient_quota"]
    failure_markers = ["config invalid", "invalid config at", "config reload skipped (invalid config)"]

    warnings = [f"gateway:{m}" for m in warning_markers if m in new_text]
    failures = [f"gateway:{m}" for m in failure_markers if m in new_text]

    state["gateway_err_last_size"] = current_size
    _save_state(state)
    return failures, warnings


def main() -> int:
    failures = []
    failures += check_cron()
    ready_failures, ready_warnings = check_ready()
    failures += ready_failures
    memu_failures, memu_warnings = check_memu()
    failures += memu_failures
    gateway_failures, gateway_warnings = scan_gateway_errors()
    failures += gateway_failures
    warnings = ready_warnings + memu_warnings + gateway_warnings

    payload = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "ok": len(failures) == 0,
        "failures": failures,
        "warnings": warnings,
    }
    print(json.dumps(payload, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
