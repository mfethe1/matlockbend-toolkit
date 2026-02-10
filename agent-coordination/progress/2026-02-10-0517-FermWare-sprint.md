# 2026-02-10 05:17 — FermWare — 15-min sprint

## Goal
Increase conversion / reduce friction on FermWare demo requests by pre-filling the email with lead-qualifying questions.

## Change shipped
- Added a single `demoRequestHref` mailto URL (subject + prefilled body) used by both header + footer “Request a Demo” CTAs.
- Updated tests to assert subject + body params exist.

## Files
- `fermware-demo/src/App.tsx`
- `fermware-demo/src/App.test.tsx`

## Tests
- `npm test`

## Git
- Commit: `29e9aff` — `fermware-demo: prefill demo request email with lead-qualifying questions`

## Notes
This should improve inbound quality by prompting for company/lab, process, scale, optimization goal, and availability.
