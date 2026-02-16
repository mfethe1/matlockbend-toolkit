# JiraFlow 15-min sprint — 2026-02-13 08:45 ET

## Goal
Ensure health endpoints are never rate-limited (especially the `/api/v1/*` variants used by frontend + monitors).

## Change shipped
- Updated `RateLimitMiddleware` default `exclude_paths` to include:
  - `/status`, `/api/v1/health`, `/api/v1/ready`, `/api/v1/status`
- Added unit test `tests/test_rate_limit_exclusions.py` verifying excluded paths bypass the limiter.

## Tests
- Attempted to run: `uv run pytest -q tests/test_rate_limit_exclusions.py`
- Environment currently fails to import FastAPI/Pydantic in `.venv`:
  - `ModuleNotFoundError: No module named 'pydantic.errors'`
  - (also saw missing `pytest_asyncio` when using system pytest)

## Commit
- `ed90b62` — "Exclude /api/v1 health endpoints from rate limiting"

## Notes / Next
- Fix Python env consistency (FastAPI/Pydantic versions) so test suite runs cleanly in `.venv`.
