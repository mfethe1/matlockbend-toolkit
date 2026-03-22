# JiraFlow 15-Minute Sprint (2026-02-11 02:31 EST)

## Task Chosen
Harden Jira webhook HMAC verification to be robust against header normalization by proxies/load balancers while preserving fail-closed behavior.

## Why This Matters
Webhook auth fragility can cause valid Jira events (ticket creation/updates) to be dropped, which directly impacts JiraFlow reliability and customer trust.

## Changes Shipped
1. **Signature parsing hardening** in `src/jiraflow/integrations/jira.py`
   - Trim surrounding whitespace from signature header.
   - Enforce `sha256=` scheme (case-insensitive).
   - Compare only digest values using timing-safe `hmac.compare_digest`.
2. **Test coverage added** in `tests/api/test_webhook_security.py`
   - Added test for uppercase scheme + surrounding whitespace.
   - Added test for rejecting wrong scheme (`sha1=`).

## Verification
Ran targeted tests with project venv:

```bash
.venv/bin/pytest -q \
  tests/api/test_webhook_security.py::TestWebhookSignatureVerification::test_jira_signature_verification_allows_header_case_and_whitespace \
  tests/api/test_webhook_security.py::TestWebhookSignatureVerification::test_jira_signature_verification_rejects_wrong_scheme \
  tests/api/test_webhook_security.py::TestWebhookSignatureVerification::test_jira_signature_verification_correct_format
```

Result: **3 passed**.

## Commit
Planned commit message:
`fix(webhooks): harden jira signature parsing and add normalization tests`
