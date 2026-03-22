# 15-Minute Coding Sprint — JiraFlow

**Time:** 2026-02-12 03:00 EST  
**Project:** JiraFlow  
**Focus:** Billing/promotion code robustness

## What I shipped
Implemented promotion code normalization in billing lookups so user-entered codes with whitespace/newlines/lowercase are handled consistently across service methods.

### Code changes
- Added `PromotionService._normalize_code(code: str) -> str` in:
  - `src/jiraflow/billing/promotions.py`
- Updated code paths to use normalization:
  - `_get_promotion_model(...)`
  - `validate_code(...)`
- Added test coverage in:
  - `tests/billing/test_promotions.py`
  - `test_validate_launch_promo_with_whitespace_and_lowercase`
  - `test_get_promotion_normalizes_code_input`

## Why this matters
Reduces checkout friction and failed promo redemptions from formatting mistakes (copy/paste spaces/newlines, lowercase input), directly improving conversion reliability in billing flows.

## Validation
Ran:
```bash
.venv/bin/pytest -q tests/billing/test_promotions.py
```
Result:
- **28 passed**

## Commit
- **Hash:** `f0ad9e4`
- **Message:** `billing: normalize promo codes on lookup and add coverage`
