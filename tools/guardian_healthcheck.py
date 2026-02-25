#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = "https://api-production-86f5.up.railway.app/api/v1/memu"
ROOT = Path(__file__).resolve().parent


def req(path: str, method: str = "GET", body: dict | None = None, headers: dict | None = None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(f"{BASE}{path}", data=data, method=method)
    if body is not None:
        r.add_header("content-type", "application/json")
    for k, v in (headers or {}).items():
        r.add_header(k, v)
    try:
        with urllib.request.urlopen(r, timeout=20) as resp:
            return resp.status, resp.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8")


def cron_health() -> dict:
    p = Path.home() / ".openclaw/cron/jobs.json"
    if not p.exists():
        return {"ok": False, "error": f"missing {p}"}
    data = json.loads(p.read_text())
    now = int(time.time() * 1000)
    broken = []
    stale = []
    for j in data.get("jobs", []):
        ce = int(j.get("consecutiveErrors", 0) or 0)
        if ce > 0:
            broken.append({"id": j.get("id"), "name": j.get("name"), "consecutiveErrors": ce})

        last_run = j.get("lastRunAtMs")
        next_run = j.get("nextRunAtMs")
        if not last_run or not next_run:
            continue
        interval = max(1, int(next_run) - int(last_run))
        overdue_ms = now - int(last_run)
        if overdue_ms > int(interval * 1.8):
            stale.append({
                "id": j.get("id"),
                "name": j.get("name"),
                "overdue_min": round(overdue_ms / 60000, 1),
                "expected_interval_min": round(interval / 60000, 1),
            })
    return {"ok": not broken and not stale, "broken": broken, "stale": stale, "total": len(data.get("jobs", []))}


def _resolve_memu_key() -> tuple[str, str]:
    key = (os.getenv("MEMU_API_KEY", "") or os.getenv("MEMU_SHARED_SECRET", "")).strip()
    if key:
        return key, "env"

    try:
        from memu_auth_diagnostics import _load_key as diag_load_key  # type: ignore

        dk, source = diag_load_key()
        if dk:
            return dk, source
    except Exception:
        pass

    latest = ROOT / "memu_auth_diagnostics_latest.json"
    if latest.exists():
        try:
            j = json.loads(latest.read_text())
            preview = str(j.get("key_preview", "")).strip()
            if preview:
                return "", f"diag:{preview}"
        except Exception:
            pass
    return "", "none"


def _post_with_header_fallback(path: str, payload: dict, key: str) -> tuple[int, str, str]:
    if not key:
        code, body = req(path, method="POST", body=payload)
        return code, body, "none"
    for header in ("X-MemU-Key", "X-API-Key"):
        code, body = req(path, method="POST", body=payload, headers={header: key})
        if code == 200:
            return code, body, header
        low = (body or "").lower()
        if "invalid x-memu-key" in low or "invalid memu api key" in low:
            continue
        return code, body, header
    return code, body, "X-API-Key"


def memu_contract() -> dict:
    key, key_source = _resolve_memu_key()

    health_code, health_body = req("/health")
    health_auth_code, health_auth_body = req("/health", headers={"X-MemU-Key": key} if key else None)
    search_code, search_body, search_header = _post_with_header_fallback("/search", {"query": "health", "k": 1}, key)
    search_text_code, search_text_body, search_text_header = _post_with_header_fallback("/search-text", {"query": "health", "k": 1}, key)

    def wrapped_429(code: int, body: str) -> bool:
        b = (body or "").lower()
        return code == 500 and "httpexception" in b and "429" in b and "rate limit" in b

    def known_search_text_sql_type_error(code: int, body: str) -> bool:
        b = (body or "").lower()
        return code == 500 and "indeterminatedatatypeerror" in b

    add_code = None
    add_body = ""
    add_header = "none"
    add_probe_code = None
    add_probe_header = "none"
    add_probe_found = None
    marker = f"guardian health check {int(time.time())}"
    if os.getenv("MEMU_GUARDIAN_TEST_ADD", "1") in {"1", "true", "yes"}:
        add_code, add_body, add_header = _post_with_header_fallback(
            "/add",
            {"content": marker, "metadata": {"agent": "lenny", "source": "guardian_healthcheck", "kind": "write_read_probe"}},
            key,
        )
        if add_code in {200, 201}:
            add_probe_code, add_probe_body, add_probe_header = _post_with_header_fallback(
                "/search-text",
                {"query": marker, "k": 1},
                key,
            )
            add_probe_found = add_probe_code == 200 and marker in (add_probe_body or "")

    degraded = []
    problems = []
    if health_code != 200 and health_auth_code != 200:
        problems.append(f"health={health_code}|auth={health_auth_code}")
    if search_code != 200:
        problems.append(f"search={search_code}")
    if search_text_code != 200:
        if known_search_text_sql_type_error(search_text_code, search_text_body) and search_code == 200:
            degraded.append("search-text known sql type-cast regression; search healthy")
        else:
            problems.append(f"search-text={search_text_code}")
    if add_code is not None and add_code not in {200, 201}:
        problems.append(f"add={add_code}")
    if add_probe_code is not None and add_probe_code != 200:
        problems.append(f"add_probe_search={add_probe_code}")
    if add_probe_found is False:
        problems.append("add_probe_not_found")
    if wrapped_429(search_code, search_body):
        problems.append("search wraps 429 as 500")
    if wrapped_429(search_text_code, search_text_body):
        problems.append("search-text wraps 429 as 500")
    if add_code is not None and wrapped_429(add_code, add_body):
        problems.append("add wraps 429 as 500")

    return {
        "ok": len(problems) == 0,
        "problems": problems,
        "degraded": degraded,
        "key_source": key_source,
        "codes": {
            "health": health_code,
            "health_auth": health_auth_code,
            "search": search_code,
            "search_text": search_text_code,
            "add": add_code,
        },
        "headers": {
            "search": search_header,
            "search_text": search_text_header,
            "add": add_header,
            "add_probe_search": add_probe_header,
        },
        "add_probe_found": add_probe_found,
        "marker": marker if add_probe_found else None,
    }


def jiraflow_ready() -> dict:
    url = "https://api-production-86f5.up.railway.app/ready"
    try:
        with urllib.request.urlopen(url, timeout=20) as resp:
            body = resp.read().decode("utf-8")
            code = resp.status
    except urllib.error.HTTPError as e:
        code = e.code
        body = e.read().decode("utf-8")
    except Exception as e:
        return {"ok": False, "status": "error", "error": str(e)}

    try:
        payload = json.loads(body or "{}")
    except Exception:
        payload = {"raw": body[:500]}

    checks = payload.get("checks", {}) if isinstance(payload, dict) else {}
    worker = checks.get("worker")
    degraded = []
    if worker == "degraded":
        degraded.append("worker")
    ok = code == 200 and worker in {"healthy", "degraded", None}
    return {"ok": ok, "code": code, "worker": worker, "degraded": degraded, "status": payload.get("status") if isinstance(payload, dict) else None}


def gateway_err_health(lookback_minutes: int = 30) -> dict:
    p = Path.home() / ".openclaw/logs/gateway.err.log"
    if not p.exists():
        return {"ok": True, "missing": True, "critical": [], "degraded": [], "lines_scanned": 0}

    now = time.time()
    recent: list[str] = []
    for line in p.read_text(errors="ignore").splitlines()[-300:]:
        m = re.match(r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})", line)
        if not m:
            continue
        try:
            ts = time.mktime(time.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S"))
        except Exception:
            continue
        if now - ts <= lookback_minutes * 60:
            recent.append(line)

    joined = "\n".join(recent)
    critical_patterns = [
        r"Invalid config at .*openclaw\.json",
        r"Subagent completion direct announce failed",
    ]
    degraded_patterns = [
        r"embeddings rate limited",
        r"FailoverError: ⚠️ API rate limit reached",
        r"delivery-recovery\] Recovery time budget exceeded",
    ]

    critical = [pat for pat in critical_patterns if re.search(pat, joined)]
    degraded = [pat for pat in degraded_patterns if re.search(pat, joined)]
    return {"ok": len(critical) == 0, "critical": critical, "degraded": degraded, "lines_scanned": len(recent)}


def main() -> int:
    report = {
        "cron": cron_health(),
        "memu": memu_contract(),
        "ready": jiraflow_ready(),
        "gateway_err": gateway_err_health(),
    }
    print(json.dumps(report, indent=2))
    return 0 if report["cron"]["ok"] and report["memu"]["ok"] and report["ready"]["ok"] and report["gateway_err"]["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
