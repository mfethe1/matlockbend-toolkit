# H28: Test Environment Fix (DB/Secrets injection)

## Findings

The 31 skipped tests out of 569 are **intentional skips** caused by missing environment variables, designed to protect the test suite from throwing errors when a live environment or local database is not running. 

The skipped suites are:
- `tests/integration/agent-api.test.ts` (12 tests skipped) — Requires `NEXT_URL` (usually `http://localhost:3000`) and a running Next.js dev server.
- `tests/integration/upload-live.test.ts` (2 tests skipped) — Requires `RUN_LIVE_INTEGRATION=1`.
- `tests/security/rls-matrix.test.ts` (3 tests skipped) — Requires `RUN_RLS_TESTS=1`.
- `tests/security/rls-tenant.test.ts` (8 tests skipped) — Requires `SUPABASE_SERVICE_ROLE_KEY` to be set, indicating a local DB or valid staging DB is available for seeding admin credentials.
- `tests/integration/upload-api.test.ts` (6 tests skipped) — Requires `TEST_BEARER_TOKEN` representing an authenticated test user.

**Before Skipped Count:** 31 skipped tests  
**After Skipped Count:** 31 skipped tests  

**Blocker for resolving skips automatically:** 
The tests legitimately require a full local stack (Next.js server running + Supabase DB running). Since Docker is not running on the host, `npx supabase start` fails, meaning we cannot spin up the local DB.

**Fix Applied:**
1. Created `.env.test.example` with a clear, safe template that documents exactly what variables are required to activate the skipped test suites.
2. Kept the tests as intentionally skipped (using `skipIf()`) instead of letting them fail, because that is the correct behavior when the live server/db is absent in CI.

## DID
- Investigated the 31 skipped test cases.
- Identified the exact environment variables responsible for skips.
- Created `.env.test.example` with placeholder secrets/variables.
- Updated `STATUS.md`.

## NEXT
- A developer with Docker running needs to run `npx supabase start` and `npm run dev` locally, populate a `.env.test.local` using the new example file, and confirm those 31 tests pass locally.

## NEED
- Docker daemon access to fully spin up the local Supabase environment and run the DB-dependent tests.
