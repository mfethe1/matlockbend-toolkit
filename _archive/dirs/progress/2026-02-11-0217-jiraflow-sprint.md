# JiraFlow 15-Minute Sprint (2026-02-11 02:17 EST)

## Objective
Harden Stripe billing configuration ingestion to prevent checkout failures caused by accidental whitespace in Stripe price IDs.

## Change Shipped
- Updated `apply_plan_overrides` in `src/jiraflow/billing/models.py` to normalize Stripe price IDs with a `_clean_price_id()` helper:
  - trims leading/trailing whitespace
  - treats blank values as missing
- Applied normalization to all plan Stripe price ID fields:
  - free monthly
  - starter monthly/annual
  - pro monthly/annual
  - team monthly/annual

## Why this matters
Revenue-critical: malformed env var values (e.g., copied with trailing spaces/newlines) can break checkout/subscription changes in production. This patch makes billing config resilient.

## Validation
- Added test: `test_apply_plan_overrides_strips_price_id_whitespace`
- Ran: `.venv/bin/pytest -q tests/billing/test_plan_overrides.py`
- Result: **3 passed**

## Commit
- `fix(billing): normalize stripe price IDs from env overrides`
