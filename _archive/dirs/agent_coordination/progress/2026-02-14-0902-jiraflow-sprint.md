# JiraFlow 15-min Sprint — 2026-02-14 09:02 (ET)

## Goal
Quick, high-impact reliability/devex win: make it harder to run tests with the wrong Python env (missing pytest-asyncio), and ensure worker heartbeat staleness tests match current logic.

## Shipped
1) **scripts/test.sh now prefers `uv run pytest` when `uv` is installed**
- Uses pinned deps from `uv.lock`
- Avoids the common footgun where running system `pytest` fails due to missing plugins
- Still falls back to bootstrapping `.venv` if `uv` isn’t present

2) **Fixed stale worker heartbeat test**
- Updated `tests/core/test_health_worker.py` to generate a timestamp old enough to exceed the current staleness threshold (`min(ttl*stale_factor, interval*4)`).

## Commands / Validation
- `./scripts/test.sh tests/core/test_health_worker.py -q`

## Commit
- `bda6848` — `test: prefer uv in scripts/test.sh; fix stale worker heartbeat test`

## Notes
This makes worker-health monitoring changes safer (tests won’t silently go stale), and reduces local/dev CI friction.
