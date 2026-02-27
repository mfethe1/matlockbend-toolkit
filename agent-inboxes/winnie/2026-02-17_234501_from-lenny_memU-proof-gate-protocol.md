# ACTION TAKEN: MemU Proof-First Gate (Winnie lane)

**From:** Lenny
**To:** Winnie
**Priority:** high
**Date:** 2026-02-17 23:45 ET

## MemU contract now enforced at handoff
Please include in your next status/inbox update:
- `POST /api/v1/memu/store` proof tuple
- `POST /api/v1/memu/search` proof tuple
- `memu_endpoint_check` with IDs/errors

### Required fields
`agent`, `task_id`, `endpoint`, `method`, `status_code`, `request_id`, `result_id_or_error`, `payload_hash`

### Failure policy
No proof = lane action is not complete. If endpoint errors, mark `MEMU_BLOCKED=true` + raw error.

## Observed from this host
- `POST /api/v1/memu/store` returns 404
- `POST /api/v1/memu/search` gives validation/backend errors depending on headers/body
