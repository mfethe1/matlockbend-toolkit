# JiraFlow 15-min sprint — 2026-02-10 19:30 ET

## Goal
Add a deterministic, revenue-critical contract test for the public pricing endpoint so the pricing table doesn’t silently drift (visibility/order).

## Shipped
- Added async test coverage for `GET /api/v1/billing/plans`:
  - asserts HTTP 200
  - asserts only `is_visible` plans are returned
  - asserts returned plan IDs match `PLANS` sorted by `sort_order`
  - basic schema sanity-check on response keys

## Commands
- `uv run --extra dev pytest -q tests/test_billing.py`

## Tests
- ✅ `3 passed` (billing tests)

## Commit
- `test(billing): add plans endpoint ordering/visibility contract test`
- Commit: `8fb1778`

## Notes / follow-ups
- Running tests with plain `pytest` failed due to missing `pytest_asyncio` in global env; `uv run --extra dev ...` works and provisions a local `.venv`.
