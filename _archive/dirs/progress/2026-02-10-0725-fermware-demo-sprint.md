# 2026-02-10 07:25 — 15m Sprint (FermWare Demo)

## Goal
Fix a subtle simulator correctness issue: induction growth penalty should apply based on **time >= inductionTime**, even if the caller forgets to flip `setpoints.induced`.

## Changes Shipped
- Updated `calculateMu()` to treat the system as induced once `state.time >= setpoints.inductionTime`.
- Updated product formation logic in `simulateStep()` to use the same time-based induction condition.
- Added a regression test asserting biomass growth after induction matches the `induced: true` path.

## Files
- `fermware-demo/src/simulator.ts`
- `fermware-demo/src/simulator.test.ts`

## Tests
- `npm test` (vitest) — PASS

## Commit
- `fermware-demo: apply induction penalty based on time`
