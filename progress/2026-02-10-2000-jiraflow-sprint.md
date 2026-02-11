# JiraFlow 15-min sprint — 2026-02-10 20:00 (America/Indianapolis)

## Goal
Fix a user-facing CLI breakage: `jiraflow health` was calling a non-existent endpoint (`/api/v1/health`) even though the API mounts health probes at the root (`/health`).

## Changes shipped
- Updated `jiraflow` CLI health command to call `GET /health`.
- Added output of `environment` field (useful for confirming staging vs prod).

## Validation
- `python3 -m compileall -q src/jiraflow/cli/tool.py` (syntax check)
- Note: `pytest` not available in current global Python, so no test run in this sprint.

## Commit
- `fix(cli): health command hits /health endpoint` (471e802)

## Files changed
- `src/jiraflow/cli/tool.py`
