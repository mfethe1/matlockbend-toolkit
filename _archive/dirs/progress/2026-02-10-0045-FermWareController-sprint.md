# 15-minute sprint — FermWare Controller

**When:** 2026-02-10 00:45 (America/Indianapolis)

## Goal
Make `pytest` work out-of-the-box (without requiring an editable install) for the `projects/fermware-controller` repo.

## Change shipped
- Added `tests/conftest.py` to prepend the repo's `src/` directory onto `sys.path`.
  - Fixes `ModuleNotFoundError: No module named 'fermware'` during test collection when the package isn't installed.

## Verification
```bash
cd projects/fermware-controller
pytest -q
# 4 passed
```

## Notes
- Still seeing a `PytestConfigWarning: Unknown config option: asyncio_mode` because `pytest-asyncio` isn't installed in the current global env. It is listed under `[project.optional-dependencies].dev`; installing dev deps should remove the warning.
