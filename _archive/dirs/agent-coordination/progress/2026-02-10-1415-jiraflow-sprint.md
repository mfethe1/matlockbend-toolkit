# JiraFlow 15-min sprint (2026-02-10 14:15 ET)

## Goal
Reduce deployment friction by providing a fast, operator-friendly way to validate required env/config before startup.

## Shipped
- Added `scripts/check_config.py`:
  - Validates Pydantic settings
  - Prints missing required fields + full validation errors
  - Can generate a minimal `.env` template with a strong `AUTH_JWT_SECRET_KEY`
- Updated `src/jiraflow/core/config.py`:
  - Added `JIRAFLOW_SKIP_SETTINGS_INIT=1` escape hatch to skip eager `settings = get_settings()` during tooling/validation flows.

## Commands
- Validate config:
  - `uv run python scripts/check_config.py`
- Generate minimal env template:
  - `uv run python scripts/check_config.py --print-env-template`

## Tests/Checks
- `uv run python -m compileall -q src/jiraflow/core/config.py scripts/check_config.py`

## Git
- Commit: `79cd75e` — "Add config validation script and allow skipping eager settings init"
