# JiraFlow 15-min sprint — 2026-02-13 06:30 (America/Indianapolis)

## Goal
Reduce noisy Pydantic v2 deprecation warnings and future-proof integrations by migrating deprecated `class Config` to `ConfigDict`.

## Changes shipped
- Updated these integration models to use `model_config = ConfigDict(populate_by_name=True)`:
  - `src/jiraflow/integrations/asana.py`
  - `src/jiraflow/integrations/azure_devops.py`
  - `src/jiraflow/integrations/linear.py`

## Tests
- `uv run pytest -q tests/api/test_health.py` (7 passed)

## Commit
- `36fafa7` — `chore(pydantic): migrate integrations to ConfigDict`

## Notes / Next
- Additional Pydantic `class Config` warnings remain in other modules (e.g. `jiraflow/auth/sso.py`, `jiraflow/api/responses.py`, bulk routes). Same migration pattern can be applied incrementally.
