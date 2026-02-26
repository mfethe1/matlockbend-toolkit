# 15-Minute Coding Sprint — JiraFlow

- **Timestamp:** 2026-02-12 02:00 (America/Indianapolis)
- **Project:** JiraFlow
- **Focus:** Webhook reliability hardening

## Task Chosen
Prevent Jira webhook helper from throwing on malformed `organization_id` values.

## What I Shipped
1. Updated `_get_jira_org_and_integration` in `src/jiraflow/api/routes/webhooks.py`:
   - Added safe `UUID` parsing with `try/except`.
   - Returns `(None, None)` and logs `jira_webhook_invalid_org_id` instead of raising.
2. Added regression tests in `tests/api/routes/test_webhooks_helpers.py`:
   - Missing `organization_id` returns `(None, None)` and skips DB calls.
   - Invalid UUID returns `(None, None)` and skips DB calls.

## Validation
- Ran:
  - `uv run pytest tests/api/routes/test_webhooks_helpers.py`
- Result:
  - **2 passed**

## Commit
- **SHA:** `6906e1c`
- **Message:** `Handle invalid Jira org IDs in webhook helper`

## Impact
- Avoids avoidable 500s from malformed webhook payload metadata.
- Improves webhook ingestion resilience and keeps queue processing stable under noisy/external input.
