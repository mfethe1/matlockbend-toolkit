---
name: release-qa-playwright
description: Methodically run pre-launch QA for web apps using Playwright, with focus on sign-in flows, primary buttons/CTAs, route protection, and newly shipped features (including 3D pages). Use when preparing a deployment, validating a hotfix, or preventing UI/auth regressions by splitting test execution across multiple sub-agents.
---

# Release QA (Playwright)

## Quick workflow

1. **Sync and install** in target repo.
2. **Run smoke first** (auth + landing + core feature path).
3. **Run full suite in parallel shards** using multiple sub-agents.
4. **Collect failures** (trace, screenshot, error context).
5. **Fix + re-run failed specs**, then final smoke pass.

## Commands

- Smoke:
  - `npx playwright test tests/e2e/01-landing.spec.ts tests/e2e/02-login.spec.ts tests/e2e/03-protected-routes.spec.ts --reporter=line`
- Full:
  - `npm run test:e2e`
- Single shard:
  - `npx playwright test --shard=1/4 --reporter=line`

## Sub-agent parallel pattern

When speed matters, dispatch 3–4 sub-agents, each running one shard:

- Agent A: `--shard=1/4`
- Agent B: `--shard=2/4`
- Agent C: `--shard=3/4`
- Agent D: `--shard=4/4`

Each agent must report:
- pass/fail summary
- failing spec paths
- trace artifact locations (`test-results/**/trace.zip`)
- whether auth/sign-in succeeded end-to-end

## Required gates before launch

- Sign-in works (OAuth + magic link if enabled).
- Route guards redirect correctly for unauth users.
- All primary CTA buttons navigate or trigger correct action.
- New features in this release have at least one passing e2e path.
- No critical Playwright failures remain.

## Artifacts to inspect on failure

- `test-results/**/error-context.md`
- `test-results/**/trace.zip`
- app logs / deployment logs for matching timestamps

## Resources

- Use `references/release-gate-checklist.md` for final go/no-go signoff.
- Use `scripts/run-release-qa.sh` for local smoke/full/sharded execution.
