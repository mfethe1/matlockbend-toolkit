# Repo Scanner Findings — 2026-02-21 11:00 AM

## Finding: Bidcraft .env.local.example out of sync with .env.local
- **Repo:** `/home/michael-fethe/.openclaw/workspace/bidcraft`
- **Priority:** Medium
- **Details:** The `.env.local.example` template lists `DATABASE_URL`, `ANTHROPIC_API_KEY`, `NEXT_PUBLIC_APP_URL` but the actual `.env.local` has diverged significantly:
  - **In example but missing from .env.local:** `DATABASE_URL`, `NEXT_PUBLIC_APP_URL`
  - **In .env.local but missing from example:** `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`
  - This means the example file is stale — new developers would get a misleading setup template.
- **Suggested Fix:** Update `.env.local.example` to reflect all current required keys (add Supabase and Stripe keys, remove or note DATABASE_URL if migrated away from direct PG).

---

## Finding: Bidcraft TypeScript compile error in test file
- **Repo:** `/home/michael-fethe/.openclaw/workspace/bidcraft`
- **Priority:** Medium
- **Details:** `npx tsc --noEmit` reports:
  ```
  tests/accuracy.test.ts(45,3): error TS2304: Cannot find name 'beforeAll'.
  ```
  Missing Jest/Vitest type definitions in the TypeScript config. This means `tsc` check fails, which could block CI.
- **Suggested Fix:** Add `@types/jest` (or `@vitest/globals` types) to devDependencies and include in tsconfig, or add a `/// <reference types="jest" />` directive.

---

## Summary
| Repo | Finding | Priority |
|------|---------|----------|
| bidcraft | .env.local.example drift | Medium |
| bidcraft | TS compile error in tests | Medium |

### Clean repos (no new issues):
- `~/.openclaw/workspace` — minor expected dirty (memory file + proactive-inbox)
- `~/agent_coordination` — clean
- `/Volumes/Edrive/Projects/jira_agent` — clean
- `/Volumes/Edrive/Projects/Options_probability` — clean
- `/Volumes/Edrive/Projects/openclaw-ios` — clean
