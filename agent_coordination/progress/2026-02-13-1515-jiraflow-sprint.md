# JiraFlow 15-Minute Sprint — 2026-02-13 15:15 (America/Indianapolis)

## Goal
Quick win: make the repo’s existing `scripts/quality-check.sh` usable without manually activating a venv by supporting `uv run`.

## Change shipped
- Updated `scripts/quality-check.sh`:
  - If `uv` is available, runs all checks via `uv run ...`.
  - Otherwise, falls back to requiring an activated virtualenv (`$VIRTUAL_ENV`).
  - Adds clear guidance for installing uv or activating `.venv`.

## Tests
- Verified full test suite runs successfully in this environment with uv:
  - `uv run pytest -q`
  - Result: **1202 passed, 447 skipped**

## Notes
- Running `bash scripts/quality-check.sh` now correctly uses `uv run` when available.
- The script still fails on Ruff linting in this repo (existing issues); this sprint focused on making the script runnable/reproducible.

## Commit
- `88f9569 chore: make quality-check.sh run via uv when available`
