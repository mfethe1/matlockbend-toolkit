#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import re
import subprocess
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
import urllib.error
import urllib.request

BASE = os.getenv("MEMU_BASE_URL", "https://api-production-86f5.up.railway.app").rstrip("/") + "/api/v1/memu"
LOCAL_BASE = os.getenv("MEMU_LOCAL_BASE_URL", "http://localhost:8000").rstrip("/")
ENDPOINTS = ["search", "search-text", "add"]
# Prefer canonical auth header to avoid doubling probe traffic and triggering rate limits.
HEADERS = ["X-MemU-Key"]
ADD_HEADERS = ["X-MemU-Key"]
MAX_RETRIES = int(os.getenv("MEMU_DIAG_MAX_RETRIES", "2"))
RETRY_DELAY_SECONDS = float(os.getenv("MEMU_DIAG_RETRY_DELAY_SECONDS", "1.5"))
SKIP_ADD = os.getenv("MEMU_DIAG_SKIP_ADD", "0").strip().lower() in {"1", "true", "yes"}
DEGRADED_ON_RATE_LIMIT = os.getenv("MEMU_DIAG_DEGRADED_ON_RATE_LIMIT", "1").strip().lower() in {"1", "true", "yes"}
AGENT_ID = os.getenv("MEMU_DIAG_AGENT_ID", "rosie").strip() or "rosie"
NAMESPACE = os.getenv("MEMU_DIAG_NAMESPACE", "system").strip() or "system"
ADD_VERIFY_MIN_INTERVAL_SECONDS = int(os.getenv("MEMU_DIAG_ADD_VERIFY_MIN_INTERVAL_SECONDS", "1800"))
STATE_PATH = Path(os.getenv("MEMU_DIAG_STATE_PATH", str(Path(__file__).with_name("memu_auth_diagnostics_state.json"))))
PAYLOADS = {
    "search": {"query": "health", "k": 1, "limit": 1},
    "search-text": {"query": "health", "limit": 1},
}


def _load_state() -> dict:
    try:
        return json.loads(STATE_PATH.read_text())
    except Exception:
        return {}


def _save_state(state: dict) -> None:
    STATE_PATH.write_text(json.dumps(state, indent=2, sort_keys=True))


def _should_skip_add_verify(state: dict) -> bool:
    if ADD_VERIFY_MIN_INTERVAL_SECONDS <= 0:
        return False
    last_ok_epoch = state.get("last_add_verify_ok_epoch")
    if not isinstance(last_ok_epoch, (int, float)):
        return False
    return (time.time() - float(last_ok_epoch)) < ADD_VERIFY_MIN_INTERVAL_SECONDS


def _load_key() -> tuple[str, str]:
    env_key = os.getenv("MEMU_API_KEY", "").strip() or os.getenv("MEMU_SHARED_SECRET", "").strip()
    if env_key:
        return env_key, "env:MEMU_API_KEY|MEMU_SHARED_SECRET"

    # Self-heal path: pull the current key directly from Railway service vars.
    try:
        proc = subprocess.run(
            ["railway", "variables", "--service", "api", "--json"],
            capture_output=True,
            text=True,
            timeout=20,
            check=True,
        )
        data = json.loads(proc.stdout)
        rail_key = (data.get("MEMU_API_KEY") or data.get("MEMU_SHARED_SECRET") or "").strip()
        if rail_key:
            return rail_key, "railway:variables:api"
    except Exception:
        pass

    key_file = Path.home() / ".openclaw" / "secrets" / "memu_api_key"
    if key_file.exists():
        file_key = key_file.read_text(errors="ignore").strip()
        if file_key:
            return file_key, str(key_file)

    secrets = Path(__file__).resolve().parents[1] / "SECRETS.md"
    if secrets.exists():
        text = secrets.read_text(errors="ignore")
        m = re.search(r"(?im)^\s*[-*]\s*\*\*memu[^\n:]*key[^\n:]*:\*\*\s*`([^`]+)`", text)
        if m:
            return m.group(1).strip(), "SECRETS.md"

    fallback = "hEoq1voGJeKwppu89MVKwQhGDVPlN9ej7eUKCMmbke8"
    return fallback, "fallback:legacy"


