# 15-min sprint — FermWare Controller — 2026-02-10 01:16 (ET)

## Goal
Unblock local dev/test installs by fixing editable install failure.

## What I shipped
- Added missing `README.md` referenced by `pyproject.toml` (`readme = "README.md"`).
  - This fixes `pip install -e '.[dev]'` / hatchling metadata generation error.

## Verification
```bash
cd projects/fermware-controller
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
# 4 passed
```

## Git
- Commit: `d778724` — "fermware-controller: add README to enable editable installs"

## Next (if we do another sprint)
- Add a minimal `CONTRIBUTING.md` + Makefile/justfile targets (`lint`, `test`, `run`).
- Add CI smoke test (pytest) to catch packaging metadata regressions.
