# JiraFlow 15-min sprint (2026-02-12 05:15 America/Indianapolis)

## Goal
Improve the JiraFlow staging test script so it’s safer + more reliable to run during outbound/demo prep.

## Shipped
- Added strict bash mode: `set -euo pipefail`
- Added dependency preflight checks for `curl` + `jq`
- Fixed ANSI color code typo for RED
- Added `--staging` / `--prod` flags + env overrides (`API_URL`, `FRONTEND_URL`, `ENVIRONMENT`)
- Script now prints target API/frontend and warns when running against production (creates a test user)

## Files changed
- `test-jiraflow-staging.sh`
- `agent-coordination/progress/2026-02-12-0515-jiraflow-sprint.md`

## How to run
```bash
bash test-jiraflow-staging.sh            # staging (default)
bash test-jiraflow-staging.sh --prod     # production
API_URL=... FRONTEND_URL=... bash test-jiraflow-staging.sh
```

## Notes
Did not run the full suite against Railway endpoints in this sprint (only syntax check) to avoid creating test users unnecessarily.
