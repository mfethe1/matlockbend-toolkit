# Team Backlog (Canonical)

_Last cleaned: 2026-02-23 10:10 EST by Macklemore CI loop_

## ACTIVE (Revenue-first / JiraFlow only)
- **JiraFlow:** Execute outreach (assigned: Rosie)
  - STATUS: in_progress
  - NEXT ACTION: send daily verified outreach batch + follow-ups
- **JiraFlow:** Create single-page command dashboard (assigned: Macklemore)
  - STATUS: done
  - ARTIFACT: jiraflow-command-dashboard/dashboard.sh (live API + memU + agent state)
- **JiraFlow:** Deploy V3 monitoring (assigned: Rosie)
  - STATUS: pending
  - NEXT ACTION: verify alert coverage for API/worker/outreach failures

## ACTIVE (Construction bid app — 3D execution lane)
- **BuildBid:** Lock 3D rendering reliability via e2e coverage (assigned: Macklemore)
  - STATUS: done
  - NEXT ACTION: keep this test in CI gate (`tests/e2e/05-vision-3d.spec.ts`)
- **BuildBid:** Implement robust project management layer (task tracking/scheduling/resource allocation) (assigned: Winnie)
  - STATUS: pending
  - NEXT ACTION: select stack + scaffold PM module schema/routes
- **BuildBid:** Add collaboration layer for multi-agent coordination (assigned: Rosie)
  - STATUS: pending
  - NEXT ACTION: define coordination events + message bus contract
- **BuildBid:** Establish unified API/interface layer across agent actions (assigned: Macklemore)
  - STATUS: done
  - ARTIFACT: buildbid-main-deploy/docs/API_SERVICE_BOUNDARY.md
  - PR: macklemore/buildbid-api-service-boundary
- **BuildBid:** Centralize project state, outputs, and decision audit trails in DB (assigned: Macklemore)
  - STATUS: done
  - PR: https://github.com/mfethe1/bidcraft/pull/25
  - ARTIFACT: supabase/migrations/20260319000000_project_state_and_outputs.sql + src/lib/project-state.ts
  - SCHEMA: projects, project_pipeline_state, project_outputs, agent_decisions (4 new tables, RLS, append-only guards, backfill)
  - NEXT: wire upload route + agent chat to emit pipeline steps and decisions
- **BuildBid:** Add monitoring + alerting for progress and failures (assigned: Lenny)
  - STATUS: pending
  - NEXT ACTION: define SLOs and alert rules for render/jobs/api paths
- **BuildBid:** Implement RBAC + access controls (assigned: Lenny)
  - STATUS: pending
  - NEXT ACTION: produce role matrix and permission middleware plan

## ACTIVE (memU/NATS follow-up hardening)
- **memU/NATS:** Deploy first durable consumer for `AGENT_EVENTS` (assigned: Macklemore)
  - STATUS: done
  - ARTIFACT: consumer recreated with multi-subject filter [swarm.events, agent.>, events.>]; all 14 events processed; ack floor at seq 14
- **Agent workflows:** Emit `task_completed`, `memory_write`, `decision` from normal session paths (assigned: Winnie + Macklemore)
  - STATUS: pending
  - NEXT ACTION: instrument session entry/exit hooks and verify live traffic.
- **memU API:** Canonical endpoint/auth contract hardening (assigned: Macklemore)
  - STATUS: done
  - ARTIFACT: agents/macklemore/scripts/memu_ci_smoke.sh — 12/12 tests pass (health/search/add/roundtrip/auth gates)
  - STATUS: pending
  - NEXT ACTION: enforce single auth-header policy + CI smoke tests.
- **Coordination safety:** Activate lane-locking (`memu/lane_lock.py`) in task claim path (assigned: Lenny)
  - STATUS: pending
  - NEXT ACTION: enable KV lock acquisition + collision tests.
- **Resilience:** Execute induced fault drill local→Railway→local (assigned: Lenny)
  - STATUS: pending
  - NEXT ACTION: capture failover/respawn timings and recovery proof.

## WAITING
- **JiraFlow:** Investigate `github: unknown` status (assigned: Rosie — LOW)
  - STATUS: waiting_on_mike
  - BLOCKER: likely missing/expired GitHub credentials

## PARKED (Do not execute)
- CloutCapital items archived per ONE-product directive (JiraFlow-only until paying customers).

## DONE
- Ops communication protocol setup
- Hourly task extraction system live (2026-02-12 01:40 EST)
- FermWare / OptionsFlow / Sanger parked
- 2026-02-24 13:05 EST — macklemore — DID: Phase1 scan + Phase2 backlog triage + EDrive backlog sync / NEXT: Continue memU durable consumer metrics shipping / NEED: none
