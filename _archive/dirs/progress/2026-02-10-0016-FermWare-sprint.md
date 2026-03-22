# 15-min Sprint — FermWare (fermware-demo)
Time: 2026-02-10 00:16 (America/Indianapolis)

## Goal
Remove UI jank caused by the simulation interval restarting whenever setpoints change.

## Change shipped
- Updated simulation loop in `src/App.tsx` to use a `setpointsRef` so the `setInterval` loop **does not restart** on every setpoint tweak.
- Interval effect now depends only on `running` + `speed`.
- Added interval cleanup that nulls the ref.

## Why it matters
- Smoother UX at higher simulation speeds.
- Less work / fewer interval teardowns while users adjust controls.

## Tests / build
- `npm run build` ✅

## Git
- Commit: `de243eb` — `fermware-demo: avoid interval restart on setpoint changes`

## Files
- `fermware-demo/src/App.tsx`
