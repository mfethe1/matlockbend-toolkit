"""Promotional Codes & Discounts for JiraFlow subscriptions."""

from datetime import UTC, datetime
from enum import Enum
from typing import Any, List, Optional
from uuid import UUID, uuid4

import stripe
import structlog
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from jiraflow.billing.models import PLANS, PlanType
from jiraflow.billing.tables import PromotionModel, PromotionRedemptionModel
from jiraflow.core.config import settings

logger = structlog.get_logger()


class DiscountType(str, Enum):
    PERCENT = "percent"
    FIXED = "fixed"
    TRIAL_EXTENSION = "trial_extension"


class PromotionStatus(str, Enum):
    ACTIVE = "active"
    EXPIRED = "expired"
    EXHAUSTED = "exhausted"
    DISABLED = "disabled"


class Promotion(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    code: str
    name: str
    description: str | None = None

    discount_type: DiscountType
    discount_value: int
    duration_months: int = 1

    max_redemptions: int | None = None
    redemption_count: int = 0
    min_plan_type: PlanType = PlanType.STARTER

    valid_from: datetime
    valid_until: datetime | None = None
    status: PromotionStatus = PromotionStatus.ACTIVE

    stripe_coupon_id: str | None = None

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    class Config:
        from_attributes = True

    def is_valid(self) -> bool:
        now = datetime.now(UTC)

        # Ensure timezone-aware comparison
        if self.valid_from.tzinfo is None:
            valid_from = self.valid_from.replace(tzinfo=UTC)
        else:
            valid_from = self.valid_from

        if self.status != PromotionStatus.ACTIVE:
            return False
        if now < valid_from:
            return False

        if self.valid_until:
            if self.valid_until.tzinfo is None:
                valid_until = self.valid_until.replace(tzinfo=UTC)
            else:
                valid_until = self.valid_until
            if now > valid_until:
                return False

        if self.max_redemptions and self.redemption_count >= self.max_redemptions:
            return False

        return True

    def calculate_discount(self, original_price: int) -> int:
        if self.discount_type == DiscountType.PERCENT:
            discount_amount = int(original_price * self.discount_value / 100)
            return max(0, original_price - discount_amount)
        elif self.discount_type == DiscountType.FIXED:
            return max(0, original_price - self.discount_value)
        return original_price


class RedemptionResult(BaseModel):
    success: bool
    promotion: Promotion | None = None
    error: str | None = None
    discount_amount: int = 0
    final_price: int = 0


class PromotionService:
    def __init__(self, db: AsyncSession):
        api_key = settings.billing.stripe_secret_key
        if api_key:
            stripe.api_key = api_key.get_secret_value()
        self.db = db

    async def _get_promotion_model(self, code: str) -> PromotionModel | None:
        stmt = select(PromotionModel).where(PromotionModel.code == code.upper())
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_promotion(self, code: str) -> Promotion | None:
        model = await self._get_promotion_model(code)
        if not model:
            return None
        return Promotion.model_validate(model)

    async def create_promotion(self, promotion: Promotion) -> Promotion:
        model = PromotionModel(
            id=promotion.id,
            code=promotion.code.upper(),
            name=promotion.name,
            description=promotion.description,
            discount_type=promotion.discount_type.value,
            discount_value=promotion.discount_value,
            duration_months=promotion.duration_months,
            max_redemptions=promotion.max_redemptions,
            redemption_count=promotion.redemption_count,
            min_plan_type=promotion.min_plan_type.value,
            valid_from=promotion.valid_from,
            valid_until=promotion.valid_until,
            status=promotion.status.value,
            stripe_coupon_id=promotion.stripe_coupon_id,
        )
        self.db.add(model)
        await self.db.commit()
        await self.db.refresh(model)
        return Promotion.model_validate(model)

    async def validate_code(
        self,
        code: str,
        organization_id: UUID,
        plan_type: PlanType,
    ) -> RedemptionResult:
        code = code.upper().strip()

        # Check if already redeemed by this organization
        stmt = select(PromotionRedemptionModel).where(
            PromotionRedemptionModel.organization_id == organization_id,
            PromotionRedemptionModel.promotion_code == code,
        )
        result = await self.db.execute(stmt)
        existing_redemption = result.scalar_one_or_none()

        if existing_redemption:
            return RedemptionResult(
                success=False, error="Promotion code already redeemed by this organization"
            )

        promotion = await self.get_promotion(code)
        if not promotion:
            return RedemptionResult(success=False, error="Invalid promotion code")

        if not promotion.is_valid():
            if promotion.status == PromotionStatus.EXPIRED:
                return RedemptionResult(success=False, error="Promotion code has expired")
            if promotion.status == PromotionStatus.EXHAUSTED:
                return RedemptionResult(
                    success=False, error="Promotion code is no longer available"
                )
            return RedemptionResult(success=False, error="Promotion code is not valid")

        plan_order = {
            PlanType.FREE: 0,
            PlanType.STARTER: 1,
            PlanType.TEAM: 2,
            PlanType.ENTERPRISE: 3,
        }

        # Check plan eligibility
        if plan_order.get(plan_type, 0) < plan_order.get(promotion.min_plan_type, 0):
            return RedemptionResult(
                success=False,
                error=f"This code requires {promotion.min_plan_type.value} plan or higher",
            )

        plan = PLANS.get(plan_type)
        if not plan:
            return RedemptionResult(success=False, error="Invalid plan type")

        original_price = plan.price_monthly
        discount_amount = 0
        final_price = original_price

        if promotion.discount_type == DiscountType.TRIAL_EXTENSION:
            final_price = original_price
        else:
            final_price = promotion.calculate_discount(original_price)
            discount_amount = original_price - final_price

        return RedemptionResult(
            success=True,
            promotion=promotion,
            discount_amount=discount_amount,
            final_price=final_price,
        )

    async def redeem_code(
        self,
        code: str,
        organization_id: UUID,
        plan_type: PlanType,
        user_id: UUID | None = None,
    ) -> RedemptionResult:
        result = await self.validate_code(code, organization_id, plan_type)

        if not result.success or not result.promotion:
            return result

        promotion = result.promotion
        promo_model = await self._get_promotion_model(code)  # fetch model again for update
        if not promo_model:
            return RedemptionResult(success=False, error="Promotion not found during redemption")

        # Update usage
        promo_model.redemption_count += 1
        if (
            promo_model.max_redemptions
            and promo_model.redemption_count >= promo_model.max_redemptions
        ):
            promo_model.status = PromotionStatus.EXHAUSTED.value

        # Record redemption
        plan = PLANS.get(plan_type)
        original_price = plan.price_monthly if plan else 0

        redemption = PromotionRedemptionModel(
            promotion_id=promo_model.id,
            organization_id=organization_id,
            promotion_code=code,
            plan_type=plan_type.value,
            discount_amount=result.discount_amount,
            original_price=original_price,
            final_price=result.final_price,
            redeemed_by_user_id=user_id,
            stripe_coupon_applied=bool(promo_model.stripe_coupon_id),
        )
        self.db.add(redemption)

        await self.db.commit()
        await self.db.refresh(promo_model)

        # Update returned promotion object
        result.promotion = Promotion.model_validate(promo_model)

        logger.info(
            "promotion_redeemed",
            code=code,
            organization_id=str(organization_id),
            plan_type=plan_type.value,
            discount_amount=result.discount_amount,
        )

        return result

    async def list_promotions(self, active_only: bool = True) -> list[Promotion]:
        stmt = select(PromotionModel)
        if active_only:
            stmt = stmt.where(PromotionModel.status == PromotionStatus.ACTIVE.value)

        result = await self.db.execute(stmt)
        models = result.scalars().all()
        return [Promotion.model_validate(m) for m in models]

    async def get_applicable_promotions(self, plan_type: PlanType) -> list[Promotion]:
        plan_order = {
            PlanType.FREE: 0,
            PlanType.STARTER: 1,
            PlanType.TEAM: 2,
            PlanType.ENTERPRISE: 3,
        }
        current_plan_order = plan_order.get(plan_type, 0)

        stmt = select(PromotionModel).where(PromotionModel.status == PromotionStatus.ACTIVE.value)
        result = await self.db.execute(stmt)
        all_promos = result.scalars().all()

        applicable = []
        for model in all_promos:
            promo = Promotion.model_validate(model)
            min_order = plan_order.get(promo.min_plan_type, 0)
            if current_plan_order >= min_order and promo.is_valid():
                applicable.append(promo)

        return applicable

    async def create_stripe_coupon(self, promotion: Promotion) -> str | None:
        """Create a Stripe coupon from a promotion and update the promotion with the coupon ID.

        Args:
            promotion: The promotion to create a Stripe coupon for.

        Returns:
            The Stripe coupon ID if successful, None otherwise.
        """
        try:
            coupon_params: dict[str, Any] = {
                "id": f"promo_{promotion.code.upper()}",
                "name": promotion.name,
                "metadata": {
                    "promotion_id": str(promotion.id),
                    "promotion_code": promotion.code,
                },
            }

            if promotion.discount_type == DiscountType.PERCENT:
                coupon_params["percent_off"] = promotion.discount_value
            elif promotion.discount_type == DiscountType.FIXED:
                coupon_params["amount_off"] = promotion.discount_value
                coupon_params["currency"] = "usd"
            elif promotion.discount_type == DiscountType.TRIAL_EXTENSION:
                logger.info(
                    "trial_extension_promotion",
                    code=promotion.code,
                    days=promotion.discount_value,
                )
                return None

            if promotion.duration_months == 1:
                coupon_params["duration"] = "once"
            elif promotion.duration_months >= 12:
                coupon_params["duration"] = "forever"
            else:
                coupon_params["duration"] = "repeating"
                coupon_params["duration_in_months"] = promotion.duration_months

            if promotion.max_redemptions:
                coupon_params["max_redemptions"] = promotion.max_redemptions

            if promotion.valid_until:
                coupon_params["redeem_by"] = int(promotion.valid_until.timestamp())

            coupon = stripe.Coupon.create(**coupon_params)

            model = await self._get_promotion_model(promotion.code)
            if model:
                model.stripe_coupon_id = coupon.id
                await self.db.commit()

            logger.info(
                "stripe_coupon_created",
                code=promotion.code,
                stripe_coupon_id=coupon.id,
            )

            return coupon.id

        except stripe.error.StripeError as e:
            logger.error(
                "stripe_coupon_creation_failed",
                code=promotion.code,
                error=str(e),
            )
            raise

    async def delete_stripe_coupon(self, promotion: Promotion) -> bool:
        """Delete a Stripe coupon associated with a promotion.

        Args:
            promotion: The promotion whose Stripe coupon should be deleted.

        Returns:
            True if successful, False otherwise.
        """
        if not promotion.stripe_coupon_id:
            return True

        try:
            stripe.Coupon.delete(promotion.stripe_coupon_id)

            model = await self._get_promotion_model(promotion.code)
            if model:
                model.stripe_coupon_id = None
                await self.db.commit()

            logger.info(
                "stripe_coupon_deleted",
                code=promotion.code,
                stripe_coupon_id=promotion.stripe_coupon_id,
            )

            return True

        except stripe.error.StripeError as e:
            logger.error(
                "stripe_coupon_deletion_failed",
                code=promotion.code,
                error=str(e),
            )
            return False

    async def get_stripe_coupon_id(self, code: str) -> str | None:
        """Get the Stripe coupon ID for a promotion code.

        Args:
            code: The promotion code to look up.

        Returns:
            The Stripe coupon ID if available, None otherwise.
        """
        promotion = await self.get_promotion(code)
        if not promotion:
            return None
        return promotion.stripe_coupon_id

    async def apply_coupon_to_subscription(
        self,
        subscription_id: str,
        code: str,
        organization_id: UUID,
    ) -> bool:
        """Apply a promotion coupon to an existing Stripe subscription.

        Args:
            subscription_id: The Stripe subscription ID.
            code: The promotion code to apply.
            organization_id: The organization ID for validation.

        Returns:
            True if the coupon was applied successfully, False otherwise.
        """
        promotion = await self.get_promotion(code)
        if not promotion:
            logger.warning("apply_coupon_promotion_not_found", code=code)
            return False

        if not promotion.stripe_coupon_id:
            logger.warning("apply_coupon_no_stripe_coupon", code=code)
            return False

        if not promotion.is_valid():
            logger.warning("apply_coupon_invalid_promotion", code=code)
            return False

        try:
            stripe.Subscription.modify(
                subscription_id,
                coupon=promotion.stripe_coupon_id,
            )

            logger.info(
                "coupon_applied_to_subscription",
                code=code,
                subscription_id=subscription_id,
                organization_id=str(organization_id),
            )

            return True

        except stripe.error.StripeError as e:
            logger.error(
                "apply_coupon_to_subscription_failed",
                code=code,
                subscription_id=subscription_id,
                error=str(e),
            )
            return False

    async def update_promotion(self, promotion: Promotion) -> Promotion:
        """Update an existing promotion in the database.

        Args:
            promotion: The promotion with updated fields.

        Returns:
            The updated promotion.
        """
        model = await self._get_promotion_model(promotion.code)
        if not model:
            raise ValueError(f"Promotion {promotion.code} not found")

        model.name = promotion.name
        model.description = promotion.description
        model.max_redemptions = promotion.max_redemptions
        model.valid_until = promotion.valid_until
        model.status = promotion.status.value

        await self.db.commit()
        await self.db.refresh(model)

        return Promotion.model_validate(model)

    async def disable_promotion(self, code: str) -> bool:
        """Disable a promotion by setting its status to DISABLED.

        Args:
            code: The promotion code to disable.

        Returns:
            True if successful, False if promotion not found.
        """
        model = await self._get_promotion_model(code)
        if not model:
            return False

        model.status = PromotionStatus.DISABLED.value
        await self.db.commit()

        logger.info("promotion_disabled", code=code)
        return True


def get_promotion_service(db: AsyncSession) -> PromotionService:
    return PromotionService(db)
