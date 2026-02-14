# JiraFlow 15-min Sprint — 2026-02-13 06:15 (ET)

## Goal
Improve JiraFlow's technical-debt scanner so it **detects marker comments that have no trailing description** (e.g. `# TODO` / `# FIXME:`), instead of silently skipping them.

## Shipped
- Updated `CommentScanner` marker regexes to match marker-only comments.
- Improved `DebtItem` creation so empty marker comments produce a non-empty title/description (`(no details)`), preventing useless blank report rows.
- Added unit test coverage.

## Files changed
- `src/jiraflow/maintenance/tech_debt.py`
- `tests/core/test_tech_debt_comment_scanner.py`

## Test
```bash
uv run --extra dev pytest -q tests/core/test_tech_debt_comment_scanner.py
```

## Commit
- `4e042fb tech-debt: detect TODO/FIXME markers without descriptions`
