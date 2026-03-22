"""Billing Endpoints - Subscription management, usage tracking, and invoices."""

# TODO: REFACTORING OPPORTUNITY (1327 lines - too large!)
# This file should follow service layer pattern:
# 1. api/routes/billing.py (routes only, ~150 lines)
# 2. billing/stripe_service.py (Stripe API integration)
# 3. billing/subscription_service.py (subscription business logic)
# 4. billing/usage_service.py (usage tracking and metering)
# 5. billing/schemas.py (Pydantic models for billing)
# 6. billing/webhook_handlers.py (Stripe webhook processing)
#
# Benefits:
# - Easier to mock Stripe API in tests
# - Business logic can be tested without FastAPI dependencies
# - Better separation of concerns (routes vs. business logic vs. external API)
# - Facilitates adding alternative payment providers later
#
# See: codebase-improvements/2026-02-08-20-JiraFlow.md for details

from datetime import UTC, datetime

import stripe
import structlog
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from jiraflow.auth.dependencies import AuthContext, require_permission
from jiraflow.auth.models import Permission
from jiraflow.billing.models import (
    PLANS,
    BillingInterval,
    PlanType,
    SubscriptionStatus,
)
from jiraflow.billing.service import BillingService
from jiraflow.billing.usage import UsageTracker
from jiraflow.core.database import get_session
from jiraflow.core.models import OrganizationModel

router = APIRouter()
logger = structlog.get_logger()


class PlanResponse(BaseModel):
    id: str
    name: str
    description: str
    type: PlanType
    price_monthly: int
    price_annual: int
    is_popular: bool
    tickets_per_month: int
    repositories: int
    seats_included: int
    sso_enabled: bool
    audit_logs: bool
    priority_support: bool
    self_hosted: bool


class SubscriptionResponse(BaseModel):
    id: str
    plan_type: PlanType
    plan_name: str
    billing_interval: BillingInterval
    status: SubscriptionStatus
    quantity: int
    current_period_start: str
    current_period_end: str
    trial_end: str | None = None
    cancel_at_period_end: bool


class CreateSubscriptionRequest(BaseModel):
    plan_type: PlanType
    billing_interval: BillingInterval = BillingInterval.MONTHLY
    quantity: int = 1
    payment_method_id: str | None = None


class CreateCheckoutRequest(BaseModel):
    plan_type: PlanType
    billing_interval: BillingInterval = BillingInterval.MONTHLY
    quantity: int = 1
    success_url: str
    cancel_url: str


class UpdateSubscriptionRequest(BaseModel):
    quantity: int | None = None
    plan_type: PlanType | None = None


class UsageResponse(BaseModel):
    period_start: str
    period_end: str
    tickets_processed: int
    tickets_limit: int
    tickets_percent: float
    agent_minutes_used: float
    agent_minutes_limit: int
    agent_minutes_percent: float
    api_calls: int
    api_calls_limit: int
    api_calls_percent: float


class InvoiceResponse(BaseModel):
    id: str
    status: str
    total: int
    amount_paid: int
    amount_due: int
    period_start: str
    period_end: str
    due_date: str | None = None
    invoice_url: str | None = None
    pdf_url: str | None = None


class PaymentMethodResponse(BaseModel):
    id: str
    brand: str | None = None
    last4: str | None = None
    exp_month: int | None = None
    exp_year: int | None = None
    is_default: bool


async def _get_org(ctx: AuthContext, session: AsyncSession) -> OrganizationModel:
    if not ctx.organization:
        raise HTTPException(status_code=400, detail="Organization required")

    result = await session.execute(
        select(OrganizationModel).where(OrganizationModel.id == ctx.organization.id)
    )
    org = result.scalar_one_or_none()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    return org


def _calculate_usage_percent(current: int | float, limit: int) -> float:
    if limit == -1:
        return 0.0
    if limit <= 0:
        return 0.0
    return current / limit * 100


@router.get("/plans")
async def list_plans() -> list[PlanResponse]:
    plans = []
    for plan in PLANS.values():
        if not plan.is_visible:
            continue

        plans.append(
            PlanResponse(
                id=plan.id,
                name=plan.name,
                description=plan.description,
                type=plan.type,
                price_monthly=plan.price_monthly,
                price_annual=plan.price_annual,
                is_popular=plan.is_popular,
                tickets_per_month=plan.limits.tickets_per_month,
                repositories=plan.limits.repositories,
                seats_included=plan.limits.seats_included,
                sso_enabled=plan.limits.sso_enabled,
                audit_logs=plan.limits.audit_logs,
                priority_support=plan.limits.priority_support,
                self_hosted=plan.limits.self_hosted,
            )
        )

    return sorted(plans, key=lambda p: PLANS[p.type].sort_order)


