# 2026-02-10 08:47 — FermWare — 15-min sprint

## Goal
Fix a subtle bug in the fermentation simulator that produced incorrect Respiratory Quotient (RQ) values when oxygen uptake rate (OUR) was non-zero but < 1 mmol/L/h.

## Change shipped
- **Fixed RQ calculation** in `simulateStep()`:
  - Old: `CER / (OUR || 1)` (incorrectly forces denominator to 1 when OUR < 1)
  - New: `OUR > 1e-9 ? CER / OUR : 0`
- Added a **regression test** ensuring **RQ stays 1.0** when `rng=0.5` (so CER==OUR) even with OUR < 1.

## Tests
- `npm test` (vitest) ✅

## Commit
- `78ebfc9` — Fix respiratory quotient calculation at low OUR

## Notes
This is a small but important correctness fix for any UI/plotting that relies on RQ, especially early-stage/low-biomass conditions.