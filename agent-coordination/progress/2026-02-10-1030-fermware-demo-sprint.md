# 2026-02-10 10:30 — FermWare Demo — 15-min Sprint

## Goal
Quick quality win: keep simulated temperature values within a physically plausible range even with measurement noise.

## Change shipped
- **Clamp temperature output** in `simulateStep()` to **[20, 45] °C**.
- Added unit test assertion for temperature bounds.

## Why
Previously, temperature had noise applied with **no clamp**, so over long runs it could drift slightly outside the UI slider bounds (25–42 °C) / plausible process range. This is small but visible and undermines perceived realism.

## Tests
- `npm test` (vitest) — **pass**

## Commit
- `487c91d` — `fermware-demo: clamp temperature output to physical bounds`
