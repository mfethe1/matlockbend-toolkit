# Work Log - JiraFlow Agent Monetization Enhancements

**Date:** February 9, 2026  
**Project:** JiraFlow Agent  
**Focus:** Railway Staging Deployment

---

## Session: February 10, 2026 - Overnight Fixes (JiraFlow Staging)

### Summary
Fixed critical issues preventing the Staging environment from deploying and passing health checks.
- **Enabled Migrations:** Updated `railway.toml` to run `alembic upgrade head` on deploy (was previously skipped).
- **Fixed Health Checks:** Corrected bug in `health.py` where `check_anthropic` and `check_stripe` crashed due to incorrect settings access (`settings.anthropic` -> `settings.ai`).
- **Updated Documentation:** Clarified `REDIS_URL` requirement in `RAILWAY_STAGING_ENV_SETUP.md`.
- **Status:** Staging deployment triggered. Health check expected to pass after deploy.

### Changes Made
- `railway.toml`: Added migration command to `startCommand`.
- `src/jiraflow/core/health.py`: Fixed settings attribute errors.
- `RAILWAY_STAGING_ENV_SETUP.md`: Added `REDIS_URL` documentation.

---

## Session: February 9, 2026 - Railway Staging Deployment (Phase 2)

### Summary

Configured and partially deployed the Staging environment on Railway.
- Setup `railway.toml` for Backend and Frontend.
- Configured PostgreSQL and Redis services.
- Created `DEPLOY_STAGING.md` and `RAILWAY_STAGING_ENV_SETUP.md`.
- Verified local environment variables and auto-set common ones.
- **Status:** Blocked on missing external secrets (GitHub App, Stripe).

### Changes Made

- Created `deploy.ps1` and `redeploy.ps1` helper scripts.
- Created `railway.toml` in root and `frontend/`.
- Updated `next.config.js` for standalone output.
- Documented deployment process and missing variables.

---

## Session: February 8, 2026 - Stripe Coupon API Integration

### Summary

Completed Stripe coupon integration for the promotional codes system. Added methods to create, delete, and apply Stripe coupons from promotions. Fixed admin routes that incorrectly used in-memory dict instead of database methods.

### Changes Made

#### 1. Stripe Coupon Methods (PromotionService)

**File:** `src/jiraflow/billing/promotions.py` (MODIFIED)

Added 6 new methods:

| Method | Description |
|--------|-------------|
| `create_stripe_coupon()` | Creates Stripe coupon from promotion (percent/fixed discounts) |
| `delete_stripe_coupon()` | Deletes Stripe coupon and clears reference |
| `get_stripe_coupon_id()` | Retrieves Stripe coupon ID for a promotion code |
| `apply_coupon_to_subscription()` | Applies promotion coupon to existing subscription |
| `update_promotion()` | Updates promotion in database |
| `disable_promotion()` | Disables a promotion by code |

Features:
- Percent discounts create `percent_off` coupons
- Fixed discounts create `amount_off` coupons in USD
- Trial extensions skip coupon creation (handled differently)
- Duration mapping: 1 month → "once", 12+ months → "forever", else "repeating"
- Redemption limits and expiration dates synced to Stripe

#### 2. Admin Routes Fixes

**File:** `src/jiraflow/api/routes/billing.py` (MODIFIED)

Fixed 3 routes that incorrectly used `service._promotions` dict:

| Route | Before | After |
|-------|--------|-------|
| `POST /admin/promotions` | `service._promotions[...] = promo` | `await service.create_promotion(promo)` |
| `PATCH /admin/promotions/{code}` | `service._promotions[...] = promo` | `await service.update_promotion(promo)` |
| `DELETE /admin/promotions/{code}` | `promo.status = DISABLED; service._promotions[...] = promo` | `await service.disable_promotion(code)` |

#### 3. Test Coverage

**File:** `tests/billing/test_promotions.py` (MODIFIED)

Added 13 new tests in 2 new test classes:

**TestStripeIntegration (8 tests):**
- `test_create_stripe_coupon_percent` - Creates percent-off coupon
- `test_create_stripe_coupon_fixed` - Creates fixed amount coupon
- `test_create_stripe_coupon_trial_extension_returns_none` - Trial extensions skip coupon
- `test_delete_stripe_coupon` - Deletes coupon and clears reference
- `test_delete_stripe_coupon_no_coupon_returns_true` - No-op when no coupon
- `test_apply_coupon_to_subscription` - Applies coupon to subscription
- `test_apply_coupon_to_subscription_no_stripe_coupon` - Fails without Stripe coupon
- `test_apply_coupon_invalid_code` - Fails with invalid code

**TestPromotionManagement (5 tests):**
- `test_update_promotion` - Updates promotion fields
- `test_disable_promotion` - Disables promotion
- `test_disable_promotion_not_found` - Returns false for missing promo
- `test_get_stripe_coupon_id` - Retrieves coupon ID
- `test_get_stripe_coupon_id_not_found` - Returns None for missing promo

### Test Results

```
Billing Tests: 256 passed, 154 warnings
Promotion Tests: 26 passed (13 existing + 13 new)
```

### Files Changed Summary

| File | Status | Changes |
|------|--------|---------|
| `src/jiraflow/billing/promotions.py` | MODIFIED | +6 methods (~150 lines) |
| `src/jiraflow/api/routes/billing.py` | MODIFIED | Fixed 3 admin routes |
| `tests/billing/test_promotions.py` | MODIFIED | +13 tests (~180 lines) |

---

## Previous Session: February 2, 2026

