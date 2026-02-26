# 2026-02-15 01:30 — JiraFlow — 15m Sprint

## Goal
Reduce dev friction: ensure tests run reliably on macOS machines where system Python may be 3.14+ (and where running `pytest` directly can fail due to missing plugins like `pytest-asyncio`).

## Change shipped
- Added `scripts/test.sh` as the single recommended entrypoint for running tests.
- Hardened `scripts/run_tests_uv.sh` so it **pins the Python interpreter** used by `uv sync` and `uv run` via `-p $PYTHON_VERSION`.
  - Also exports `UV_PROJECT_ENVIRONMENT=$VENV_DIR` so the venv location is deterministic.

This prevents `uv sync` from silently recreating the venv with a different Python than requested.

## How to use
```bash
./scripts/test.sh
./scripts/test.sh -q tests/core/test_health_worker.py
PYTHON_VERSION=3.13 ./scripts/test.sh
```

## Verification
```bash
./scripts/test.sh -q tests/core/test_health_worker.py
```
Result: **8 passed**.

## Commit
- `4316bf5` — `test: add scripts/test.sh wrapper + pin uv python for sync`
