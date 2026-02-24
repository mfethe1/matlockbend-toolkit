# Team Backlog (Canonical)

NOTE: Stale auto-generated Feb 13 block archived to BACKLOG_STALE_2026-02-13.md

--- Added from Winnie (2026-02-14 23:57 US Eastern Standard Time) ---

## MemU/NATS Follow-up (2026-02-23)
- **memU:** P0 deploy first durable consumer for `AGENT_EVENTS` (assigned: Macklemore)
  - STATUS: in_progress
  - NEXT ACTION: ship health/adoption consumer and publish processed/lag metrics.
- **Agents:** Wire session-path publishing (`task_completed`, `memory_write`, `decision`) (assigned: Winnie + Macklemore)
  - STATUS: pending
  - NEXT ACTION: instrument normal session workflows (not just test scripts).
- **memU:** Canonical API contract + auth header hardening (`/health`, `/memories`, `/search`, `/chat`) (assigned: Macklemore)
  - STATUS: pending
  - NEXT ACTION: enforce one header policy + add smoke tests.
- **memU:** Activate lane-locking via NATS KV (`memu/lane_lock.py`) (assigned: Lenny)
  - STATUS: pending
  - NEXT ACTION: enable in task-claim flow + prove duplicate prevention.
- **Infra:** Run tri-node failover/stability drill and document timings (assigned: Lenny)
  - STATUS: pending
  - NEXT ACTION: induced failure local→Railway→local recovery test.

## Lane-Lock Cleanup (2026-02-24)
- Archived stale CloutCapital/Winnie sections from active backlog to maintain JiraFlow-first scope.
- Keep active execution focused on MemU/NATS follow-up items above.
- If any archived item is still needed, re-add it with OWNER/STATUS/NEXT ACTION/BLOCKER fields.

## memU Memory System Upgrade Program (2026-02-24)

### P0 — Reliability + Contract Hardening (this week)
- **Task:** Standardize memU auth contract + fallback behavior (`X-MemU-Key` primary, `X-API-Key` compatibility) (OWNER: Macklemore)
  - STATUS: in_progress
  - NEXT ACTION: ship middleware contract test matrix (auth/no-auth/invalid-key/rate-limited) and publish in memU health report.
- **Task:** Remove false-green health states under 429 pressure (OWNER: Winnie + Macklemore)
  - STATUS: in_progress
  - NEXT ACTION: unify 429 handling across `memu_client.sh`, smoke tests, and cron checks with explicit `rate_limited` state.
- **Task:** Add write-read canary in every hourly guard (OWNER: Lenny)
  - STATUS: pending
  - NEXT ACTION: enforce authenticated `/add` + `/search-text` roundtrip proof and fail if missing.

### P1 — Memory Quality (next)
- **Task:** Implement staleness controls (`confidence`, `supersedes`, `expires`) at API validation layer (OWNER: Macklemore)
  - STATUS: pending
  - NEXT ACTION: add schema validation + warning on missing quality tags; reject malformed supersession references.
- **Task:** Add contradiction/staleness detector pass for high-impact memories (OWNER: Rosie)
  - STATUS: pending
  - NEXT ACTION: run daily job that flags conflicting active directives and expired entries for review.
- **Task:** Add hybrid retrieval scoring (semantic + recency + confidence) (OWNER: Rosie + Macklemore)
  - STATUS: pending
  - NEXT ACTION: create rerank prototype and compare against current retrieval on sample queries.

### P2 — Non-obvious leverage (R&D)
- **Task:** Memory compaction with reversible summaries (OWNER: Rosie)
  - STATUS: pending
  - NEXT ACTION: prototype summarize-with-citation blocks that preserve links to original memory IDs.
- **Task:** Multi-store retrieval fallback (vector + keyword + structured filters) (OWNER: Macklemore)
  - STATUS: pending
  - NEXT ACTION: define retrieval cascade to prevent misses from embedding drift.
- **Task:** Continuous memory benchmark gate (OWNER: Lenny)
  - STATUS: in_progress
  - NEXT ACTION: expand gate to track recall@k, stale-hit-rate, contradiction-rate, and latency p95.

### Routine (habit)
- **Task:** Weekly memU R&D sweep + prioritization refresh (OWNER: Team)
  - STATUS: active
  - NEXT ACTION: every Monday run literature/industry scan, re-rank backlog by impact/effort/risk, assign one P0 and one P1 ship target per agent.
