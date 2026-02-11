# 15-Minute Sprint — JiraFlow

**Time:** 2026-02-11 02:46 EST  
**Project:** JiraFlow  
**Focus:** Revenue-critical billing hardening (checkout URL validation)

## Task Chosen
Harden Stripe checkout session input validation to prevent unsafe or invalid redirect URLs from reaching billing flow.

## What I Shipped
### 1) Backend validation added
File: `src/jiraflow/api/routes/billing.py`
- Added URL parsing/validation for `CreateCheckoutRequest.success_url` and `cancel_url`
- Enforced:
  - absolute `http(s)` URLs only
  - `https` required for non-localhost domains
  - localhost/http remains allowed for local development

### 2) Test coverage added
File: `tests/test_billing.py`
- Added model validation tests:
  - rejects non-http scheme (`javascript:`)
  - rejects non-https URL for non-localhost (`http://example.com/...`)

## Validation Run
- `python3 -m compileall src/jiraflow/api/routes/billing.py tests/test_billing.py` ✅
- Full pytest not runnable in this environment due to missing project test deps (`pytest_asyncio`, `structlog`) in current interpreter.

## Git
- **Commit:** `a2bfed3`
- **Message:** `billing: enforce safe checkout return URLs`

## Impact
- Reduces risk of malformed/unsafe redirect URLs breaking checkout conversion.
- Adds guardrails for production billing paths where dropped checkout sessions directly hurt revenue.
