# JiraFlow 15-minute Sprint — 2026-02-13 18:45 (America/Indianapolis)

## Goal
Fix a high-friction CLI command so local operators/devs can quickly sanity-check configuration.

## Shipped
**Fixed `jiraflow status` CLI** to match the current `Settings` model:
- Use `settings.host/settings.port` (not `settings.api.port`)
- Correctly unwrap `SecretStr` for DB/Redis URLs
- Correct AI provider key paths (`settings.ai.*`) and make messaging accurate
- Add small note that this is a config sanity check (no network calls)

## Code
- File: `src/jiraflow/cli/main.py`
- Commit: `c1ee1ae` — "Fix jiraflow CLI status command to match Settings model"

## Tests
Not run on this host (Python deps like `typer` not installed in the global interpreter).

## Impact
Reduces confusion and prevents broken CLI output during onboarding / troubleshooting, improving time-to-first-success for JiraFlow deployments.
