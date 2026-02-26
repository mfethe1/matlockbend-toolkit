# JiraFlow 15-Min Sprint (2026-02-12 02:16 EST)

## Task Chosen
Add a hard quantity guardrail in Stripe checkout service to prevent accidental overbilling from direct service callers.

## Why This Matters
- Revenue protection: avoids creating oversized Stripe checkout sessions (500+ seats) due to caller mistakes.
- API consistency: route layer already enforces `quantity <= 500`; service layer now enforces the same limit.
- Defense in depth: catches invalid usage from internal code paths, not just HTTP endpoints.

## Changes Shipped
1. `src/jiraflow/billing/service.py`
   - Added validation in `create_checkout_session`:
     - Raise `ValueError("quantity cannot exceed 500")` when `quantity > 500`.

2. `tests/billing/test_service.py`
   - Added `test_create_checkout_session_rejects_excessive_quantity` to lock behavior.

## Tests Run
```bash
.venv/bin/python -m pytest -q tests/billing/test_service.py -k "checkout_session_rejects_invalid_quantity or checkout_session_rejects_excessive_quantity"
```

Result: **2 passed**.

## Commit
Planned commit message:
`billing: enforce checkout quantity safety cap at service layer`
