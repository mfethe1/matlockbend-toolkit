# Test Run — 2026-02-20

## Results
- Total: 153
- Passed: 131
- Failed: 8
- Skipped: 14

## New Tests (HITL)
- POST /api/rfi SPEC_CONTRADICTION: FAIL (404 — not deployed)
- POST /api/rfi NIC_RISK: FAIL (404 — not deployed)
- POST /api/rfi generated_at: FAIL (404 — not deployed)
- POST /api/nic-scan detection: FAIL (404 — not deployed)
- POST /api/nic-scan empty: FAIL (404 — not deployed)
- POST /api/nic-scan missing text_blocks: FAIL (404 — not deployed)
- POST /api/nic-scan HIGH risk: FAIL (404 — not deployed)
- GET /demo-enterprise: FAIL (404 — not deployed)
- GET /api/rfi (wrong method): PASS

## Failures
All 8 failures share the same root cause:

**Root cause: Routes not deployed to production.** The route files exist on `origin/main` (`src/app/api/rfi/route.ts`, `src/app/api/nic-scan/route.ts`, `src/app/demo-enterprise/page.tsx`) but `https://buildbid.app` returns 404 for all three endpoints. The production deployment is either stale or the build failed after the routes were pushed.

### Bug fixes applied to test code
1. **NIC_RISK test** — added missing `spec_ref` field (route validates all 5 required fields)
2. **NIC scan HIGH risk test** — changed `"HIGH"` to `"high"` to match route's actual lowercase `risk_level` values

### Action items
- [ ] Investigate Railway deployment — trigger a fresh build or check build logs for errors
- [ ] Re-run tests once deployment confirms routes are live
