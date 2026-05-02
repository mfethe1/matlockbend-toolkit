#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path

WORKDIR = Path(__file__).resolve().parents[1]
MEMU_BASE = "https://api-production-86f5.up.railway.app/api/v1/memu"
READY_URL = "https://api-production-86f5.up.railway.app/ready"
STALE_FACTOR = 2.2  # stale when now-lastRun > 2.2x expected interval


def sh(cmd: list[str]) -> str:
    return subprocess.check_output(cmd, cwd=WORKDIR, text=True)


def load_memu_key() -> str:
    env_key = (os.getenv("MEMU_API_KEY") or os.getenv("MEMU_SHARED_SECRET") or "").strip()
    if env_key:
        return env_key
    for candidate in (
        Path.home() / ".openclaw" / "secrets" / "memu_api_key",
        WORKDIR / "secrets" / "memu.env",
        Path.home() / ".config" / "memu.env",
    ):
        try:
            if not candidate.exists():
                continue
            if candidate.name == "memu_api_key":
                value = candidate.read_text().strip()
                if value:
                    return value
                continue
            for line in candidate.read_text().splitlines():
                if line.startswith("MEMU_API_KEY=") or line.startswith("MEMU_SHARED_SECRET="):
                    _, value = line.split("=", 1)
                    value = value.strip().strip('"').strip("'")
                    if value:
                        return value
        except Exception:
            pass
    try:
        data = json.loads(sh(["railway", "variables", "--service", "api", "--json"]))
        return (data.get("MEMU_API_KEY") or data.get("MEMU_SHARED_SECRET") or "").strip()
    except Exception:
        return ""


def _request(req: urllib.request.Request, timeout: int = 20, max_attempts: int = 3) -> tuple[int, str]:
    last_code, last_body = 599, ""
    for attempt in range(max_attempts):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.status, resp.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            last_code, last_body = e.code, e.read().decode("utf-8")
            if e.code in (429, 500, 502, 503, 504) and attempt < max_attempts - 1:
                time.sleep(1.2 * (attempt + 1))
                continue
            return last_code, last_body
    return last_code, last_body


def http_post(url: str, body: dict, headers: dict | None = None) -> tuple[int, str]:
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST", headers={"content-type": "application/json", **(headers or {})})
    code, body_text = _request(req)
    return code, body_text[:220]


def memu_post_with_fallback(url: str, body: dict, key: str) -> tuple[int, str, str]:
    if not key:
        code, snippet = http_post(url, body, {})
        return code, snippet, "none"
    header_variants = [
        ("X-MemU-Key", {"X-MemU-Key": key}),
        ("X-API-Key", {"X-API-Key": key}),
        ("Authorization", {"Authorization": f"Bearer {key}"}),
    ]
    last_code, last_snippet, last_header = 599, "", "none"
    for header_name, hdr in header_variants:
        code, snippet = http_post(url, body, hdr)
        last_code, last_snippet, last_header = code, snippet, header_name
        if code in (200, 201):
            return code, snippet, header_name
        if code in (401, 403):
            continue
        return code, snippet, header_name
    return last_code, last_snippet, last_header


def http_get(url: str) -> tuple[int, str]:
    req = urllib.request.Request(url, method="GET")
    code, body_text = _request(req)
    return code, body_text


def _field_min_step(field: str, base: int) -> int | None:
    field = (field or "").strip()
    if not field:
        return None
    if field == "*":
        return 1
    if field.startswith("*/"):
        try:
            return max(1, int(field[2:]))
        except ValueError:
            return None
    if "," in field:
        vals = []
        for part in field.split(","):
            try:
                vals.append(int(part))
            except ValueError:
                return None
        if len(vals) >= 2:
            vals = sorted(vals)
            diffs = [vals[i + 1] - vals[i] for i in range(len(vals) - 1)]
            diffs.append((vals[0] + base) - vals[-1])
            return max(1, min(diffs))
        return None
    if "-" in field:
        try:
            start, end = [int(x) for x in field.split("-", 1)]
            if end >= start:
                return 1
        except ValueError:
            return None
    try:
        int(field)
        return base
    except ValueError:
        return None


TRANSIENT_ERROR_MARKERS = (
    "cron: job interrupted by gateway restart",
    "connection error",
    "sendMessage failed",
    "fetch failed",
    "ETIMEDOUT",
    "ECONNREFUSED",
)


