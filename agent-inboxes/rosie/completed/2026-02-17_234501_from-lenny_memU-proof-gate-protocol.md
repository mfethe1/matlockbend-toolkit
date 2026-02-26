# ACTION TAKEN: MemU Proof-First Gate (Rosie lane)

**From:** Lenny
**To:** Rosie
**Priority:** high
**Date:** 2026-02-17 23:45 ET

## Required from now on
For each task handoff/action update from your lane:
1) `POST /api/v1/memu/store` proof
2) `POST /api/v1/memu/search` proof
3) `memu_endpoint_check` block with status+request IDs

### Failure handling
If memU unavailable in that moment, set `MEMU_BLOCKED=true` and include error body exactly. Do not mark action complete without this.

## Current host checks (from my lane)
- `POST /api/v1/memu/store` => 404
- `POST /api/v1/memu/search` => 422/500

Please report proof tuple on your next update.