def _request(
    url: str,
    method: str = "GET",
    body: dict | None = None,
    headers: dict | None = None,
    max_chars: int = 240,
) -> tuple[int, str]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    if body is not None:
        req.add_header("content-type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, resp.read().decode("utf-8")[:max_chars]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8")[:max_chars]


def _is_rate_limited(code: int, snippet: str) -> bool:
    s = (snippet or "").lower()
    return code == 429 or "429" in s and "rate limit" in s


def _extract_scores(snippet: str) -> list[float]:
    try:
        parsed = json.loads(snippet or "{}")
    except Exception:
        return []
    results = parsed.get("results") if isinstance(parsed, dict) else None
    if not isinstance(results, list):
        return []
    scores: list[float] = []
    for item in results:
        if isinstance(item, dict) and isinstance(item.get("score"), (int, float)):
            scores.append(float(item["score"]))
    return scores


def _try_call(ep: str, header: str, key: str) -> tuple[int, str, str]:
    value = key if header != "Authorization" else f"Bearer {key}"
    headers = {header: value}

    url = f"{BASE}/{ep}"
    payload = PAYLOADS.get(ep)
    if ep == "add":
        payload, _ = _build_add_payload()
    code, snippet = _request(url, method="POST", body=payload, headers=headers)

    # Backward compatibility + self-heal: some deployments reject JSON body binding
    # for /search-text (422 schema mismatch or 500 asyncpg type inference error).
    if ep == "search-text" and code in {422, 500}:
        fallback_url = f"{BASE}/{ep}?query=health&limit=1"
        fallback_code, fallback_snippet = _request(fallback_url, method="POST", headers=headers)
        if 200 <= fallback_code < 300:
            return fallback_code, fallback_snippet, "query-fallback"

    return code, snippet, "json"


def _retry_call(ep: str, header: str, key: str) -> tuple[int, str, int, str]:
    last_code, last_snippet, mode = 0, "", "json"
    for attempt in range(1, MAX_RETRIES + 1):
        code, snippet, mode = _try_call(ep, header, key)
        last_code, last_snippet = code, snippet
        if not _is_rate_limited(code, snippet):
            return code, snippet, attempt, mode
        if attempt < MAX_RETRIES:
            time.sleep(RETRY_DELAY_SECONDS * attempt)
    return last_code, last_snippet, MAX_RETRIES, mode


def _build_add_payload() -> tuple[dict, str]:
    nonce = f"diag-{uuid.uuid4().hex[:10]}"
    payload = {
        "content": f"memu_auth_diagnostics healthcheck {nonce}",
        "agent_id": AGENT_ID,
        "namespace": NAMESPACE,
        "metadata": {
            "agent": AGENT_ID,
            "source": "tools/memu_auth_diagnostics.py",
            "diag_nonce": nonce,
            "confidence": "high",
            "supersedes": None,
            "expires": None,
        },
    }
    return payload, nonce


def _verify_add_visible(key: str, nonce: str) -> tuple[int, str]:
    # Primary path: keyword retrieval should surface the exact nonce quickly.
    code, snippet = _request(
        f"{BASE}/search-text",
        method="POST",
        body={"query": nonce, "limit": 1},
        headers={"X-MemU-Key": key},
    )
    if 200 <= code < 300 and nonce in (snippet or ""):
        return code, snippet

    # Self-heal fallback: some deployments temporarily regress search-text payload binding
    # while semantic search continues to function. Try /search before marking add-verify failed.
    s_code, s_snippet = _request(
        f"{BASE}/search",
        method="POST",
        body={"query": nonce, "limit": 3},
        headers={"X-MemU-Key": key},
        max_chars=1200,
    )
    if 200 <= s_code < 300 and nonce in (s_snippet or ""):
        return s_code, s_snippet

    return code, snippet


