"""
Triage Rule Plugin Interface

Allows external agents to add custom scoring logic to the triage engine.
"""

from abc import abstractmethod
from typing import Any

from pydantic import BaseModel, Field

from jiraflow.plugins.base import Plugin, PluginType


class TriageScore(BaseModel):
    """Score returned by triage rule plugins."""

    # Priority adjustment (-100 to +100)
    priority_boost: int = Field(default=0, ge=-100, le=100)

    # Tags to add to ticket
    tags: list[str] = Field(default_factory=list)

    # Confidence in this score (0.0 - 1.0)
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)

    # Optional: Suggested assignee (user ID or email)
    suggested_assignee: str | None = None

    # Optional: Suggested team/group
    suggested_team: str | None = None

    # Optional: Category/classification
    category: str | None = None

    # Custom metadata
    metadata: dict[str, Any] = Field(default_factory=dict)

    # Explanation of the score
    reason: str = ""


class TicketContext(BaseModel):
    """Context provided to triage plugins about a ticket."""

    # Core ticket fields
    id: str
    external_id: str | None = None
    title: str
    description: str = ""

    # Source information
    source: str = "unknown"  # jira, github, linear, etc.
    source_url: str | None = None

    # Reporter/author
    reporter_id: str | None = None
    reporter_email: str | None = None

    # Organization context
    organization_id: str | None = None
    project_key: str | None = None

    # Existing labels/tags
    labels: list[str] = Field(default_factory=list)

    # Priority from source (if any)
    source_priority: str | None = None

    # Additional fields from source
    custom_fields: dict[str, Any] = Field(default_factory=dict)

    # SLA information
    sla_deadline: str | None = None  # ISO datetime string

    # Attachments/links
    attachment_count: int = 0
    linked_issues: list[str] = Field(default_factory=list)


class TriageRulePlugin(Plugin):
    """
    Base class for custom triage rule plugins.

    Implement this to add custom scoring logic to the triage engine.
    Your plugin's score will be combined with other rules based on
    weight and confidence.

    Example:
        class SecurityTriagePlugin(TriageRulePlugin):
            name = "security-priority"
            version = "1.0.0"

            async def score(self, ticket: TicketContext) -> TriageScore:
                keywords = ["security", "vulnerability", "CVE"]
                text = f"{ticket.title} {ticket.description}".lower()
                matches = sum(1 for kw in keywords if kw in text)

                return TriageScore(
                    priority_boost=matches * 10,
                    tags=["security"] if matches > 0 else [],
                    confidence=0.8,
                )
    """

    plugin_type: PluginType = PluginType.TRIAGE_RULE

    # Rule weight (0.0 - 1.0) - how much this rule's score matters
    weight: float = 1.0

    # Run order (lower = earlier)
    priority: int = 100

    @abstractmethod
    async def score(self, ticket: TicketContext) -> TriageScore:
        """
        Calculate a triage score for the ticket.

        This is the main method to implement. Analyze the ticket
        and return a TriageScore indicating how to adjust its priority.

        Args:
            ticket: The ticket to score with full context

        Returns:
            TriageScore with priority adjustments, tags, and metadata
        """
        raise NotImplementedError

    async def should_run(self, ticket: TicketContext) -> bool:
        """
        Determine if this rule should run for the given ticket.

        Override to skip processing for certain tickets.
        Default: Always run.

        Args:
            ticket: The ticket to check

        Returns:
            True if the rule should run, False to skip
        """
        return True

    async def process(self, ticket: TicketContext) -> TriageScore | None:
        """
        Process a ticket through this rule.

        This handles the should_run check and error handling.
        Plugins should override score(), not this method.

        Args:
            ticket: The ticket to process

        Returns:
            TriageScore if processed, None if skipped
        """
        if not self.enabled:
            return None

        try:
            if not await self.should_run(ticket):
                self.logger.debug("rule_skipped", ticket_id=ticket.id)
                return None

            score = await self.score(ticket)

            self.logger.debug(
                "rule_scored",
                ticket_id=ticket.id,
                priority_boost=score.priority_boost,
                confidence=score.confidence,
                tags=score.tags,
            )

            return score

        except Exception as e:
            self.logger.error(
                "rule_error",
                ticket_id=ticket.id,
                error=str(e),
                exc_info=True,
            )
            # Return neutral score on error
            return TriageScore(
                confidence=0.0,
                reason=f"Plugin error: {e}",
            )


