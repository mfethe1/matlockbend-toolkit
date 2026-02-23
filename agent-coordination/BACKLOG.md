# Team Backlog (Canonical)

_Last cleaned: 2026-02-23 10:10 EST by Macklemore CI loop_

## ACTIVE (Revenue-first / JiraFlow only)
- **JiraFlow:** Execute outreach (assigned: Rosie)
  - STATUS: in_progress
  - NEXT ACTION: send daily verified outreach batch + follow-ups
- **JiraFlow:** Create single-page command dashboard (assigned: Macklemore)
  - STATUS: pending
  - NEXT ACTION: define MVP panel (pipeline counts, cron health, demos booked)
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
  - STATUS: pending
  - NEXT ACTION: draft service boundary + endpoint contract doc
- **BuildBid:** Centralize project state, outputs, and decision audit trails in DB (assigned: Macklemore)
  - STATUS: pending
  - NEXT ACTION: create schema proposal + migration plan
- **BuildBid:** Add monitoring + alerting for progress and failures (assigned: Lenny)
  - STATUS: pending
  - NEXT ACTION: define SLOs and alert rules for render/jobs/api paths
- **BuildBid:** Implement RBAC + access controls (assigned: Lenny)
  - STATUS: pending
  - NEXT ACTION: produce role matrix and permission middleware plan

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
