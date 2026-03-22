"""
Billing Notifications Module

Sends notifications for billing events via Slack, email, and webhooks.
"""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import httpx
import structlog
from pydantic import BaseModel, Field

from jiraflow.billing.models import PLANS, PlanType, UsageType
from jiraflow.core.config import settings

logger = structlog.get_logger()


class BillingNotification(BaseModel):
    """Billing notification payload."""

    organization_id: UUID
    organization_name: str
    event_type: str
    title: str
    message: str
    severity: str = "info"  # info, warning, critical
    data: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class BillingNotificationService:
    """
    Sends billing-related notifications.

    Notification types:
    - Usage warnings (80%, 90%, 100%)
    - Payment failures
    - Subscription changes
    - Invoice generated
    - Trial expiring
    """

    def __init__(self, slack_webhook_url: str | None = None):
        self.slack_webhook_url = slack_webhook_url or getattr(settings, "slack_webhook_url", None)
        self._client: httpx.AsyncClient | None = None

    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=30.0)
        return self._client

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None

    async def notify_usage_warning(
        self,
        organization_id: UUID,
        organization_name: str,
        usage_type: UsageType,
        current_usage: int,
        limit: int,
        percent_used: float,
    ) -> bool:
        """Send usage warning notification."""
        severity = "info"
        if percent_used >= 100:
            severity = "critical"
        elif percent_used >= 90:
            severity = "warning"

        notification = BillingNotification(
            organization_id=organization_id,
            organization_name=organization_name,
            event_type="usage_warning",
            title=f"Usage Alert: {usage_type.value}",
            message=f"{organization_name} has used {percent_used:.0f}% of their {usage_type.value} limit ({current_usage:,}/{limit:,})",
            severity=severity,
            data={
                "usage_type": usage_type.value,
                "current_usage": current_usage,
                "limit": limit,
                "percent_used": percent_used,
            },
        )

        return await self._send_slack(notification)

    async def notify_limit_exceeded(
        self,
        organization_id: UUID,
        organization_name: str,
        usage_type: UsageType,
        current_usage: int,
        limit: int,
    ) -> bool:
        """Send notification when limit is exceeded."""
        notification = BillingNotification(
            organization_id=organization_id,
            organization_name=organization_name,
            event_type="limit_exceeded",
            title=f"Limit Exceeded: {usage_type.value}",
            message=f"{organization_name} has exceeded their {usage_type.value} limit! Current: {current_usage:,}, Limit: {limit:,}",
            severity="critical",
            data={
                "usage_type": usage_type.value,
                "current_usage": current_usage,
                "limit": limit,
                "overage": current_usage - limit,
            },
        )

        return await self._send_slack(notification)

    async def notify_payment_failed(
        self,
        organization_id: UUID,
        organization_name: str,
        invoice_id: str,
        amount_due: int,
        attempt_count: int,
    ) -> bool:
        """Send payment failure notification."""
        notification = BillingNotification(
            organization_id=organization_id,
            organization_name=organization_name,
            event_type="payment_failed",
            title="Payment Failed",
            message=f"Payment failed for {organization_name}. Amount: ${amount_due / 100:.2f}. Attempt #{attempt_count}.",
            severity="critical",
            data={
                "invoice_id": invoice_id,
                "amount_due": amount_due,
                "attempt_count": attempt_count,
            },
        )

        return await self._send_slack(notification)

    async def notify_subscription_created(
        self,
        organization_id: UUID,
        organization_name: str,
        plan_type: PlanType,
    ) -> bool:
        """Send new subscription notification."""
        plan = PLANS.get(plan_type)
        plan_name = plan.name if plan else plan_type.value

        notification = BillingNotification(
            organization_id=organization_id,
            organization_name=organization_name,
            event_type="subscription_created",
            title="New Subscription",
            message=f"{organization_name} subscribed to the {plan_name} plan!",
            severity="info",
            data={
                "plan_type": plan_type.value,
                "plan_name": plan_name,
            },
        )

        return await self._send_slack(notification)

    async def notify_subscription_cancelled(
        self,
        organization_id: UUID,
        organization_name: str,
        plan_type: PlanType,
        cancel_at_period_end: bool = True,
    ) -> bool:
        """Send subscription cancellation notification."""
        plan = PLANS.get(plan_type)
        plan_name = plan.name if plan else plan_type.value

        if cancel_at_period_end:
            message = f"{organization_name} scheduled cancellation of their {plan_name} plan at period end."
        else:
            message = f"{organization_name} cancelled their {plan_name} plan immediately."

        notification = BillingNotification(
            organization_id=organization_id,
            organization_name=organization_name,
            event_type="subscription_cancelled",
            title="Subscription Cancelled",
            message=message,
            severity="warning",
            data={
                "plan_type": plan_type.value,
                "cancel_at_period_end": cancel_at_period_end,
            },
        )

        return await self._send_slack(notification)

    async def notify_trial_expiring(
        self,
        organization_id: UUID,
        organization_name: str,
        days_remaining: int,
    ) -> bool:
        """Send trial expiration warning."""
        severity = "warning" if days_remaining <= 3 else "info"

        notification = BillingNotification(
            organization_id=organization_id,
            organization_name=organization_name,
            event_type="trial_expiring",
            title="Trial Expiring Soon",
            message=f"{organization_name}'s trial expires in {days_remaining} days.",
            severity=severity,
            data={
                "days_remaining": days_remaining,
            },
        )

        return await self._send_slack(notification)

    async def notify_invoice_paid(
        self,
        organization_id: UUID,
        organization_name: str,
        invoice_id: str,
        amount_paid: int,
    ) -> bool:
        """Send invoice paid notification."""
        notification = BillingNotification(
            organization_id=organization_id,
            organization_name=organization_name,
            event_type="invoice_paid",
            title="Invoice Paid",
            message=f"{organization_name} paid ${amount_paid / 100:.2f}.",
            severity="info",
            data={
                "invoice_id": invoice_id,
                "amount_paid": amount_paid,
            },
        )

        return await self._send_slack(notification)

    async def _send_slack(self, notification: BillingNotification) -> bool:
        """Send notification to Slack."""
        if not self.slack_webhook_url:
            logger.debug(
                "slack_webhook_not_configured",
                event_type=notification.event_type,
            )
            return False

        # Color coding by severity
        colors = {
            "info": "#36a64f",  # Green
            "warning": "#ff9800",  # Orange
            "critical": "#dc3545",  # Red
        }

        color = colors.get(notification.severity, "#36a64f")

        # Build Slack message
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": notification.title,
                },
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": notification.message,
                },
            },
        ]

        # Add data fields if present
        if notification.data:
            fields = []
            for key, value in list(notification.data.items())[:10]:  # Limit fields
                fields.append(
                    {
                        "type": "mrkdwn",
                        "text": f"*{key}:* {value}",
                    }
                )
            if fields:
                blocks.append(
                    {
                        "type": "section",
                        "fields": fields[:10],  # Slack limit
                    }
                )

        # Add context
        blocks.append(
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"Organization: {notification.organization_name} | {notification.timestamp.isoformat()}",
                    }
                ],
            }
        )

        payload = {
            "attachments": [
                {
                    "color": color,
                    "blocks": blocks,
                }
            ],
        }

        try:
            response = await self.client.post(
                self.slack_webhook_url,
                json=payload,
            )
            response.raise_for_status()

            logger.info(
                "billing_notification_sent",
                event_type=notification.event_type,
                organization_id=str(notification.organization_id),
            )

            return True

        except httpx.HTTPError as e:
            logger.error(
                "slack_notification_failed",
                event_type=notification.event_type,
                error=str(e),
            )
            return False


