import pytest
from unittest.mock import MagicMock, patch
from uuid import uuid4
from datetime import datetime, UTC
from jiraflow.auth.models import UserRole
from jiraflow.billing.models import PlanType, SubscriptionStatus


# Helper to create organization and link user
async def setup_org_and_auth(db_session, user_id):
    from jiraflow.core.models import OrganizationModel, OrganizationMembershipModel
    from jiraflow.auth.jwt import create_access_token

    org_id = uuid4()
    org = OrganizationModel(
        id=org_id,
        name="Test Org",
        slug="test-org",
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
        plan="free",
        plan_seats=1,
    )
    db_session.add(org)

    membership = OrganizationMembershipModel(
        id=uuid4(), user_id=user_id, organization_id=org_id, role=UserRole.ADMIN.value
    )
    db_session.add(membership)
    await db_session.commit()

    token = create_access_token(user_id=user_id, org_id=org_id)
    headers = {"Authorization": f"Bearer {token}"}

    return org, headers


@pytest.fixture
def expanded_mock_stripe():
    from jiraflow.billing.models import PLANS, PlanType

    original_pro_monthly = PLANS[PlanType.PRO].stripe_price_id_monthly
    original_pro_annual = PLANS[PlanType.PRO].stripe_price_id_annual
    original_enterprise_monthly = PLANS[PlanType.ENTERPRISE].stripe_price_id_monthly
    original_enterprise_annual = PLANS[PlanType.ENTERPRISE].stripe_price_id_annual

    PLANS[PlanType.PRO].stripe_price_id_monthly = "price_pro_monthly_test"
    PLANS[PlanType.PRO].stripe_price_id_annual = "price_pro_annual_test"
    PLANS[PlanType.ENTERPRISE].stripe_price_id_monthly = "price_enterprise_monthly_test"
    PLANS[PlanType.ENTERPRISE].stripe_price_id_annual = "price_enterprise_annual_test"

    with (
        patch("stripe.Subscription") as sub_mock,
        patch("stripe.Customer") as customer_mock,
        patch("stripe.PaymentMethod") as pm_mock,
        patch("stripe.checkout.Session") as session_mock,
    ):
        sub_instance = MagicMock()
        sub_instance.id = "sub_test_123"
        sub_instance.status = "active"
        sub_instance.current_period_start = 1600000000
        sub_instance.current_period_end = 1700000000
        sub_instance.trial_end = None
        sub_instance.cancel_at_period_end = False
        sub_instance.items.data = [MagicMock(quantity=1, price=MagicMock(id="price_monthly"))]
        sub_instance.metadata = {}
        sub_instance.latest_invoice = MagicMock()
        sub_instance.latest_invoice.payment_intent = MagicMock()
        sub_instance.latest_invoice.payment_intent.client_secret = "cs_test_secret_123"

        sub_mock.create.return_value = sub_instance
        sub_mock.retrieve.return_value = sub_instance
        sub_mock.modify.return_value = sub_instance
        sub_mock.delete.return_value = sub_instance

        customer_instance = MagicMock()
        customer_instance.id = "cus_test_123"
        customer_mock.create.return_value = customer_instance

        yield {
            "subscription": sub_mock,
            "customer": customer_mock,
            "payment_method": pm_mock,
            "session": session_mock,
            "sub_instance": sub_instance,
        }

    PLANS[PlanType.PRO].stripe_price_id_monthly = original_pro_monthly
    PLANS[PlanType.PRO].stripe_price_id_annual = original_pro_annual
    PLANS[PlanType.ENTERPRISE].stripe_price_id_monthly = original_enterprise_monthly
    PLANS[PlanType.ENTERPRISE].stripe_price_id_annual = original_enterprise_annual


@pytest.mark.asyncio
async def test_create_subscription(async_client, expanded_mock_stripe, db_user, db_session):
    # Setup
    org, auth_headers = await setup_org_and_auth(db_session, db_user.id)

    # Execute
    response = await async_client.post(
        "/api/v1/billing/subscription",
        headers=auth_headers,
        json={"plan_type": "pro", "billing_interval": "monthly", "quantity": 5},
    )

    # Verify
    assert response.status_code == 200
    data = response.json()
    assert data["plan_type"] == "pro"
    assert data["quantity"] == 5
    assert data["status"] == "active"

    # Verify Stripe call
    expanded_mock_stripe["subscription"].create.assert_called_once()
    call_kwargs = expanded_mock_stripe["subscription"].create.call_args[1]
    assert call_kwargs["items"][0]["quantity"] == 5


