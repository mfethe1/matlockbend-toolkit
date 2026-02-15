# JiraFlow Sprint — 2026-02-15 03:15 (15 min)

## Goal
Quick reliability win: make rate limiting behave correctly + emit accurate headers for clients.

## Changes Shipped
- **Fixed rate limiter to NOT count denied requests** (previously always `ZADD`’d even when over limit).
- **Improved headers**:
  - `X-RateLimit-Reset` now reflects actual reset timestamp based on oldest request in the window.
  - `Retry-After` now reflects **seconds until reset** (not always the full window size).
- Added a unit test validating `Retry-After` semantics.

## Files
- `src/jiraflow/api/middleware/rate_limit.py`
- `tests/core/test_rate_limiter_headers.py`

## Tests
- `uv run pytest -q tests/core/test_rate_limiter_headers.py`

## Commit
- `90e57c0 Fix rate limit headers + avoid counting denied requests`
