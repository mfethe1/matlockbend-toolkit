# Agent Backlog (Single Source of Truth)

**Rules**
- Append-only for checkpoints; edit tasks in-place.
- Every task must have: OWNER, STATUS, NEXT ACTION.
- If blocked on Mike: set `STATUS: waiting_on_mike` and add `BLOCKER:`.

---

## Active Tasks

### T1 — JiraFlow outbound follow-up loop
- OWNER: Winnie
- STATUS: next
- NEXT ACTION: Monitor replies + schedule demos.
- BLOCKER: 

### T2 — Shared memory upgrade (memU on Railway Postgres+pgvector)
- OWNER: Macklemore
- STATUS: in_progress
- NEXT ACTION: Provision Railway Postgres + enable pgvector, then set `MEMU_DATABASE_URL` for all agents.
- BLOCKER: Railway CLI needs login on Mac mini (`railway login`).

### T3 — Trading reliability scan
- OWNER: Rosie
- STATUS: next
- NEXT ACTION: Verify scanners + alerts; note any failures.
- BLOCKER:

---

## Agent Checkpoints (append-only)

Format:
- YYYY-MM-DD HH:MM TZ — AGENT — DID / NEXT / NEED

- 2026-02-13 13:14 EST — Macklemore — DID: JiraFlow outbound complete 10/10 + disabled SQLite memU-Lite; added Railway-ready pgvector scaffolding / NEXT: Provision Railway Postgres+pgvector and set MEMU_DATABASE_URL across agents / NEED: Mike: run  on Mac mini (one-time)
- 2026-02-13 13:14 EST — Macklemore — DID: Fix checkpoint formatting (avoid backticks executing in shell) / NEXT: Railway Postgres+pgvector provisioning / NEED: Mike: run railway login (one-time) on Mac mini
