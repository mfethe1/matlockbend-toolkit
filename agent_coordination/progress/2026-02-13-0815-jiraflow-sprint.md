# JiraFlow 15-min Sprint — 2026-02-13 08:15 (ET)

## Goal
Quick reliability win: fix tech-debt trend calculation that could crash across month/year boundaries.

## Change
- **Fixed:** `TechDebtTracker.get_trend()` now uses `timedelta(days=...)` instead of `datetime.replace(day=day-days)`.
  - Prevents `ValueError` when `day - days <= 0` (e.g., Feb 13 with `days=20`).
- **Added test:** `tests/core/test_tech_debt_tracker_trend.py` regression test verifying:
  - No crash for `days > current_day`
  - Correct filtering of history items

## Tests
- `uv run -m pytest -q tests/core/test_tech_debt_tracker_trend.py tests/core/test_tech_debt_comment_scanner.py`

## Commit
- `5b02e6c Fix tech debt trend cutoff across month boundaries`

## Notes / Next
- Consider switching `TechDebtTracker._history` to a typed dataclass and persisting snapshots (SQLite/JSONL) so trend survives restarts.
