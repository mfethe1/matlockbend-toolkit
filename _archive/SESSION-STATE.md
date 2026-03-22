# SESSION-STATE.md — Active Working Memory

This file is the agent's "RAM" — survives compaction, restarts, distractions.

## Current Task
[Memory reliability upgrade for Telegram + cross-agent continuity]
- Apply stricter WAL behavior: write key facts before response
- Ensure long-term persistence for user directives
- Improve cross-session continuity through explicit handoff notes

## Key Context
- User reports memory loss after replies and wants stronger persistence
- User approved enabling stricter memory behavior now
- memU is available in stack but not consistently used as default recall/write path in this chat flow
- User notification preference: only send immediate alerts for critical items needing urgent attention; batch non-urgent updates for catch-up or once-daily digest

## Pending Actions
- [x] Add SESSION-STATE read requirement to AGENTS.md startup routine
- [x] Record this user directive in daily memory
- [ ] Add memU-backed write/read hook in automation path used by this chat (next implementation step)
- [ ] Run short validation after hook is enabled (write + retrieve)

## Recent Decisions
- 2026-02-23: User requested stronger memory; agent switched to strict memory mode and documented WAL-first behavior.
- 2026-02-23: AGENTS.md updated so future sessions load SESSION-STATE.md by default.
- 2026-02-24: Michael reaffirmed proactive-execution preference in group chat ("remember to proactively take actions like this"); treat as ongoing directive for reversible actions.
- 2026-02-24: Michael set explicit approval heuristic: implied YES by default on clear/reversible paths; only ask on irreversible/high-blast-radius actions. Before asking, run reflection check: "Is there a clear easy path forward?" If yes, execute without asking.
- 2026-02-24: Michael explicitly confirmed implied approval for ongoing shared-state/JetStream/memU implementation work and authorized continuation without extra check-ins.

## Memory Policy (WAL)
- If user says "remember" / gives preference / gives decision / corrects assistant:
  1) Write to SESSION-STATE.md and daily memory first
  2) Then respond to user
- Promote durable decisions to MEMORY.md when broadly useful beyond one day

---
*Last updated: 2026-02-23 17:10 EST*