**Date:** February 2, 2026  
**Project:** JiraFlow Agent  
**Focus:** Monetization Features Enhancement

---

## Summary

Enhanced the JiraFlow billing system with promotional codes and upgrade recommendation capabilities. All existing tests continue to pass (1073 tests), and 24 new tests were added for the new features.

---

## Changes Made

### 1. Promotional Codes System

**File:** `src/jiraflow/billing/promotions.py` (NEW)

Implemented a complete promotional codes system for marketing campaigns and customer acquisition:

- **`DiscountType` enum**: PERCENT, FIXED, TRIAL_EXTENSION
- **`Promotion` model**: Full promo code representation with:
  - Code validation (alphanumeric + dashes only)
  - Start/end date enforcement
  - Maximum redemption limits
  - Plan-specific restrictions
  - Minimum amount requirements
  - Discount calculations
- **`PromotionService`**: Business logic layer with:
  - Default promotions (JIRAFLOW2024 - 20% off, PARTNER50 - 50% off, TRIAL30 - 30-day trial extension)
  - Code validation with plan compatibility checking
  - Redemption tracking
  - Stripe coupon synchronization support
  - Applicable promotions listing

### 2. Upgrade Recommendations Engine

**File:** `src/jiraflow/billing/recommendations.py` (NEW)

Implemented intelligent upgrade recommendation system:

- **`UpgradeRecommendationService`**: Analyzes usage patterns and recommends plan upgrades:
  - Usage threshold detection (recommends upgrade at 80%+ utilization)
  - Category-based recommendations (tickets, agent_runs, api_calls, pr_generations)
  - Detailed justifications for upgrade suggestions
  - Annual savings calculator (2 months free on annual plans)
  - Plan feature comparison with gained/lost feature analysis

### 3. New API Endpoints

**File:** `src/jiraflow/api/routes/billing.py` (MODIFIED)

Added 5 new endpoints:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/billing/promotions/validate` | POST | Validate a promo code for a plan |
| `/billing/promotions/apply` | POST | Redeem a promo code |
| `/billing/recommendations/upgrade` | GET | Get personalized upgrade recommendation |
| `/billing/recommendations/savings` | GET | Calculate annual billing savings |
| `/billing/recommendations/compare` | GET | Compare features between two plans |

### 4. Module Exports

**File:** `src/jiraflow/billing/__init__.py` (MODIFIED)

Updated exports to include:
- `DiscountType`, `Promotion`, `PromotionService`
- `UpgradeRecommendationService`

### 5. Test Coverage

**Files:** 
- `tests/billing/test_promotions.py` (NEW) - 13 tests
- `tests/billing/test_recommendations.py` (NEW) - 11 tests

Test coverage includes:
- Percent and fixed discount calculations
- Promotion validity checks (dates, redemptions)
- Code validation and redemption flows
- Plan restriction enforcement
- Upgrade recommendation logic
- Annual savings calculations
- Plan comparison functionality

---

## Test Results

```
All Tests: 1073 passed, 446 skipped, 0 failures
New Tests: 24 passed (promotions: 13, recommendations: 11)
```

---

## Pre-existing Issues (Not Addressed)

- **Stripe type hints** in `src/jiraflow/billing/service.py`: Some LSP warnings about Stripe SDK types. These are pre-existing and not blocking.
- **Pydantic deprecation warnings**: Multiple files use class-based `Config` instead of `ConfigDict`. This is a codebase-wide pattern that should be addressed separately.
- **datetime.utcnow() deprecation**: Several files use deprecated `datetime.utcnow()`. Should be migrated to `datetime.now(datetime.UTC)`.

---

## Architecture Notes

### Existing Billing Infrastructure (Already Present)

The codebase already had a comprehensive billing system:

| Component | Description |
|-----------|-------------|
| `billing/models.py` | Plan definitions (Free/Starter/Team/Enterprise), subscriptions, usage records |
| `billing/service.py` | Full Stripe integration (checkout, subscriptions, webhooks, portal) |
| `billing/usage.py` | Usage tracking with Redis caching |
| `billing/metering.py` | Metered billing with overage calculations |
| `billing/notifications.py` | Slack-based billing alerts |
| `middleware/usage_limits.py` | Request-level usage enforcement |

### New Additions Complement Existing System

The promotional codes and recommendations integrate with the existing infrastructure:
- Promotions can sync with Stripe coupons
- Recommendations use existing plan limits from `PlanLimits`
- API endpoints follow existing route patterns

---

## Files Changed Summary

| File | Status | Lines |
|------|--------|-------|
| `src/jiraflow/billing/promotions.py` | NEW | ~310 |
| `src/jiraflow/billing/recommendations.py` | NEW | ~270 |
| `src/jiraflow/billing/__init__.py` | MODIFIED | +4 exports |
| `src/jiraflow/api/routes/billing.py` | MODIFIED | +~100 (5 endpoints) |
| `tests/billing/test_promotions.py` | NEW | ~180 |
| `tests/billing/test_recommendations.py` | NEW | ~150 |

---

## Next Steps (Suggested)

1. ~~**Database migrations**: Add tables for storing promotions and redemption history~~ ✅ Done
2. ~~**Stripe integration**: Wire up actual Stripe coupon API calls~~ ✅ Done
3. **Admin UI**: Build admin interface for managing promotions
4. **Analytics**: Track promotion effectiveness and conversion rates
5. **Email integration**: Send upgrade recommendation emails based on usage patterns
6. **Checkout flow integration**: Apply promo codes during checkout session creation
7. **Webhook handling**: Handle Stripe coupon events (coupon.created, coupon.deleted)
