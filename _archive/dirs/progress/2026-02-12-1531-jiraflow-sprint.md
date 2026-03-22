# JiraFlow — 15-minute sprint (2026-02-12 15:31 ET)

## Goal
Quick win: improve reliability of usage-limit enforcement by centralizing exempt-path logic and adding unit tests to prevent regressions.

## Shipped
- Added `_is_exempt_path()` helper and reused it in both `check_usage_limit()` and `UsageLimitMiddleware.dispatch()`.
- Added fast unit tests covering:
  - exempt paths (health/docs + common prefixes)
  - usage type mapping for key endpoints

## Tests
- `pytest -q tests/api/test_usage_limits.py`

## Commit
- `5a56ace` — `test: cover usage limit path classification`
