from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

import stripe
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy import select

from jiraflow.auth.dependencies import get_current_user
from jiraflow.billing.models import BillingInterval, PLANS, PlanType
from jiraflow.billing.service import BillingService
from jiraflow.billing.webhook_events import ProcessedWebhookEventModel
from jiraflow.billing.webhooks import (
    handle_checkout_session_completed,
    handle_invoice_paid,
    handle_invoice_payment_failed,
    handle_subscription_created,
    handle_subscription_deleted,
    handle_subscription_updated,
)
from jiraflow.core.config import settings
from jiraflow.core.database import db

router = APIRouter(prefix="/api/stripe", tags=["billing"])


def _parse_plan(tier: str) -> PlanType:
    aliases = {
        "free": PlanType.FREE,
        "starter": PlanType.STARTER,
        "pro": PlanType.PRO,
        "team": PlanType.TEAM,
        "enterprise": PlanType.ENTERPRISE,
    }
    key = (tier or "").strip().lower()
    if key not in aliases:
        raise HTTPException(status_code=400, detail="Invalid tier")
    return aliases[key]


@router.get("/plans")
async def list_plans() -> JSONResponse:
    plans = []
    for plan in sorted(PLANS.values(), key=lambda p: p.sort_order):
        if not plan.is_visible:
            continue
        plans.append(
            {
                "id": plan.id,
                "name": plan.name,
                "description": plan.description,
                "price_monthly": plan.price_monthly,
                "price_annual": plan.price_annual,
            }
        )
    return JSONResponse({"plans": plans})


@router.post("/create-checkout-session")
async def create_checkout_session(
    request: Request,
    tier: str = Query(...),
    interval: BillingInterval = Query(default=BillingInterval.MONTHLY),
    user=Depends(get_current_user),
):
    plan_type = _parse_plan(tier)
    if plan_type == PlanType.FREE:
        raise HTTPException(status_code=400, detail="Free plan does not require checkout")

    organization_id = getattr(request.state, "organization_id", None)
    if not organization_id:
        raise HTTPException(status_code=400, detail="Organization context is required")

    service = BillingService()

    try:
        checkout_url = await service.create_checkout_session(
            organization_id=organization_id,
            customer_id=None,
            plan_type=plan_type,
            billing_interval=interval,
            quantity=1,
            success_url=settings.site.base_url + "/billing/success",
            cancel_url=settings.site.base_url + "/billing/cancel",
        )
        return JSONResponse({"url": checkout_url})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/webhook")
async def stripe_webhook(request: Request):
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature", "")

    service = BillingService()
    try:
        event = await service.handle_webhook(payload, sig_header)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Webhook error: {e}") from e

    event_type = event.get("event_type")
    event_id = event.get("event_id")

    async with db.session() as session:
        # Idempotency: Stripe may retry webhook events; skip if we've already seen this event_id.
        if event_id:
            existing = await session.execute(
                select(ProcessedWebhookEventModel).where(
                    ProcessedWebhookEventModel.event_id == event_id
                )
            )
            if existing.scalar_one_or_none() is not None:
                return JSONResponse(
                    {
                        "received": True,
                        "event_type": event_type,
                        "event_id": event_id,
                        "idempotent_replay": True,
                        "processed_at": datetime.now(UTC).isoformat(),
                    }
                )

        org_id = event.get("organization_id")
        try:
            org_uuid = UUID(org_id) if org_id else None
        except Exception:
            org_uuid = None

        tracker = None
        if event_id:
            tracker = ProcessedWebhookEventModel(
                event_id=event_id,
                event_type=event_type or "",
                organization_id=org_uuid,
            )
            session.add(tracker)
            # Flush early so a concurrent duplicate will hit the unique constraint promptly.
            await session.flush()

        if event_type == "customer.subscription.created":
            await handle_subscription_created(
                session=session,
                subscription_id=event.get("subscription_id", ""),
                organization_id=event.get("organization_id", ""),
                status=event.get("status", ""),
                customer_id=event.get("customer_id", ""),
                current_period_end=event.get("current_period_end"),
            )
        elif event_type == "customer.subscription.updated":
            await handle_subscription_updated(
                session=session,
                subscription_id=event.get("subscription_id", ""),
                status=event.get("status", ""),
                cancel_at_period_end=event.get("cancel_at_period_end", False),
                current_period_end=event.get("current_period_end"),
            )
        elif event_type == "customer.subscription.deleted":
            await handle_subscription_deleted(
                session=session,
                subscription_id=event.get("subscription_id", ""),
                organization_id=event.get("organization_id"),
            )
        elif event_type == "invoice.paid":
            await handle_invoice_paid(
                session=session,
                invoice_id=event.get("invoice_id", ""),
                subscription_id=event.get("subscription_id"),
                amount_paid=event.get("amount_paid", 0),
            )
        elif event_type == "invoice.payment_failed":
            await handle_invoice_payment_failed(
                session=session,
                invoice_id=event.get("invoice_id", ""),
                subscription_id=event.get("subscription_id"),
                attempt_count=event.get("attempt_count", 0),
            )
        elif event_type == "checkout.session.completed":
            await handle_checkout_session_completed(
                session=session,
                session_id=event.get("session_id", ""),
                customer_id=event.get("customer_id", ""),
                subscription_id=event.get("subscription_id"),
                metadata=event.get("metadata", {}),
            )

        if tracker is not None:
            tracker.processed_at = datetime.utcnow()

        await session.commit()

    return JSONResponse(
        {
            "received": True,
            "event_type": event_type,
            "event_id": event_id,
            "processed_at": datetime.now(UTC).isoformat(),
        }
    )
