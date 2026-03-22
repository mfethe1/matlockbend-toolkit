# JiraFlow — 15-minute sprint (2026-02-13 09:00)

## Goal
Fail fast (with a clear error) when Stripe billing env vars are missing, instead of silently initializing Stripe with an empty key.

## Change shipped
- Updated `src/subscriptions/service.ts`:
  - Added `requireEnv(name)` helper.
  - Lazy-initialize Stripe via `getStripe()` which throws a clear startup/runtime error if `STRIPE_SECRET_KEY` is not set.
  - Replaced direct `stripe.*` calls with `getStripe().*`.

## Why it matters
Billing-related code should fail loudly and immediately when misconfigured; otherwise you get confusing downstream Stripe errors and wasted debugging time during revenue-critical deploys.

## Verification
- Change is small/syntactic; no project-level TS test runner found at repo root.

## Git
- `git add src/subscriptions/service.ts` completed.
- `git commit ...` appears to hang on the SMB-mounted repo (creates `.git/index.lock` and stalls). Next step: complete the commit from a local clone or troubleshoot git-on-SMB behavior.
