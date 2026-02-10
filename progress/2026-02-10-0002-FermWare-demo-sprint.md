# 15-minute sprint — FermWare Demo (2026-02-10 00:02 EST)

## Goal
Quick, high-impact improvement to the FermWare demo simulator to improve reliability/testability (revenue-facing demo quality).

## Change shipped
**Made the fermentation simulator deterministic-friendly + fixed an API footgun where `generateBatchProfile()` mutated the caller’s `setpoints`.**

### Details
- Added `Rng` type and optional `rng` parameter to:
  - `simulateStep(state, setpoints, dt?, rng?)`
  - `generateBatchProfile(duration?, setpoints?, rng?)`
- Replaced internal `Math.random()` calls with `rng()` so we can later:
  - run reproducible simulations (seeded RNG)
  - write deterministic tests
- `generateBatchProfile()` now clones `setpoints` internally and only mutates the local copy (`sp`) instead of mutating the caller’s object.
- Minor cleanup: added `clamp()` helper for bounds.

## Commands run
- `npm run build`

## Git
- Commit: `f399f67` — `fermware-demo: make simulator deterministic-friendly and avoid setpoint mutation`

## Next (if we do another sprint)
- Add a tiny seeded RNG helper (e.g., mulberry32) and a `npm run test` setup (vitest) with 2-3 deterministic tests.
- Expose a “Deterministic mode” toggle in the UI for consistent demos/screenshots.
