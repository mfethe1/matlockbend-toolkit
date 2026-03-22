# 2026-02-10 07:30 — FermWare Controller — 15m Sprint

## Goal
Make it trivial to get a working dev/test environment so `pytest` doesn’t fail from missing deps when someone runs tests outside a venv.

## Change shipped
- Added `make venv` + `make bootstrap` targets.
- `bootstrap` now runs `python -m ensurepip --upgrade` before installing deps (fixes Python builds that create venvs without pip).
- Updated README “Option A” dev instructions to use `make bootstrap`.

## Commands
```bash
cd projects/fermware-controller
make bootstrap
.venv/bin/python -m pytest -q
```

## Test result
- `16 passed`

## Git
- Commit: `305fa6d` — `fermware-controller: add make bootstrap target (venv + ensurepip)`
