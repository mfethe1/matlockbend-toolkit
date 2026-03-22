# 15-min sprint — FermWare Controller (2026-02-10 01:45 EST)

## Goal
Remove noisy pytest warning so test output/CI logs are clean.

## Change shipped
- Removed `asyncio_mode = "auto"` from `pyproject.toml` pytest config (was triggering `PytestConfigWarning: Unknown config option: asyncio_mode` when pytest-asyncio isn’t installed).
- Added a short comment explaining why the setting is omitted.

## Tests
- `pytest -q` (5 passed)

## Commit
- `be8e866` — `fermware-controller: remove pytest-asyncio setting to avoid warnings`

## Notes
This is a small “paper-cut” fix but improves signal/noise for every local test run and any CI environment that doesn’t install `pytest-asyncio`.