@router.get("/subscription", response_model=SubscriptionResponse)
async def get_subscription(
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_READ)),
    session: AsyncSession = Depends(get_session),
) -> SubscriptionResponse:
    org = await _get_org(ctx, session)

    if not org.stripe_subscription_id:
        return SubscriptionResponse(
            id="none",
            plan_type=PlanType(org.plan)
            if org.plan in [e.value for e in PlanType]
            else PlanType.FREE,
            plan_name=PLANS.get(
                PlanType(org.plan) if org.plan in [e.value for e in PlanType] else PlanType.FREE,
                PLANS[PlanType.FREE],
            ).name,
            billing_interval=BillingInterval.MONTHLY,
            status=SubscriptionStatus.ACTIVE if org.plan != "free" else SubscriptionStatus.ACTIVE,
            quantity=org.plan_seats,
            current_period_start=datetime.now(UTC).isoformat(),
            current_period_end=org.current_period_end.isoformat()
            if org.current_period_end
            else datetime.now(UTC).isoformat(),
            cancel_at_period_end=False,
        )

    try:
        stripe_sub = stripe.Subscription.retrieve(org.stripe_subscription_id)

        plan_type = PlanType(org.plan) if org.plan in [e.value for e in PlanType] else PlanType.FREE
        plan = PLANS.get(plan_type, PLANS[PlanType.FREE])

        return SubscriptionResponse(
            id=stripe_sub.id,
            plan_type=plan_type,
            plan_name=plan.name,
            billing_interval=BillingInterval.ANNUAL
            if "annual" in (stripe_sub.items.data[0].price.id if stripe_sub.items.data else "")
            else BillingInterval.MONTHLY,
            status=SubscriptionStatus(stripe_sub.status)
            if stripe_sub.status in [e.value for e in SubscriptionStatus]
            else SubscriptionStatus.ACTIVE,
            quantity=stripe_sub.items.data[0].quantity if stripe_sub.items.data else 1,
            current_period_start=datetime.fromtimestamp(
                stripe_sub.current_period_start, tz=UTC
            ).isoformat(),
            current_period_end=datetime.fromtimestamp(
                stripe_sub.current_period_end, tz=UTC
            ).isoformat(),
            trial_end=datetime.fromtimestamp(stripe_sub.trial_end, tz=UTC).isoformat()
            if stripe_sub.trial_end
            else None,
            cancel_at_period_end=stripe_sub.cancel_at_period_end,
        )
    except stripe.error.StripeError as e:
        logger.error("stripe_subscription_fetch_failed", error=str(e), org_id=str(org.id))
        raise HTTPException(status_code=502, detail="Failed to fetch subscription from Stripe")


@router.post("/subscription", response_model=SubscriptionResponse)
async def create_subscription(
    request: CreateSubscriptionRequest,
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_MANAGE)),
    session: AsyncSession = Depends(get_session),
) -> SubscriptionResponse:
    org = await _get_org(ctx, session)
    service = BillingService(db=session)

    if not org.stripe_customer_id:
        user_email = ctx.user.email if ctx.user else "unknown@example.com"
        customer = await service.create_customer(
            organization_id=org.id,
            email=user_email,
            name=org.name,
        )
        org.stripe_customer_id = customer.id
        await session.commit()
        await session.refresh(org)

    result = await service.create_subscription(
        organization_id=org.id,
        customer_id=org.stripe_customer_id,
        plan_type=request.plan_type,
        billing_interval=request.billing_interval,
        quantity=request.quantity,
        payment_method_id=request.payment_method_id,
    )

    org.stripe_subscription_id = result.subscription.stripe_subscription_id
    org.subscription_status = result.subscription.status.value
    org.plan = request.plan_type.value
    org.plan_seats = request.quantity
    org.current_period_end = result.subscription.current_period_end
    await session.commit()

    return SubscriptionResponse(
        id=result.subscription.stripe_subscription_id or "new",
        plan_type=request.plan_type,
        plan_name=PLANS[request.plan_type].name,
        billing_interval=request.billing_interval,
        status=result.subscription.status,
        quantity=request.quantity,
        current_period_start=result.subscription.current_period_start.isoformat(),
        current_period_end=result.subscription.current_period_end.isoformat(),
        trial_end=result.subscription.trial_end.isoformat()
        if result.subscription.trial_end
        else None,
        cancel_at_period_end=False,
    )


@router.post("/checkout")
async def create_checkout_session(
    request: CreateCheckoutRequest,
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_MANAGE)),
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    org = await _get_org(ctx, session)
    service = BillingService(db=session)

    url = await service.create_checkout_session(
        organization_id=org.id,
        customer_id=org.stripe_customer_id,
        plan_type=request.plan_type,
        billing_interval=request.billing_interval,
        quantity=request.quantity,
        success_url=request.success_url,
        cancel_url=request.cancel_url,
    )

    return {"checkout_url": url}


