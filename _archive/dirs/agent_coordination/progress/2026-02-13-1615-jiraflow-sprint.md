# JiraFlow – 15-minute sprint (2026-02-13 16:15 ET)

## Goal
Fail fast in **production** if Jira/GitHub webhook secrets are missing (prevent silently running a deployment where all webhook requests will be rejected).

## Changes shipped
- Added `Settings.allow_insecure_webhooks` (env aliases: `ALLOW_INSECURE_WEBHOOKS` / `WEBHOOKS_ALLOW_INSECURE`).
  - Default: `false`.
  - Intended only for one-off debugging.
- Updated FastAPI lifespan startup:
  - In `production`, if `JIRA_WEBHOOK_SECRET` or `GITHUB_WEBHOOK_SECRET` are missing:
    - **Raise RuntimeError** (default)
    - OR allow startup if `allow_insecure_webhooks=true`
- Set `populate_by_name=True` for `Settings` so tests/code can instantiate settings using field names.
- Added tests covering both strict + override behaviors.

## Commands / verification
- `uv sync --group dev`
- `uv run pytest -q tests/test_webhook_secret_enforcement.py`

## Files changed
- `src/jiraflow/core/config.py`
- `src/jiraflow/api/app.py`
- `tests/test_webhook_secret_enforcement.py`

## Notes
This is a revenue/safety win: production deployments won’t accidentally go live in a broken state where webhooks can’t be verified.
