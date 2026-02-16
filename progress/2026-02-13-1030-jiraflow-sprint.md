# JiraFlow — 15-minute sprint (2026-02-13 10:30 ET)

## Goal
Quick win that reduces setup friction for contributors/devs on macOS/Linux where `python` may not exist.

## Shipped
Updated docs + script usage text to prefer `python3` (and mention `uv run` as an alternative):
- `CONTRIBUTING.md`: venv creation now uses `python3 -m venv ...` + note about `uv run`.
- `SECURITY_TEST_RESULTS.md`: test invocation now uses `python3` and adds an `uv run` alternative.
- `scripts/setup_wizard.py`: usage string updated to `python3 ...` + `uv` alternative.

## Verification
- `uv run python -m compileall -q scripts/setup_wizard.py`

## Commit
- `03f0ca5 docs: use python3/uv in setup instructions`

## Next (if time)
- Sweep remaining docs/scripts for `python ...` invocations and standardize on `python3`/`uv run`.
- Add a small `make test`/`just test` wrapper that always runs via `uv run`.
