# 2026-02-14 09:45 — JiraFlow — 15-minute sprint

## Goal
Make `jiraflow` CLI remote health output more ops-friendly for diagnosing worker-heartbeat incidents.

## Change shipped
Enhanced `jiraflow cli tool health` worker line to include:
- Redis TTL remaining (`ttl=...s`)
- Staleness threshold (`max_age=...s`)
- Worker identity extras: `env`, `version`, `sha`

This makes it much faster to understand *why* the worker is degraded (missing vs stale) and which deploy instance is reporting.

## Files changed
- `src/jiraflow/cli/tool.py`

## Verification
- `python3 -m compileall -q src/jiraflow/cli/tool.py`

## Commit
- `135723c` — `cli: enrich health output with worker TTL/env`
