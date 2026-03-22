"""
Billing Models
Subscription plans, usage tracking, and invoicing.
"""

from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class PlanType(str, Enum):
    """Subscription plan types.

    Supports two tier structures:
    - 3-tier: Free/Pro/Enterprise (simplified)
    - 4-tier: Free/Starter/Team/Enterprise (legacy)

    Pro is an alias for Starter for backward compatibility.
    """

    FREE = "free"
    STARTER = "starter"
    PRO = "pro"  # New tier - positioned between Free and Enterprise
    TEAM = "team"
    ENTERPRISE = "enterprise"


class BillingInterval(str, Enum):
    """Billing cycle intervals."""

    MONTHLY = "monthly"
    ANNUAL = "annual"


class SubscriptionStatus(str, Enum):
    """Subscription status states."""

    ACTIVE = "active"
    TRIALING = "trialing"
    PAST_DUE = "past_due"
    CANCELED = "canceled"
    UNPAID = "unpaid"
    INCOMPLETE = "incomplete"


class UsageType(str, Enum):
    """Types of billable usage."""

    # Core usage types
    TICKETS = "tickets"
    TICKET_PROCESSED = "ticket_processed"  # Alias for compatibility
    AGENT_RUNS = "agent_runs"
    AGENT_MINUTES = "agent_minutes"  # Alias for compatibility
    API_CALLS = "api_calls"
    PR_GENERATIONS = "pr_generations"
    STORAGE_GB = "storage_gb"


class PlanLimits(BaseModel):
    """Resource limits for a plan."""

    # Core limits
    tickets_per_month: int = Field(default=50)
    repositories: int = Field(default=1)
    agent_minutes_per_month: int = Field(default=60)
    api_calls_per_month: int = Field(default=10000)

    # Seats
    seats_included: int = Field(default=1)
    max_seats: int = Field(default=10)
    price_per_additional_seat: int = Field(default=0)  # cents

    # Features
    custom_workflows: bool = Field(default=False)
    priority_support: bool = Field(default=False)
    sso_enabled: bool = Field(default=False)
    audit_logs: bool = Field(default=False)
    audit_log_retention_days: int = Field(default=7)
    api_access: bool = Field(default=True)
    webhooks: bool = Field(default=True)
    custom_integrations: bool = Field(default=False)
    dedicated_support: bool = Field(default=False)
    sla_guarantee: bool = Field(default=False)
    self_hosted: bool = Field(default=False)

    # AI features
    ai_triage: bool = Field(default=True)
    ai_auto_dispatch: bool = Field(default=False)
    ai_project_controls: bool = Field(default=False)


class Plan(BaseModel):
    """
    Subscription plan definition.

    Competitive pricing vs baloon.dev and eesel AI:
    - Free: 50 tickets/mo, 1 repo (vs eesel's $239/mo minimum)
    - Starter: $99/mo for 100 tickets, 3 repos
    - Team: $299/mo for 500 tickets, 10 repos, SSO
    - Enterprise: Custom pricing, unlimited
    """

    id: str
    name: str
    description: str
    type: PlanType

    # Pricing (in cents)
    price_monthly: int = Field(default=0)
    price_annual: int = Field(default=0)  # Total annual price

    # Limits
    limits: PlanLimits

    # Stripe IDs
    stripe_price_id_monthly: str | None = None
    stripe_price_id_annual: str | None = None

    # Display
    is_popular: bool = Field(default=False)
    is_visible: bool = Field(default=True)
    sort_order: int = Field(default=0)


