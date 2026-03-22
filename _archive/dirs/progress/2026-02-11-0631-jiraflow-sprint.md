# 15-Minute Sprint — JiraFlow

**Time:** 2026-02-11 06:31 (America/Indianapolis)
**Project:** JiraFlow
**Focus:** Billing webhook hardening (reliability + fraud/noise resistance)

## What I shipped
Implemented defensive validation in `BillingService.handle_webhook()` to **fail closed** on malformed Stripe webhook events instead of throwing unhandled `KeyError`/`TypeError` exceptions.

### Changes
- Added validation that Stripe webhook event is a dict.
- Added required field checks for:
  - `event.type`
  - `event.id`
  - `event.data.object` (must be a dict)
- Returns clear error: `ValueError("Malformed webhook payload")` when structure is invalid.

## Why this matters
- Prevents malformed or replay-garbage payloads from bubbling into internal server errors.
- Improves webhook endpoint resilience under noisy traffic or bad actors.
- Keeps billing event processing predictable (important for revenue events).

## Tests
Added/updated tests in `tests/billing/test_service.py`:
- `test_handle_malformed_event_missing_data_object`
- `test_handle_malformed_event_missing_event_id`

Executed:
```bash
uv run pytest -q tests/billing/test_service.py::TestWebhookHandling
```
Result: **12 passed**

## Commit
- **Hash:** `9552c72`
- **Message:** `fix(billing): reject malformed stripe webhook payloads`
