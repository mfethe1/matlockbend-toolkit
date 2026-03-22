# 2026-02-10 10:15 — FermWare Demo — 15-min Sprint

## Goal
Remove noisy Recharts container-size warnings from Vitest/JSDOM runs so CI output stays clean and failures are easier to spot.

## Change
- Mocked `recharts` `ResponsiveContainer` in Vitest setup to inject stable `width/height` into child charts.
- Kept the rest of `recharts` real via `vi.importActual`.

## Files
- `fermware-demo/src/test/setup.ts`

## Tests
- `cd fermware-demo && npm test`

## Notes
This eliminates the repeated warnings:
> The width(-1) and height(-1) of chart should be greater than 0
which are a known jsdom measurement artifact, not an app issue.
