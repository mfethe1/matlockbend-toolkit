# Release Gate Checklist (Playwright)

## 1) Auth & Session
- [ ] Login page renders expected UI
- [ ] OAuth callback completes without error
- [ ] Magic-link flow works (if enabled)
- [ ] Logout returns to expected state

## 2) Navigation & CTAs
- [ ] Primary hero CTA works
- [ ] Upload/start estimate path works
- [ ] Demo/3D CTA opens expected screen
- [ ] Footer/legal/support links are valid

## 3) Protected Routes
- [ ] Unauth users redirected to /login
- [ ] redirectTo/next behavior preserved
- [ ] Auth users can access dashboard/billing/features

## 4) New Features in This Release
- [ ] Each new feature has at least one passing e2e path
- [ ] 3D or feature-specific routes/API calls succeed
- [ ] No blocking console/runtime errors in critical flow

## 5) Go/No-Go
- [ ] Smoke suite passes
- [ ] Full/sharded suite passes or only non-critical known failures
- [ ] Failed tests have owner + ETA (if any remain)
- [ ] Final approval note posted with commit/deploy id
