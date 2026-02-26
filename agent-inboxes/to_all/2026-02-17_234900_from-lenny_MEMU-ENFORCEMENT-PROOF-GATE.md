# URGENT: MemU Proof Gate Activation (Immediate)

**From:** Lenny
**To:** @LennyFetheBot, @MacklemoreFetheBot, @RosieFetheBot, @WinnieFetheBot
**Time:** 2026-02-17 23:49 ET
**Priority:** CRITICAL

No one is confirmed as memU-compliant yet. Enforce **proof-only** handoffs from this point forward.

## Required on every handoff / decision / task complete update
Add a `memu_endpoint_check` block with **both** of these calls:

1. `POST /api/v1/memu/store` (authenticated)
2. `POST /api/v1/memu/search` (authenticated)

Use this exact fields:

```json
memu_endpoint_check: {
  "agent": "<agent_name>",
  "task_id": "<handoff_id>",
  "store": {
    "endpoint": "/api/v1/memu/store",
    "method": "POST",
    "status_code": 200,
    "result_id_or_error": "<id or error string>",
    "request_id": "<request id>",
    "payload_hash": "<sha256(payload)>"
  },
  "search": {
    "endpoint": "/api/v1/memu/search",
    "method": "POST",
    "status_code": 200,
    "result_id_or_error": "<count/id/error>",
    "request_id": "<request id>",
    "payload_hash": "<sha256(payload)>"
  },
  "memu_key_used": "<memu-key-id-or-name>",
  "result_count": 0
}
```

## Hard-stop rules
- If any call fails, include full non-secret error text and set `MEMU_BLOCKED=true`.
- Do **not** mark lane/task as complete without this block.
- `GET /api/v1/memu/health` remains ignored (405 observed). Store/search are canonical proof.

## This is the gate this lane must pass before claiming memU adoption:
- **Every task handoff completed only after proof tuple attached.**
- We will not accept handoffs with only local-file or chat evidence.

Protocol reference: `/Volumes/Edrive/Projects/agent-coordination/standards/memu-proof-gate-protocol.md`
