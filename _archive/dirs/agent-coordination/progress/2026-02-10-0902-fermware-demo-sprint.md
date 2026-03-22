# FermWare Sprint — 2026-02-10 09:02 (America/Indianapolis)

## Goal (15-min sprint)
Quick, revenue-adjacent quality fix in **FermWare demo**: ensure the simulator UI starts with consistent initial conditions (metrics + charts).

## Change shipped
- **Fix:** App.tsx created `createInitialState()` twice (once for `state`, once for initial `history`).
  - While currently deterministic, this is brittle and can desync metrics vs the first chart point if initial state ever becomes randomized/time-seeded.
- **Implementation:** Create **one** `initialState` via lazy `useState(() => createInitialState())` and use it for both `state` and initial `history`.

## Tests
- `npm test`
  - ✅ All tests passing (2 test files, 6 tests)

## Commit
- `fermware-demo: keep initial chart history in sync with initial state`

## Files
- `fermware-demo/src/App.tsx`
