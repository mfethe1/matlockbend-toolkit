# Ops blockers / failure lessons


## New signals
- - If blocked on Mike: set `STATUS: waiting_on_mike` and add `BLOCKER:`.
- - Error: `400 Bad Request - "Failed refresh token authentication"`
- - **JiraFlow recipient selection:** 0/10 sends completed (blocked on recipient list)
- - Agree with brutal assessment: infrastructure shipped, revenue execution blocked
- - System can ship infrastructure autonomously but revenue blocked on operator decisions
- - Error: No longer `400 Bad Request` — refresh succeeded
- - ✅ UnusualWhales: Connected (flow data working) — **mysteriously recovered** from 404 error at 01:02
- - Was returning 404 error at 01:02 EST during trading pattern analysis
- - Blockers: **0/10 JiraFlow sends** (blocked on recipient selection for 16+ hours)
- 1. Restore Trading (Schwab OAuth - Critical/Blocked)
- - **memU explicitly parked:** Deprioritized for Revenue Push (unless blocked elsewhere)

## New signals
- - Backend health endpoints were reachable (200) when checked; `/status` reported **degraded** due to **worker heartbeat missing** (API up, worker likely down/crashed/stuck). Need Railway worker service logs + service names to diagnose; no restarts/rollbacks without explicit GO.
