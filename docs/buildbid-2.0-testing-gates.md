# BuildBid 2.0 Tonight — Quality Gate Protocol

**Mandate (Michael):** every feature change requires unit, integration, and periodic E2E validation with no regressions.

## Default Gates by change size

### 1) Unit-level changes
Run:
- `cd /home/michael-fethe/.openclaw/workspace/bidcraft`
- `npm run test` or targeted `npx vitest related --run <changed files>`
- For verifier/type changes: add/execute rule-level unit tests in dedicated test file.

### 2) Integration checks
Run:
- `npx next build`
- Focus on impacted contract paths (API + estimate rendering + share endpoints)
- Smoke validation for DB/adapter shape changes in sample estimates.

### 3) Periodic E2E sweep
- At least every 2 major blocks or before every major PR handoff:
  - `npx tsx scripts/3d-layout-test.ts`
  - `BASE_URL=https://buildbid.app npx tsx scripts/e2e-test.ts`
- Known expected check: `Share page HTML contains Three.js canvas setup` is currently expected and should remain non-failing in the broader summary only if intentionally unchanged.

## Regression discipline
- No merge/feature handoff without:
  1. passing unit OR targeted tests
  2. passing build
  3. one integration smoke test output captured
  4. explicit `DID / NEXT / NEED` update in status files for each milestone.

## Coordination
- Every major feature deliverable should include:
  - artifact path list
  - validation outputs
  - follow-on risk list
- Keep writes in `memory/<date>.md` + `shared-state`/`status/<agent>.json` updates.
