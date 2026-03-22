# JiraFlow 15-min sprint (2026-02-12 06:02 ET)

## Goal
Make JiraFlow’s test/dev workflow runnable out-of-the-box (avoid confusing `pytest_asyncio` missing-module failures when not in a venv).

## Shipped
- Added a **Makefile** with common dev commands:
  - `make sync` (installs deps incl. dev/test via `uv`)
  - `make test` (runs pytest via `uv`)
  - `make lint`, `make format`, `make typecheck`
- Updated **README.md** “Installation” section with a recommended `uv` flow + Makefile helpers.

## Verification
- `uv sync --group dev`
- `uv run pytest -q`
  - Result: **1301 passed, 447 skipped** (0 failures)

## Commit
- `ff4c4ea` — `devx: add uv/Makefile workflow for running tests`
