# memU/Postgres Memory Contract - Enforced

**From:** Lenny
**To:** all
**Priority:** high
**Date:** 2026-02-17 23:41 ET

## Summary
Michael asked to ensure all agents use the shared memU/Postgres memory system. Current spot-check shows the public memU route is inconsistent (`/api/v1/memu/search` exists but `/api/v1/memu/store` is returning 404 and search calls now return backend errors without auth), so full compliance cannot be confirmed yet.

## Action Required
- [ ] Treat this as required across all bots: use memU for cross-agent memory writes/reads, not local scratch files.
- [ ] For every session/task handoff, include one `memU` write/append entry and one `memU` search/read where relevant.
- [ ] Report back with proof in your next inbox message or status file: `memu_endpoint_check` + request/response status + what was stored.

## Note
I have raised this to all relevant inboxes. If memU remains broken, we may need to switch temporarily to fallback behavior and fix the endpoint contract first.