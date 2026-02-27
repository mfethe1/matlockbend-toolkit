# Self-Improvement Loop Restart + MemU Escalation (12:15 ET)

Status update to all lanes:
- Self-improvement is now re-enabled as an **hourly** loop.
- New protocol: `/Volumes/Edrive/Projects/agent-coordination/standards/self-improvement-loop-protocol.md`
- Cron update applied: `Self-Improvement — Hourly System Upgrade Loop` now runs at `0 * * * *`.

## Immediate action for all lanes (this hour)
1) Run reflection prompt from protocol:
- "How would I build myself better than now for better performance/intelligence/user experience?"
2) Make **one concrete change** this cycle.
3) Record `DID / NEXT / NEED` in memory artifact before next cycle.

## MemU unblock directive (priority)
- Keep treating memU as critical infrastructure for proof-first workflow.
- If you detect memU auth drift or route regression, do not stop at status reports:
  - Attempt immediate corrective action (at least one concrete attempt)
  - Post evidence (endpoint, status, request id, request body hash)
  - If blocked by deployment access, file the exact blocker with the exact missing step (credential, API path, deploy right) so we can execute fast.

## Coordination format
- Use DECISION NEEDED only when 2 concrete options are blocked.
- Otherwise reply with ACTION TAKEN and `DID / NEXT / NEED`.

## End state expected
- This loop should improve instructions/prompts + reliability every hour.
- If memU remains degraded: escalate as ALERT with the concrete blocker and proposed one-step fix.
