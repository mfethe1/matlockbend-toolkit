from datetime import UTC, datetime
from uuid import UUID

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from jiraflow.core.models import OrganizationModel

logger = structlog.get_logger()


async def handle_subscription_created(
    session: AsyncSession,
    subscription_id: str,
    organization_id: str,
    status: str,
    customer_id: str,
    current_period_end: int | None = None,
) -> None:
    try:
        org_uuid = UUID(organization_id)
    except Exception:
        logger.error("subscription_created_invalid_org_id", organization_id=organization_id)
        return

    result = await session.execute(
        select(OrganizationModel).where(OrganizationModel.id == org_uuid)
    )
    org = result.scalar_one_or_none()

    if not org:
        logger.error("subscription_created_org_not_found", organization_id=organization_id)
        return

    org.stripe_subscription_id = subscription_id
    org.stripe_customer_id = customer_id
    org.subscription_status = status

    if current_period_end:
        org.current_period_end = datetime.fromtimestamp(current_period_end, tz=UTC)

    await session.commit()

    logger.info(
        "subscription_activated",
        organization_id=organization_id,
        subscription_id=subscription_id,
        status=status,
    )


async def handle_subscription_updated(
    session: AsyncSession,
    subscription_id: str,
    status: str,
    cancel_at_period_end: bool,
    current_period_end: int | None = None,
) -> None:
    result = await session.execute(
        select(OrganizationModel).where(OrganizationModel.stripe_subscription_id == subscription_id)
    )
    org = result.scalar_one_or_none()

    if not org:
        logger.warning("subscription_updated_org_not_found", subscription_id=subscription_id)
        return

    org.subscription_status = status

    if current_period_end:
        org.current_period_end = datetime.fromtimestamp(current_period_end, tz=UTC)

    await session.commit()

    logger.info(
        "subscription_updated",
        organization_id=str(org.id),
        subscription_id=subscription_id,
        status=status,
        cancel_at_period_end=cancel_at_period_end,
    )


async def handle_subscription_deleted(
    session: AsyncSession,
    subscription_id: str,
    organization_id: str | None = None,
) -> None:
    if organization_id:
        org_uuid = UUID(organization_id)
        result = await session.execute(
            select(OrganizationModel).where(OrganizationModel.id == org_uuid)
        )
    else:
        result = await session.execute(
            select(OrganizationModel).where(
                OrganizationModel.stripe_subscription_id == subscription_id
            )
        )

    org = result.scalar_one_or_none()

    if not org:
        logger.warning("subscription_deleted_org_not_found", subscription_id=subscription_id)
        return

    org.subscription_status = "canceled"
    org.plan = "free"

    await session.commit()

    logger.info(
        "subscription_deactivated",
        organization_id=str(org.id),
        subscription_id=subscription_id,
    )


async def handle_invoice_paid(
    session: AsyncSession,
    invoice_id: str,
    subscription_id: str | None,
    amount_paid: int,
    customer_email: str | None = None,
) -> None:
    if not subscription_id:
        logger.info("invoice_paid_no_subscription", invoice_id=invoice_id)
        return

    result = await session.execute(
        select(OrganizationModel).where(OrganizationModel.stripe_subscription_id == subscription_id)
    )
    org = result.scalar_one_or_none()

    if not org:
        logger.warning("invoice_paid_org_not_found", subscription_id=subscription_id)
        return

    if org.subscription_status in ("past_due", "unpaid"):
        org.subscription_status = "active"
        await session.commit()

    logger.info(
        "invoice_paid",
        organization_id=str(org.id),
        invoice_id=invoice_id,
        amount_paid=amount_paid,
    )


async def handle_invoice_payment_failed(
    session: AsyncSession,
    invoice_id: str,
    subscription_id: str | None,
    attempt_count: int,
) -> None:
    if not subscription_id:
        logger.warning("payment_failed_no_subscription", invoice_id=invoice_id)
        return

    result = await session.execute(
        select(OrganizationModel).where(OrganizationModel.stripe_subscription_id == subscription_id)
    )
    org = result.scalar_one_or_none()

    if not org:
        logger.warning("payment_failed_org_not_found", subscription_id=subscription_id)
        return

    org.subscription_status = "past_due"
    await session.commit()

    logger.warning(
        "invoice_payment_failed",
        organization_id=str(org.id),
        invoice_id=invoice_id,
        attempt_count=attempt_count,
    )


async def handle_checkout_session_completed(
    session: AsyncSession,
    session_id: str,
    customer_id: str,
    subscription_id: str | None,
    customer_email: str | None = None,
    metadata: dict | None = None,
) -> None:
    if not subscription_id:
        logger.info("checkout_completed_no_subscription", session_id=session_id)
        return

    organization_id = (metadata or {}).get("organization_id")

    if organization_id:
        org_uuid = UUID(organization_id)
        result = await session.execute(
            select(OrganizationModel).where(OrganizationModel.id == org_uuid)
        )
        org = result.scalar_one_or_none()

        if org:
            org.stripe_customer_id = customer_id
            org.stripe_subscription_id = subscription_id
            org.subscription_status = "active"
            await session.commit()

            logger.info(
                "checkout_completed",
                organization_id=organization_id,
                subscription_id=subscription_id,
            )
            return

    logger.warning(
        "checkout_completed_org_not_found",
        session_id=session_id,
        organization_id=organization_id,
    )