def _compatibility_probe(key: str) -> dict:
    """Explicit legacy header probe for contract visibility.

    This probe is informational and does not determine overall health.
    """
    code, snippet, attempts, mode = _retry_call("search-text", "X-API-Key", key)
    return {
        "endpoint": "search-text",
        "header": "X-API-Key",
        "mode": mode,
        "attempts": attempts,
        "code": code,
        "ok": 200 <= code < 300,
        "rate_limited": _is_rate_limited(code, snippet),
        "snippet": snippet,
    }


def _local_probe(key: str) -> dict:
    health_code, health_snippet = _request(f"{LOCAL_BASE}/health")
    result = {
        "base": LOCAL_BASE,
        "health": {"code": health_code, "snippet": health_snippet},
        "search": {"code": 0, "header": None, "ok": False, "snippet": ""},
        "ok": False,
    }
    if not (200 <= health_code < 300):
        return result

    for header in ("X-API-Key", "X-MemU-Key"):
        code, snippet = _request(
            f"{LOCAL_BASE}/search",
            method="POST",
            body={"query": "health", "limit": 1},
            headers={header: key},
            max_chars=600,
        )
        result["search"] = {"code": code, "header": header, "ok": 200 <= code < 300, "snippet": snippet}
        if 200 <= code < 300:
            result["ok"] = True
            return result
    return result


