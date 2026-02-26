# JiraFlow 15-minute sprint — 2026-02-12 05:30 (America/Indianapolis)

## Goal
Quick quality win in JiraFlow code review engine: improve detection of TODO-style markers so generated reviews catch more real-world comment patterns.

## Shipped
- Expanded `STYLE001` ("TODO Comment") rule to detect **TODO + FIXME** across:
  - Python `# TODO` / `# FIXME`
  - JS/TS `// TODO` / `// FIXME`
  - JS/TS block comments `/* TODO */` / `/* FIXME */`
- Added a focused unit test verifying detection + correct line numbers.
  - Test loads `code_review.py` directly to avoid `jiraflow/__init__.py` side effects pulling optional runtime deps.

## Code changes
- `src/jiraflow/excellence/code_review.py`
- `tests/core/test_code_review_pattern_analyzer.py`

## Tests
- Attempted: `pytest -q tests/core/test_code_review_pattern_analyzer.py`
- Result: test runner fails early due to missing `pytest_asyncio` from `tests/conftest.py` in this environment.
  - Next step: ensure the project dev deps are installed (or run via the intended venv/uv workflow), then re-run full test suite.

## Commit
- `2563c41` — `code_review: detect FIXME + block TODO comments`
