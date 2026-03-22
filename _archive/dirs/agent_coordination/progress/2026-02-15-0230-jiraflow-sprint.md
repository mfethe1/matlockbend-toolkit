# JiraFlow — 15-minute sprint (2026-02-15 02:30 ET)

## Goal
Make security testing docs match the repo’s reproducible `uv`-based test runner so devs don’t hit missing-deps / wrong-Python issues (macOS defaulting to Python 3.14+).

## Change shipped
- Updated **docs/SECURITY_TESTING.md** to replace raw `pytest ...` commands with `./scripts/test.sh ...` equivalents.
- Updated **docs/SECURITY.md** similarly.

## Tests
- Ran: `./scripts/test.sh -q tests/api/test_webhook_security.py -q`
- Result: **18 passed**

## Commit
- `9b46be8` — `docs: use uv test wrapper for security test commands`

## Notes
This avoids the common failure mode where `pytest` is invoked outside the pinned venv and fails with missing plugins like `pytest-asyncio`.