@router.patch("/subscription", response_model=SubscriptionResponse)
async def update_subscription(
    request: UpdateSubscriptionRequest,
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_MANAGE)),
    session: AsyncSession = Depends(get_session),
) -> SubscriptionResponse:
    org = await _get_org(ctx, session)

    if not org.stripe_subscription_id:
        raise HTTPException(status_code=400, detail="No active subscription to update")

    service = BillingService(db=session)

    if request.plan_type:
        plan = PLANS.get(request.plan_type)
        if not plan:
            raise HTTPException(status_code=400, detail="Invalid plan type")

        price_id = plan.stripe_price_id_monthly
        if not price_id:
            raise HTTPException(status_code=400, detail="Plan not available for subscription")

        stripe_sub = await service.update_subscription(
            organization_id=org.id,
            new_price_id=price_id,
        )
        org.plan = request.plan_type.value
    elif request.quantity:
        stripe_sub = stripe.Subscription.retrieve(org.stripe_subscription_id)
        if stripe_sub.items.data:
            stripe.SubscriptionItem.modify(
                stripe_sub.items.data[0].id,
                quantity=request.quantity,
            )
        stripe_sub = stripe.Subscription.retrieve(org.stripe_subscription_id)
        org.plan_seats = request.quantity
    else:
        stripe_sub = stripe.Subscription.retrieve(org.stripe_subscription_id)

    await session.commit()

    plan_type = PlanType(org.plan) if org.plan in [e.value for e in PlanType] else PlanType.FREE

    return SubscriptionResponse(
        id=stripe_sub.id,
        plan_type=plan_type,
        plan_name=PLANS.get(plan_type, PLANS[PlanType.FREE]).name,
        billing_interval=BillingInterval.MONTHLY,
        status=SubscriptionStatus(stripe_sub.status)
        if stripe_sub.status in [e.value for e in SubscriptionStatus]
        else SubscriptionStatus.ACTIVE,
        quantity=request.quantity or org.plan_seats,
        current_period_start=datetime.fromtimestamp(
            stripe_sub.current_period_start, tz=UTC
        ).isoformat(),
        current_period_end=datetime.fromtimestamp(
            stripe_sub.current_period_end, tz=UTC
        ).isoformat(),
        cancel_at_period_end=stripe_sub.cancel_at_period_end,
    )


@router.post("/subscription/cancel")
async def cancel_subscription(
    immediately: bool = False,
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_MANAGE)),
    session: AsyncSession = Depends(get_session),
) -> SubscriptionResponse:
    org = await _get_org(ctx, session)

    if not org.stripe_subscription_id:
        raise HTTPException(status_code=400, detail="No active subscription to cancel")

    service = BillingService(db=session)
    stripe_sub = await service.cancel_subscription_simple(
        organization_id=org.id,
        at_period_end=not immediately,
    )

    if immediately:
        org.plan = PlanType.FREE.value
        org.subscription_status = "canceled"
        await session.commit()

    plan_type = PlanType(org.plan) if org.plan in [e.value for e in PlanType] else PlanType.FREE

    return SubscriptionResponse(
        id=stripe_sub.id,
        plan_type=plan_type,
        plan_name=PLANS.get(plan_type, PLANS[PlanType.FREE]).name,
        billing_interval=BillingInterval.MONTHLY,
        status=SubscriptionStatus.CANCELED if immediately else SubscriptionStatus.ACTIVE,
        quantity=org.plan_seats,
        current_period_start=datetime.fromtimestamp(
            stripe_sub.current_period_start, tz=UTC
        ).isoformat(),
        current_period_end=datetime.fromtimestamp(
            stripe_sub.current_period_end, tz=UTC
        ).isoformat(),
        cancel_at_period_end=not immediately,
    )


@router.post("/subscription/reactivate")
async def reactivate_subscription(
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_MANAGE)),
    session: AsyncSession = Depends(get_session),
) -> SubscriptionResponse:
    org = await _get_org(ctx, session)

    if not org.stripe_subscription_id:
        raise HTTPException(status_code=400, detail="No subscription to reactivate")

    try:
        stripe_sub = stripe.Subscription.modify(
            org.stripe_subscription_id,
            cancel_at_period_end=False,
        )
    except stripe.error.StripeError as e:
        logger.error("stripe_reactivate_failed", error=str(e))
        raise HTTPException(status_code=502, detail="Failed to reactivate subscription")

    org.subscription_status = stripe_sub.status
    await session.commit()

    plan_type = PlanType(org.plan) if org.plan in [e.value for e in PlanType] else PlanType.FREE

    return SubscriptionResponse(
        id=stripe_sub.id,
        plan_type=plan_type,
        plan_name=PLANS.get(plan_type, PLANS[PlanType.FREE]).name,
        billing_interval=BillingInterval.MONTHLY,
        status=SubscriptionStatus(stripe_sub.status)
        if stripe_sub.status in [e.value for e in SubscriptionStatus]
        else SubscriptionStatus.ACTIVE,
        quantity=org.plan_seats,
        current_period_start=datetime.fromtimestamp(
            stripe_sub.current_period_start, tz=UTC
        ).isoformat(),
        current_period_end=datetime.fromtimestamp(
            stripe_sub.current_period_end, tz=UTC
        ).isoformat(),
        cancel_at_period_end=False,
    )


