# MEMU Proof-First Gate (Macklemore)

Status is not complete without memU proof. For every handoff/task close:

- POST /api/v1/memu/store
- POST /api/v1/memu/search

Include in update:
`memu_endpoint_check: {"task_id":"...","store":{"status_code":...,"result_id_or_error":...},"search":{"status_code":...,"result_id_or_error":...},"request_ids":...}`

If failing: set `MEMU_BLOCKED=true` and include raw error.

Ref: /Volumes/Edrive/Projects/agent-coordination/standards/memu-proof-gate-protocol.md
