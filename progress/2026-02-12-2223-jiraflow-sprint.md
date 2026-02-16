# JiraFlow 15-min Sprint (2026-02-12 22:23 ET)

## Goal
Small, concrete revenue-adjacent improvement: make subscription gating errors more machine-readable so the frontend (and sales demos) can show precise upgrade prompts.

## Change shipped (code)
Added `required_feature` to the `feature_not_available` 402 payload in `require_feature()`.

- File: `src/jiraflow/billing/gating.py`
  - Added: `"required_feature": feature`
- File: `tests/billing/test_gating.py`
  - Updated assertion to expect `required_feature == "sso_enabled"`

## Validation
- Ran: `python3 -m compileall -q src/jiraflow/billing/gating.py tests/billing/test_gating.py` ✅

### Blockers
- Could not run pytest: `pytest` not available in system python or the local venvs.
- Could not complete `git commit` on `/Users/mfethe/EDrive-mount/...` (SMB mount): `git commit` repeatedly hung; killing it left `.git/index.lock` behind.

## Current repo state
Changes are staged:
- `src/jiraflow/billing/gating.py`
- `tests/billing/test_gating.py`

## Next steps (to finish the loop)
1. On a local (non-SMB) checkout, run:
   - `uv run pytest tests/billing/test_gating.py -q` (or install pytest in the active venv)
2. Commit with message:
   - `billing: include required_feature in gating error detail`
3. Push.
