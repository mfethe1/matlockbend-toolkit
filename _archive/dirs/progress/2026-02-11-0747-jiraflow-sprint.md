# JiraFlow 15-Minute Sprint (2026-02-11 07:47 EST)

## Focus
Harden checkout redirect validation to reduce accidental token leakage and improve billing-flow security.

## Change Shipped
Rejected URL fragments (the `#...` portion) for Stripe checkout `success_url`/`cancel_url` in both:
- API request model validator (`CreateCheckoutRequest`)
- Billing service runtime validator (`BillingService._validate_checkout_url`)

Why this matters:
- Fragments are client-side only and never sent to server
- They can carry sensitive values (`#token=...`) that end up in browser history/screenshots
- Blocking them keeps redirect targets safer and consistent

## Files Updated
- `src/jiraflow/api/routes/billing.py`
- `src/jiraflow/billing/service.py`
- `tests/api/test_billing.py`
- `tests/billing/test_service.py`
- `tests/test_billing.py`

## Tests Run
```bash
.venv/bin/pytest -q tests/billing/test_service.py tests/api/test_billing.py tests/test_billing.py -k fragments
```
Result: **3 passed**

## Commit
`a9f1602` — **Harden checkout redirect URLs by rejecting fragments**