# Predefined plans
PLANS = {
    PlanType.FREE: Plan(
        id="free",
        name="Free",
        description="Get started with AI-powered Jira automation",
        type=PlanType.FREE,
        price_monthly=0,
        price_annual=0,
        limits=PlanLimits(
            tickets_per_month=50,
            repositories=1,
            agent_minutes_per_month=30,
            api_calls_per_month=1000,
            seats_included=3,
            max_seats=3,
            ai_triage=True,
            ai_auto_dispatch=False,
        ),
        sort_order=0,
    ),
    PlanType.STARTER: Plan(
        id="starter",
        name="Starter",
        description="For small teams getting started with automation",
        type=PlanType.STARTER,
        price_monthly=9900,  # $99
        price_annual=99000,  # $990 (2 months free)
        limits=PlanLimits(
            tickets_per_month=100,
            repositories=3,
            agent_minutes_per_month=120,
            api_calls_per_month=10000,
            seats_included=5,
            max_seats=10,
            price_per_additional_seat=1500,  # $15/seat
            custom_workflows=True,
            ai_triage=True,
            ai_auto_dispatch=True,
        ),
        sort_order=1,
    ),
    PlanType.PRO: Plan(
        id="pro",
        name="Pro",
        description="For professional teams scaling their workflow automation",
        type=PlanType.PRO,
        price_monthly=19900,  # $199
        price_annual=199000,  # $1990 (2 months free)
        stripe_price_id_monthly=None,  # Set via env: STRIPE_PRICE_PRO_MONTHLY
        stripe_price_id_annual=None,  # Set via env: STRIPE_PRICE_PRO_ANNUAL
        limits=PlanLimits(
            tickets_per_month=300,
            repositories=5,
            agent_minutes_per_month=300,
            api_calls_per_month=50000,
            seats_included=10,
            max_seats=25,
            price_per_additional_seat=2000,  # $20/seat
            custom_workflows=True,
            priority_support=True,
            sso_enabled=False,
            audit_logs=True,
            audit_log_retention_days=30,
            ai_triage=True,
            ai_auto_dispatch=True,
            ai_project_controls=False,
        ),
        is_popular=True,  # Mark Pro as the popular choice
        sort_order=2,
    ),
    PlanType.TEAM: Plan(
        id="team",
        name="Team",
        description="For growing teams with advanced needs",
        type=PlanType.TEAM,
        price_monthly=29900,  # $299
        price_annual=299000,  # $2990 (2 months free)
        limits=PlanLimits(
            tickets_per_month=500,
            repositories=10,
            agent_minutes_per_month=600,
            api_calls_per_month=100000,
            seats_included=10,
            max_seats=50,
            price_per_additional_seat=2500,  # $25/seat
            custom_workflows=True,
            priority_support=True,
            sso_enabled=True,
            audit_logs=True,
            audit_log_retention_days=90,
            custom_integrations=True,
            ai_triage=True,
            ai_auto_dispatch=True,
            ai_project_controls=True,
        ),
        is_popular=False,  # Pro is now the popular choice
        sort_order=3,
    ),
    PlanType.ENTERPRISE: Plan(
        id="enterprise",
        name="Enterprise",
        description="For large organizations with custom requirements",
        type=PlanType.ENTERPRISE,
        price_monthly=0,  # Custom pricing
        price_annual=0,
        limits=PlanLimits(
            tickets_per_month=999999,  # Unlimited
            repositories=999999,
            agent_minutes_per_month=999999,
            api_calls_per_month=999999,
            seats_included=50,
            max_seats=999999,
            price_per_additional_seat=0,  # Custom
            custom_workflows=True,
            priority_support=True,
            sso_enabled=True,
            audit_logs=True,
            audit_log_retention_days=365,
            custom_integrations=True,
            dedicated_support=True,
            sla_guarantee=True,
            self_hosted=True,
            ai_triage=True,
            ai_auto_dispatch=True,
            ai_project_controls=True,
        ),
        sort_order=4,
    ),
}


def apply_plan_overrides(billing_settings: Any) -> None:
    """Apply Stripe price IDs and plan pricing overrides from settings.

    This function is intentionally defensive: billing_settings may be a Pydantic
    model, a SimpleNamespace, or an object with only a subset of attributes.
    """

    def get(name: str):
        return getattr(billing_settings, name, None)

    free = PLANS.get(PlanType.FREE)
    starter = PLANS.get(PlanType.STARTER)
    pro = PLANS.get(PlanType.PRO)
    team = PLANS.get(PlanType.TEAM)

    if free and get("stripe_price_free_monthly"):
        free.stripe_price_id_monthly = get("stripe_price_free_monthly")

    if starter:
        if get("stripe_price_starter_monthly"):
            starter.stripe_price_id_monthly = get("stripe_price_starter_monthly")
        if get("stripe_price_starter_annual"):
            starter.stripe_price_id_annual = get("stripe_price_starter_annual")
        if get("starter_price_monthly") is not None:
            starter.price_monthly = get("starter_price_monthly")

    if pro:
        if get("stripe_price_pro_monthly"):
            pro.stripe_price_id_monthly = get("stripe_price_pro_monthly")
        if get("stripe_price_pro_annual"):
            pro.stripe_price_id_annual = get("stripe_price_pro_annual")
        if get("pro_price_monthly") is not None:
            pro.price_monthly = get("pro_price_monthly")

    if team:
        if get("stripe_price_team_monthly"):
            team.stripe_price_id_monthly = get("stripe_price_team_monthly")
        if get("stripe_price_team_annual"):
            team.stripe_price_id_annual = get("stripe_price_team_annual")
        if get("team_price_monthly") is not None:
            team.price_monthly = get("team_price_monthly")


