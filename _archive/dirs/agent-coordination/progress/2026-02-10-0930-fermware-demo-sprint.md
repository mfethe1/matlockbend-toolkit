# 2026-02-10 09:30 — FermWare Demo — 15-min Sprint

## Goal
Quick revenue-adjacent improvement: make the “Request a demo” CTA easy to repoint to a sales alias without touching code.

## Change shipped
- Added `buildDemoRequestHref(email)` helper and exported it.
- `App` now reads `VITE_DEMO_CONTACT_EMAIL` (falls back to `michael.fethe@protelynx.ai`) and builds the demo mailto link from that.
- Added unit test coverage for the helper.

## Tests
- `npm test` (vitest) — PASS

## Commit
- `8bb68fc` — `fermware-demo: make demo contact email configurable`

## Notes / Next
- Consider adding `VITE_DEMO_CONTACT_EMAIL` to a `.env.example` so deployers know it exists.
