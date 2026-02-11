# JiraFlow 15-Minute Sprint (2026-02-10 21:46 EST)

## Objective
Reduce Pydantic v2 deprecation risk in billing-related code by migrating `Promotion` model config to modern `ConfigDict` style.

## Change Implemented
- File: `src/jiraflow/billing/promotions.py`
- Updated import:
  - `from pydantic import BaseModel, ConfigDict, Field`
- Replaced legacy class-based config:
  - `class Config: from_attributes = True`
- With pydantic v2-native config:
  - `model_config = ConfigDict(from_attributes=True)`

## Impact
- Keeps billing/promotion model aligned with pydantic v2+ standards.
- Reduces future breakage risk as v3 removes class-based `Config` support.
- Touches revenue path (promo code redemption and Stripe coupon management).

## Validation
- ✅ `uv run pytest -q tests/billing/test_promotions.py::TestPromotion -q`
  - Result: `6 passed`
- ℹ️ Full promotions test file has pre-existing fixture issues (`mocker` missing in env), unrelated to this change.

## Commit
- Prepared in `jira_agent_local` repository.
