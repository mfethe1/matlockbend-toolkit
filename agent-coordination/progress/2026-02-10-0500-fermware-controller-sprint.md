# FermWare Controller — 15-min sprint (2026-02-10 05:00)

## Goal
Make dev/test workflow work out-of-the-box on macOS where `python` shim may not exist.

## Change shipped
- Updated `projects/fermware-controller/Makefile` to:
  - default `PYTHON ?= python3`
  - run tooling via `$(PYTHON) -m ...` (pytest/ruff/mypy) so the selected interpreter/venv is used
  - support overrides (e.g. `make PYTHON=.venv/bin/python test`)

## Verification
- Created a local venv with uv and installed dev deps
- Ran: `make PYTHON=.venv/bin/python test`
- Result: **12 passed**

## Notes
This removes a common onboarding papercut and makes CI/local usage more predictable across environments.
