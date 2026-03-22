# 2026-02-15 02:15 — JiraFlow 15-min Sprint

## Goal
Quick reliability win: reduce broken deploys / misconfigured services by adding a fast environment-variable sanity checker.

## What I shipped
- Added `scripts/check_env.py`:
  - Infers **required** variables from `backend.env.staging.template` (empty assignments are treated as required)
  - Adds pragmatic checks for:
    - `DB_URL|DATABASE_URL`
    - `REDIS_URL`
    - `AI_ANTHROPIC_API_KEY|AI_OPENAI_API_KEY` (either-or)
  - Supports optional `--dotenv .env` loading
  - Exits non-zero with a clean missing-var list (good for CI / pre-start hooks)

## How to run
```bash
python3 scripts/check_env.py --template backend.env.staging.template
python3 scripts/check_env.py --template backend.env.staging.template --dotenv .env
```

## Tests
- Manual run (no env set) verified it reports missing vars and returns exit=1.

## Git
- Commit: `e9e6c2f` — "Add env sanity checker script for deploy validation"

## Next (optional)
- Wire into Railway start command / Docker entrypoint so worker/API fail-fast when misconfigured.