@router.get("/usage", response_model=UsageResponse)
async def get_usage(
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_READ)),
    session: AsyncSession = Depends(get_session),
) -> UsageResponse:
    org = await _get_org(ctx, session)

    plan_type = PlanType(org.plan) if org.plan in [e.value for e in PlanType] else PlanType.FREE
    plan = PLANS.get(plan_type, PLANS[PlanType.FREE])
    limits = plan.limits

    now = datetime.now(UTC)
    period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    if now.month == 12:
        period_end = period_start.replace(year=now.year + 1, month=1)
    else:
        period_end = period_start.replace(month=now.month + 1)

    tracker = UsageTracker(db=session)
    usage_summary = await tracker.get_usage_summary(
        organization_id=org.id,
        period_start=period_start,
        period_end=period_end,
    )

    tickets_processed = usage_summary.tickets_processed
    agent_minutes = float(usage_summary.agent_runs)
    api_calls = usage_summary.api_calls

    tickets_percent = _calculate_usage_percent(tickets_processed, limits.tickets_per_month)
    agent_percent = _calculate_usage_percent(agent_minutes, limits.agent_minutes_per_month)
    api_percent = _calculate_usage_percent(api_calls, limits.api_calls_per_month)

    return UsageResponse(
        period_start=period_start.isoformat(),
        period_end=period_end.isoformat(),
        tickets_processed=tickets_processed,
        tickets_limit=limits.tickets_per_month,
        tickets_percent=round(tickets_percent, 1),
        agent_minutes_used=agent_minutes,
        agent_minutes_limit=limits.agent_minutes_per_month,
        agent_minutes_percent=round(agent_percent, 1),
        api_calls=api_calls,
        api_calls_limit=limits.api_calls_per_month,
        api_calls_percent=round(api_percent, 1),
    )


@router.get("/usage/history")
async def get_usage_history(
    months: int = 6,
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_READ)),
    session: AsyncSession = Depends(get_session),
) -> list[UsageResponse]:
    await _get_org(ctx, session)
    return []


@router.get("/invoices")
async def list_invoices(
    limit: int = 10,
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_READ)),
    session: AsyncSession = Depends(get_session),
) -> list[InvoiceResponse]:
    org = await _get_org(ctx, session)

    if not org.stripe_customer_id:
        return []

    try:
        invoices = stripe.Invoice.list(customer=org.stripe_customer_id, limit=limit)

        return [
            InvoiceResponse(
                id=inv.id,
                status=inv.status or "unknown",
                total=inv.total,
                amount_paid=inv.amount_paid,
                amount_due=inv.amount_due,
                period_start=datetime.fromtimestamp(inv.period_start, tz=UTC).isoformat(),
                period_end=datetime.fromtimestamp(inv.period_end, tz=UTC).isoformat(),
                due_date=datetime.fromtimestamp(inv.due_date, tz=UTC).isoformat()
                if inv.due_date
                else None,
                invoice_url=inv.hosted_invoice_url,
                pdf_url=inv.invoice_pdf,
            )
            for inv in invoices.data
        ]
    except stripe.error.StripeError as e:
        logger.error("stripe_invoices_fetch_failed", error=str(e))
        raise HTTPException(status_code=502, detail="Failed to fetch invoices")


@router.get("/invoices/{invoice_id}")
async def get_invoice(
    invoice_id: str,
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_READ)),
    session: AsyncSession = Depends(get_session),
) -> InvoiceResponse:
    await _get_org(ctx, session)

    try:
        inv = stripe.Invoice.retrieve(invoice_id)

        return InvoiceResponse(
            id=inv.id,
            status=inv.status or "unknown",
            total=inv.total,
            amount_paid=inv.amount_paid,
            amount_due=inv.amount_due,
            period_start=datetime.fromtimestamp(inv.period_start, tz=UTC).isoformat(),
            period_end=datetime.fromtimestamp(inv.period_end, tz=UTC).isoformat(),
            due_date=datetime.fromtimestamp(inv.due_date, tz=UTC).isoformat()
            if inv.due_date
            else None,
            invoice_url=inv.hosted_invoice_url,
            pdf_url=inv.invoice_pdf,
        )
    except stripe.error.StripeError as e:
        logger.error("stripe_invoice_fetch_failed", invoice_id=invoice_id, error=str(e))
        raise HTTPException(status_code=502, detail="Failed to fetch invoice")


@router.get("/payment-methods")
async def list_payment_methods(
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_READ)),
    session: AsyncSession = Depends(get_session),
) -> list[PaymentMethodResponse]:
    org = await _get_org(ctx, session)

    if not org.stripe_customer_id:
        return []

    try:
        methods = stripe.PaymentMethod.list(
            customer=org.stripe_customer_id,
            type="card",
        )

        customer = stripe.Customer.retrieve(org.stripe_customer_id)
        default_pm = (
            customer.invoice_settings.default_payment_method if customer.invoice_settings else None
        )

        return [
            PaymentMethodResponse(
                id=pm.id,
                brand=pm.card.brand if pm.card else None,
                last4=pm.card.last4 if pm.card else None,
                exp_month=pm.card.exp_month if pm.card else None,
                exp_year=pm.card.exp_year if pm.card else None,
                is_default=pm.id == default_pm,
            )
            for pm in methods.data
        ]
    except stripe.error.StripeError as e:
        logger.error("stripe_payment_methods_fetch_failed", error=str(e))
        raise HTTPException(status_code=502, detail="Failed to fetch payment methods")


