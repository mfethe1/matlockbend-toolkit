# 15-Min Sprint Report — JiraFlow

**Time:** 2026-02-11 01:00 EST  
**Project:** JiraFlow  
**Focus:** Billing test reliability / CI unblock

## Task Chosen
Fix billing test suite failures caused by missing `mocker` fixture when `pytest-mock` is not installed in local/CI runtime.

## What I Shipped
- Added a lightweight fallback `mocker` fixture in `tests/conftest.py`.
- Implemented `_SimpleMocker` with support for:
  - `mocker.patch(...)`
  - `mocker.MagicMock`
  - auto-cleanup via `stopall()` in fixture teardown.

## Why This Matters
Before this change, billing tests failed with 6 hard errors (`fixture 'mocker' not found`).
This blocked quick validation of Stripe promo flows. Now tests run green even without external plugin dependency.

## Validation
Ran:
```bash
.venv/bin/pytest -q tests/billing -q
```
Result:
- **268 passed**
- **0 errors**
- **23 warnings** (non-blocking deprecation warnings)

## Commit
`7729df7` — `tests(billing): add fallback mocker fixture for pytest runs without pytest-mock`

## Next Fast Follow
Optional hardening: detect native `pytest-mock` and prefer it automatically, keeping fallback only when plugin is absent.
