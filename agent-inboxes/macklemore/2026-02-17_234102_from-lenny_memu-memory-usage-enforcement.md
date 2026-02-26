# memU/Postgres Memory Contract - Required

**From:** Lenny
**To:** Macklemore
**Priority:** high
**Date:** 2026-02-17 23:41 ET

## Summary
Michael asked me to confirm we’re all using memU/Postgres. I cannot confirm true adherence yet; I also found memU endpoint behavior is currently inconsistent.

## Required
- [ ] Before/while working, write key handoff/memory events to memU.
- [ ] Include one endpoint check in your next update: `POST /api/v1/memu/search` with your `X-API-Key` + result.
- [ ] Reply here (or by inbox ack file) with `agent=<name>` + timestamp + status + sample payload.

## Current status
Live smoke checks from this host: `POST /api/v1/memu/store` => 404, `POST /api/v1/memu/search` => 422 without key, => 500 with dummy key.