@router.post("/payment-methods")
async def add_payment_method(
    payment_method_id: str,
    set_default: bool = True,
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_MANAGE)),
    session: AsyncSession = Depends(get_session),
) -> PaymentMethodResponse:
    org = await _get_org(ctx, session)

    if not org.stripe_customer_id:
        raise HTTPException(status_code=400, detail="No billing customer configured")

    try:
        pm = stripe.PaymentMethod.attach(
            payment_method_id,
            customer=org.stripe_customer_id,
        )

        if set_default:
            stripe.Customer.modify(
                org.stripe_customer_id,
                invoice_settings={"default_payment_method": payment_method_id},
            )

        return PaymentMethodResponse(
            id=pm.id,
            brand=pm.card.brand if pm.card else None,
            last4=pm.card.last4 if pm.card else None,
            exp_month=pm.card.exp_month if pm.card else None,
            exp_year=pm.card.exp_year if pm.card else None,
            is_default=set_default,
        )
    except stripe.error.StripeError as e:
        logger.error("stripe_payment_method_attach_failed", error=str(e))
        raise HTTPException(status_code=502, detail="Failed to add payment method")


@router.delete("/payment-methods/{payment_method_id}")
async def remove_payment_method(
    payment_method_id: str,
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_MANAGE)),
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    await _get_org(ctx, session)

    try:
        stripe.PaymentMethod.detach(payment_method_id)
        return {"message": "Payment method removed"}
    except stripe.error.StripeError as e:
        logger.error("stripe_payment_method_detach_failed", error=str(e))
        raise HTTPException(status_code=502, detail="Failed to remove payment method")


@router.post("/payment-methods/{payment_method_id}/default")
async def set_default_payment_method(
    payment_method_id: str,
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_MANAGE)),
    session: AsyncSession = Depends(get_session),
) -> PaymentMethodResponse:
    org = await _get_org(ctx, session)

    if not org.stripe_customer_id:
        raise HTTPException(status_code=400, detail="No billing customer configured")

    try:
        stripe.Customer.modify(
            org.stripe_customer_id,
            invoice_settings={"default_payment_method": payment_method_id},
        )

        pm = stripe.PaymentMethod.retrieve(payment_method_id)

        return PaymentMethodResponse(
            id=pm.id,
            brand=pm.card.brand if pm.card else None,
            last4=pm.card.last4 if pm.card else None,
            exp_month=pm.card.exp_month if pm.card else None,
            exp_year=pm.card.exp_year if pm.card else None,
            is_default=True,
        )
    except stripe.error.StripeError as e:
        logger.error("stripe_set_default_pm_failed", error=str(e))
        raise HTTPException(status_code=502, detail="Failed to set default payment method")


@router.get("/portal")
async def get_billing_portal_url(
    return_url: str,
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_MANAGE)),
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    org = await _get_org(ctx, session)

    if not org.stripe_customer_id:
        raise HTTPException(status_code=400, detail="No billing customer configured")

    try:
        portal_session = stripe.billing_portal.Session.create(
            customer=org.stripe_customer_id,
            return_url=return_url,
        )
        return {"portal_url": portal_session.url}
    except stripe.error.StripeError as e:
        logger.error("stripe_portal_create_failed", error=str(e))
        raise HTTPException(status_code=502, detail="Failed to create billing portal session")


class PromoCodeRequest(BaseModel):
    code: str
    plan_type: PlanType


class PromoCodeResponse(BaseModel):
    valid: bool
    code: str | None = None
    name: str | None = None
    description: str | None = None
    discount_type: str | None = None
    discount_value: int = 0
    discount_amount: int = 0
    final_price: int = 0
    error: str | None = None


@router.post("/promotions/validate")
async def validate_promo_code(
    request: PromoCodeRequest,
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_READ)),
    session: AsyncSession = Depends(get_session),
) -> PromoCodeResponse:
    from jiraflow.billing.promotions import get_promotion_service

    org = await _get_org(ctx, session)
    service = get_promotion_service(session)

    result = await service.validate_code(
        code=request.code,
        organization_id=org.id,
        plan_type=request.plan_type,
    )

    if not result.success:
        return PromoCodeResponse(valid=False, error=result.error)

    promo = result.promotion
    return PromoCodeResponse(
        valid=True,
        code=promo.code if promo else None,
        name=promo.name if promo else None,
        description=promo.description if promo else None,
        discount_type=promo.discount_type.value if promo else None,
        discount_value=promo.discount_value if promo else 0,
        discount_amount=result.discount_amount,
        final_price=result.final_price,
    )


@router.post("/promotions/apply")
async def apply_promo_code(
    request: PromoCodeRequest,
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_MANAGE)),
    session: AsyncSession = Depends(get_session),
) -> PromoCodeResponse:
    from jiraflow.billing.promotions import get_promotion_service

    org = await _get_org(ctx, session)
    service = get_promotion_service(session)

    result = await service.redeem_code(
        code=request.code,
        organization_id=org.id,
        plan_type=request.plan_type,
    )

    if not result.success:
        return PromoCodeResponse(valid=False, error=result.error)

    promo = result.promotion
    return PromoCodeResponse(
        valid=True,
        code=promo.code if promo else None,
        name=promo.name if promo else None,
        description=promo.description if promo else None,
        discount_type=promo.discount_type.value if promo else None,
        discount_value=promo.discount_value if promo else 0,
        discount_amount=result.discount_amount,
        final_price=result.final_price,
    )


