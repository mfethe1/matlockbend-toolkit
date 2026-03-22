# 15-min Sprint — FermWare Demo (2026-02-10 02:32 ET)

## Goal
Quick revenue-impacting win: improve shareability/SEO of FermWare demo landing page and fix build errors so CI/deploys aren’t blocked.

## Shipped
- Added canonical/robots/theme-color + OpenGraph + Twitter meta tags to `fermware-demo/index.html`.
- Added basic JSON-LD structured data (`SoftwareApplication`) for FermWare.
- Fixed TypeScript build failures:
  - `vite.config.ts` now imports `defineConfig` from `vitest/config` so the `test:` key type-checks.
  - `src/App.test.tsx` now imports `describe/it/expect` from `vitest` so `tsc -b` passes.

## Verification
- `npm run build` ✅
- `npm test` ✅ (note: recharts logs width/height warnings in jsdom but test passes)

## Commit
- `376be8a` — `fermware-demo: add SEO/OG tags; fix vitest config types`

## Next (if we do another sprint)
- Replace placeholder OG image (`/vite.svg`) with a real social card + add it to `/public`.
- Add `twitter:site`/`twitter:creator` once handles are chosen.
- Consider a `/demo` canonical URL once deployed location is finalized.