class Subscription(BaseModel):
    """Organization subscription."""

    id: UUID = Field(default_factory=uuid4)
    organization_id: UUID

    # Plan
    plan_type: PlanType
    billing_interval: BillingInterval = Field(default=BillingInterval.MONTHLY)

    # Status
    status: SubscriptionStatus = Field(default=SubscriptionStatus.ACTIVE)

    # Dates
    current_period_start: datetime
    current_period_end: datetime
    trial_end: datetime | None = None
    canceled_at: datetime | None = None
    cancel_at_period_end: bool = Field(default=False)

    # Seats
    quantity: int = Field(default=1)  # Number of seats

    # Stripe
    stripe_subscription_id: str | None = None
    stripe_customer_id: str | None = None

    # Custom limits (override plan defaults)
    custom_limits: dict[str, Any] = Field(default_factory=dict)

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    def get_effective_limits(self) -> PlanLimits:
        """Get effective limits (plan defaults + custom overrides)."""
        plan = PLANS.get(self.plan_type)
        if not plan:
            return PlanLimits()

        limits_dict = plan.limits.model_dump()
        limits_dict.update(self.custom_limits)
        return PlanLimits(**limits_dict)

    def is_active(self) -> bool:
        """Check if subscription is currently active."""
        return self.status in [SubscriptionStatus.ACTIVE, SubscriptionStatus.TRIALING]


class Usage(BaseModel):
    """Usage record for billing."""

    id: UUID = Field(default_factory=uuid4)
    organization_id: UUID
    subscription_id: UUID

    # Period
    period_start: datetime
    period_end: datetime

    # Usage counts
    usage_type: UsageType
    quantity: int = Field(default=0)

    # Metadata
    metadata: dict[str, Any] = Field(default_factory=dict)

    recorded_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class UsageSummary(BaseModel):
    """Aggregated usage summary for a billing period."""

    organization_id: UUID
    period_start: datetime
    period_end: datetime

    # Counts
    tickets_processed: int = Field(default=0)
    agent_minutes_used: float = Field(default=0)
    api_calls: int = Field(default=0)
    storage_gb: float = Field(default=0)

    # Limits from plan
    tickets_limit: int = Field(default=0)
    agent_minutes_limit: int = Field(default=0)
    api_calls_limit: int = Field(default=0)

    # Percentages
    tickets_percent: float = Field(default=0)
    agent_minutes_percent: float = Field(default=0)
    api_calls_percent: float = Field(default=0)


class Invoice(BaseModel):
    """Invoice record."""

    id: UUID = Field(default_factory=uuid4)
    organization_id: UUID
    subscription_id: UUID

    # Stripe
    stripe_invoice_id: str | None = None
    stripe_invoice_url: str | None = None
    stripe_pdf_url: str | None = None

    # Amounts (in cents)
    subtotal: int = Field(default=0)
    tax: int = Field(default=0)
    total: int = Field(default=0)
    amount_paid: int = Field(default=0)
    amount_due: int = Field(default=0)

    # Status
    status: str = Field(default="draft")  # draft, open, paid, void, uncollectible

    # Dates
    period_start: datetime
    period_end: datetime
    due_date: datetime | None = None
    paid_at: datetime | None = None

    # Line items
    line_items: list[dict[str, Any]] = Field(default_factory=list)

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class PaymentMethod(BaseModel):
    """Stored payment method."""

    id: UUID = Field(default_factory=uuid4)
    organization_id: UUID

    # Stripe
    stripe_payment_method_id: str

    # Card details (for display only)
    card_brand: str | None = None  # visa, mastercard, etc.
    card_last4: str | None = None
    card_exp_month: int | None = None
    card_exp_year: int | None = None

    # Status
    is_default: bool = Field(default=False)

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class PromotionRedemption(BaseModel):
    """Record of a promotion code redemption."""

    id: UUID = Field(default_factory=uuid4)
    organization_id: UUID
    promotion_code: str
    plan_type: PlanType
    discount_amount: int
    original_price: int
    final_price: int
    redeemed_by_user_id: UUID | None = None
    redeemed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    stripe_coupon_applied: bool = Field(default=False)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ReferralCode(BaseModel):
    """Referral code for user acquisition."""

    id: UUID = Field(default_factory=uuid4)
    code: str
    owner_organization_id: UUID
    owner_user_id: UUID | None = None
    reward_type: str = "credit"
    reward_amount: int = 1000
    max_referrals: int | None = None
    referral_count: int = 0
    total_revenue_generated: int = 0
    is_active: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    expires_at: datetime | None = None


class Referral(BaseModel):
    """Record of a successful referral."""

    id: UUID = Field(default_factory=uuid4)
    referral_code_id: UUID
    referrer_organization_id: UUID
    referred_organization_id: UUID
    referred_user_email: str
    status: str = "pending"
    reward_paid: bool = False
    reward_amount: int = 0
    converted_at: datetime | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
