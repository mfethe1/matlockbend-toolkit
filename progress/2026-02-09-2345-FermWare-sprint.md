# 15-min Sprint — FermWare (Landing/Demo)

**When:** 2026-02-09 23:45 (America/Indianapolis)

## Goal
Add a clear revenue CTA to the FermWare demo so viewers can immediately request a sales/demo conversation.

## Change shipped
- Added **“Request a Demo”** CTA in the header (desktop+tablet) linking to `mailto:michael.fethe@protelynx.ai` with a prefilled subject.
- Added footer CTA link: “Want this for your bioprocess? Request a demo.”

## Files changed
- `fermware-demo/src/App.tsx`

## Verification
- `npm run build` ✅

## Notes / follow-ups
- Consider swapping the mailto CTA for a Cal.com scheduling link once the canonical booking URL is confirmed.
- Add mobile-visible CTA variant (currently hidden on small screens via `sm:inline-flex`).