# Global notification service instance
_notification_service: BillingNotificationService | None = None


def get_billing_notification_service() -> BillingNotificationService:
    """Get or create billing notification service."""
    global _notification_service
    if _notification_service is None:
        _notification_service = BillingNotificationService()
    return _notification_service


async def send_billing_notification_to_org(
    session: Any,
    organization_id: UUID,
    notification: BillingNotification,
) -> bool:
    """Send billing notification to organization's configured Slack channel."""
    try:
        from jiraflow.integrations.notifications import NotificationMessage, SlackProvider
        from jiraflow.integrations.slack_notifications import _get_slack_config

        slack_config = await _get_slack_config(session, organization_id)
        if not slack_config:
            logger.debug("org_slack_not_configured", organization_id=str(organization_id))
            return False

        provider = SlackProvider(slack_config)
        try:
            severity_emoji = {
                "info": ":information_source:",
                "warning": ":warning:",
                "critical": ":rotating_light:",
            }
            emoji = severity_emoji.get(notification.severity, ":bell:")

            message = NotificationMessage(
                title=f"{emoji} {notification.title}",
                body=notification.message,
                url=None,
                metadata={
                    "event_type": notification.event_type,
                    "severity": notification.severity,
                    **notification.data,
                },
            )
            return await provider.send(message)
        finally:
            await provider.close()
    except Exception as e:
        logger.error(
            "org_billing_notification_failed", error=str(e), organization_id=str(organization_id)
        )
        return False


async def notify_promotion_redeemed(
    organization_id: UUID,
    organization_name: str,
    promo_code: str,
    discount_amount: int,
    plan_type: PlanType,
) -> bool:
    """Send notification when a promotion code is redeemed."""
    service = get_billing_notification_service()

    notification = BillingNotification(
        organization_id=organization_id,
        organization_name=organization_name,
        event_type="promotion_redeemed",
        title="Promotion Code Redeemed",
        message=f"{organization_name} redeemed promo code {promo_code} for ${discount_amount / 100:.2f} off on {plan_type.value} plan.",
        severity="info",
        data={
            "promo_code": promo_code,
            "discount_amount": discount_amount,
            "plan_type": plan_type.value,
        },
    )

    return await service._send_slack(notification)


async def notify_referral_signup(
    referrer_org_id: UUID,
    referrer_org_name: str,
    referred_email: str,
    reward_amount: int,
) -> bool:
    """Send notification when a referral signs up."""
    service = get_billing_notification_service()

    notification = BillingNotification(
        organization_id=referrer_org_id,
        organization_name=referrer_org_name,
        event_type="referral_signup",
        title="New Referral Signup",
        message=f"Your referral ({referred_email}) signed up! You'll receive ${reward_amount / 100:.2f} credit when they subscribe.",
        severity="info",
        data={
            "referred_email": referred_email,
            "reward_amount": reward_amount,
        },
    )

    return await service._send_slack(notification)