@pytest.mark.asyncio
async def test_update_subscription_plan(async_client, expanded_mock_stripe, db_user, db_session):
    # Setup
    org, auth_headers = await setup_org_and_auth(db_session, db_user.id)
    org.stripe_customer_id = "cus_test_123"
    org.stripe_subscription_id = "sub_test_123"
    org.plan = "pro"
    await db_session.commit()

    # Execute
    response = await async_client.patch(
        "/api/v1/billing/subscription", headers=auth_headers, json={"plan_type": "enterprise"}
    )

    # Verify
    assert response.status_code == 200
    data = response.json()
    assert data["plan_type"] == "enterprise"

    # Verify Stripe call
    expanded_mock_stripe["subscription"].modify.assert_called()
    # Should update DB
    await db_session.refresh(org)
    assert org.plan == "enterprise"


@pytest.mark.asyncio
async def test_update_subscription_quantity(
    async_client, expanded_mock_stripe, db_user, db_session
):
    # Setup
    org, auth_headers = await setup_org_and_auth(db_session, db_user.id)
    org.stripe_customer_id = "cus_test_123"
    org.stripe_subscription_id = "sub_test_123"
    org.plan = "pro"
    org.plan_seats = 5
    await db_session.commit()

    # Mock retrieve to return items
    item_mock = MagicMock()
    item_mock.id = "si_test_123"
    expanded_mock_stripe["sub_instance"].items.data = [item_mock]

    # Mock SubscriptionItem.modify
    with patch("stripe.SubscriptionItem.modify") as item_modify_mock:
        # Execute
        response = await async_client.patch(
            "/api/v1/billing/subscription", headers=auth_headers, json={"quantity": 10}
        )

        # Verify
        assert response.status_code == 200
        data = response.json()
        assert data["quantity"] == 10

        item_modify_mock.assert_called_with("si_test_123", quantity=10)

    # Check DB
    await db_session.refresh(org)
    assert org.plan_seats == 10


@pytest.mark.asyncio
async def test_cancel_subscription_at_period_end(
    async_client, expanded_mock_stripe, db_user, db_session
):
    # Setup
    org, auth_headers = await setup_org_and_auth(db_session, db_user.id)
    org.stripe_customer_id = "cus_test_123"
    org.stripe_subscription_id = "sub_test_123"
    org.plan = "pro"
    await db_session.commit()

    # Update mock to return cancel_at_period_end=True after modification
    expanded_mock_stripe["sub_instance"].cancel_at_period_end = True

    # Execute
    response = await async_client.post(
        "/api/v1/billing/subscription/cancel", headers=auth_headers, params={"immediately": "false"}
    )

    # Verify
    assert response.status_code == 200
    data = response.json()
    assert data["cancel_at_period_end"] is True

    # Verify Stripe call
    expanded_mock_stripe["subscription"].modify.assert_called_with(
        "sub_test_123", cancel_at_period_end=True
    )


@pytest.mark.asyncio
async def test_cancel_subscription_immediately(
    async_client, expanded_mock_stripe, db_user, db_session
):
    # Setup
    org, auth_headers = await setup_org_and_auth(db_session, db_user.id)
    org.stripe_customer_id = "cus_test_123"
    org.stripe_subscription_id = "sub_test_123"
    org.plan = "pro"
    await db_session.commit()

    # Execute
    response = await async_client.post(
        "/api/v1/billing/subscription/cancel", headers=auth_headers, params={"immediately": "true"}
    )

    # Verify
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "canceled"

    # Verify Stripe call
    expanded_mock_stripe["subscription"].delete.assert_called_with("sub_test_123")

    # Check DB
    await db_session.refresh(org)
    assert org.plan == "free"
    assert org.subscription_status == "canceled"


@pytest.mark.asyncio
async def test_reactivate_subscription(async_client, expanded_mock_stripe, db_user, db_session):
    # Setup
    org, auth_headers = await setup_org_and_auth(db_session, db_user.id)
    org.stripe_customer_id = "cus_test_123"
    org.stripe_subscription_id = "sub_test_123"
    org.plan = "pro"
    await db_session.commit()

    # Update mock to return cancel_at_period_end=False
    expanded_mock_stripe["sub_instance"].cancel_at_period_end = False

    # Execute
    response = await async_client.post(
        "/api/v1/billing/subscription/reactivate", headers=auth_headers
    )

    # Verify
    assert response.status_code == 200
    data = response.json()
    assert data["cancel_at_period_end"] is False

    # Verify Stripe call
    expanded_mock_stripe["subscription"].modify.assert_called_with(
        "sub_test_123", cancel_at_period_end=False
    )
