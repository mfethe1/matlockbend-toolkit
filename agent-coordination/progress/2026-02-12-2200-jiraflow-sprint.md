# JiraFlow 15-min sprint — 2026-02-12 22:00 (ET)

## Goal
Improve JiraFlow’s code review PatternAnalyzer so it reliably flags TODO/FIXME markers in common JS/TS multiline block comment styles.

## Shipped
- Expanded the `STYLE001` TODO/FIXME regex to catch multiline `/* ... */` comments where the TODO appears on a later line prefixed with `*`.
- Added unit test coverage for the multiline block comment case.

## Details
- Updated regex:
  - Before: `(?:/\*+\s*(?:TODO|FIXME)\b)`
  - After:  `(?:/\*+[\s\*]*(?:TODO|FIXME)\b)` (allows whitespace/newlines and leading `*`)

## Tests
- `pytest -q tests/core/test_code_review_pattern_analyzer.py`

## Commit
- `75b3f8e` — `code_review: detect TODOs in multiline /* */ comments`