# Built-in triage rules


class KeywordTriageRule(TriageRulePlugin):
    """
    Score tickets based on keyword matching.

    Configure with:
        config = {
            "keywords": {
                "urgent": {"boost": 30, "tags": ["urgent"]},
                "bug": {"boost": 10, "tags": ["bug"]},
            }
        }
    """

    name = "keyword-triage"
    version = "1.0.0"
    description = "Score tickets based on keyword matching"
    priority = 50  # Run early

    async def score(self, ticket: TicketContext) -> TriageScore:
        keywords_config = self.get_config("keywords", {})

        text = f"{ticket.title} {ticket.description}".lower()
        total_boost = 0
        all_tags = []
        matches = []

        for keyword, config in keywords_config.items():
            if keyword.lower() in text:
                boost = config.get("boost", 10)
                tags = config.get("tags", [])

                total_boost += boost
                all_tags.extend(tags)
                matches.append(keyword)

        # Clamp boost to valid range
        total_boost = max(-100, min(100, total_boost))

        return TriageScore(
            priority_boost=total_boost,
            tags=list(set(all_tags)),
            confidence=0.7 if matches else 0.3,
            reason=f"Matched keywords: {', '.join(matches)}" if matches else "No keyword matches",
        )


class LabelTriageRule(TriageRulePlugin):
    """
    Score tickets based on existing labels.

    Configure with:
        config = {
            "label_scores": {
                "critical": 50,
                "high-priority": 30,
                "low-priority": -20,
            }
        }
    """

    name = "label-triage"
    version = "1.0.0"
    description = "Score tickets based on existing labels"
    priority = 60

    async def score(self, ticket: TicketContext) -> TriageScore:
        label_scores = self.get_config("label_scores", {})

        total_boost = 0
        matched_labels = []

        for label in ticket.labels:
            label_lower = label.lower()
            for config_label, score in label_scores.items():
                if config_label.lower() == label_lower:
                    total_boost += score
                    matched_labels.append(label)
                    break

        total_boost = max(-100, min(100, total_boost))

        return TriageScore(
            priority_boost=total_boost,
            confidence=0.9 if matched_labels else 0.3,
            reason=f"Label scores from: {', '.join(matched_labels)}"
            if matched_labels
            else "No label matches",
        )


class SizeTriageRule(TriageRulePlugin):
    """
    Score tickets based on estimated size/complexity.

    Longer descriptions with more detail may indicate more complex issues.
    """

    name = "size-triage"
    version = "1.0.0"
    description = "Estimate ticket complexity from description length"
    priority = 80

    async def score(self, ticket: TicketContext) -> TriageScore:
        description_length = len(ticket.description)
        attachment_count = ticket.attachment_count
        linked_count = len(ticket.linked_issues)

        # Complexity indicators
        complexity_score = 0
        tags = []

        if description_length > 2000:
            complexity_score += 10
            tags.append("detailed")
        elif description_length < 100:
            complexity_score -= 5
            tags.append("needs-detail")

        if attachment_count > 3:
            complexity_score += 5
            tags.append("has-attachments")

        if linked_count > 2:
            complexity_score += 5
            tags.append("has-dependencies")

        return TriageScore(
            priority_boost=max(-20, min(20, complexity_score)),
            tags=tags,
            confidence=0.5,
            metadata={
                "description_length": description_length,
                "attachment_count": attachment_count,
                "linked_issues": linked_count,
            },
        )
