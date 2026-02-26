# 2026-02-10 11:30 — FermWare demo sprint

## Goal
Add a higher-intent CTA (schedule a call) to the FermWare demo header to increase conversion vs email-only.

## Changes shipped
- Added `Schedule a Call` header CTA (opens in new tab).
- Added `VITE_CALCOM_URL` env var support (defaults to `https://cal.com/` placeholder).
- Added `buildScheduleCallHref()` helper + tests.

## Commands
- `npm test`

## Notes
- Next: set `VITE_CALCOM_URL` to the real Cal.com event (e.g., a FermWare intro slot) in deployment env.