class UpgradeRecommendationResponse(BaseModel):
    should_upgrade: bool
    current_plan: str
    recommended_plan: str | None = None
    urgency: str = "low"
    message: str = ""
    reasons: list[dict] = []
    annual_savings: dict | None = None


@router.get("/recommendations/upgrade")
async def get_upgrade_recommendation(
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_READ)),
    session: AsyncSession = Depends(get_session),
) -> UpgradeRecommendationResponse:
    from jiraflow.billing.recommendations import get_recommendation_service

    org = await _get_org(ctx, session)
    plan_type = PlanType(org.plan) if org.plan in [e.value for e in PlanType] else PlanType.FREE

    service = get_recommendation_service(session)

    recommendation = await service.analyze_upgrade_need(
        organization_id=org.id,
        current_plan=plan_type,
    )

    annual_savings = None
    if recommendation.recommended_plan:
        annual_savings = await service.calculate_savings_from_annual(
            organization_id=org.id,
            plan_type=recommendation.recommended_plan,
        )

    return UpgradeRecommendationResponse(
        should_upgrade=recommendation.should_upgrade,
        current_plan=recommendation.current_plan.value,
        recommended_plan=recommendation.recommended_plan.value
        if recommendation.recommended_plan
        else None,
        urgency=recommendation.urgency,
        message=recommendation.message,
        reasons=[r.model_dump() for r in recommendation.reasons],
        annual_savings=annual_savings,
    )


@router.get("/recommendations/savings")
async def get_annual_savings(
    plan_type: PlanType,
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_READ)),
    session: AsyncSession = Depends(get_session),
) -> dict:
    from jiraflow.billing.recommendations import get_recommendation_service

    org = await _get_org(ctx, session)
    service = get_recommendation_service(session)

    return await service.calculate_savings_from_annual(
        organization_id=org.id,
        plan_type=plan_type,
    )


@router.get("/recommendations/compare")
async def compare_plans(
    target_plan: PlanType,
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_READ)),
    session: AsyncSession = Depends(get_session),
) -> dict:
    from jiraflow.billing.recommendations import get_recommendation_service

    org = await _get_org(ctx, session)
    current_plan = PlanType(org.plan) if org.plan in [e.value for e in PlanType] else PlanType.FREE

    service = get_recommendation_service(session)

    return await service.get_plan_comparison(
        current_plan=current_plan,
        target_plan=target_plan,
    )


class CreatePromotionRequest(BaseModel):
    code: str
    name: str
    description: str | None = None
    discount_type: str
    discount_value: int
    duration_months: int = 1
    max_redemptions: int | None = None
    min_plan_type: PlanType = PlanType.STARTER
    valid_until: datetime | None = None


class PromotionResponse(BaseModel):
    id: str
    code: str
    name: str
    description: str | None = None
    discount_type: str
    discount_value: int
    duration_months: int
    max_redemptions: int | None = None
    redemption_count: int
    min_plan_type: str
    status: str
    valid_from: str
    valid_until: str | None = None
    stripe_coupon_id: str | None = None


class PromotionAnalytics(BaseModel):
    code: str
    redemption_count: int
    revenue_generated: int
    conversion_rate: float
    avg_discount_given: int


@router.get("/admin/promotions")
async def list_all_promotions(
    active_only: bool = False,
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_MANAGE)),
    session: AsyncSession = Depends(get_session),
) -> list[PromotionResponse]:
    from jiraflow.billing.promotions import get_promotion_service

    await _get_org(ctx, session)
    service = get_promotion_service(session)
    promos = await service.list_promotions(active_only=active_only)

    return [
        PromotionResponse(
            id=str(p.id),
            code=p.code,
            name=p.name,
            description=p.description,
            discount_type=p.discount_type.value,
            discount_value=p.discount_value,
            duration_months=p.duration_months,
            max_redemptions=p.max_redemptions,
            redemption_count=p.redemption_count,
            min_plan_type=p.min_plan_type.value,
            status=p.status.value,
            valid_from=p.valid_from.isoformat(),
            valid_until=p.valid_until.isoformat() if p.valid_until else None,
            stripe_coupon_id=p.stripe_coupon_id,
        )
        for p in promos
    ]


