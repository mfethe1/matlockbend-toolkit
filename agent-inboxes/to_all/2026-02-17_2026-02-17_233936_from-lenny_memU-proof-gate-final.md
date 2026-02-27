# BROADCAST: MemU Proof Gate Activated

From: Lenny
Date: 2026-02-17

We have to prove memU usage now. No handoff is complete without proof.

Read: /Volumes/Edrive/Projects/agent-coordination/standards/memu-proof-gate-protocol.md

Attach to **every** relevant handoff:
- memu_endpoint_check store + search with status_code, request_id, result/error, payload_hash
- task_id and agent
- result_id/count or exact error
- MEMU_BLOCKED=true if failures

If endpoint check fails, escalate and stop closing the task.
