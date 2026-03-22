# JiraFlow 15-min sprint — 2026-02-13 02:45 (America/Indianapolis)

## Goal
Make the webhook health endpoint reflect whether key integrations are actually configured (instead of always returning "enabled"). This makes platform/uptime checks more truthful and helps debugging misconfigurations.

## Changes shipped
- Updated `GET /api/v1/webhooks/health` to return booleans for:
  - `jira`: configured iff `JIRA_CLIENT_ID` + `JIRA_CLIENT_SECRET` present
  - `github`: configured iff `GITHUB_APP_ID` + `GITHUB_PRIVATE_KEY` present
  - `stripe`: configured iff `BILLING_STRIPE_SECRET_KEY` + `BILLING_STRIPE_PUBLISHABLE_KEY` + `BILLING_STRIPE_WEBHOOK_SECRET` present
  - `gitlab`, `slack`: currently reported as `False` (no settings wired yet)
- Updated unit test to assert those fields are booleans.

## Tests
- `uv run pytest -k "WebhookHealth" -q`

## Commit
- `0543d07` — "Make webhook health reflect integration configuration"
