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

## Winnie NOW
- **JiraFlow:** Execute outreach (assigned: Rosie)
  - Notes: Outbound Batch 1 (10 msgs) marked **CRITICAL** in 2026-02-12 00:00 log.
- **CloutCapital:** Setup Live Solana/Jupiter API (assigned: Rosie)

## Winnie NEXT
- **CloutCapital:** Build Python scrapers (assigned: Winnie)
- **CloutCapital:** Integrate Vision Parser (assigned: Macklemore)
- **CloutCapital:** Implement Sentiment Hedging (assigned: Rosie/Inbox)
- **JiraFlow:** Deploy V3 monitoring (assigned: Rosie)
- **JiraFlow:** Run Trading System Validation Checklist (assigned: Rosie)
- **JiraFlow:** Create single-page command dashboard (assigned: Macklemore)

## Winnie WAITING
- **JiraFlow:** Investigate `github: unknown` status (likely missing credentials) (assigned: Rosie — LOW)

## Winnie DONE
- **CloutCapital:** Risk Manager Implementation (assigned: Rosie)
- **CloutCapital:** Short Engine Execution Logic (assigned: Rosie)
- **Ops:** Setup communication protocol
- **Ops:** Confirmed Hourly Task Extraction System is live (2026-02-12 01:40 EST)
- **Admin:** Park FermWare, OptionsFlow, Sanger projects
