"""
Billing Service
Stripe integration for subscription management.
"""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import stripe
import structlog
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from jiraflow.billing.models import (
    PLANS,
    BillingInterval,
    Invoice,
    PaymentMethod,
    Plan,
    PlanType,
    Subscription,
    SubscriptionStatus,
    Usage,
    UsageSummary,
    UsageType,
    apply_plan_overrides,
)
from jiraflow.billing.promotions import DiscountType, PromotionService
from jiraflow.billing.usage import UsageRecord
from jiraflow.core.config import settings
from jiraflow.core.models import OrganizationModel

logger = structlog.get_logger()


class CreateSubscriptionResult(BaseModel):
    """Result of creating a subscription."""

    subscription: Subscription
    client_secret: str | None = None  # For payment confirmation
    redirect_url: str | None = None  # For checkout redirect


class BillingService:
    """
    Stripe-powered billing service.

    Features:
    - Subscription management
    - Usage tracking
    - Invoice generation
    - Payment method management
    - Webhook processing
    """

    def __init__(self, db: AsyncSession | None = None):
        api_key = settings.billing.stripe_secret_key
        if api_key:
            stripe.api_key = api_key.get_secret_value()
        apply_plan_overrides(settings.billing)
        self.db = db

    async def create_customer(
        self,
        organization_id: UUID,
        email: str,
        name: str,
        metadata: dict[str, str] | None = None,
    ) -> stripe.Customer:
        """
        Create a Stripe customer for an organization.

        Args:
            organization_id: Organization UUID
            email: Customer email address
            name: Customer name
            metadata: Optional additional metadata

        Returns:
            Stripe Customer object

        Raises:
            stripe.error.StripeError: If customer creation fails
            RuntimeError: If database session is not available
        """
        if self.db is None:
            raise RuntimeError("Database session is required for create_customer")

        try:
            # Create customer in Stripe
            customer = stripe.Customer.create(
                email=email,
                name=name,
                metadata={
                    "organization_id": str(organization_id),
                    **(metadata or {}),
                },
            )

            # Update organization with customer ID
            result = await self.db.execute(
                select(OrganizationModel).where(OrganizationModel.id == organization_id)
            )
            org = result.scalar_one_or_none()
            if org is None:
                raise RuntimeError(f"Organization {organization_id} not found")
            org.stripe_customer_id = customer.id
            await self.db.commit()

            logger.info(
                "Created Stripe customer",
                organization_id=str(organization_id),
                customer_id=customer.id,
                email=email,
            )

            return customer

        except stripe.error.StripeError as e:
            logger.error(
                "Failed to create Stripe customer",
                organization_id=str(organization_id),
                email=email,
                error=str(e),
                error_type=type(e).__name__,
            )
            raise

    async def create_subscription_simple(
        self,
        organization_id: UUID,
        price_id: str,
        trial_days: int = 0,
        metadata: dict[str, str] | None = None,
    ) -> stripe.Subscription:
        """Create a Stripe subscription for an organization (simple version).

        Args:
            organization_id: Organization UUID
            price_id: Stripe price ID (e.g., price_starter_monthly)
            trial_days: Trial period days (default: 0)
            metadata: Optional additional metadata

        Returns:
            Stripe Subscription object

        Raises:
            stripe.error.StripeError: If subscription creation fails
            RuntimeError: If organization has no customer ID or DB not available
        """
        if self.db is None:
            raise RuntimeError("Database session required")

        try:
            # Get organization
            result = await self.db.execute(
                select(OrganizationModel).where(OrganizationModel.id == organization_id)
            )
            org = result.scalar_one_or_none()
            if org is None:
                raise RuntimeError(f"Organization {organization_id} not found")

            if not org.stripe_customer_id:
                raise RuntimeError(f"Organization {organization_id} has no Stripe customer")

            # Create subscription in Stripe
            subscription = stripe.Subscription.create(
                customer=org.stripe_customer_id,
                items=[{"price": price_id}],
                trial_period_days=trial_days if trial_days > 0 else None,
                metadata={
                    "organization_id": str(organization_id),
                    **(metadata or {}),
                },
            )

            # Update organization
            org.stripe_subscription_id = subscription.id
            org.subscription_status = subscription.status
            await self.db.commit()

            logger.info(
                "Created Stripe subscription",
                organization_id=str(organization_id),
                subscription_id=subscription.id,
                price_id=price_id,
            )

            return subscription

        except stripe.error.StripeError as e:
            logger.error(
                "Failed to create Stripe subscription",
                organization_id=str(organization_id),
                error=str(e),
            )
            raise

    async def create_subscription(
        self,
        organization_id: UUID,
        customer_id: str,
        plan_type: PlanType,
        billing_interval: BillingInterval = BillingInterval.MONTHLY,
        quantity: int = 1,
        trial_days: int = 14,
        payment_method_id: str | None = None,
    ) -> CreateSubscriptionResult:
        """
        Create a new subscription.

        Args:
            organization_id: Organization ID
            customer_id: Stripe customer ID
            plan_type: Plan to subscribe to
            billing_interval: Monthly or annual
            quantity: Number of seats
            trial_days: Trial period length
            payment_method_id: Optional payment method

        Returns:
            Subscription and optional payment confirmation details
        """
        plan = PLANS.get(plan_type)
        if not plan:
            raise ValueError(f"Invalid plan type: {plan_type}")

        # Get price ID
        price_id = (
            plan.stripe_price_id_monthly
            if billing_interval == BillingInterval.MONTHLY
            else plan.stripe_price_id_annual
        )

        if not price_id:
            raise ValueError(f"No Stripe price configured for {plan_type} {billing_interval}")

        # Attach payment method if provided
        if payment_method_id:
            stripe.PaymentMethod.attach(
                payment_method_id,
                customer=customer_id,
            )
            stripe.Customer.modify(
                customer_id,
                invoice_settings={"default_payment_method": payment_method_id},
            )

        # Create subscription
        sub_params = {
            "customer": customer_id,
            "items": [{"price": price_id, "quantity": quantity}],
            "metadata": {"organization_id": str(organization_id)},
            "payment_behavior": "default_incomplete",
            "expand": ["latest_invoice.payment_intent"],
        }

        if trial_days > 0:
            sub_params["trial_period_days"] = trial_days

        stripe_sub = stripe.Subscription.create(**sub_params)

        # Convert to our model
        subscription = Subscription(
            organization_id=organization_id,
            plan_type=plan_type,
            billing_interval=billing_interval,
            status=SubscriptionStatus(stripe_sub.status),
            current_period_start=datetime.fromtimestamp(stripe_sub.current_period_start),
            current_period_end=datetime.fromtimestamp(stripe_sub.current_period_end),
            trial_end=datetime.fromtimestamp(stripe_sub.trial_end)
            if stripe_sub.trial_end
            else None,
            quantity=quantity,
            stripe_subscription_id=stripe_sub.id,
            stripe_customer_id=customer_id,
        )

        # Get payment intent for confirmation
        client_secret = None
        if stripe_sub.latest_invoice and stripe_sub.latest_invoice.payment_intent:
            client_secret = stripe_sub.latest_invoice.payment_intent.client_secret

        return CreateSubscriptionResult(
            subscription=subscription,
            client_secret=client_secret,
        )

    async def create_checkout_session(
        self,
        organization_id: UUID,
        customer_id: str | None,
        plan_type: PlanType,
        billing_interval: BillingInterval = BillingInterval.MONTHLY,
        quantity: int = 1,
        success_url: str = "",
        cancel_url: str = "",
    ) -> str:
        """
        Create a Stripe Checkout session.

        Returns:
            Checkout session URL
        """
        plan = PLANS.get(plan_type)
        if not plan:
            raise ValueError(f"Invalid plan type: {plan_type}")

        price_id = (
            plan.stripe_price_id_monthly
            if billing_interval == BillingInterval.MONTHLY
            else plan.stripe_price_id_annual
        )

        if not price_id:
            raise ValueError(f"No Stripe price configured for {plan_type}")

        session_params = {
            "mode": "subscription",
            "line_items": [{"price": price_id, "quantity": quantity}],
            "success_url": success_url,
            "cancel_url": cancel_url,
            "subscription_data": {
                "trial_period_days": 14,
                "metadata": {"organization_id": str(organization_id)},
            },
        }

        if customer_id:
            session_params["customer"] = customer_id
        else:
            # Ensure Stripe creates a Customer record when the user doesn't have one yet.
            # This simplifies downstream subscription/customer reconciliation.
            session_params["customer_creation"] = "always"

        session = stripe.checkout.Session.create(**session_params)
        return session.url

    async def update_subscription(
        self,
        organization_id: UUID,
        new_price_id: str,
    ) -> stripe.Subscription:
        """Update subscription to new plan.

        Args:
            organization_id: Organization UUID
            new_price_id: New Stripe price ID

        Returns:
            Updated Stripe Subscription object

        Raises:
            stripe.error.StripeError: If subscription update fails
            RuntimeError: If organization has no subscription or DB not available
        """
        if self.db is None:
            raise RuntimeError("Database session required")

        try:
            # Get organization
            result = await self.db.execute(
                select(OrganizationModel).where(OrganizationModel.id == organization_id)
            )
            org = result.scalar_one_or_none()
            if org is None:
                raise RuntimeError(f"Organization {organization_id} not found")

            if not org.stripe_subscription_id:
                raise RuntimeError("No subscription to update")

            # Get current subscription
            subscription = stripe.Subscription.retrieve(org.stripe_subscription_id)

            # Update with new price
            subscription = stripe.Subscription.modify(
                org.stripe_subscription_id,
                items=[
                    {
                        "id": subscription["items"]["data"][0].id,
                        "price": new_price_id,
                    }
                ],
            )

            logger.info(
                "Updated subscription",
                organization_id=str(organization_id),
                new_price_id=new_price_id,
            )

            return subscription

        except stripe.error.StripeError as e:
            logger.error("Failed to update subscription", error=str(e))
            raise

    async def cancel_subscription_simple(
        self,
        organization_id: UUID,
        at_period_end: bool = True,
    ) -> stripe.Subscription:
        """Cancel subscription (default: at period end).

        Args:
            organization_id: Organization UUID
            at_period_end: If True, cancel at period end. Otherwise, cancel immediately.

        Returns:
            Stripe Subscription object

        Raises:
            stripe.error.StripeError: If cancellation fails
            RuntimeError: If organization has no subscription or DB not available
        """
        if self.db is None:
            raise RuntimeError("Database session required")

        try:
            # Get organization
            result = await self.db.execute(
                select(OrganizationModel).where(OrganizationModel.id == organization_id)
            )
            org = result.scalar_one_or_none()
            if org is None:
                raise RuntimeError(f"Organization {organization_id} not found")

            if not org.stripe_subscription_id:
                raise RuntimeError("No subscription to cancel")

            if at_period_end:
                # Cancel at period end
                subscription = stripe.Subscription.modify(
                    org.stripe_subscription_id,
                    cancel_at_period_end=True,
                )
            else:
                # Cancel immediately
                subscription = stripe.Subscription.delete(org.stripe_subscription_id)

            # Update status if cancelled immediately
            if not at_period_end:
                org.subscription_status = "cancelled"
                await self.db.commit()

            logger.info(
                "Cancelled subscription",
                organization_id=str(organization_id),
                at_period_end=at_period_end,
            )

            return subscription

        except stripe.error.StripeError as e:
            logger.error("Failed to cancel subscription", error=str(e))
            raise

    async def cancel_subscription(
        self,
        stripe_subscription_id: str,
        cancel_immediately: bool = False,
    ) -> Subscription:
        """
        Cancel a subscription.

        Args:
            stripe_subscription_id: Stripe subscription ID
            cancel_immediately: If True, cancel now. Otherwise, cancel at period end.
        """
        if cancel_immediately:
            stripe_sub = stripe.Subscription.cancel(stripe_subscription_id)
        else:
            stripe_sub = stripe.Subscription.modify(
                stripe_subscription_id,
                cancel_at_period_end=True,
            )

        return Subscription(
            organization_id=UUID(stripe_sub.metadata.get("organization_id", "")),
            plan_type=PlanType.FREE,  # Would need to look up
            status=SubscriptionStatus(stripe_sub.status),
            current_period_start=datetime.fromtimestamp(stripe_sub.current_period_start),
            current_period_end=datetime.fromtimestamp(stripe_sub.current_period_end),
            cancel_at_period_end=stripe_sub.cancel_at_period_end,
            canceled_at=datetime.fromtimestamp(stripe_sub.canceled_at)
            if stripe_sub.canceled_at
            else None,
            stripe_subscription_id=stripe_sub.id,
            stripe_customer_id=stripe_sub.customer,
        )

    async def update_subscription_quantity(
        self,
        stripe_subscription_id: str,
        quantity: int,
    ) -> Subscription:
        """Update the number of seats on a subscription."""
        stripe_sub = stripe.Subscription.retrieve(stripe_subscription_id)

        # Update quantity on the subscription item
        stripe.SubscriptionItem.modify(
            stripe_sub["items"]["data"][0].id,
            quantity=quantity,
        )

        stripe_sub = stripe.Subscription.retrieve(stripe_subscription_id)

        return Subscription(
            organization_id=UUID(stripe_sub.metadata.get("organization_id", "")),
            plan_type=PlanType.FREE,
            status=SubscriptionStatus(stripe_sub.status),
            current_period_start=datetime.fromtimestamp(stripe_sub.current_period_start),
            current_period_end=datetime.fromtimestamp(stripe_sub.current_period_end),
            quantity=quantity,
            stripe_subscription_id=stripe_sub.id,
            stripe_customer_id=stripe_sub.customer,
        )

    async def record_usage(
        self,
        organization_id: UUID,
        subscription_id: UUID,
        usage_type: UsageType,
        quantity: int,
        metadata: dict[str, Any] | None = None,
    ) -> Usage:
        """
        Record usage for billing.

        This is stored locally for usage-based billing and limits.
        """
        now = datetime.now(UTC)

        # Determine billing period (simplified - would use subscription dates)
        period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if now.month == 12:
            period_end = period_start.replace(year=now.year + 1, month=1)
        else:
            period_end = period_start.replace(month=now.month + 1)

        return Usage(
            organization_id=organization_id,
            subscription_id=subscription_id,
            period_start=period_start,
            period_end=period_end,
            usage_type=usage_type,
            quantity=quantity,
            metadata=metadata or {},
        )

    async def get_usage_summary(
        self,
        organization_id: UUID,
        period_start: datetime,
        period_end: datetime,
    ) -> UsageSummary:
        """
        Get aggregated usage for a billing period.

        In production, this would query the database.
        """
        # Placeholder - would aggregate from Usage records
        return UsageSummary(
            organization_id=organization_id,
            period_start=period_start,
            period_end=period_end,
            tickets_processed=0,
            agent_minutes_used=0,
            api_calls=0,
            tickets_limit=500,
            agent_minutes_limit=600,
            api_calls_limit=100000,
        )

    async def check_usage_limit(
        self,
        organization_id: UUID,
        usage_type: UsageType,
        requested_quantity: int = 1,
    ) -> tuple[bool, int, int]:
        """
        Check if usage is within limits.

        Returns:
            Tuple of (allowed, current_usage, limit)
        """
        if self.db is None:
            raise RuntimeError("Database session required for usage check")

        # 1. Get Organization to check Plan
        result = await self.db.execute(
            select(OrganizationModel).where(OrganizationModel.id == organization_id)
        )
        org = result.scalar_one_or_none()
        if not org:
            logger.warning("usage_check_org_not_found", organization_id=str(organization_id))
            return (False, 0, 0)

        # 2. Get Plan Limits
        # Handle case where plan string in DB might be different case or valid/invalid
        try:
            plan_enum = PlanType(org.plan.lower())
            plan = PLANS.get(plan_enum, PLANS[PlanType.FREE])
        except ValueError:
            plan = PLANS[PlanType.FREE]

        # 3. Determine specific limit based on usage_type
        limit = 0
        if usage_type == UsageType.TICKETS:
            limit = plan.limits.tickets_per_month
        elif usage_type == UsageType.AGENT_MINUTES:
            limit = plan.limits.agent_minutes_per_month
        elif usage_type == UsageType.API_CALLS:
            limit = plan.limits.api_calls_per_month
        elif usage_type == UsageType.STORAGE_GB:
            # Placeholder: Storage limits not defined in PlanLimits yet, assume generous default
            limit = 10

        # Unlimited plans (Enterprise) use 999999
        if limit >= 999999:
            return (True, 0, limit)

        # 4. Calculate Current Usage for this Period
        now = datetime.now(UTC)
        period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if now.month == 12:
            period_end = period_start.replace(year=now.year + 1, month=1)
        else:
            period_end = period_start.replace(month=now.month + 1)

        stmt = select(UsageRecord).where(
            UsageRecord.organization_id == organization_id,
            UsageRecord.usage_type == usage_type.value,
            UsageRecord.period_start >= period_start,
            UsageRecord.period_end <= period_end,
        )
        usage_records = await self.db.execute(stmt)
        total_usage = sum(r.quantity for r in usage_records.scalars().all())

        # 5. Check Limit
        if total_usage + requested_quantity > limit:
            return (False, total_usage, limit)

        return (True, total_usage, limit)

    async def get_invoices(
        self,
        customer_id: str,
        limit: int = 10,
    ) -> list[Invoice]:
        """Get invoice history for a customer."""
        invoices = stripe.Invoice.list(customer=customer_id, limit=limit)

        return [
            Invoice(
                organization_id=UUID("00000000-0000-0000-0000-000000000000"),  # Would look up
                subscription_id=UUID("00000000-0000-0000-0000-000000000000"),
                stripe_invoice_id=inv.id,
                stripe_invoice_url=inv.hosted_invoice_url,
                stripe_pdf_url=inv.invoice_pdf,
                subtotal=inv.subtotal,
                tax=inv.tax or 0,
                total=inv.total,
                amount_paid=inv.amount_paid,
                amount_due=inv.amount_due,
                status=inv.status,
                period_start=datetime.fromtimestamp(inv.period_start),
                period_end=datetime.fromtimestamp(inv.period_end),
                due_date=datetime.fromtimestamp(inv.due_date) if inv.due_date else None,
            )
            for inv in invoices.data
        ]

    async def add_payment_method(
        self,
        organization_id: UUID,
        customer_id: str,
        payment_method_id: str,
        set_default: bool = True,
    ) -> PaymentMethod:
        """Add a payment method to a customer."""
        # Attach to customer
        pm = stripe.PaymentMethod.attach(
            payment_method_id,
            customer=customer_id,
        )

        # Set as default if requested
        if set_default:
            stripe.Customer.modify(
                customer_id,
                invoice_settings={"default_payment_method": payment_method_id},
            )

        return PaymentMethod(
            organization_id=organization_id,
            stripe_payment_method_id=pm.id,
            card_brand=pm.card.brand if pm.card else None,
            card_last4=pm.card.last4 if pm.card else None,
            card_exp_month=pm.card.exp_month if pm.card else None,
            card_exp_year=pm.card.exp_year if pm.card else None,
            is_default=set_default,
        )

    async def handle_webhook(
        self,
        payload: bytes,
        signature: str,
    ) -> dict[str, Any]:
        """
        Process Stripe webhook events.

        Returns:
            Processed event data
        """
        webhook_secret = settings.billing.stripe_webhook_secret
        if not webhook_secret:
            raise ValueError("Stripe webhook secret not configured")

        try:
            event = stripe.Webhook.construct_event(
                payload,
                signature,
                webhook_secret.get_secret_value(),
            )
        except stripe.error.SignatureVerificationError:
            raise ValueError("Invalid webhook signature")

        event_type = event["type"]
        data = event["data"]["object"]

        result = {
            "event_type": event_type,
            "event_id": event["id"],
        }

        if event_type == "customer.subscription.created":
            result["subscription_id"] = data["id"]
            result["status"] = data["status"]
            result["organization_id"] = data["metadata"].get("organization_id")
            result["customer_id"] = data.get("customer")
            result["current_period_end"] = data.get("current_period_end")

        elif event_type == "customer.subscription.updated":
            result["subscription_id"] = data["id"]
            result["status"] = data["status"]
            result["cancel_at_period_end"] = data.get("cancel_at_period_end", False)
            result["current_period_end"] = data.get("current_period_end")

        elif event_type == "customer.subscription.deleted":
            result["subscription_id"] = data["id"]
            result["organization_id"] = data["metadata"].get("organization_id")

        elif event_type == "invoice.paid":
            result["invoice_id"] = data["id"]
            result["subscription_id"] = data.get("subscription")
            result["amount_paid"] = data["amount_paid"]
            result["customer_email"] = data.get("customer_email")

        elif event_type == "invoice.payment_failed":
            result["invoice_id"] = data["id"]
            result["subscription_id"] = data.get("subscription")
            result["attempt_count"] = data.get("attempt_count", 0)

        elif event_type == "checkout.session.completed":
            result["session_id"] = data["id"]
            result["customer_id"] = data["customer"]
            result["subscription_id"] = data.get("subscription")
            result["metadata"] = data.get("subscription_data", {}).get("metadata", {})

        return result

    def get_plan(self, plan_type: PlanType) -> Plan:
        """Get plan details."""
        plan = PLANS.get(plan_type)
        if not plan:
            raise ValueError(f"Invalid plan type: {plan_type}")
        return plan

    def get_all_plans(self, visible_only: bool = True) -> list[Plan]:
        """Get all available plans."""
        plans = list(PLANS.values())
        if visible_only:
            plans = [p for p in plans if p.is_visible]
        return sorted(plans, key=lambda p: p.sort_order)
