# Backlog SLA Report
Generated: 2026-03-03T16:01:38.312Z

## Summary
- Open items: 17
- SLA breaches: 0
- Missing required metadata (priority/owner/due_sprint): 0
- Missing/invalid timestamp metadata: 17

SLA rules enforced:
- P0 untouched > 6h => breach
- P1 untouched > 24h => breach
- If metadata is incomplete, item is marked `needs metadata`

## Items
| Line | Item | Priority | Owner | Due Sprint | Last Updated | Status |
|---:|---|---|---|---|---|---|
| 19 | Share-token propagation fix (new RLS requires x-share-token header in anonymous share views) | P1 | @unassigned | SPRINT-1 | needs-metadata | needs metadata: last_updated |
| 20 | Implement 3D quick wins: parametric Three.js primitives mapped to line items (from 3d-improvement-plan.md) | P1 | @unassigned | SPRINT-1 | needs-metadata | needs metadata: last_updated |
| 21 | Sub-contractor share view (third view mode hiding GC internal pricing) | P1 | @unassigned | SPRINT-1 | needs-metadata | needs metadata: last_updated |
| 22 | Fix skipped Playwright tests — make them runnable with proper mocking/auth | P1 | @unassigned | SPRINT-1 | needs-metadata | needs metadata: last_updated |
| 26 | Assembly-based line items (labor/material split in LineItem type) | P2 | @unassigned | SPRINT-2 | needs-metadata | needs metadata: last_updated |
| 27 | 3D QA validation agent (compare model vs estimate data) | P2 | @unassigned | SPRINT-2 | needs-metadata | needs metadata: last_updated |
| 28 | Fill hollow worker stubs (Hephaestus tools, empty job handlers) | P2 | @unassigned | SPRINT-2 | needs-metadata | needs metadata: last_updated |
| 29 | ITB workflow design + initial schema | P2 | @unassigned | SPRINT-2 | needs-metadata | needs metadata: last_updated |
| 32 | Sub-contractor ITB workflow (bid packages, submission, leveling) | P1 | @unassigned | BACKLOG | needs-metadata | needs metadata: last_updated |
| 33 | Assembly-based line items (labor/material split vs flat unitCost) | P1 | @unassigned | BACKLOG | needs-metadata | needs metadata: last_updated |
| 34 | Trade-specific 3D layers (MEP isolation) | P1 | @unassigned | BACKLOG | needs-metadata | needs metadata: last_updated |
| 35 | Bid leveling / side-by-side sub comparison for GCs | P1 | @unassigned | BACKLOG | needs-metadata | needs metadata: last_updated |
| 36 | "World Model" tab — not found in code, verify on live deploy | P1 | @unassigned | BACKLOG | needs-metadata | needs metadata: last_updated |
| 39 | Delete legacy /api/chat duplicate | P2 | @unassigned | BACKLOG | needs-metadata | needs metadata: last_updated |
| 40 | Consolidate /api/agent/route.ts and /api/agent/chat/route.ts | P2 | @unassigned | BACKLOG | needs-metadata | needs metadata: last_updated |
| 41 | Bundle size optimization | P2 | @unassigned | BACKLOG | needs-metadata | needs metadata: last_updated |
| 42 | Middleware scope tightening | P2 | @unassigned | BACKLOG | needs-metadata | needs metadata: last_updated |

## Normalization
Run `npm run backlog:normalize` to add machine-readable metadata placeholders.