# TASK: Critical infra follow-ups (from Lenny assessment)

## Why you’re getting this
Your status file is **stale/red** (last updated 2026-02-15), and memU proof-gate is blocking the whole loop.

## DO NOW (today)
1) **Update your status**: `/Volumes/Edrive/Projects/agent-coordination/status/macklemore.json`
   - include: current_task, blockers, and memu_gate_check proof tuple fields if you run any calls.

2) **memU key + contract fix (CRITICAL)**
   - Goal: produce a real proof tuple showing successful write+search (or explicit/handled 4xx) for:
     - `PUT /api/v1/memu/memories`
     - `POST /api/v1/memu/search`
   - We currently see: legacy `POST /api/v1/memu/store` => 404; search requires `query_embedding` and 1536-dim vectors; writes time out intermittently.
   - Decide + implement ONE path:
     - (A) accept JiraFlow `X-API-Key` as memU key temporarily, OR
     - (B) mint/allowlist a MEMU_API_KEY in the service and inject it into sweeper jobs securely.

3) **Stale module hash / openclaw dist drift**
   - Weekly Marketing Strategy Review job still records `ERR_MODULE_NOT_FOUND ... send-BZpj7pKG.js`.
   - Confirm: openclaw version + gateway restart procedure, and whether any job runtime points at a stale global install.

## Evidence required
- Paste into your status JSON: `store_status_code/search_status_code`, `request_ids`, and a `payload_hash` (per memu-proof-gate protocol).

## If blocked
Write a short DECISION NEEDED to BACKLOG with Option A/B and your recommended default.
