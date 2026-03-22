"""Tests for promotional codes and discounts."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
import pytest_asyncio

from jiraflow.billing.models import PlanType
from jiraflow.billing.promotions import (
    DiscountType,
    Promotion,
    PromotionService,
    PromotionStatus,
)
from jiraflow.billing.tables import PromotionModel


class TestPromotion:
    def test_percent_discount_calculation(self):
        promo = Promotion(
            code="TEST20",
            name="Test 20%",
            discount_type=DiscountType.PERCENT,
            discount_value=20,
            valid_from=pytest.importorskip("datetime").datetime.now(
                pytest.importorskip("datetime").timezone.utc
            ),
        )

        original = 10000
        discounted = promo.calculate_discount(original)

        assert discounted == 8000

    def test_fixed_discount_calculation(self):
        from datetime import UTC, datetime

        promo = Promotion(
            code="TEST50",
            name="$50 Off",
            discount_type=DiscountType.FIXED,
            discount_value=5000,
            valid_from=datetime.now(UTC),
        )

        original = 10000
        discounted = promo.calculate_discount(original)

        assert discounted == 5000

    def test_fixed_discount_does_not_go_negative(self):
        from datetime import UTC, datetime

        promo = Promotion(
            code="BIG",
            name="Big Discount",
            discount_type=DiscountType.FIXED,
            discount_value=20000,
            valid_from=datetime.now(UTC),
        )

        original = 10000
        discounted = promo.calculate_discount(original)

        assert discounted == 0

    def test_is_valid_active_promotion(self):
        from datetime import UTC, datetime

        promo = Promotion(
            code="VALID",
            name="Valid Promo",
            discount_type=DiscountType.PERCENT,
            discount_value=10,
            valid_from=datetime.now(UTC),
            status=PromotionStatus.ACTIVE,
        )

        assert promo.is_valid() is True

    def test_is_valid_expired_promotion(self):
        from datetime import UTC, datetime

        promo = Promotion(
            code="EXPIRED",
            name="Expired Promo",
            discount_type=DiscountType.PERCENT,
            discount_value=10,
            valid_from=datetime.now(UTC),
            status=PromotionStatus.EXPIRED,
        )

        assert promo.is_valid() is False

    def test_is_valid_exhausted_redemptions(self):
        from datetime import UTC, datetime

        promo = Promotion(
            code="EXHAUSTED",
            name="Exhausted Promo",
            discount_type=DiscountType.PERCENT,
            discount_value=10,
            valid_from=datetime.now(UTC),
            max_redemptions=10,
            redemption_count=10,
            status=PromotionStatus.ACTIVE,
        )

        assert promo.is_valid() is False


class TestPromotionService:
    @pytest_asyncio.fixture
    async def service(self, db_session):
        now = datetime.now(UTC)

        launch_promo = PromotionModel(
            id=uuid4(),
            code="JIRAFLOW2024",
            name="JiraFlow 2024 Launch",
            description="20% off for new users",
            discount_type="percent",
            discount_value=20,
            duration_months=3,
            min_plan_type="starter",
            valid_from=now,
            status="active",
            redemption_count=0,
        )
        db_session.add(launch_promo)

        trial_promo = PromotionModel(
            id=uuid4(),
            code="TRIAL30",
            name="Extended Trial",
            description="30-day extended trial",
            discount_type="trial_extension",
            discount_value=30,
            duration_months=1,
            min_plan_type="free",
            valid_from=now,
            status="active",
            redemption_count=0,
        )
        db_session.add(trial_promo)

        starter_promo = PromotionModel(
            id=uuid4(),
            code="STARTER10",
            name="Starter Discount",
            description="10% off for starter",
            discount_type="percent",
            discount_value=10,
            duration_months=1,
            min_plan_type="starter",
            valid_from=now,
            status="active",
            redemption_count=0,
        )
        db_session.add(starter_promo)

        await db_session.commit()

        return PromotionService(db=db_session)

    @pytest.mark.asyncio
    async def test_validate_invalid_code(self, service):
        result = await service.validate_code(
            code="INVALID123",
            organization_id=uuid4(),
            plan_type=PlanType.STARTER,
        )

        assert result.success is False
        assert result.error == "Invalid promotion code"

    @pytest.mark.asyncio
    async def test_validate_launch_promo(self, service):
        result = await service.validate_code(
            code="JIRAFLOW2024",
            organization_id=uuid4(),
            plan_type=PlanType.STARTER,
        )

        assert result.success is True
        assert result.promotion is not None
        assert result.promotion.code == "JIRAFLOW2024"
        assert result.discount_amount > 0

    @pytest.mark.asyncio
    async def test_validate_promo_wrong_plan(self, service):
        result = await service.validate_code(
            code="JIRAFLOW2024",
            organization_id=uuid4(),
            plan_type=PlanType.FREE,
        )

        assert result.success is False
        assert "requires" in result.error.lower()

    @pytest.mark.asyncio
    async def test_redeem_code_increments_count(self, service):
        promo_before = await service.get_promotion("JIRAFLOW2024")
        count_before = promo_before.redemption_count

        await service.redeem_code(
            code="JIRAFLOW2024",
            organization_id=uuid4(),
            plan_type=PlanType.STARTER,
        )

        promo_after = await service.get_promotion("JIRAFLOW2024")
        assert promo_after.redemption_count == count_before + 1

    @pytest.mark.asyncio
    async def test_list_promotions(self, service):
        promos = await service.list_promotions(active_only=True)

        assert len(promos) >= 2
        assert all(p.is_valid() for p in promos)

    @pytest.mark.asyncio
    async def test_get_applicable_promotions(self, service):
        starter_promos = await service.get_applicable_promotions(PlanType.STARTER)
        free_promos = await service.get_applicable_promotions(PlanType.FREE)

        assert len(starter_promos) >= len(free_promos)

    @pytest.mark.asyncio
    async def test_trial_extension_promo(self, service):
        result = await service.validate_code(
            code="TRIAL30",
            organization_id=uuid4(),
            plan_type=PlanType.FREE,
        )

        assert result.success is True
        assert result.promotion.discount_type == DiscountType.TRIAL_EXTENSION
        assert result.promotion.discount_value == 30


class TestStripeIntegration:
    @pytest_asyncio.fixture
    async def service_with_promo(self, db_session):
        now = datetime.now(UTC)

        promo = PromotionModel(
            id=uuid4(),
            code="STRIPE20",
            name="Stripe Test 20%",
            description="20% off for Stripe test",
            discount_type="percent",
            discount_value=20,
            duration_months=1,
            min_plan_type="starter",
            valid_from=now,
            status="active",
            redemption_count=0,
        )
        db_session.add(promo)
        await db_session.commit()

        return PromotionService(db=db_session)

    @pytest.mark.asyncio
    async def test_create_stripe_coupon_percent(self, service_with_promo, mocker):
        mock_coupon = mocker.MagicMock()
        mock_coupon.id = "coupon_test123"
        mocker.patch("stripe.Coupon.create", return_value=mock_coupon)

        promo = await service_with_promo.get_promotion("STRIPE20")
        coupon_id = await service_with_promo.create_stripe_coupon(promo)

        assert coupon_id == "coupon_test123"

        updated_promo = await service_with_promo.get_promotion("STRIPE20")
        assert updated_promo.stripe_coupon_id == "coupon_test123"

    @pytest.mark.asyncio
    async def test_create_stripe_coupon_fixed(self, db_session, mocker):
        now = datetime.now(UTC)
        promo_model = PromotionModel(
            id=uuid4(),
            code="FIXED50",
            name="$50 Off",
            discount_type="fixed",
            discount_value=5000,
            duration_months=1,
            min_plan_type="starter",
            valid_from=now,
            status="active",
            redemption_count=0,
        )
        db_session.add(promo_model)
        await db_session.commit()

        service = PromotionService(db=db_session)

        mock_coupon = mocker.MagicMock()
        mock_coupon.id = "coupon_fixed_test"
        mock_create = mocker.patch("stripe.Coupon.create", return_value=mock_coupon)

        promo = await service.get_promotion("FIXED50")
        coupon_id = await service.create_stripe_coupon(promo)

        assert coupon_id == "coupon_fixed_test"
        call_kwargs = mock_create.call_args[1]
        assert call_kwargs["amount_off"] == 5000
        assert call_kwargs["currency"] == "usd"

    @pytest.mark.asyncio
    async def test_create_stripe_coupon_trial_extension_returns_none(self, db_session, mocker):
        now = datetime.now(UTC)
        promo_model = PromotionModel(
            id=uuid4(),
            code="TRIAL14",
            name="14 Day Trial",
            discount_type="trial_extension",
            discount_value=14,
            duration_months=1,
            min_plan_type="free",
            valid_from=now,
            status="active",
            redemption_count=0,
        )
        db_session.add(promo_model)
        await db_session.commit()

        service = PromotionService(db=db_session)

        mocker.patch("stripe.Coupon.create")

        promo = await service.get_promotion("TRIAL14")
        coupon_id = await service.create_stripe_coupon(promo)

        assert coupon_id is None

    @pytest.mark.asyncio
    async def test_delete_stripe_coupon(self, service_with_promo, mocker):
        mock_coupon = mocker.MagicMock()
        mock_coupon.id = "coupon_delete_test"
        mocker.patch("stripe.Coupon.create", return_value=mock_coupon)
        mocker.patch("stripe.Coupon.delete")

        promo = await service_with_promo.get_promotion("STRIPE20")
        await service_with_promo.create_stripe_coupon(promo)

        promo = await service_with_promo.get_promotion("STRIPE20")
        assert promo.stripe_coupon_id is not None

        result = await service_with_promo.delete_stripe_coupon(promo)

        assert result is True
        updated_promo = await service_with_promo.get_promotion("STRIPE20")
        assert updated_promo.stripe_coupon_id is None

    @pytest.mark.asyncio
    async def test_delete_stripe_coupon_no_coupon_returns_true(self, service_with_promo):
        promo = await service_with_promo.get_promotion("STRIPE20")
        assert promo.stripe_coupon_id is None

        result = await service_with_promo.delete_stripe_coupon(promo)

        assert result is True

    @pytest.mark.asyncio
    async def test_apply_coupon_to_subscription(self, service_with_promo, mocker):
        mock_coupon = mocker.MagicMock()
        mock_coupon.id = "coupon_apply_test"
        mocker.patch("stripe.Coupon.create", return_value=mock_coupon)
        mocker.patch("stripe.Subscription.modify")

        promo = await service_with_promo.get_promotion("STRIPE20")
        await service_with_promo.create_stripe_coupon(promo)

        org_id = uuid4()
        result = await service_with_promo.apply_coupon_to_subscription(
            subscription_id="sub_test123",
            code="STRIPE20",
            organization_id=org_id,
        )

        assert result is True

    @pytest.mark.asyncio
    async def test_apply_coupon_to_subscription_no_stripe_coupon(self, service_with_promo):
        org_id = uuid4()
        result = await service_with_promo.apply_coupon_to_subscription(
            subscription_id="sub_test123",
            code="STRIPE20",
            organization_id=org_id,
        )

        assert result is False

    @pytest.mark.asyncio
    async def test_apply_coupon_invalid_code(self, service_with_promo):
        org_id = uuid4()
        result = await service_with_promo.apply_coupon_to_subscription(
            subscription_id="sub_test123",
            code="INVALID",
            organization_id=org_id,
        )

        assert result is False


class TestPromotionManagement:
    @pytest_asyncio.fixture
    async def service_with_promo(self, db_session):
        now = datetime.now(UTC)

        promo = PromotionModel(
            id=uuid4(),
            code="MANAGE10",
            name="Management Test",
            description="For testing update/disable",
            discount_type="percent",
            discount_value=10,
            duration_months=1,
            min_plan_type="starter",
            valid_from=now,
            status="active",
            redemption_count=0,
        )
        db_session.add(promo)
        await db_session.commit()

        return PromotionService(db=db_session)

    @pytest.mark.asyncio
    async def test_update_promotion(self, service_with_promo):
        promo = await service_with_promo.get_promotion("MANAGE10")
        assert promo.name == "Management Test"

        promo.name = "Updated Name"
        promo.description = "Updated description"
        promo.max_redemptions = 100

        updated = await service_with_promo.update_promotion(promo)

        assert updated.name == "Updated Name"
        assert updated.description == "Updated description"
        assert updated.max_redemptions == 100

    @pytest.mark.asyncio
    async def test_disable_promotion(self, service_with_promo):
        promo = await service_with_promo.get_promotion("MANAGE10")
        assert promo.status == PromotionStatus.ACTIVE

        result = await service_with_promo.disable_promotion("MANAGE10")

        assert result is True
        disabled_promo = await service_with_promo.get_promotion("MANAGE10")
        assert disabled_promo.status == PromotionStatus.DISABLED

    @pytest.mark.asyncio
    async def test_disable_promotion_not_found(self, service_with_promo):
        result = await service_with_promo.disable_promotion("NONEXISTENT")

        assert result is False

    @pytest.mark.asyncio
    async def test_get_stripe_coupon_id(self, service_with_promo, mocker):
        mock_coupon = mocker.MagicMock()
        mock_coupon.id = "coupon_lookup_test"
        mocker.patch("stripe.Coupon.create", return_value=mock_coupon)

        promo = await service_with_promo.get_promotion("MANAGE10")
        await service_with_promo.create_stripe_coupon(promo)

        coupon_id = await service_with_promo.get_stripe_coupon_id("MANAGE10")

        assert coupon_id == "coupon_lookup_test"

    @pytest.mark.asyncio
    async def test_get_stripe_coupon_id_not_found(self, service_with_promo):
        coupon_id = await service_with_promo.get_stripe_coupon_id("NONEXISTENT")

        assert coupon_id is None
