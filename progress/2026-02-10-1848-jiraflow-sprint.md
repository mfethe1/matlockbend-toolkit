# JiraFlow 15-min sprint — 2026-02-10 18:48 ET

## Goal
Quick, shippable quality win around billing (revenue-critical): improve API schema stability + add regression coverage.

## Shipped
- Added explicit FastAPI `response_model=list[PlanResponse]` to `GET /api/v1/billing/plans`.
- Added new API test to validate:
  - only visible plans are returned
  - results are sorted by plan `sort_order`
  - response shape has expected core fields
- Fixed test environment config: added missing `BILLING_STRIPE_PUBLISHABLE_KEY` in `tests/conftest.py` to prevent config ValidationError.

## Tests
- `./.venv/bin/python -m pytest -q tests/api/test_billing_plans_endpoint.py`

## Commit
- `b619d50` — `test(billing): cover plans endpoint + fix stripe env in tests`

## Notes / Follow-ups
- There are many Pydantic deprecation warnings (class-based Config). Not touched in this sprint.
