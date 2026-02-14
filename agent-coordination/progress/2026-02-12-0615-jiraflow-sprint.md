# JiraFlow — 15-minute sprint (2026-02-12 06:15 ET)

## Goal
Make it easy to run JiraFlow backend quality checks/tests on a fresh machine where dependencies aren’t installed globally.

## Change shipped
- Updated `scripts/quality-check.sh` to:
  - Prefer an active virtualenv when present.
  - Fall back to running commands via `uv run` when no venv is active (so `pytest-asyncio` and other dev deps resolve correctly).
  - Provide clearer setup instructions when neither a venv nor `uv` is available.

## Validation
- Ran: `bash scripts/quality-check.sh` (no venv) → script correctly switched to `uv run`.
- Ruff step fails due to pre-existing repo lint issues (480 findings); script stops on first failing check as designed.

## Commit
- `9825e53` — `chore(dev): allow quality-check.sh to run via uv when no venv`

## Next (if we do another sprint)
- Add a `scripts/test.sh` wrapper that runs only `uv run pytest` (faster feedback loop than full ruff+mypy).
- Consider making lint non-blocking (optional flag) so devs can still run tests easily.
