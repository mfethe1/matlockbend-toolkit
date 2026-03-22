# 2026-02-14 07:00 — JiraFlow — 15-min sprint

## Goal
Ship a concrete, high-leverage JiraFlow improvement in ~15 minutes.

## What I shipped
1) **Fixed a corrupted README.md** that contained NUL bytes (was detected as `file: data`), which breaks grep/search tooling and can confuse renderers.
2) **Documented the correct test runner** (`./scripts/test.sh`) so contributors reliably run tests inside the repo venv (ensures `pytest-asyncio` and other dev deps are present).

## Changes
- `README.md`
  - Removed 28 embedded NUL bytes (file now clean UTF-8 text)
  - Updated “Running Tests” section to recommend `./scripts/test.sh` and show venv activation fallback

## Tests
- `./scripts/test.sh -q tests/core/test_health_worker.py`

## Git
- Commit: `f871eae` — `docs: clean README null bytes and document test runner`

## Notes / Impact
- Developer productivity + fewer “pytest_asyncio missing” footguns.
- README now searchable (ripgrep no longer bails with binary-file match).
