# 15-min Sprint — FermWare (Demo UI)

**When:** 2026-02-10 06:30 (America/Indianapolis)

## Goal
Quick UX win: make charts non-empty on initial load (before the first simulation tick) and after Reset.

## Changes shipped
- Seeded `history` state with the initial fermentation state so Recharts has data immediately.
- Updated **Reset** to also reset `history` to `[initial]` (instead of empty array).

## Tests
- `npm test` (vitest) ✅

## Commit
- `a69f32c` — `fermware-demo: seed charts with initial state and reset history`

## Notes / Follow-ups
- Vitest logs Recharts “width/height should be > 0” warnings in JSDOM; harmless, but we can stub `ResponsiveContainer` in tests later to silence.
