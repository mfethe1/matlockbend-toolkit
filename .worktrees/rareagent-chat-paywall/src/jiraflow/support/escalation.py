# SPDX-License-Identifier: MIT
"""
Escalation Management System

Manages support ticket escalation with SLA tracking, routing rules,
and automatic escalation based on triggers.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any
from uuid import UUID, uuid4


class EscalationTier(str, Enum):
    """Support escalation tiers."""

    TIER0_AI = "tier0_ai"  # AI/Bot handling
    TIER1_BASIC = "tier1_basic"  # Basic support
    TIER2_TECHNICAL = "tier2_technical"  # Technical support
    TIER3_ENGINEERING = "tier3_engineering"  # Engineering
    TIER4_SPECIALIST = "tier4_specialist"  # Specialists (Security, Billing, etc.)
    TIER5_MANAGEMENT = "tier5_management"  # Management escalation


class EscalationStatus(str, Enum):
    """Status of an escalation."""

    PENDING = "pending"  # Waiting to be picked up
    IN_PROGRESS = "in_progress"  # Being worked on
    ON_HOLD = "on_hold"  # Waiting for customer/external
    RESOLVED = "resolved"  # Issue resolved
    CLOSED = "closed"  # Ticket closed
    BREACHED = "breached"  # SLA breached


class EscalationTrigger(str, Enum):
    """Triggers for automatic escalation."""

    SLA_WARNING = "sla_warning"  # Approaching SLA deadline
    SLA_BREACH = "sla_breach"  # SLA breached
    CUSTOMER_REQUEST = "customer_request"  # Customer requested escalation
    SENTIMENT_NEGATIVE = "sentiment_negative"  # Negative sentiment detected
    VIP_CUSTOMER = "vip_customer"  # VIP customer ticket
    SECURITY_ISSUE = "security_issue"  # Security-related
    RESOLUTION_FAILED = "resolution_failed"  # Multiple resolution attempts failed
    INACTIVE = "inactive"  # No response for extended period
    MANUAL = "manual"  # Manual escalation by agent


@dataclass
class EscalationRule:
    """Rule for automatic escalation."""

    id: UUID
    name: str
    description: str
    trigger: EscalationTrigger
    conditions: dict[str, Any]  # Additional conditions
    from_tier: EscalationTier | None  # None = any tier
    to_tier: EscalationTier
    priority: int  # Lower = higher priority
    is_active: bool = True
    notify_customer: bool = True
    notify_agents: list[UUID] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class EscalationEvent:
    """An escalation event in history."""

    id: UUID
    ticket_id: UUID
    timestamp: datetime
    trigger: EscalationTrigger
    from_tier: EscalationTier | None
    to_tier: EscalationTier
    from_agent_id: UUID | None
    to_agent_id: UUID | None
    reason: str
    notes: str | None = None
    rule_id: UUID | None = None


@dataclass
class SLADefinition:
    """SLA definition for a tier/plan combination."""

    id: UUID
    name: str
    plan: str  # Customer plan
    tier: EscalationTier
    response_time_hours: int  # Time to first response
    resolution_time_hours: int  # Time to resolution
    warning_threshold_percent: int = 80  # Warn at 80% of time
    priority_multiplier: dict[str, float] = field(default_factory=dict)


@dataclass
class EscalationTicket:
    """A ticket in the escalation system."""

    id: UUID
    external_ticket_id: str | None  # Jira/external system ID
    customer_id: UUID
    organization_id: UUID | None
    subject: str
    description: str

    # Status
    status: EscalationStatus
    current_tier: EscalationTier
    priority: str  # "critical", "high", "medium", "low"

    # Assignment
    assigned_team: str | None
    assigned_agent_id: UUID | None

    # Timing
    created_at: datetime
    updated_at: datetime
    first_response_at: datetime | None = None
    resolved_at: datetime | None = None

    # SLA
    sla_deadline: datetime | None = None
    sla_breached: bool = False
    sla_warning_sent: bool = False

    # History
    escalation_history: list[EscalationEvent] = field(default_factory=list)

    # Metadata
    tags: list[str] = field(default_factory=list)
    custom_fields: dict[str, Any] = field(default_factory=dict)

    @property
    def time_in_queue(self) -> timedelta:
        """Time ticket has been waiting."""
        return datetime.now(UTC) - self.created_at

    @property
    def escalation_count(self) -> int:
        """Number of escalations."""
        return len(self.escalation_history)

    @property
    def sla_remaining(self) -> timedelta | None:
        """Time remaining before SLA breach."""
        if not self.sla_deadline:
            return None
        remaining = self.sla_deadline - datetime.now(UTC)
        return remaining if remaining.total_seconds() > 0 else timedelta(0)


class EscalationManager:
    """
    Manages ticket escalations with SLA tracking and routing.

    Features:
    - Multi-tier escalation paths
    - SLA monitoring and breach detection
    - Automatic escalation rules
    - Workload-based routing
    - Escalation analytics
    """

    def __init__(self) -> None:
        # Storage (would be database in production)
        self._tickets: dict[UUID, EscalationTicket] = {}
        self._rules: list[EscalationRule] = []
        self._sla_definitions: dict[str, dict[EscalationTier, SLADefinition]] = {}
        self._team_agents: dict[str, list[UUID]] = {}
        self._agent_workload: dict[UUID, int] = {}

        # Initialize default rules
        self._initialize_default_rules()
        self._initialize_default_slas()

    def create_ticket(
        self,
        customer_id: UUID,
        subject: str,
        description: str,
        priority: str = "medium",
        organization_id: UUID | None = None,
        external_ticket_id: str | None = None,
        initial_tier: EscalationTier = EscalationTier.TIER0_AI,
        customer_plan: str = "free",
        tags: list[str] | None = None,
    ) -> EscalationTicket:
        """Create a new escalation ticket."""
        now = datetime.now(UTC)

        # Calculate SLA deadline
        sla = self._get_sla(customer_plan, initial_tier)
        sla_deadline = None
        if sla:
            hours = sla.resolution_time_hours
            # Apply priority multiplier
            multiplier = sla.priority_multiplier.get(priority, 1.0)
            hours = int(hours * multiplier)
            sla_deadline = now + timedelta(hours=hours)

        ticket = EscalationTicket(
            id=uuid4(),
            external_ticket_id=external_ticket_id,
            customer_id=customer_id,
            organization_id=organization_id,
            subject=subject,
            description=description,
            status=EscalationStatus.PENDING,
            current_tier=initial_tier,
            priority=priority,
            assigned_team=None,
            assigned_agent_id=None,
            created_at=now,
            updated_at=now,
            sla_deadline=sla_deadline,
            tags=tags or [],
        )

        self._tickets[ticket.id] = ticket

        # Check if any rules should trigger immediately
        self._check_escalation_rules(ticket)

        return ticket

    def escalate(
        self,
        ticket_id: UUID,
        to_tier: EscalationTier,
        reason: str,
        trigger: EscalationTrigger = EscalationTrigger.MANUAL,
        notes: str | None = None,
        from_agent_id: UUID | None = None,
    ) -> EscalationEvent:
        """Escalate a ticket to a higher tier."""
        ticket = self._tickets.get(ticket_id)
        if not ticket:
            raise ValueError(f"Ticket {ticket_id} not found")

        from_tier = ticket.current_tier

        # Create escalation event
        event = EscalationEvent(
            id=uuid4(),
            ticket_id=ticket_id,
            timestamp=datetime.now(UTC),
            trigger=trigger,
            from_tier=from_tier,
            to_tier=to_tier,
            from_agent_id=from_agent_id,
            to_agent_id=None,  # Will be assigned
            reason=reason,
            notes=notes,
        )

        # Update ticket
        ticket.current_tier = to_tier
        ticket.updated_at = datetime.now(UTC)
        ticket.escalation_history.append(event)

        # Clear current assignment for new tier to pick up
        old_agent = ticket.assigned_agent_id
        ticket.assigned_agent_id = None
        ticket.assigned_team = self._get_team_for_tier(to_tier)

        # Update workload
        if old_agent:
            self._agent_workload[old_agent] = max(0, self._agent_workload.get(old_agent, 1) - 1)

        # Auto-assign to next available agent in tier
        new_agent = self._find_available_agent(to_tier)
        if new_agent:
            ticket.assigned_agent_id = new_agent
            event.to_agent_id = new_agent
            self._agent_workload[new_agent] = self._agent_workload.get(new_agent, 0) + 1

        return event

    def assign_agent(
        self,
        ticket_id: UUID,
        agent_id: UUID,
    ) -> None:
        """Assign a ticket to an agent."""
        ticket = self._tickets.get(ticket_id)
        if not ticket:
            raise ValueError(f"Ticket {ticket_id} not found")

        # Update workload for old agent
        if ticket.assigned_agent_id:
            old_agent = ticket.assigned_agent_id
            self._agent_workload[old_agent] = max(0, self._agent_workload.get(old_agent, 1) - 1)

        # Assign new agent
        ticket.assigned_agent_id = agent_id
        ticket.updated_at = datetime.now(UTC)
        self._agent_workload[agent_id] = self._agent_workload.get(agent_id, 0) + 1

        # Set status to in progress
        if ticket.status == EscalationStatus.PENDING:
            ticket.status = EscalationStatus.IN_PROGRESS
            if not ticket.first_response_at:
                ticket.first_response_at = datetime.now(UTC)

    def update_status(
        self,
        ticket_id: UUID,
        status: EscalationStatus,
        notes: str | None = None,
    ) -> None:
        """Update ticket status."""
        ticket = self._tickets.get(ticket_id)
        if not ticket:
            raise ValueError(f"Ticket {ticket_id} not found")

        ticket.status = status
        ticket.updated_at = datetime.now(UTC)

        if status == EscalationStatus.RESOLVED:
            ticket.resolved_at = datetime.now(UTC)

        if status in (EscalationStatus.RESOLVED, EscalationStatus.CLOSED):
            # Free up agent workload
            if ticket.assigned_agent_id:
                agent = ticket.assigned_agent_id
                self._agent_workload[agent] = max(0, self._agent_workload.get(agent, 1) - 1)

    def check_sla_breaches(self) -> list[EscalationTicket]:
        """Check for SLA breaches and warnings."""
        now = datetime.now(UTC)
        breached_tickets: list[EscalationTicket] = []

        for ticket in self._tickets.values():
            if ticket.status in (EscalationStatus.RESOLVED, EscalationStatus.CLOSED):
                continue

            if not ticket.sla_deadline:
                continue

            # Check for breach
            if now >= ticket.sla_deadline and not ticket.sla_breached:
                ticket.sla_breached = True
                ticket.status = EscalationStatus.BREACHED
                breached_tickets.append(ticket)

                # Auto-escalate on breach
                self.escalate(
                    ticket_id=ticket.id,
                    to_tier=self._get_next_tier(ticket.current_tier),
                    reason="SLA breach",
                    trigger=EscalationTrigger.SLA_BREACH,
                )

            # Check for warning
            elif not ticket.sla_warning_sent:
                sla = self._get_sla_for_ticket(ticket)
                if sla:
                    warning_time = ticket.sla_deadline - timedelta(
                        hours=sla.resolution_time_hours * (1 - sla.warning_threshold_percent / 100)
                    )
                    if now >= warning_time:
                        ticket.sla_warning_sent = True
                        # Trigger warning rule
                        self._trigger_rule(ticket, EscalationTrigger.SLA_WARNING)

        return breached_tickets

    def add_rule(self, rule: EscalationRule) -> None:
        """Add an escalation rule."""
        self._rules.append(rule)
        self._rules.sort(key=lambda r: r.priority)

    def remove_rule(self, rule_id: UUID) -> bool:
        """Remove an escalation rule."""
        initial_count = len(self._rules)
        self._rules = [r for r in self._rules if r.id != rule_id]
        return len(self._rules) < initial_count

    def register_agent(
        self,
        agent_id: UUID,
        team: str,
        tiers: list[EscalationTier],
    ) -> None:
        """Register an agent for a team/tier."""
        for tier in tiers:
            team_key = f"{team}_{tier.value}"
            if team_key not in self._team_agents:
                self._team_agents[team_key] = []
            if agent_id not in self._team_agents[team_key]:
                self._team_agents[team_key].append(agent_id)

        if agent_id not in self._agent_workload:
            self._agent_workload[agent_id] = 0

    def get_queue_stats(self, tier: EscalationTier | None = None) -> dict[str, Any]:
        """Get queue statistics."""
        tickets = list(self._tickets.values())
        if tier:
            tickets = [t for t in tickets if t.current_tier == tier]

        pending = [t for t in tickets if t.status == EscalationStatus.PENDING]
        in_progress = [t for t in tickets if t.status == EscalationStatus.IN_PROGRESS]
        breached = [t for t in tickets if t.sla_breached]

        avg_wait_time = None
        if pending:
            total_wait = sum(t.time_in_queue.total_seconds() for t in pending)
            avg_wait_time = total_wait / len(pending) / 60  # In minutes

        return {
            "total_tickets": len(tickets),
            "pending": len(pending),
            "in_progress": len(in_progress),
            "breached": len(breached),
            "avg_wait_time_minutes": avg_wait_time,
            "by_priority": {
                "critical": len([t for t in tickets if t.priority == "critical"]),
                "high": len([t for t in tickets if t.priority == "high"]),
                "medium": len([t for t in tickets if t.priority == "medium"]),
                "low": len([t for t in tickets if t.priority == "low"]),
            },
        }

    def get_agent_workload(self, agent_id: UUID) -> int:
        """Get current workload for an agent."""
        return self._agent_workload.get(agent_id, 0)

    # Private methods

    def _check_escalation_rules(self, ticket: EscalationTicket) -> None:
        """Check and apply escalation rules to a ticket."""
        for rule in self._rules:
            if not rule.is_active:
                continue

            if rule.from_tier and ticket.current_tier != rule.from_tier:
                continue

            if self._rule_matches(rule, ticket):
                self.escalate(
                    ticket_id=ticket.id,
                    to_tier=rule.to_tier,
                    reason=f"Rule: {rule.name}",
                    trigger=rule.trigger,
                )
                break  # Only apply first matching rule

    def _rule_matches(self, rule: EscalationRule, ticket: EscalationTicket) -> bool:
        """Check if a rule matches a ticket."""
        conditions = rule.conditions

        if "priority" in conditions:
            if ticket.priority != conditions["priority"]:
                return False

        if "tags" in conditions:
            if not any(tag in ticket.tags for tag in conditions["tags"]):
                return False

        if "customer_plan" in conditions:
            # Would check customer plan from customer service
            pass

        return True

    def _trigger_rule(self, ticket: EscalationTicket, trigger: EscalationTrigger) -> None:
        """Trigger rules matching a specific trigger."""
        for rule in self._rules:
            if rule.is_active and rule.trigger == trigger:
                if self._rule_matches(rule, ticket):
                    self.escalate(
                        ticket_id=ticket.id,
                        to_tier=rule.to_tier,
                        reason=f"Trigger: {trigger.value}",
                        trigger=trigger,
                    )
                    break

    def _get_sla(self, plan: str, tier: EscalationTier) -> SLADefinition | None:
        """Get SLA definition for plan and tier."""
        plan_slas = self._sla_definitions.get(plan, {})
        return plan_slas.get(tier)

    def _get_sla_for_ticket(self, ticket: EscalationTicket) -> SLADefinition | None:
        """Get SLA for a specific ticket."""
        # Would look up customer plan
        return self._get_sla("free", ticket.current_tier)

    def _get_team_for_tier(self, tier: EscalationTier) -> str:
        """Get team name for a tier."""
        team_mapping = {
            EscalationTier.TIER0_AI: "ai_support",
            EscalationTier.TIER1_BASIC: "support",
            EscalationTier.TIER2_TECHNICAL: "technical_support",
            EscalationTier.TIER3_ENGINEERING: "engineering",
            EscalationTier.TIER4_SPECIALIST: "specialists",
            EscalationTier.TIER5_MANAGEMENT: "management",
        }
        return team_mapping.get(tier, "support")

    def _get_next_tier(self, current_tier: EscalationTier) -> EscalationTier:
        """Get next escalation tier."""
        tier_order = [
            EscalationTier.TIER0_AI,
            EscalationTier.TIER1_BASIC,
            EscalationTier.TIER2_TECHNICAL,
            EscalationTier.TIER3_ENGINEERING,
            EscalationTier.TIER4_SPECIALIST,
            EscalationTier.TIER5_MANAGEMENT,
        ]

        try:
            current_index = tier_order.index(current_tier)
            if current_index < len(tier_order) - 1:
                return tier_order[current_index + 1]
        except ValueError:
            pass

        return EscalationTier.TIER5_MANAGEMENT

    def _find_available_agent(self, tier: EscalationTier) -> UUID | None:
        """Find available agent for a tier based on workload."""
        team = self._get_team_for_tier(tier)
        team_key = f"{team}_{tier.value}"

        agents = self._team_agents.get(team_key, [])
        if not agents:
            return None

        # Find agent with lowest workload
        min_workload = float("inf")
        best_agent = None

        for agent_id in agents:
            workload = self._agent_workload.get(agent_id, 0)
            if workload < min_workload:
                min_workload = workload
                best_agent = agent_id

        return best_agent

    def _initialize_default_rules(self) -> None:
        """Initialize default escalation rules."""
        # VIP customer escalation
        self._rules.append(
            EscalationRule(
                id=uuid4(),
                name="VIP Customer Auto-Escalate",
                description="Automatically escalate VIP customer tickets to Tier 2",
                trigger=EscalationTrigger.VIP_CUSTOMER,
                conditions={},
                from_tier=EscalationTier.TIER0_AI,
                to_tier=EscalationTier.TIER2_TECHNICAL,
                priority=1,
            )
        )

        # Security issue escalation
        self._rules.append(
            EscalationRule(
                id=uuid4(),
                name="Security Issue Escalation",
                description="Route security issues to specialists",
                trigger=EscalationTrigger.SECURITY_ISSUE,
                conditions={"tags": ["security", "vulnerability", "breach"]},
                from_tier=None,
                to_tier=EscalationTier.TIER4_SPECIALIST,
                priority=2,
            )
        )

        # Critical priority escalation
        self._rules.append(
            EscalationRule(
                id=uuid4(),
                name="Critical Priority Escalation",
                description="Escalate critical tickets to engineering",
                trigger=EscalationTrigger.MANUAL,
                conditions={"priority": "critical"},
                from_tier=EscalationTier.TIER1_BASIC,
                to_tier=EscalationTier.TIER3_ENGINEERING,
                priority=3,
            )
        )

    def _initialize_default_slas(self) -> None:
        """Initialize default SLA definitions."""
        plans = ["free", "starter", "team", "enterprise"]

        # Response times in hours by plan
        response_times = {
            "free": {EscalationTier.TIER1_BASIC: 24, EscalationTier.TIER2_TECHNICAL: 48},
            "starter": {EscalationTier.TIER1_BASIC: 8, EscalationTier.TIER2_TECHNICAL: 24},
            "team": {EscalationTier.TIER1_BASIC: 4, EscalationTier.TIER2_TECHNICAL: 8},
            "enterprise": {EscalationTier.TIER1_BASIC: 1, EscalationTier.TIER2_TECHNICAL: 4},
        }

        # Resolution times in hours by plan
        resolution_times = {
            "free": {EscalationTier.TIER1_BASIC: 72, EscalationTier.TIER2_TECHNICAL: 168},
            "starter": {EscalationTier.TIER1_BASIC: 48, EscalationTier.TIER2_TECHNICAL: 72},
            "team": {EscalationTier.TIER1_BASIC: 24, EscalationTier.TIER2_TECHNICAL: 48},
            "enterprise": {EscalationTier.TIER1_BASIC: 8, EscalationTier.TIER2_TECHNICAL: 24},
        }

        for plan in plans:
            self._sla_definitions[plan] = {}
            for tier in [EscalationTier.TIER1_BASIC, EscalationTier.TIER2_TECHNICAL]:
                self._sla_definitions[plan][tier] = SLADefinition(
                    id=uuid4(),
                    name=f"{plan}_{tier.value}",
                    plan=plan,
                    tier=tier,
                    response_time_hours=response_times.get(plan, {}).get(tier, 24),
                    resolution_time_hours=resolution_times.get(plan, {}).get(tier, 72),
                    priority_multiplier={
                        "critical": 0.25,
                        "high": 0.5,
                        "medium": 1.0,
                        "low": 2.0,
                    },
                )
