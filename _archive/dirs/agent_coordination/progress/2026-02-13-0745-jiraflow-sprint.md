# JiraFlow 15-min Sprint — 2026-02-13 07:45 ET

## Goal
Unbreak No-Code workflows API router + align BillingSettings validation with backend requirements.

## Shipped
### 1) Workflows API router fix
- `src/jiraflow/api/routes/workflows.py`
  - Added `prefix="/workflows"` to the module router.
  - Keeps collection routes at `""` (so `/workflows` works without a trailing slash).
  - Fixes FastAPI include_router error: `Prefix and path cannot be both empty`.

### 2) Billing settings validation (backend)
- `src/jiraflow/core/config.py`
  - Billing "enabled" detection no longer treats `stripe_publishable_key` as a backend requirement.
  - Validation no longer requires `BILLING_STRIPE_PUBLISHABLE_KEY`.
  - Added `populate_by_name=True` so tests/config can instantiate `BillingSettings(...)` with field names even when `validation_alias` is set.

## Tests
- `pytest tests/api/test_workflows.py` ✅
- `pytest tests/core/test_config_billing_settings.py` ✅

(Full suite still has 1 known failure in `tests/billing/test_service.py::TestCheckoutSession::test_create_checkout_session_no_customer`.)

## Commit
- `53d6405` — Fix workflows router prefix; relax billing settings validation