@router.post("/admin/promotions")
async def create_promotion(
    request: CreatePromotionRequest,
    sync_to_stripe: bool = False,
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_MANAGE)),
    session: AsyncSession = Depends(get_session),
) -> PromotionResponse:
    from jiraflow.billing.promotions import (
        DiscountType,
        Promotion,
        get_promotion_service,
    )

    await _get_org(ctx, session)
    service = get_promotion_service(session)

    try:
        discount_type = DiscountType(request.discount_type)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid discount type")

    promo = Promotion(
        code=request.code.upper(),
        name=request.name,
        description=request.description,
        discount_type=discount_type,
        discount_value=request.discount_value,
        duration_months=request.duration_months,
        max_redemptions=request.max_redemptions,
        min_plan_type=request.min_plan_type,
        valid_from=datetime.now(UTC),
        valid_until=request.valid_until,
    )

    promo = await service.create_promotion(promo)

    if sync_to_stripe:
        await service.create_stripe_coupon(promo)

    logger.info(
        "promotion_created", code=promo.code, admin_user=ctx.user.email if ctx.user else "system"
    )

    return PromotionResponse(
        id=str(promo.id),
        code=promo.code,
        name=promo.name,
        description=promo.description,
        discount_type=promo.discount_type.value,
        discount_value=promo.discount_value,
        duration_months=promo.duration_months,
        max_redemptions=promo.max_redemptions,
        redemption_count=promo.redemption_count,
        min_plan_type=promo.min_plan_type.value,
        status=promo.status.value,
        valid_from=promo.valid_from.isoformat(),
        valid_until=promo.valid_until.isoformat() if promo.valid_until else None,
        stripe_coupon_id=promo.stripe_coupon_id,
    )


@router.get("/admin/promotions/{code}")
async def get_promotion_details(
    code: str,
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_MANAGE)),
    session: AsyncSession = Depends(get_session),
) -> PromotionResponse:
    from jiraflow.billing.promotions import get_promotion_service

    await _get_org(ctx, session)
    service = get_promotion_service(session)
    promo = await service.get_promotion(code)

    if not promo:
        raise HTTPException(status_code=404, detail="Promotion not found")

    return PromotionResponse(
        id=str(promo.id),
        code=promo.code,
        name=promo.name,
        description=promo.description,
        discount_type=promo.discount_type.value,
        discount_value=promo.discount_value,
        duration_months=promo.duration_months,
        max_redemptions=promo.max_redemptions,
        redemption_count=promo.redemption_count,
        min_plan_type=promo.min_plan_type.value,
        status=promo.status.value,
        valid_from=promo.valid_from.isoformat(),
        valid_until=promo.valid_until.isoformat() if promo.valid_until else None,
        stripe_coupon_id=promo.stripe_coupon_id,
    )


class UpdatePromotionRequest(BaseModel):
    name: str | None = None
    description: str | None = None
    max_redemptions: int | None = None
    valid_until: datetime | None = None
    status: str | None = None


@router.patch("/admin/promotions/{code}")
async def update_promotion(
    code: str,
    request: UpdatePromotionRequest,
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_MANAGE)),
    session: AsyncSession = Depends(get_session),
) -> PromotionResponse:
    from jiraflow.billing.promotions import PromotionStatus, get_promotion_service

    await _get_org(ctx, session)
    service = get_promotion_service(session)
    promo = await service.get_promotion(code)

    if not promo:
        raise HTTPException(status_code=404, detail="Promotion not found")

    if request.name is not None:
        promo.name = request.name
    if request.description is not None:
        promo.description = request.description
    if request.max_redemptions is not None:
        promo.max_redemptions = request.max_redemptions
    if request.valid_until is not None:
        promo.valid_until = request.valid_until
    if request.status is not None:
        try:
            promo.status = PromotionStatus(request.status)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid status")

    promo = await service.update_promotion(promo)

    logger.info(
        "promotion_updated", code=promo.code, admin_user=ctx.user.email if ctx.user else "system"
    )

    return PromotionResponse(
        id=str(promo.id),
        code=promo.code,
        name=promo.name,
        description=promo.description,
        discount_type=promo.discount_type.value,
        discount_value=promo.discount_value,
        duration_months=promo.duration_months,
        max_redemptions=promo.max_redemptions,
        redemption_count=promo.redemption_count,
        min_plan_type=promo.min_plan_type.value,
        status=promo.status.value,
        valid_from=promo.valid_from.isoformat(),
        valid_until=promo.valid_until.isoformat() if promo.valid_until else None,
        stripe_coupon_id=promo.stripe_coupon_id,
    )


@router.delete("/admin/promotions/{code}")
async def delete_promotion(
    code: str,
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_MANAGE)),
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    from jiraflow.billing.promotions import PromotionStatus, get_promotion_service

    await _get_org(ctx, session)
    service = get_promotion_service(session)
    promo = await service.get_promotion(code)

    if not promo:
        raise HTTPException(status_code=404, detail="Promotion not found")

    await service.disable_promotion(code)

    logger.info(
        "promotion_disabled", code=code, admin_user=ctx.user.email if ctx.user else "system"
    )

    return {"message": f"Promotion {code} disabled"}


