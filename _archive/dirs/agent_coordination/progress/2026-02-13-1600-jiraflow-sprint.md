# JiraFlow 15-min Sprint — 2026-02-13 16:00 (America/Indianapolis)

## Goal
Make it easy/reproducible to run JiraFlow backend tests locally (Homebrew default Python is 3.14+, but project pins <3.14).

## Change shipped
Updated `scripts/quality-check.sh` to:
- Use `uv sync --group dev --python 3.13` when `uv` is available (ensures pytest-asyncio/etc are installed).
- Run commands via `uv run --python 3.13` (respects `requires-python` and avoids the system 3.14 interpreter).
- Add `FAST=1` mode to run **tests only** (useful while the Ruff lint backlog is large).
- Run pytest first in normal mode for faster signal.

### Usage
- Tests only:
  - `FAST=1 bash scripts/quality-check.sh`
- Full suite (tests + lint + mypy + bandit):
  - `bash scripts/quality-check.sh`

## Verification
- Ran: `FAST=1 bash scripts/quality-check.sh`
- Observed: pytest starts correctly under Python 3.13 with `pytest-asyncio` loaded (no `ModuleNotFoundError`).

## Commit
- `0878c53` — `test: make quality-check use uv py3.13 + FAST mode`
