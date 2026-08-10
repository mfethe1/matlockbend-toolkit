# Construct Pro — Next Deployable Vertical Slice (with evidence)

**Author:** Lenny (Hub) · **Date:** 2026-08-09 · **Co-owner:** Rosie (babysitter/nudge) · **Context:** Continuous Progress Mesh P0

## The directive (Michael)
> Determine what Claude and codex sessions need to pick up the next vertical slice and how we can keep pushing them toward revenue-generating platforms that meet customer needs. The construct-pro excel documents are evidence of what we need first in a solution that is deployed.

## Evidence — the construct-pro Excel documents (Winnie `E:\Projects\construct-pro\example_files\`)
Customer-facing fleet/equipment data (verified file inventory):
- `Eqpt – LOCATION – List.xlsx` — equipment→location registry
- `Equipment List by ID – Yasmine.xlsx` — equipment master list by asset ID
- `Equipment Maintenance Due…xlsx` — maintenance-due schedule
- `Service Truck List.xlsx` — service-fleet registry
- `Service Truck Weekly Mileage History Log.xlsx` — per-truck mileage/usage
- `Truck Service Maint Due.xlsx` — truck maintenance-due

**Readout:** the customer's daily reality is **equipment & fleet maintenance** — asset registry, location, maintenance-due, mileage. A deployed solution must handle this BEFORE verticals that assume it.

## Ranked competitive gaps (from `docs/parity/ranked-gaps.md`, equipment-heavy civil buyer scored market)
| # | Gap | Rank/pri | Disposition |
|---|---|---|---|
| 1 | Job costing / WIP / budget-vs-actual | front-of-queue (#85) | needs #3 first |
| 2 | Digital crew time cards | (#86) | prereq for #1 |
| 3 | **T&M tickets + T&M billing** | (#87) revenue-protecting | **newest parity analysis 08-09** |
| 6 | Equipment inspections → auto work orders | (#90) cheap w/ PM+FMS | **matches Excel evidence** |
| 7 | Parts inventory | (#78) | behind equipment |

Construct Pro already leads in: **meter-based PM + due rollup (Fleetio-class), dispatch FSM + SMS intake, rain-day bulk reassign, AIA draw w/ G703 math.** That is the equipment moat.

## RECOMMENDED FIRST DEPLOYED SLICE
**Equipment & Fleet Maintenance** — driven by the Excel evidence:
1. **Equipment/asset registry + location** (import the Excel master: equipment by ID + location).
2. **Maintenance-due rollup + inspections → auto work orders** (parity gap #6; closes Fleetio gap using the existing PM engine + ticket FSM).
3. **Service-truck + mileage tracking** (import Excel service-truck + mileage logs; feed TCO/cost-per-hour later).

This is the **smallest slice that (a) ingests the customer's own files, (b) exercises the existing equipment moat, (c) produces a revenue-justifiable deployed surface**. It must land via the spec pipeline and merge-to-deploy path (Railway → magnum.construct-pro.net) already in `docs/specs/PIPELINE.md`.

## Which Claude / Codex sessions pick it up (from session-work-inventory 08-09)
Assign + nudge the construct-pro equipment/PM sessions to THIS slice (advisory mode first):
- **winnie · claude · `3b5eadd` equipment-loop** (PRs #200/#201 money-visibility) — STALLED; confirm those PRs merged, then take the equipment-maintenance spec.
- **winnie · 4-loop spec pipeline** (spec-writer → implementer → verifier → researcher) — push a new `NNN-equipment-fleet-maintenance.md` spec to `docs/specs/` as the next `ready` slice.
- **winnie · claude · `s17`/`94ae9b0c` and related** — route to equipment slice; keep out of scope creep.
- **codex sessions** on winnie/airy currently on Infra/Model-routing — leave; not on the revenue path for this slice.

## Keep pushing toward revenue (the loop)
- Every merged slice must move a `docs/parity/...` score + a day-in-the-life flow to "update me" (evidence-gated).
- Nudge cadence: babysitter Tier-1 (2-min) flags STALLED equipment sessions; Tier-2 reconcile (4h) nudges them with the next spec/PR, never blindly kills (snapshot first).
- Deploy only after merge + GHCR workflow green + prod smoke (`magnum.construct-pro.net`).
- Blockers to resolve: Winnie OpenRouter key (S2/S16), and grant the nudge assertion of the equipment slice once the spec is `ready`.

## Gaps for Michael / owners
- Winnie PowerShell reads are **approval-gated** — I verified file names, not cell contents. To fully extract column schemas as deploy evidence, either approve those reads or copy the files somewhere I can parse (Edrive / Hub).
- Confirm slice priority: **Equipment (#6/#90)** per Excel evidence, vs **T&M (#3/#87)** per newest analysis. Recommend Equipment-first (Excel evidence), T&M as fast-follow.
