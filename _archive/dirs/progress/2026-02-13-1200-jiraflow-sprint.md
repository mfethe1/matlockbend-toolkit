# JiraFlow — 15-min Sprint (2026-02-13 12:00 ET)

## Goal
Unblock local test/dev workflow: running `pytest`/FastAPI imports was failing on this host because the repo was being executed under Python 3.14, which currently breaks Pydantic/FastAPI (`ModuleNotFoundError: pydantic.errors`).

## Shipped
- **Pinned supported Python range** in `pyproject.toml`:
  - `requires-python = ">=3.11,<3.14"`
  - Added comment explaining why (Py 3.14+ currently unreliable for Pydantic/FastAPI as of 2026-02).
- Added `.python-version` set to `3.11.14` to steer `uv`/local tooling to a known-good interpreter.
- Made `uv sync --group dev` actually install test deps by adding them to `[dependency-groups].dev`:
  - `pytest`, `pytest-asyncio`, `pytest-cov` (+ existing `fakeredis`)

## Tests
- Could not complete a clean `pytest` run inside the existing `.venv` because it was created under **Python 3.14** and Pydantic import fails.
- Follow-up recommended: recreate the venv using Python 3.11/3.12 and rerun `pytest`.

## Commit
- `6261d4a Pin Python <3.14; add uv dev test deps`