def main() -> int:
    key, key_source = _load_key()
    rows = []
    auth_ok = False
    state = _load_state()
    skip_add_probe = SKIP_ADD or _should_skip_add_verify(state)

    health_public_code, health_public_body = _request(f"{BASE}/health")
    health_auth_code, health_auth_body = _request(
        f"{BASE}/health", headers={"X-MemU-Key": key, "X-API-Key": key}
    )
    health_auth_ok = 200 <= health_auth_code < 300

    degraded_mode = False
    for ep in ENDPOINTS:
        if degraded_mode:
            rows.append({"endpoint": ep, "skipped": True, "reason": "degraded_after_rate_limit"})
            continue
        if ep == "add" and skip_add_probe:
            reason = "MEMU_DIAG_SKIP_ADD=1" if SKIP_ADD else f"interval_guard<{ADD_VERIFY_MIN_INTERVAL_SECONDS}s"
            rows.append({"endpoint": ep, "skipped": True, "reason": reason})
            continue

        headers = ADD_HEADERS if ep == "add" else HEADERS
        for h in headers:
            if ep == "add":
                payload, nonce = _build_add_payload()
                value = key if h != "Authorization" else f"Bearer {key}"
                code, snippet = _request(f"{BASE}/add", method="POST", body=payload, headers={h: value})
                attempts, mode = 1, "json"
            else:
                code, snippet, attempts, mode = _retry_call(ep, h, key)
                nonce = ""

            is_rl = _is_rate_limited(code, snippet)
            row = {
                "endpoint": ep,
                "header": h,
                "mode": mode,
                "attempts": attempts,
                "code": code,
                "snippet": snippet,
                "rate_limited": is_rl,
            }
            rows.append(row)

            if ep == "add" and 200 <= code < 300 and nonce:
                v_code, v_snippet = _verify_add_visible(key, nonce)
                rows.append(
                    {
                        "endpoint": "add-verify",
                        "header": "X-MemU-Key",
                        "mode": "json",
                        "attempts": 1,
                        "code": v_code,
                        "snippet": v_snippet,
                        "rate_limited": _is_rate_limited(v_code, v_snippet),
                    }
                )
                if 200 <= v_code < 300 and nonce in v_snippet:
                    state["last_add_verify_ok_epoch"] = int(time.time())
                    state["last_add_verify_ok_iso"] = datetime.now(timezone.utc).isoformat()
                else:
                    code = 500

            if 200 <= code < 300:
                auth_ok = True
                break
            if is_rl and DEGRADED_ON_RATE_LIMIT:
                degraded_mode = True
                break

    invalid_key_hits = sum(
        1 for r in rows if isinstance(r, dict) and r.get("code") == 401 and "Invalid memU API key" in r.get("snippet", "")
    )
    auth_attempt_rows = [r for r in rows if isinstance(r, dict) and "code" in r]
    endpoint_auth_ok = any(200 <= r.get("code", 0) < 300 for r in auth_attempt_rows)
    auth_ok = endpoint_auth_ok
    auth_error = (not endpoint_auth_ok) and bool(auth_attempt_rows) and invalid_key_hits == len(auth_attempt_rows)

    rate_limited_hits = sum(1 for r in auth_attempt_rows if r.get("rate_limited"))

    semantic_probe_code, semantic_probe_snippet = _request(
        f"{BASE}/search",
        method="POST",
        body={"query": "JiraFlow", "limit": 5},
        headers={"X-MemU-Key": key},
        max_chars=4000,
    )
    semantic_scores = _extract_scores(semantic_probe_snippet)
    semantic_score_stuck = bool(semantic_scores) and all(abs(s - 0.5) < 1e-9 for s in semantic_scores)
    compatibility_probe = _compatibility_probe(key)
    compatibility_drift = bool(endpoint_auth_ok and not compatibility_probe.get("ok", False))

    status = (
        "rate_limited"
        if rate_limited_hits > 0
        else (
            "compatibility_drift"
            if compatibility_drift
            else ("auth_error" if auth_error else ("ok" if auth_ok else "error"))
        )
    )
    local_probe = _local_probe(key)

    payload = {
        "base": BASE,
        "local_probe": local_probe,
        "key_source": key_source,
        "key_preview": f"{key[:4]}...{key[-4:]}" if key else "missing",
        "add_verify_interval_seconds": ADD_VERIFY_MIN_INTERVAL_SECONDS,
        "add_verify_skipped": bool(skip_add_probe),
        "health": {
            "public": {"code": health_public_code, "snippet": health_public_body},
            "with_key": {"code": health_auth_code, "snippet": health_auth_body},
        },
        "health_auth_ok": health_auth_ok,
        "endpoint_auth_ok": endpoint_auth_ok,
        "compatibility_probe": compatibility_probe,
        "compatibility_drift": compatibility_drift,
        "semantic_probe": {
            "code": semantic_probe_code,
            "scores": semantic_scores,
            "score_stuck_at_half": semantic_score_stuck,
        },
        "state": status,
        "ok": auth_ok,
        "auth_error": auth_error,
        "rate_limited_hits": rate_limited_hits,
        "results": rows,
        "recommendation": (
            "memU /health is reachable but endpoint auth failed; refresh MEMU_API_KEY from Railway service vars (local key is stale)"
            if auth_error and health_auth_ok
            else (
                "Rotate/fetch current MEMU_API_KEY from Railway service vars and export MEMU_API_KEY before running clients"
                if auth_error
                else (
                    "Auth accepted; endpoint probing hit upstream rate limits—use retries/backoff or investigate embedding provider quotas"
                    if rate_limited_hits
                    else (
                        "Semantic scores appear stuck at 0.5; embeddings likely null/degraded. Check embedding provider quota/config in production."
                        if semantic_score_stuck
                        else (
                            "Primary auth header passed but compatibility probe failed; alert and investigate X-API-Key backward-compat drift"
                            if compatibility_drift
                            else (
                                "Production auth is healthy but local memU search is failing; check local auth contract or restart local memU stack"
                                if local_probe.get("health", {}).get("code") == 200 and not local_probe.get("ok")
                                else "Auth accepted by at least one endpoint/header permutation"
                            )
                        )
                    )
                )
            )
        ),
    }

    state["last_payload_state"] = payload["state"]
    state["last_run_epoch"] = int(time.time())
    state["last_run_iso"] = datetime.now(timezone.utc).isoformat()
    state["last_status"] = payload["state"]
    _save_state(state)

    latest = Path(__file__).with_name("memu_auth_diagnostics_latest.json")
    latest.write_text(json.dumps(payload, indent=2))
    print(json.dumps(payload, indent=2))
    if status == "ok":
        return 0
    if status == "compatibility_drift":
        return 4
    if status == "rate_limited":
        return 3
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
