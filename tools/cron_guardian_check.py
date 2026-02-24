#!/usr/bin/env python3
"""Guardian cron + memU health check with actionable exit codes.

Checks:
1) openclaw cron list --json -> consecutiveErrors and missed runs
2) JiraFlow /ready
3) memU endpoints (search/search-text/add) with API key autodiscovery

Exit codes:
0 healthy, 1 warnings, 2 hard-fail
"""
import json
import os
import subprocess
import sys
import time
from urllib import request, error

BASE = os.getenv("MEMU_BASE_URL", "https://api-production-86f5.up.railway.app").rstrip("/")
MAX_MISSED_SECONDS = int(os.getenv("CRON_MAX_MISSED_SECONDS", str(2 * 3600)))
MAX_STUCK_RUNNING_SECONDS = int(os.getenv("CRON_MAX_RUNNING_SECONDS", "1800"))
NONCRITICAL_DEGRADED = {
    x.strip() for x in os.getenv("BACKEND_NONCRITICAL_DEGRADED", "worker").split(",") if x.strip()
}


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip() or p.stdout.strip())
    return p.stdout


def fetch_json(url, payload=None, headers=None, timeout=15):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = request.Request(url, data=data, headers=headers or {}, method="GET" if data is None else "POST")
    with request.urlopen(req, timeout=timeout) as r:
        body = r.read().decode("utf-8")
        return r.status, json.loads(body)


def resolve_memu_key():
    key = os.getenv("MEMU_API_KEY") or os.getenv("MEMU_SHARED_SECRET")
    if key:
        return key, "env"
    try:
        raw = run(["railway", "variable", "list", "-e", "production", "-s", "api", "--json"])
        vars_json = json.loads(raw)
        key = vars_json.get("MEMU_API_KEY") or vars_json.get("MEMU_SHARED_SECRET")
        if key:
            return key, "railway"
    except Exception:
        pass
    return None, "missing"


def main():
    warnings = []
    fails = []

    raw = run(["openclaw", "cron", "list", "--json"])
    raw = raw[raw.find("{"):]
    data = json.loads(raw)
    now_ms = int(time.time() * 1000)

    for j in data.get("jobs", []):
        st = j.get("state", {})
        name = j.get("name", j.get("id"))
        errs = st.get("consecutiveErrors", 0)
        if errs and errs > 0:
            fails.append(f"cron_error:{name}:{errs}")

        enabled = j.get("enabled", True)
        next_run = st.get("nextRunAtMs")
        last_run = st.get("lastRunAtMs")
        running_at = st.get("runningAtMs")

        if enabled and next_run and (now_ms - int(next_run)) > (MAX_MISSED_SECONDS * 1000):
            warnings.append(f"cron_missed:{name}:{(now_ms-int(next_run))//1000}s")
        if enabled and last_run and (now_ms - int(last_run)) > (7 * 24 * 3600 * 1000):
            warnings.append(f"cron_no_recent_run:{name}")
        if enabled and running_at and (now_ms - int(running_at)) > (MAX_STUCK_RUNNING_SECONDS * 1000):
            fails.append(f"cron_stuck_running:{name}:{(now_ms-int(running_at))//1000}s")

        # Silent-failure guard: announce jobs that keep running but never deliver.
        # Do NOT warn on expected no-output runs (e.g., NO_REPLY monitors) reported as "not-delivered".
        delivery = j.get("delivery") or {}
        last_delivery_status = str(st.get("lastDeliveryStatus", "unknown")).lower()
        expected_no_delivery = {"not-delivered", "no_output", "empty"}
        if (
            delivery.get("mode") == "announce"
            and st.get("lastRunStatus") == "ok"
            and st.get("lastDelivered") is False
            and last_delivery_status not in expected_no_delivery
        ):
            warnings.append(f"cron_no_delivery:{name}:{st.get('lastDeliveryStatus','unknown')}")

    try:
        status, ready = fetch_json(f"{BASE}/ready")
        if status != 200 or ready.get("status") != "ready":
            fails.append("backend_not_ready")
        checks = ready.get("checks", {})
        for service, svc_status in checks.items():
            if svc_status == "degraded":
                if service in NONCRITICAL_DEGRADED:
                    continue
                warnings.append(f"backend_degraded:{service}")
            elif svc_status not in ("healthy", "unknown"):
                warnings.append(f"backend_status:{service}:{svc_status}")
    except Exception as e:
        fails.append(f"backend_error:{e}")

    key, key_source = resolve_memu_key()
    headers = {"Content-Type": "application/json"}
    if key:
        headers["X-API-Key"] = key
        headers["x-memu-key"] = key
    else:
        fails.append("memu_key_missing")

    tests = {
        "search": {"query": "health probe", "k": 1, "top_k": 1},
        "search-text": {"query": "health probe", "k": 1, "top_k": 1},
        "add": {"content": "guardian health probe", "metadata": {"source": "cron_guardian_check"}},
    }

    for ep, payload in tests.items():
        ok = False
        for attempt in range(3):
            try:
                code, _body = fetch_json(f"{BASE}/api/v1/memu/{ep}", payload=payload, headers=headers)
                if code in (200, 201):
                    ok = True
                    break
            except error.HTTPError as e:
                code = e.code
                if code == 429:
                    time.sleep((attempt + 1) * 1.5)
                    continue
                fails.append(f"memu_{ep}_http_{code}")
                break
            except Exception as e:
                fails.append(f"memu_{ep}_err:{type(e).__name__}")
                break
        if not ok and not any(x.startswith(f"memu_{ep}_") for x in fails):
            warnings.append(f"memu_{ep}_rate_limited")

    summary = {
        "fails": fails,
        "warnings": warnings,
        "memu_key_source": key_source,
        "timestamp": int(time.time()),
    }
    print(json.dumps(summary, indent=2))

    if fails:
        return 2
    if warnings:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
