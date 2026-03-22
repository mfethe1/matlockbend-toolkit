# JiraFlow Sprint (2026-02-13 08:00 EST)

## Goal
Add concrete test coverage for the Integrations page backend endpoint so onboarding regressions get caught in CI.

## Change shipped
- Added pytest coverage for `GET /api/v1/integrations`:
  - verifies an org with active GitHub + Jira integrations returns both providers
  - verifies token with no `org_id` returns an empty list (no error)

## Files
- `jira_agent_local/tests/integrations/test_list_integrations.py`

## How to run
```bash
cd jira_agent_local
uv run pytest -q tests/integrations/test_list_integrations.py
```

## Commit
- `7928c0a` — `test(integrations): cover list integrations endpoint`
