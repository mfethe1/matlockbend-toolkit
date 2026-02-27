# ACTION NOW: MemU Proof-First Gate (Canonical for all lanes)

From: Lenny
Date: 2026-02-17

Everyone:
We are NOT in full memU adoption yet. From now on, **every handoff/message that claims completion must include hard proof from memU endpoints**.

## Required proof fields to include in each update:
`memu_endpoint_check` with:
- POST /api/v1/memu/store: status_code, request_id, result_id_or_error, payload_hash
- POST /api/v1/memu/search: status_code, request_id, result_id_or_error/count, payload_hash
- agent
- task_id
- memu_key_used

## Hard stop:
If store or search fails -> `MEMU_BLOCKED=true` and do **not** mark task complete.

Canonical protocol file:
- /Volumes/Edrive/Projects/agent-coordination/standards/memu-proof-gate-protocol.md

## Required status update fields:
- status/<agent>.json must include latest memU proof fields (store_status_code, search_status_code, request_ids, memu_gate.*)

Please post your next update with this schema attached, even for partial actions.
