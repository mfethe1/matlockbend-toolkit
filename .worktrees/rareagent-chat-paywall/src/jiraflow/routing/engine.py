"""
Smart routing engine for ticket assignment.
"""

from datetime import datetime
from typing import Any
from uuid import UUID

import structlog
from pydantic import BaseModel, Field

from jiraflow.routing.matcher import (
    DeveloperProfile,
    RoutingMatch,
    SkillMatcher,
)

logger = structlog.get_logger()


class RoutingDecision(BaseModel):
    """Result of a routing decision."""

    ticket_id: str
    assigned_to: DeveloperProfile | None
    assignment_type: str  # auto, suggested, manual
    confidence: float
    alternatives: list[RoutingMatch]
    reasoning: list[str]
    created_at: datetime = Field(default_factory=datetime.utcnow)


from pydantic import BaseModel


class RoutingRule(BaseModel):
    """Custom routing rule."""

    id: str
    name: str
    priority: int = 0
    conditions: dict[str, Any]  # e.g., {"labels": ["urgent"], "priority": "high"}
    action: dict[str, Any]  # e.g., {"assign_to": "user_id", "assign_to_team": "team_id"}
    enabled: bool = True


class RoutingEngine:
    """
    Intelligent ticket routing engine.

    Features:
    - AI-powered skill matching
    - Load balancing across team
    - Round-robin fallback
    - Custom routing rules
    - Assignment suggestions with confidence
    """

    def __init__(self):
        self._matcher = SkillMatcher()
        self._rules: dict[str, list[RoutingRule]] = {}  # org_id -> rules
        self._developer_cache: dict[str, list[DeveloperProfile]] = {}  # org_id -> developers

    async def route_ticket(
        self,
        ticket_id: str,
        ticket_data: dict[str, Any],
        organization_id: UUID,
        triage_result: dict[str, Any] | None = None,
        auto_assign: bool = False,
    ) -> RoutingDecision:
        """
        Route a ticket to the best assignee.

        Args:
            ticket_id: Jira ticket ID
            ticket_data: Ticket details
            organization_id: Organization UUID
            triage_result: Optional triage result for enhanced matching
            auto_assign: Whether to automatically assign

        Returns:
            RoutingDecision with recommendation
        """
        org_key = str(organization_id)
        reasoning = []

        # Check custom rules first
        rule_match = await self._check_rules(org_key, ticket_data)
        if rule_match:
            reasoning.append(f"Matched routing rule: {rule_match.name}")
            # Would apply rule action
            # For now, continue to skill-based routing

        # Extract requirements
        requirements = self._matcher.extract_requirements(ticket_data, triage_result)
        reasoning.append(
            f"Required skills: {', '.join(requirements.skills_required) or 'none specified'}"
        )

        # Get available developers
        developers = await self._get_developers(organization_id)
        reasoning.append(f"Evaluating {len(developers)} available developers")

        # Find matches
        matches = self._matcher.find_matches(requirements, developers, limit=5)

        if not matches:
            reasoning.append("No suitable matches found")
            return RoutingDecision(
                ticket_id=ticket_id,
                assigned_to=None,
                assignment_type="manual",
                confidence=0.0,
                alternatives=[],
                reasoning=reasoning,
            )

        best_match = matches[0]
        reasoning.extend(best_match.reasons)

        # Determine confidence and assignment type
        if best_match.score >= 0.8:
            assignment_type = "auto" if auto_assign else "suggested"
            confidence = best_match.score
            reasoning.append(f"High confidence match ({confidence:.0%})")
        elif best_match.score >= 0.5:
            assignment_type = "suggested"
            confidence = best_match.score
            reasoning.append(f"Moderate confidence match ({confidence:.0%})")
        else:
            assignment_type = "suggested"
            confidence = best_match.score
            reasoning.append(f"Low confidence - manual review recommended ({confidence:.0%})")

        decision = RoutingDecision(
            ticket_id=ticket_id,
            assigned_to=best_match.developer if auto_assign and confidence >= 0.7 else None,
            assignment_type=assignment_type,
            confidence=confidence,
            alternatives=matches[1:],  # Exclude best match
            reasoning=reasoning,
        )

        logger.info(
            "ticket_routed",
            ticket_id=ticket_id,
            assigned_to=best_match.developer.name if decision.assigned_to else None,
            confidence=confidence,
            assignment_type=assignment_type,
        )

        return decision

    async def _check_rules(
        self,
        org_key: str,
        ticket_data: dict[str, Any],
    ) -> RoutingRule | None:
        """Check if any routing rules match."""
        rules = self._rules.get(org_key, [])

        for rule in sorted(rules, key=lambda r: r.priority, reverse=True):
            if not rule.enabled:
                continue

            if self._rule_matches(rule, ticket_data):
                return rule

        return None

    def _rule_matches(self, rule: RoutingRule, ticket_data: dict[str, Any]) -> bool:
        """Check if a rule matches ticket data."""
        conditions = rule.conditions

        # Check labels
        if "labels" in conditions:
            ticket_labels = set(ticket_data.get("labels", []))
            required_labels = set(conditions["labels"])
            if not required_labels.issubset(ticket_labels):
                return False

        # Check priority
        if "priority" in conditions:
            if ticket_data.get("priority", "").lower() != conditions["priority"].lower():
                return False

        # Check issue type
        if "issue_type" in conditions:
            if ticket_data.get("issue_type", "").lower() != conditions["issue_type"].lower():
                return False

        # Check component
        if "component" in conditions:
            ticket_components = set(ticket_data.get("components", []))
            if conditions["component"] not in ticket_components:
                return False

        return True

    async def _get_developers(
        self,
        organization_id: UUID,
    ) -> list[DeveloperProfile]:
        """Get available developers for an organization."""
        org_key = str(organization_id)

        # Check cache
        if org_key in self._developer_cache:
            return self._developer_cache[org_key]

        # Would fetch from database
        # Placeholder with empty list
        return []

    async def update_developer_cache(
        self,
        organization_id: UUID,
        developers: list[DeveloperProfile],
    ) -> None:
        """Update the developer cache for an organization."""
        self._developer_cache[str(organization_id)] = developers

    async def add_routing_rule(
        self,
        organization_id: UUID,
        rule: RoutingRule,
    ) -> None:
        """Add a routing rule for an organization."""
        org_key = str(organization_id)

        if org_key not in self._rules:
            self._rules[org_key] = []

        self._rules[org_key].append(rule)

        logger.info(
            "routing_rule_added",
            organization_id=org_key,
            rule_id=rule.id,
            rule_name=rule.name,
        )

    async def suggest_team(
        self,
        ticket_data: dict[str, Any],
        organization_id: UUID,
    ) -> dict[str, Any]:
        """
        Suggest the best team for a ticket.

        Returns team recommendation with reasoning.
        """
        # Extract requirements
        requirements = self._matcher.extract_requirements(ticket_data)

        # Determine team based on domain
        team_domains = {
            "frontend": ["Frontend Team", "UI/UX Team"],
            "backend": ["Backend Team", "API Team"],
            "devops": ["Platform Team", "DevOps Team"],
            "ml": ["ML Team", "Data Team"],
        }

        suggested_teams = []
        if requirements.domain:
            suggested_teams = team_domains.get(requirements.domain, [])

        return {
            "suggested_teams": suggested_teams,
            "domain": requirements.domain,
            "skills_required": requirements.skills_required,
            "reasoning": f"Based on {requirements.domain or 'general'} domain requirements",
        }


# Global routing engine
routing_engine = RoutingEngine()
