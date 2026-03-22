# JiraFlow 15-Minute Sprint — 2026-02-11 08:47 EST

## Focus
Fix onboarding GitHub installation URL generation so prospects always install the correct GitHub App (revenue-critical activation path).

## What I shipped

### 1) Onboarding GitHub install URL is now dynamic + stateful
- Updated `GET /api/v1/onboarding/github/install-url` in:
  - `src/jiraflow/api/routes/onboarding.py`
- Replaced hardcoded URL (`/apps/jiraflow/...`) with configured app name from settings.
- Added a generated `state` token (`onboarding-github:<token>`) and appended it to install URL query params.
- Response now includes:
  - `install_url`
  - `state`
  - `step`

### 2) Standardized app name config usage
- Added typed GitHub app name config in:
  - `src/jiraflow/core/config.py`
  - `GitHubSettings.app_name` default: `jiraflow-agent`
- Updated integrations route to use typed setting directly:
  - `src/jiraflow/api/routes/integrations.py`

### 3) Added test coverage
- Added onboarding test in:
  - `tests/api/test_onboarding.py`
- New test validates:
  - configured app slug is used in URL path
  - generated state is returned and included in URL query
  - response step is `connect_github`

## Validation
- Ran:
  - `.venv/bin/pytest -q tests/api/test_onboarding.py`
- Result:
  - `5 passed`

## Commit
- Repo: `jira_agent_local`
- Commit: `e781c78`
- Message: `fix(onboarding): generate configured GitHub app install URL with state`

## Impact
- Removes a hardcoded onboarding path that could point to the wrong GitHub App.
- Improves install-flow reliability and attribution continuity during onboarding.
- Directly supports conversion from signup → integration completion.
