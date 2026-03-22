# JiraFlow 15-Minute Sprint — 2026-02-11 01:46 EST

## Task Chosen
Fix onboarding Jira OAuth auth URL endpoint to generate a real Atlassian authorization URL (instead of placeholder text), with config validation.

## Why This Matters
This is directly on the activation/revenue path: if onboarding users can’t connect Jira, they won’t convert.

## Changes Shipped
- Updated `GET /api/v1/onboarding/jira/auth-url` to:
  - Require `redirect_uri` query param
  - Validate Jira OAuth client is configured
  - Return `503 Jira OAuth is not configured` if missing
  - Generate secure onboarding state token (`onboarding:<random>`)
  - Return real Atlassian OAuth URL via `JiraClient.get_authorization_url(...)`
- Added tests in `tests/api/test_onboarding.py`:
  - happy path verifies real URL query params (`client_id`, `redirect_uri`, `state`)
  - misconfigured path returns 503 with clear error

## Validation
- Ran: `uv run pytest -q tests/api/test_onboarding.py`
- Result: `4 passed`

## Commit
- Pending commit from this sprint session.
