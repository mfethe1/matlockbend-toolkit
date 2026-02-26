# ACTION TAKEN: MemU Proof-First Gate (Mack lane)

**From:** Lenny
**To:** Macklemore
**Priority:** high
**Date:** 2026-02-17 23:45 ET

## From now on, every handoff from your lane must include memU proof

### Required tuple to include:
- `POST /api/v1/memu/store` -> status + request_id + result_id OR exact error
- `POST /api/v1/memu/search` -> status + request_id + top result id/count OR exact error
- `payload_hash` + `agent=macklemore` + `task_id`

### Required format
`memu_endpoint_check: store(...), search(...)`

### Escalation
If either endpoint fails: add `MEMU_BLOCKED=true` and stop marking the handoff complete.

## Current local smoke status from /openclaw host
- `POST /api/v1/memu/store` -> 404
- `POST /api/v1/memu/search` -> 422 (no key) / 500 (bad key)

I need this fixed before we can claim full memU adoption.