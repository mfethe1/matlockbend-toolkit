"""
Help system and contextual guidance.
"""

from datetime import UTC, datetime
from enum import Enum
from typing import Any

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class HelpCategory(str, Enum):
    """Categories for help content."""

    GETTING_STARTED = "getting_started"
    TICKETS = "tickets"
    TRIAGE = "triage"
    INTEGRATIONS = "integrations"
    ANALYTICS = "analytics"
    SETTINGS = "settings"
    API = "api"
    TROUBLESHOOTING = "troubleshooting"


class HelpTopic(BaseModel):
    """A help topic/article summary."""

    id: str
    title: str
    summary: str
    category: HelpCategory
    tags: list[str] = Field(default_factory=list)
    icon: str = ""
    order: int = 0
    views: int = 0
    helpful_votes: int = 0
    not_helpful_votes: int = 0


class HelpArticle(BaseModel):
    """A detailed help article."""

    id: str
    title: str
    summary: str
    content: str  # Markdown content
    category: HelpCategory
    tags: list[str] = Field(default_factory=list)
    related_articles: list[str] = Field(default_factory=list)
    prerequisites: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    author: str = "JiraFlow Team"
    version: str = "1.0"


class ContextualHelp(BaseModel):
    """Contextual help for a specific UI element or feature."""

    element_id: str
    title: str
    content: str
    tips: list[str] = Field(default_factory=list)
    related_article_ids: list[str] = Field(default_factory=list)
    video_url: str | None = None
    learn_more_url: str | None = None


class Tooltip(BaseModel):
    """Simple tooltip for UI elements."""

    element_id: str
    text: str
    position: str = "top"  # top, bottom, left, right


class OnboardingStep(BaseModel):
    """A step in the onboarding flow."""

    id: str
    title: str
    description: str
    element_id: str | None = None  # Element to highlight
    action: str | None = None  # Required action
    completed: bool = False
    order: int = 0


class OnboardingFlow(BaseModel):
    """An onboarding flow for new users."""

    id: str
    name: str
    description: str
    steps: list[OnboardingStep] = Field(default_factory=list)
    completed: bool = False
    started_at: datetime | None = None
    completed_at: datetime | None = None


