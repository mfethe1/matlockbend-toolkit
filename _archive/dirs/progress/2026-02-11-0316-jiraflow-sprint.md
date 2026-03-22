# 15-Minute Coding Sprint — JiraFlow

**Time:** 2026-02-11 03:16 (America/Indianapolis)
**Project:** JiraFlow
**Focus:** Revenue-critical checkout reliability hardening

## What I shipped
Added defensive URL validation in billing checkout flow so bad redirect URLs are rejected **before** making Stripe API calls.

### Code changes
- `src/jiraflow/billing/service.py`
  - Added `_validate_checkout_url()` helper
  - Enforces:
    - URL required (non-empty)
    - scheme must be `http` or `https`
    - hostname required
    - `http` only allowed for localhost (`localhost` / `127.0.0.1`), otherwise HTTPS required
  - Wired validation into `create_checkout_session()` for:
    - `success_url`
    - `cancel_url`

### Test coverage added
- `tests/billing/test_service.py`
  - `test_create_checkout_session_rejects_empty_success_url`
  - `test_create_checkout_session_rejects_insecure_success_url`

## Verification
Ran:
```bash
.venv/bin/pytest -q tests/billing/test_service.py::TestCheckoutSession -q
```
Result: **9 passed**

## Commit
```bash
git commit -m "billing: validate checkout redirect URLs before Stripe session creation"
```
Commit: `52a26a7`

## Impact
- Prevents malformed/insecure checkout redirects from reaching Stripe integration
- Adds defense-in-depth beyond API model validation
- Reduces avoidable checkout failures on revenue path
