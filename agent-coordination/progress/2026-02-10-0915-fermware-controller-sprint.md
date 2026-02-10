# FermWare Controller — 15m Sprint (2026-02-10 09:15 ET)

## Goal
Make `make test` / `make lint` / etc reliably use the project virtualenv when it exists, to avoid missing-dependency failures when developers accidentally run against system Python.

## Change shipped
- Updated `projects/fermware-controller/Makefile` so `PYTHON` defaults to `.venv/bin/python` when present (falls back to `python3` otherwise).
  - This keeps the Makefile ergonomic while preventing common "ModuleNotFoundError" issues.

## Verification
- Ran `make bootstrap` (created `.venv`, installed editable project + dev deps)
- Ran `make test`
  - Result: `11 passed`

## Commit
- `fermware-controller: default Makefile to venv python when present` (`50f6b24`)

## Notes / Impact
This removes a frequent footgun where `pytest` is run outside the venv and fails (e.g., missing `typer`). This should reduce onboarding friction and make CI/local runs more consistent.