class HelpSystem:
    """
    Help and documentation system.

    Features:
    - Searchable help articles
    - Contextual help
    - Tooltips
    - Onboarding flows
    - Usage hints
    - Keyboard shortcuts reference
    """

    def __init__(self):
        self._articles: dict[str, HelpArticle] = {}
        self._topics: dict[str, HelpTopic] = {}
        self._contextual: dict[str, ContextualHelp] = {}
        self._tooltips: dict[str, Tooltip] = {}
        self._onboarding: dict[str, OnboardingFlow] = {}
        self._user_progress: dict[str, dict[str, Any]] = {}
        self._keyboard_shortcuts: list[dict[str, str]] = []

        # Initialize with default content
        self._init_default_content()

    def _init_default_content(self) -> None:
        """Initialize default help content."""
        # Getting started article
        self.add_article(
            HelpArticle(
                id="getting-started",
                title="Getting Started with JiraFlow",
                summary="Learn how to set up and start using JiraFlow",
                content="""
# Getting Started with JiraFlow

Welcome to JiraFlow! This guide will help you get started with AI-powered Jira ticket management.

## Prerequisites

Before you begin, make sure you have:
- A Jira account with API access
- A GitHub account (for code integration)
- Administrator access to configure integrations

## Quick Setup

1. **Connect Jira** - Go to Settings > Integrations > Jira and follow the OAuth flow
2. **Connect GitHub** - Install the JiraFlow GitHub App on your repositories
3. **Configure Triage** - Set up triage rules and automation preferences
4. **Start Using** - Navigate to Tickets to begin triaging

## Next Steps

- [Configure Triage Rules](/help/triage-rules)
- [Set Up Notifications](/help/notifications)
- [Explore Analytics](/help/analytics)
            """,
                category=HelpCategory.GETTING_STARTED,
                tags=["setup", "quick-start", "beginner"],
                order=1,
            )
        )

        # Triage article
        self.add_article(
            HelpArticle(
                id="triage-overview",
                title="Understanding AI Triage",
                summary="Learn how JiraFlow's AI triage system works",
                content="""
# Understanding AI Triage

JiraFlow uses AI to analyze and prioritize tickets automatically.

## How Triage Works

1. **Analysis** - AI analyzes ticket description, components, and history
2. **Scoring** - Each ticket receives a triage score (0-100)
3. **Routing** - High-scoring tickets are routed to appropriate agents
4. **Automation** - Agents can automatically work on qualifying tickets

## Triage Factors

- Description quality and clarity
- Acceptance criteria presence
- Code localization hints
- Historical success rate
- Complexity estimation

## Customization

You can customize triage behavior in Settings > Triage.
            """,
                category=HelpCategory.TRIAGE,
                tags=["triage", "ai", "scoring"],
                order=1,
            )
        )

        # Keyboard shortcuts
        self._keyboard_shortcuts = [
            {"key": "?", "description": "Show keyboard shortcuts"},
            {"key": "g t", "description": "Go to Tickets"},
            {"key": "g a", "description": "Go to Analytics"},
            {"key": "g s", "description": "Go to Settings"},
            {"key": "c", "description": "Create new ticket"},
            {"key": "/", "description": "Focus search"},
            {"key": "Esc", "description": "Close modal/dialog"},
            {"key": "j/k", "description": "Navigate list up/down"},
            {"key": "Enter", "description": "Open selected item"},
            {"key": "Ctrl+S", "description": "Save changes"},
            {"key": "Ctrl+Z", "description": "Undo"},
        ]

        # Default onboarding flow
        self._onboarding["new_user"] = OnboardingFlow(
            id="new_user",
            name="Welcome to JiraFlow",
            description="Complete these steps to get started",
            steps=[
                OnboardingStep(
                    id="connect_jira",
                    title="Connect Jira",
                    description="Link your Jira account to start importing tickets",
                    element_id="btn-connect-jira",
                    order=1,
                ),
                OnboardingStep(
                    id="connect_github",
                    title="Connect GitHub",
                    description="Install the GitHub App to enable code automation",
                    element_id="btn-connect-github",
                    order=2,
                ),
                OnboardingStep(
                    id="import_tickets",
                    title="Import Tickets",
                    description="Import your first batch of tickets for triage",
                    element_id="btn-import-tickets",
                    order=3,
                ),
                OnboardingStep(
                    id="review_triage",
                    title="Review Triage Results",
                    description="See how AI has scored and categorized your tickets",
                    element_id="nav-tickets",
                    order=4,
                ),
                OnboardingStep(
                    id="configure_automation",
                    title="Configure Automation",
                    description="Set up rules for automatic ticket processing",
                    element_id="nav-settings-automation",
                    order=5,
                ),
            ],
        )

    def add_article(self, article: HelpArticle) -> None:
        """Add a help article."""
        self._articles[article.id] = article
        self._topics[article.id] = HelpTopic(
            id=article.id,
            title=article.title,
            summary=article.summary,
            category=article.category,
            tags=article.tags,
        )

    def get_article(self, article_id: str) -> HelpArticle | None:
        """Get a help article by ID."""
        article = self._articles.get(article_id)
        if article:
            # Track view
            topic = self._topics.get(article_id)
            if topic:
                topic.views += 1
        return article

    def search(
        self,
        query: str,
        category: HelpCategory | None = None,
        limit: int = 10,
    ) -> list[HelpTopic]:
        """Search help articles."""
        query = query.lower()
        results = []

        for topic in self._topics.values():
            if category and topic.category != category:
                continue

            score = 0

            # Title match
            if query in topic.title.lower():
                score += 50

            # Summary match
            if query in topic.summary.lower():
                score += 30

            # Tag match
            if any(query in tag.lower() for tag in topic.tags):
                score += 40

            # Content match
            article = self._articles.get(topic.id)
            if article and query in article.content.lower():
                score += 20

            if score > 0:
                results.append((score, topic))

        results.sort(key=lambda x: (-x[0], -x[1].views))
        return [topic for _, topic in results[:limit]]

    def get_by_category(self, category: HelpCategory) -> list[HelpTopic]:
        """Get topics by category."""
        topics = [t for t in self._topics.values() if t.category == category]
        return sorted(topics, key=lambda t: t.order)

    def add_contextual_help(self, help: ContextualHelp) -> None:
        """Add contextual help for a UI element."""
        self._contextual[help.element_id] = help

    def get_contextual_help(self, element_id: str) -> ContextualHelp | None:
        """Get contextual help for a UI element."""
        return self._contextual.get(element_id)

    def add_tooltip(self, tooltip: Tooltip) -> None:
        """Add a tooltip."""
        self._tooltips[tooltip.element_id] = tooltip

    def get_tooltip(self, element_id: str) -> Tooltip | None:
        """Get tooltip for an element."""
        return self._tooltips.get(element_id)

    def get_keyboard_shortcuts(self, category: str | None = None) -> list[dict[str, str]]:
        """Get keyboard shortcuts."""
        return self._keyboard_shortcuts

    def get_onboarding(self, flow_id: str) -> OnboardingFlow | None:
        """Get an onboarding flow."""
        return self._onboarding.get(flow_id)

    def start_onboarding(self, user_id: str, flow_id: str) -> OnboardingFlow | None:
        """Start onboarding for a user."""
        flow = self._onboarding.get(flow_id)
        if not flow:
            return None

        # Create user's copy of the flow
        user_flow = flow.model_copy(deep=True)
        user_flow.started_at = datetime.now(UTC)

        self._user_progress.setdefault(user_id, {})[flow_id] = user_flow
        return user_flow

    def complete_onboarding_step(
        self,
        user_id: str,
        flow_id: str,
        step_id: str,
    ) -> bool:
        """Mark an onboarding step as complete."""
        user_flows = self._user_progress.get(user_id, {})
        flow = user_flows.get(flow_id)

        if not flow:
            return False

        for step in flow.steps:
            if step.id == step_id:
                step.completed = True
                break

        # Check if all steps complete
        if all(step.completed for step in flow.steps):
            flow.completed = True
            flow.completed_at = datetime.now(UTC)

        return True

    def get_user_onboarding_progress(
        self,
        user_id: str,
        flow_id: str,
    ) -> OnboardingFlow | None:
        """Get user's onboarding progress."""
        return self._user_progress.get(user_id, {}).get(flow_id)

    def vote_helpful(self, article_id: str, helpful: bool) -> None:
        """Vote on article helpfulness."""
        topic = self._topics.get(article_id)
        if topic:
            if helpful:
                topic.helpful_votes += 1
            else:
                topic.not_helpful_votes += 1

    def get_popular_articles(self, limit: int = 5) -> list[HelpTopic]:
        """Get most viewed articles."""
        topics = list(self._topics.values())
        topics.sort(key=lambda t: t.views, reverse=True)
        return topics[:limit]

    def get_related_articles(self, article_id: str) -> list[HelpTopic]:
        """Get articles related to given article."""
        article = self._articles.get(article_id)
        if not article:
            return []

        related = []
        for rel_id in article.related_articles:
            topic = self._topics.get(rel_id)
            if topic:
                related.append(topic)

        # Also find by tags
        if len(related) < 5:
            for topic in self._topics.values():
                if topic.id == article_id:
                    continue
                if any(tag in article.tags for tag in topic.tags):
                    if topic not in related:
                        related.append(topic)
                        if len(related) >= 5:
                            break

        return related


# Global help system
help_system = HelpSystem()
