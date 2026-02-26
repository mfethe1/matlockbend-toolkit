# 15-min Sprint — JiraFlow — 2026-02-14 03:30 (America/Indianapolis)

## Goal
Improve reliability/observability of JiraFlow background worker by hardening the Redis heartbeat that powers `/health` worker status.

## Change shipped
**Resilient worker heartbeat updates + cleanup**
- Heartbeat loop now:
  - clamps interval to a sane minimum (>=5s)
  - uses a slightly more forgiving TTL (`ttl = interval*2 + 5`)
  - re-initializes cache client best-effort if missing
  - logs clearer diagnostics
- Worker startup now writes an **immediate** heartbeat (so API health doesn’t wait for first loop tick)
- Worker shutdown now best-effort deletes the heartbeat key so `/health` can reflect worker down

## Files changed
- `src/jiraflow/worker/settings.py`

## Tests
- `python3 -m compileall -q src/jiraflow/worker/settings.py`

## Commit
- `df97364` — `worker: make Redis heartbeat more resilient`

## Next (if time)
- Confirm ARQ worker process is actually running in prod and updating `jiraflow:worker:health`.
- Add a tiny `/status` detail field showing heartbeat age + raw key name for faster on-call debugging.
