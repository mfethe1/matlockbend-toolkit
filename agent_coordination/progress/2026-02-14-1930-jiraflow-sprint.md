# JiraFlow 15-minute sprint — 2026-02-14 19:30 (America/Indianapolis)

## Goal
Quick reliability win: ensure FastAPI lifespan shutdown doesn’t crash due to missing `db` symbol.

## Change shipped
- **Fixed** `src/jiraflow/api/app.py` lifespan shutdown path to import `db` before calling `await db.close()`.
- Prevents a potential **NameError during graceful shutdown**, which can mask real shutdown issues and complicate deploy/restart behavior.

## Tests
- Ran: `uv run pytest tests/api/test_health.py -q` (15 tests passed)

## Commit
- `4033900` — "Fix API lifespan shutdown by importing db"

## Notes / impact
- Safer deploys & restarts: shutdown hooks now reliably close the DB pool instead of failing early.
