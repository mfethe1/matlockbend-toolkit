# JiraFlow 15-minute sprint — 2026-02-13 09:32 (ET)

## Goal
Make local test runs reliable under `uv` by ensuring core pytest tooling is installed via `uv sync --dev`.

## Change shipped
- Added core dev/test tooling to `pyproject.toml` `[dependency-groups].dev` so `uv sync --dev` installs what `pytest` needs (notably `pytest-asyncio`).
- Regenerated `uv.lock` accordingly.

## Commands
```bash
cd jira_agent_local
uv sync --dev
uv run pytest -q
```

## Test result
`uv run pytest -q` now runs successfully (collects/runs tests) instead of failing at import time.

Current suite status (local):
- 1152 passed
- 447 skipped
- 3 failed
- 32 errors

Notable failing areas:
- `tests/api/test_workflows.py` (multiple errors)
- `tests/billing/test_promotions.py` (Stripe integration related errors)
- `tests/billing/test_service.py` + `tests/core/test_config_billing_settings.py` (failures)

## Commit
- `a6b8e62` — `test: include pytest tooling in uv dev group`