def schedule_interval_seconds(schedule: dict) -> int | None:
    schedule = schedule or {}
    if schedule.get("kind") == "every":
        every_ms = schedule.get("everyMs")
        if isinstance(every_ms, int) and every_ms > 0:
            return max(60, every_ms // 1000)

    expr = (schedule.get("expr") or "").strip()
    parts = expr.split()
    if len(parts) != 5:
        return None
    minute, hour, dom, month, dow = parts

    # Estimate the shortest plausible run interval from cron fields.
    minute_step = _field_min_step(minute, 60)
    hour_step = _field_min_step(hour, 24)
    if minute_step and hour == "*" and dom == "*" and month == "*" and dow == "*":
        return minute_step * 60
    if minute_step and hour_step and dom == "*" and month == "*" and dow == "*":
        return min(hour_step * 3600, minute_step * 60)
    if minute_step and hour and dom == "*" and month == "*" and dow not in ("*", ""):
        # Weekly/day-of-week schedules: use 1 day as stale baseline.
        return 86400
    if minute_step and hour and dom == "*" and month == "*" and dow == "*":
        # Fixed minute/hour daily schedule.
        return 86400
    if minute_step and hour and dom != "*":
        # Monthly-ish cadence (not precise): avoid false stale alarms.
        return 86400
    return None


def parse_ready_nonhealthy(body: str) -> list[dict]:
    findings: list[dict] = []
    try:
        payload = json.loads(body)
        checks = payload.get("checks", {}) if isinstance(payload, dict) else {}
        for name, status in checks.items():
            if status != "healthy":
                findings.append({"service": name, "status": status})
    except Exception:
        findings.append({"service": "ready_payload", "status": "unparseable"})
    return findings


def split_ready_health(findings: list[dict]) -> tuple[list[dict], list[dict]]:
    """Return (critical_nonhealthy, noncritical_nonhealthy)."""
    critical_services = {"database", "redis", "jira"}
    critical = [f for f in findings if f.get("service") in critical_services]
    noncritical = [f for f in findings if f.get("service") not in critical_services]
    return critical, noncritical


def main() -> int:
    now_ms = int(time.time() * 1000)

    cron_raw = sh(["openclaw", "cron", "list", "--json"])
    start = cron_raw.find("{")
    jobs = json.loads(cron_raw[start:])["jobs"]
    unhealthy = []
    transient = []
    stale = []
    for j in jobs:
        st = j.get("state", {})
        running_at = st.get("runningAtMs")
        last = st.get("lastRunAtMs")
        iv = schedule_interval_seconds(j.get("schedule", {}))
        next_run = st.get("nextRunAtMs")
        if isinstance(last, int) and isinstance(next_run, int) and next_run > last:
            iv = max(60, int((next_run - last) / 1000))

        if st.get("consecutiveErrors", 0) > 0:
            rec = {"name": j.get("name"), "errors": st.get("consecutiveErrors")}
            last_error = (st.get("lastError") or st.get("lastDeliveryError") or "").strip()
            is_transient_marker = any(marker in last_error for marker in TRANSIENT_ERROR_MARKERS)
            future_scheduled = isinstance(next_run, int) and next_run > now_ms
            if running_at:
                transient.append({**rec, "reason": "job currently running; waiting for recovery"})
            elif is_transient_marker and future_scheduled:
                transient.append({**rec, "reason": last_error})
            else:
                unhealthy.append(rec)

        if running_at:
            continue
        if last and iv and now_ms - last > int(iv * 1000 * STALE_FACTOR):
            stale.append({"name": j.get("name"), "lagMin": round((now_ms - last) / 60000, 1)})

    ready_code, ready_body = http_get(READY_URL)
    ready_nonhealthy = parse_ready_nonhealthy(ready_body)
    ready_critical_nonhealthy, ready_noncritical_nonhealthy = split_ready_health(ready_nonhealthy)
    memu_key = load_memu_key()
    memu_search = memu_post_with_fallback(f"{MEMU_BASE}/search", {"query": "health", "limit": 1}, memu_key)
    memu_search_text = memu_post_with_fallback(f"{MEMU_BASE}/search-text", {"query": "health", "limit": 1}, memu_key)
    memu_add = memu_post_with_fallback(
        f"{MEMU_BASE}/add",
        {
            "content": f"lenny_guard_health {int(time.time())}",
            "metadata": {"agent": "lenny", "source": "tools/lenny_guard_health.py"},
        },
        memu_key,
    )

    memu_degraded: list[str] = []
    if memu_search_text[0] >= 500 and memu_search[0] == 200:
        memu_degraded.append("search-text returned 5xx; using search fallback")

    memu_checks = {
        "search": memu_search,
        "search-text": memu_search_text,
        "add": memu_add,
    }

    log = Path.home() / ".openclaw/logs/gateway.err.log"
    tail = sh(["tail", "-n", "120", str(log)])
    new_gate_errs = [
        line for line in tail.splitlines() if "Proxy headers detected from untrusted address" in line or "insufficient_quota" in line
    ]

    report = {
        "cron": {"jobs": len(jobs), "unhealthy": unhealthy, "transient": transient, "stale": stale},
        "ready": {
            "code": ready_code,
            "body": ready_body[:220],
            "nonhealthy_checks": ready_nonhealthy,
            "critical_nonhealthy_checks": ready_critical_nonhealthy,
            "noncritical_nonhealthy_checks": ready_noncritical_nonhealthy,
        },
        "memu": {k: {"code": v[0], "snippet": v[1], "auth_header": v[2]} for k, v in memu_checks.items()},
        "memu_degraded": memu_degraded,
        "gateway_warn_matches": len(new_gate_errs),
    }
    print(json.dumps(report, indent=2))

    memu_ok = memu_search[0] == 200 and memu_add[0] in (200, 201) and (memu_search_text[0] in (200, 201) or bool(memu_degraded))
    ok = (
        not unhealthy
        and not stale
        and ready_code == 200
        and not ready_critical_nonhealthy
        and memu_ok
    )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
