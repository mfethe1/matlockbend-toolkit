# BuildBid New Product Push — Night Work Kickoff (H10)

Owner group: All Agents (coordination via Mack + Lenny)
Request from Michael: start tonight and ship “wow” capability fast.

## Immediate assignments
- **Macklemore**: Own technical architecture for trade-aware estimator layer + dependency checker backend contract
  - Add trade schema fields to line items (tradeBucket, dependency graph tags, confidence modifiers)
  - Design world-model ingestion API extension (plot/context -> lot zoning constraints)
  - Draft implementation plan for 1-click export-ready package per trade

- **Winnie**: Own UX/product surfaces for user-facing “wow” path
  - Trade tabs in estimate review UI + trade-scoped approval/blocks
  - Visual blockers for prerequisite sequencing and zone conflicts
  - Fast demo screen for today: map/site context + generated layout variants + live quantity deltas

- **Rosie**: Own verification rule quality & market logic
  - Improve rule set with trade-specific feasibility heuristics
  - Add examples from civil/rough-in/interior/exterior edge cases and precedence rules
  - Propose hard blockers vs warnings taxonomy

- **Lenny (me)**: Own correctness and rollout
  - Extend current verifier with cross-trade dependency checks and structured finding export
  - Keep all existing SSR/3D constraints intact
  - Ship validation/tests and ensure deploy stability

## Success criteria for tonight
- One user-visible “wow” flow: import/upload -> trade-scoped review with at least one generated constructive conflict + suggested correction
- Trade tags and dependency flags persisted in estimate item model
- H10 status updated from IN_PROGRESS with short checkpoint in 2h
- No regression in existing next build/e2e baseline checks
