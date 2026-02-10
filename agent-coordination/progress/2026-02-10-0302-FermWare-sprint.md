# 15-minute sprint — FermWare demo (2026-02-10 03:02 ET)

## Goal
Fix elapsed-time formatting edge case (avoid rendering `H:60`) and lock it in with a unit test.

## Changes
- Added exported helper `formatElapsedTime(hours)` that rounds via total minutes (prevents `1:60` display).
- Updated UI to use `formatElapsedTime(state.time)`.
- Added a vitest unit test covering the rounding edge case.

## Commands / Verification
- `npm test` (vitest) — PASS

## Files touched
- `fermware-demo/src/App.tsx`
- `fermware-demo/src/App.test.tsx`

## Notes
This is a small UX polish + correctness fix that prevents confusing header time display near hour boundaries.