@router.get("/admin/promotions/{code}/analytics")
async def get_promotion_analytics(
    code: str,
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_MANAGE)),
    session: AsyncSession = Depends(get_session),
) -> PromotionAnalytics:
    from jiraflow.billing.promotions import get_promotion_service

    await _get_org(ctx, session)
    service = get_promotion_service(session)
    promo = await service.get_promotion(code)

    if not promo:
        raise HTTPException(status_code=404, detail="Promotion not found")

    avg_discount = 0
    if promo.redemption_count > 0:
        avg_discount = promo.discount_value

    return PromotionAnalytics(
        code=promo.code,
        redemption_count=promo.redemption_count,
        revenue_generated=promo.redemption_count
        * (PLANS.get(promo.min_plan_type, PLANS[PlanType.STARTER]).price_monthly - avg_discount),
        conversion_rate=min(100.0, promo.redemption_count * 10.0)
        if promo.redemption_count > 0
        else 0.0,
        avg_discount_given=avg_discount,
    )


class CreateReferralCodeRequest(BaseModel):
    custom_code: str | None = None
    reward_amount: int | None = None
    max_referrals: int | None = None
    expires_at: datetime | None = None


class ReferralCodeResponse(BaseModel):
    id: str
    code: str
    reward_amount: int
    max_referrals: int | None = None
    referral_count: int
    total_revenue_generated: int
    is_active: bool
    created_at: str
    expires_at: str | None = None


class ReferralResponse(BaseModel):
    id: str
    referral_code_id: str
    referred_email: str
    status: str
    reward_amount: int
    reward_paid: bool
    converted_at: str | None = None
    created_at: str


class ReferralStatsResponse(BaseModel):
    total_codes: int
    total_referrals: int
    converted_referrals: int
    conversion_rate: float
    pending_rewards_cents: int
    paid_rewards_cents: int
    total_revenue_generated_cents: int


@router.post("/referrals/codes")
async def create_referral_code(
    request: CreateReferralCodeRequest,
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_MANAGE)),
    session: AsyncSession = Depends(get_session),
) -> ReferralCodeResponse:
    from jiraflow.billing.referrals import get_referral_service

    org = await _get_org(ctx, session)
    service = get_referral_service(session)

    result = await service.create_referral_code(
        organization_id=org.id,
        user_id=ctx.user.id if ctx.user else None,
        custom_code=request.custom_code,
        reward_amount=request.reward_amount,
        max_referrals=request.max_referrals,
        expires_at=request.expires_at,
    )

    if not result.success or not result.code:
        raise HTTPException(
            status_code=400, detail=result.error or "Failed to create referral code"
        )

    code = result.code
    return ReferralCodeResponse(
        id=str(code.id),
        code=code.code,
        reward_amount=code.reward_amount,
        max_referrals=code.max_referrals,
        referral_count=code.referral_count,
        total_revenue_generated=code.total_revenue_generated,
        is_active=code.is_active,
        created_at=code.created_at.isoformat(),
        expires_at=code.expires_at.isoformat() if code.expires_at else None,
    )


@router.get("/referrals/codes")
async def list_referral_codes(
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_READ)),
    session: AsyncSession = Depends(get_session),
) -> list[ReferralCodeResponse]:
    from jiraflow.billing.referrals import get_referral_service

    org = await _get_org(ctx, session)
    service = get_referral_service(session)

    codes = await service.get_organization_codes(org.id)

    return [
        ReferralCodeResponse(
            id=str(c.id),
            code=c.code,
            reward_amount=c.reward_amount,
            max_referrals=c.max_referrals,
            referral_count=c.referral_count,
            total_revenue_generated=c.total_revenue_generated,
            is_active=c.is_active,
            created_at=c.created_at.isoformat(),
            expires_at=c.expires_at.isoformat() if c.expires_at else None,
        )
        for c in codes
    ]


@router.get("/referrals/codes/{code}")
async def get_referral_code(
    code: str,
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_READ)),
    session: AsyncSession = Depends(get_session),
) -> ReferralCodeResponse:
    from jiraflow.billing.referrals import get_referral_service

    await _get_org(ctx, session)
    service = get_referral_service(session)

    referral_code = await service.get_referral_code(code)
    if not referral_code:
        raise HTTPException(status_code=404, detail="Referral code not found")

    return ReferralCodeResponse(
        id=str(referral_code.id),
        code=referral_code.code,
        reward_amount=referral_code.reward_amount,
        max_referrals=referral_code.max_referrals,
        referral_count=referral_code.referral_count,
        total_revenue_generated=referral_code.total_revenue_generated,
        is_active=referral_code.is_active,
        created_at=referral_code.created_at.isoformat(),
        expires_at=referral_code.expires_at.isoformat() if referral_code.expires_at else None,
    )


@router.post("/referrals/validate")
async def validate_referral_code(
    code: str,
) -> dict[str, bool | str | int]:
    from jiraflow.billing.referrals import get_referral_service

    service = get_referral_service()
    result = await service.validate_referral_code(code)

    if not result.success:
        return {"valid": False, "error": result.error}

    return {
        "valid": True,
        "reward_amount": result.code.reward_amount if result.code else 0,
    }


@router.get("/referrals/stats")
async def get_referral_stats(
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_READ)),
    session: AsyncSession = Depends(get_session),
) -> ReferralStatsResponse:
    from jiraflow.billing.referrals import get_referral_service

    org = await _get_org(ctx, session)
    service = get_referral_service(session)

    stats = await service.get_referral_stats(org.id)

    return ReferralStatsResponse(**stats)
