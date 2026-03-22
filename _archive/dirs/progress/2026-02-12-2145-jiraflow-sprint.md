# JiraFlow 15-min Sprint — 2026-02-12 21:45 (America/Indianapolis)

## Goal
Prevent internal middleware from rate-limiting / usage-limiting operational endpoints (health + ops), so Kubernetes/monitoring can always reach them.

## Shipped
- **RateLimitMiddleware**: expanded default `exclude_paths` to include:
  - `/status`, `/version`, `/startup`, `/circuits` (in addition to `/health`, `/ready`)
- **Usage limits middleware**: expanded `EXEMPT_ENDPOINTS` to include the same ops endpoints.
- Added a small unit test file asserting these defaults:
  - `tests/api/test_middleware_exemptions.py`

## Tests
- Attempted: `pytest -q tests/api/test_middleware_exemptions.py`
- Blocked by missing dev dependency (`pytest-asyncio`) per `tests/conftest.py`.
  - Suggested fix: `uv sync --group dev` (or `make sync`) before rerunning.

## Commit
- `6cbf6a1` — Exclude ops endpoints from rate/usage limits
