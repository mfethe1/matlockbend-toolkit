# JiraFlow 15-min Sprint (2026-02-12 22:30 ET)

## Goal
Extend JiraFlow's code review PatternAnalyzer so STYLE001 (TODO/FIXME comment detection) also works for HTML comment syntax.

## Changes shipped
- Added `FileType.HTML` and extension mapping for `.html`/`.htm`.
- Expanded STYLE001 regex to detect:
  - `<!-- TODO ... -->`
  - `<!-- FIXME ... -->`
- Added unit test coverage for HTML TODO/FIXME detection.

## Tests
- `uv run -m pytest -q tests/core/test_code_review_pattern_analyzer.py`

## Commit
- `29b8c68` — "Code review: detect TODO/FIXME in HTML comments"
