# JiraFlow 15-min sprint — 2026-02-12 08:00 ET

## Goal
Ship a small, user-facing reliability improvement in the onboarding flow.

## Change shipped
**Onboarding GitHub install URL now returns a clear 503 when the GitHub App isn’t configured** (instead of returning a broken URL).

- Added guard in `GET /api/v1/onboarding/github/install-url`
- Added test coverage for the misconfiguration case

## Files changed
- `src/jiraflow/api/routes/onboarding.py`
- `tests/api/test_onboarding.py`

## Tests
- `uv run pytest -q tests/api/test_onboarding.py`

## Commit
- `cb4da67` — `onboarding: return 503 when GitHub app not configured`
