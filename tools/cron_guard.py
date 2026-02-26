#!/usr/bin/env python3
"""Cron guard: detect unhealthy cron jobs and risky model refs before runtime.

Checks:
- consecutiveErrors > 0
- stale lastRunAtMs (default 2x expected cadence + grace)
- invalid/legacy model refs in payload.model and payload.message
"""
from __future__ import annotations
import json, subprocess, time, re, sys

BAD_MODEL_PATTERNS = [
    r"google-antigravity/gemini-3\.1-pro",
    r"google-gemini-cli/gemini-3\.1-pro-preview",
    r"gemini-3-pro-high",
]


def run(cmd: list[str]) -> str:
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip() or p.stdout.strip() or f"command failed: {' '.join(cmd)}")
    return p.stdout


def expected_ms(job: dict) -> int | None:
    s = job.get("schedule", {})
    if s.get("kind") == "every":
        return int(s.get("everyMs", 0)) or None
    # cron cadence parsing is non-trivial; skip stale checks for cron jobs.
    return None


def main() -> int:
    data = json.loads(run(["cron", "list", "--json"]))
    now = int(time.time() * 1000)
    issues: list[str] = []

    for j in data.get("jobs", []):
        state = j.get("state", {})
        name = j.get("name", j.get("id", "unknown"))
        if state.get("consecutiveErrors", 0) > 0:
            issues.append(f"consecutiveErrors>0 | {name}")

        last = state.get("lastRunAtMs")
        exp = expected_ms(j)
        if last and exp:
            stale_after = int(exp * 2.2)
            if (now - int(last)) > stale_after:
                issues.append(f"stale_run | {name} | age_ms={now-int(last)} expected_ms={exp}")

        payload = j.get("payload", {})
        candidates = [str(payload.get("model", "")), str(payload.get("message", ""))]
        blob = "\n".join(candidates)
        for pat in BAD_MODEL_PATTERNS:
            if re.search(pat, blob):
                issues.append(f"bad_model_ref:{pat} | {name}")

    if issues:
        print("CRON_GUARD_FAIL")
        for i in issues:
            print(f"- {i}")
        return 2

    print("CRON_GUARD_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
