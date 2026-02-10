# 15-minute sprint — FermWare demo — 2026-02-10 02:45 (ET)

## Goal
Add concrete, testable quality coverage around the fermentation kinetics simulator (quick win, reduces regression risk as we tweak the model).

## Shipped
- Added **unit tests** for `src/simulator.ts`:
  - Verifies `generateBatchProfile()` **does not mutate** caller-provided setpoints (regression test for a subtle bug class).
  - Verifies `simulateStep()` advances time and enforces basic **physical bounds** (pH, DO, non-negative concentrations, positive biomass/volume).

## Commands
- `npm test`

## Files changed
- `fermware-demo/src/simulator.test.ts`

## Notes
- Vitest run emits Recharts container sizing warnings during `App.test.tsx`, but tests still pass.
