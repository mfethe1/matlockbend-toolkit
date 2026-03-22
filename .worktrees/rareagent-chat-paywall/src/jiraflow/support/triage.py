# SPDX-License-Identifier: MIT
"""
AI-Powered Support Triage Engine

Intelligent routing, prioritization, and automated response system
for support tickets. Uses ML to classify, prioritize, and suggest
resolutions based on historical data.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any
from uuid import UUID, uuid4


class TriageCategory(str, Enum):
    """Support ticket categories."""

    BILLING = "billing"
    TECHNICAL = "technical"
    ACCOUNT = "account"
    INTEGRATION = "integration"
    FEATURE_REQUEST = "feature_request"
    BUG_REPORT = "bug_report"
    SECURITY = "security"
    COMPLIANCE = "compliance"
    ONBOARDING = "onboarding"
    API = "api"
    PERFORMANCE = "performance"
    OTHER = "other"


class TriagePriority(str, Enum):
    """Support ticket priority levels."""

    CRITICAL = "critical"  # System down, security breach
    HIGH = "high"  # Major feature broken, blocking issue
    MEDIUM = "medium"  # Feature not working as expected
    LOW = "low"  # Questions, minor issues
    INFORMATIONAL = "informational"  # FYI, feedback


class TriageAction(str, Enum):
    """Actions to take based on triage."""

    AUTO_RESOLVE = "auto_resolve"  # AI can fully resolve
    SUGGEST_ARTICLE = "suggest_article"  # Point to knowledge base
    ESCALATE_TIER1 = "escalate_tier1"  # Basic support
    ESCALATE_TIER2 = "escalate_tier2"  # Technical support
    ESCALATE_TIER3 = "escalate_tier3"  # Engineering
    ESCALATE_SECURITY = "escalate_security"  # Security team
    ESCALATE_BILLING = "escalate_billing"  # Billing team
    NEED_MORE_INFO = "need_more_info"  # Ask for details
    MERGE_DUPLICATE = "merge_duplicate"  # Duplicate ticket
    SCHEDULE_CALL = "schedule_call"  # Complex issue needs call


@dataclass
class SentimentAnalysis:
    """Sentiment analysis of ticket content."""

    score: float  # -1 (negative) to 1 (positive)
    urgency_indicators: list[str]
    frustration_level: float  # 0-1
    tone: str  # "angry", "frustrated", "neutral", "positive"


@dataclass
class CustomerContext:
    """Context about the customer for personalized triage."""

    customer_id: UUID
    organization_id: UUID | None
    plan: str  # "free", "starter", "team", "enterprise"
    mrr: float  # Monthly recurring revenue
    tenure_days: int
    previous_tickets: int
    avg_satisfaction_score: float
    is_at_risk: bool  # Churn risk indicator
    is_vip: bool
    account_health_score: float  # 0-100


@dataclass
class SimilarTicket:
    """A similar historical ticket."""

    ticket_id: UUID
    title: str
    similarity_score: float
    resolution: str
    resolution_time_hours: float
    was_successful: bool


@dataclass
class SuggestedResponse:
    """AI-suggested response for a ticket."""

    response_text: str
    confidence: float
    sources: list[str]  # Article IDs or ticket IDs used
    requires_review: bool
    placeholders: list[str]  # Things that need to be filled in


@dataclass
class TriageResult:
    """Complete triage analysis result."""

    ticket_id: UUID
    timestamp: datetime

    # Classification
    category: TriageCategory
    category_confidence: float
    secondary_categories: list[TriageCategory]

    # Priority
    priority: TriagePriority
    priority_factors: list[str]
    sla_deadline: datetime

    # Recommended action
    action: TriageAction
    action_reasoning: str

    # Sentiment
    sentiment: SentimentAnalysis

    # Context
    customer_context: CustomerContext | None

    # Similar cases
    similar_tickets: list[SimilarTicket]

    # Resolution suggestions
    suggested_responses: list[SuggestedResponse]
    relevant_articles: list[UUID]

    # Routing
    assigned_team: str | None
    assigned_agent_id: UUID | None
    skills_required: list[str]

    # Confidence
    overall_confidence: float
    needs_human_review: bool

    # Metadata
    processing_time_ms: int
    model_version: str


@dataclass
class TriageRule:
    """Custom triage rule."""

    id: UUID
    name: str
    description: str
    priority: int  # Lower = higher priority
    conditions: dict[str, Any]
    actions: dict[str, Any]
    is_active: bool = True
    created_at: datetime = field(default_factory=datetime.utcnow)


class SupportTriageEngine:
    """
    AI-powered support triage engine.

    Features:
    - Multi-factor ticket classification
    - Priority scoring with SLA assignment
    - Sentiment and urgency detection
    - Similar ticket matching
    - Auto-response generation
    - Smart routing based on skills
    - Custom rule engine
    - Learning from resolutions
    """

    def __init__(
        self,
        knowledge_base: Any = None,  # KnowledgeBase instance
        embedding_model: str = "text-embedding-3-small",
        classification_model: str = "gpt-4o-mini",
    ) -> None:
        self.knowledge_base = knowledge_base
        self.embedding_model = embedding_model
        self.classification_model = classification_model

        # Historical data (would be database in production)
        self._ticket_history: list[dict[str, Any]] = []
        self._resolution_patterns: dict[TriageCategory, list[dict[str, Any]]] = {
            cat: [] for cat in TriageCategory
        }

        # Custom rules
        self._rules: list[TriageRule] = []

        # SLA definitions by plan and priority
        self._sla_definitions: dict[str, dict[TriagePriority, int]] = {
            "free": {
                TriagePriority.CRITICAL: 24,
                TriagePriority.HIGH: 48,
                TriagePriority.MEDIUM: 72,
                TriagePriority.LOW: 168,
                TriagePriority.INFORMATIONAL: 336,
            },
            "starter": {
                TriagePriority.CRITICAL: 8,
                TriagePriority.HIGH: 24,
                TriagePriority.MEDIUM: 48,
                TriagePriority.LOW: 72,
                TriagePriority.INFORMATIONAL: 168,
            },
            "team": {
                TriagePriority.CRITICAL: 4,
                TriagePriority.HIGH: 8,
                TriagePriority.MEDIUM: 24,
                TriagePriority.LOW: 48,
                TriagePriority.INFORMATIONAL: 72,
            },
            "enterprise": {
                TriagePriority.CRITICAL: 1,
                TriagePriority.HIGH: 4,
                TriagePriority.MEDIUM: 8,
                TriagePriority.LOW: 24,
                TriagePriority.INFORMATIONAL: 48,
            },
        }

        # Category keywords for classification
        self._category_patterns = self._build_category_patterns()

        # Priority indicators
        self._priority_indicators = self._build_priority_indicators()

        # Agent skills mapping
        self._agent_skills: dict[UUID, list[str]] = {}

        # Initialize default rules
        self._initialize_default_rules()

    async def triage(
        self,
        ticket_id: UUID,
        subject: str,
        body: str,
        customer_context: CustomerContext | None = None,
        attachments: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> TriageResult:
        """
        Perform comprehensive triage analysis on a support ticket.
        """
        start_time = datetime.now(UTC)

        # Combine subject and body for analysis
        full_text = f"{subject}\n\n{body}"

        # 1. Classify category
        category, category_confidence, secondary_cats = await self._classify_category(
            full_text, metadata
        )

        # 2. Analyze sentiment
        sentiment = await self._analyze_sentiment(full_text)

        # 3. Determine priority
        priority, priority_factors = await self._determine_priority(
            full_text, category, sentiment, customer_context
        )

        # 4. Calculate SLA deadline
        plan = customer_context.plan if customer_context else "free"
        sla_hours = self._sla_definitions.get(plan, self._sla_definitions["free"])[priority]
        sla_deadline = datetime.now(UTC) + timedelta(hours=sla_hours)

        # 5. Find similar tickets
        similar_tickets = await self._find_similar_tickets(full_text, category)

        # 6. Search knowledge base for relevant articles
        relevant_articles: list[UUID] = []
        if self.knowledge_base:
            articles = await self.knowledge_base.get_suggestions(full_text)
            relevant_articles = [a.id for a in articles[:5]]

        # 7. Determine best action
        action, action_reasoning = await self._determine_action(
            category=category,
            priority=priority,
            sentiment=sentiment,
            similar_tickets=similar_tickets,
            has_articles=len(relevant_articles) > 0,
            customer_context=customer_context,
        )

        # 8. Generate suggested responses
        suggested_responses = await self._generate_responses(
            full_text=full_text,
            category=category,
            action=action,
            similar_tickets=similar_tickets,
            relevant_articles=relevant_articles,
        )

        # 9. Determine routing
        assigned_team, skills_required = self._determine_routing(category, priority, action)
        assigned_agent = await self._find_best_agent(skills_required)

        # 10. Apply custom rules (may override above)
        action, assigned_team, priority = self._apply_rules(
            subject=subject,
            body=body,
            category=category,
            priority=priority,
            action=action,
            assigned_team=assigned_team,
            customer_context=customer_context,
        )

        # Calculate processing time
        processing_time = int((datetime.now(UTC) - start_time).total_seconds() * 1000)

        # Determine if human review needed
        needs_review = (
            category_confidence < 0.7
            or sentiment.frustration_level > 0.8
            or (customer_context and customer_context.is_vip)
            or priority == TriagePriority.CRITICAL
            or action == TriageAction.ESCALATE_SECURITY
        )

        return TriageResult(
            ticket_id=ticket_id,
            timestamp=datetime.now(UTC),
            category=category,
            category_confidence=category_confidence,
            secondary_categories=secondary_cats,
            priority=priority,
            priority_factors=priority_factors,
            sla_deadline=sla_deadline,
            action=action,
            action_reasoning=action_reasoning,
            sentiment=sentiment,
            customer_context=customer_context,
            similar_tickets=similar_tickets,
            suggested_responses=suggested_responses,
            relevant_articles=relevant_articles,
            assigned_team=assigned_team,
            assigned_agent_id=assigned_agent,
            skills_required=skills_required,
            overall_confidence=category_confidence * 0.6 + (1 - sentiment.frustration_level) * 0.4,
            needs_human_review=needs_review,
            processing_time_ms=processing_time,
            model_version="1.0.0",
        )

    async def learn_from_resolution(
        self,
        ticket_id: UUID,
        category: TriageCategory,
        resolution: str,
        was_successful: bool,
        resolution_time_hours: float,
        customer_satisfaction: float | None = None,
    ) -> None:
        """Learn from a resolved ticket to improve future triage."""
        resolution_data = {
            "ticket_id": ticket_id,
            "resolution": resolution,
            "was_successful": was_successful,
            "resolution_time_hours": resolution_time_hours,
            "customer_satisfaction": customer_satisfaction,
            "timestamp": datetime.now(UTC).isoformat(),
        }

        self._resolution_patterns[category].append(resolution_data)

        # Keep only recent history (last 1000 per category)
        if len(self._resolution_patterns[category]) > 1000:
            self._resolution_patterns[category] = self._resolution_patterns[category][-1000:]

    def add_rule(self, rule: TriageRule) -> None:
        """Add a custom triage rule."""
        self._rules.append(rule)
        self._rules.sort(key=lambda r: r.priority)

    def remove_rule(self, rule_id: UUID) -> bool:
        """Remove a custom triage rule."""
        initial_count = len(self._rules)
        self._rules = [r for r in self._rules if r.id != rule_id]
        return len(self._rules) < initial_count

    def register_agent(self, agent_id: UUID, skills: list[str]) -> None:
        """Register an agent with their skills for routing."""
        self._agent_skills[agent_id] = skills

    def get_triage_stats(
        self,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> dict[str, Any]:
        """Get triage statistics for analytics."""
        # Would aggregate from database in production
        return {
            "total_triaged": len(self._ticket_history),
            "auto_resolved_rate": 0.35,
            "avg_processing_time_ms": 250,
            "category_distribution": {cat.value: 0 for cat in TriageCategory},
            "priority_distribution": {pri.value: 0 for pri in TriagePriority},
            "avg_confidence": 0.85,
        }

    # Private methods

    async def _classify_category(
        self,
        text: str,
        metadata: dict[str, Any] | None,
    ) -> tuple[TriageCategory, float, list[TriageCategory]]:
        """Classify ticket into categories."""
        text_lower = text.lower()
        scores: dict[TriageCategory, float] = dict.fromkeys(TriageCategory, 0.0)

        # Score based on keyword patterns
        for category, patterns in self._category_patterns.items():
            for pattern, weight in patterns:
                if re.search(pattern, text_lower):
                    scores[category] += weight

        # Normalize scores
        max_score = max(scores.values()) if scores else 0
        if max_score > 0:
            for cat in scores:
                scores[cat] /= max_score

        # Sort by score
        sorted_cats = sorted(scores.items(), key=lambda x: x[1], reverse=True)

        primary = sorted_cats[0][0]
        confidence = sorted_cats[0][1]
        secondary = [cat for cat, score in sorted_cats[1:4] if score > 0.3]

        # Default confidence floor
        if confidence < 0.3:
            primary = TriageCategory.OTHER
            confidence = 0.5

        return primary, min(confidence, 1.0), secondary

    async def _analyze_sentiment(self, text: str) -> SentimentAnalysis:
        """Analyze sentiment and urgency in ticket."""
        text_lower = text.lower()

        # Urgency indicators
        urgency_patterns = [
            (r"\burgent\b", "urgent"),
            (r"\basap\b", "ASAP"),
            (r"\bimmediately\b", "immediately"),
            (r"\bcritical\b", "critical"),
            (r"\bemergency\b", "emergency"),
            (r"\bdown\b", "system down"),
            (r"\bblocked\b", "blocked"),
            (r"\bproduction\b", "production"),
            (r"\bcustomers?\s+(are|is)\s+(affected|impacted)", "customers affected"),
        ]

        urgency_indicators = [
            indicator for pattern, indicator in urgency_patterns if re.search(pattern, text_lower)
        ]

        # Frustration indicators
        frustration_patterns = [
            (r"\bfrustrat(ed|ing)\b", 0.3),
            (r"\banger|angry\b", 0.4),
            (r"\bunacceptable\b", 0.3),
            (r"\bterrible\b", 0.3),
            (r"\bworst\b", 0.2),
            (r"\bwaste\s+of\s+time\b", 0.3),
            (r"\bcancel\b", 0.2),
            (r"[!]{2,}", 0.1),  # Multiple exclamation marks
            (r"\bDISAPPOINTED\b", 0.2),  # All caps negative words
            (r"\bpathetic\b", 0.3),
            (r"\bridiculous\b", 0.2),
        ]

        frustration_score = 0.0
        for pattern, weight in frustration_patterns:
            if re.search(pattern, text_lower if weight < 0.3 else text):
                frustration_score += weight

        frustration_level = min(frustration_score, 1.0)

        # Positive indicators
        positive_patterns = [
            r"\bthank(s|you)\b",
            r"\bappreciate\b",
            r"\bgreat\b",
            r"\bhelpful\b",
            r"\bexcellent\b",
        ]

        positive_count = sum(1 for p in positive_patterns if re.search(p, text_lower))

        # Calculate overall sentiment score
        sentiment_score = 0.0
        if frustration_level > 0.5:
            sentiment_score = -frustration_level
        elif positive_count > 2:
            sentiment_score = min(positive_count * 0.2, 1.0)

        # Determine tone
        if frustration_level > 0.6:
            tone = "angry"
        elif frustration_level > 0.3:
            tone = "frustrated"
        elif positive_count > 2:
            tone = "positive"
        else:
            tone = "neutral"

        return SentimentAnalysis(
            score=sentiment_score,
            urgency_indicators=urgency_indicators,
            frustration_level=frustration_level,
            tone=tone,
        )

    async def _determine_priority(
        self,
        text: str,
        category: TriageCategory,
        sentiment: SentimentAnalysis,
        customer_context: CustomerContext | None,
    ) -> tuple[TriagePriority, list[str]]:
        """Determine ticket priority."""
        factors: list[str] = []
        priority_score = 0  # 0-100

        # Urgency indicators boost
        if sentiment.urgency_indicators:
            priority_score += len(sentiment.urgency_indicators) * 15
            factors.append(f"Urgency keywords: {', '.join(sentiment.urgency_indicators)}")

        # High frustration
        if sentiment.frustration_level > 0.6:
            priority_score += 20
            factors.append("High customer frustration detected")

        # Category-based priority
        category_priorities = {
            TriageCategory.SECURITY: 30,
            TriageCategory.BUG_REPORT: 15,
            TriageCategory.PERFORMANCE: 15,
            TriageCategory.BILLING: 10,
            TriageCategory.TECHNICAL: 10,
            TriageCategory.INTEGRATION: 10,
        }
        cat_boost = category_priorities.get(category, 0)
        if cat_boost > 0:
            priority_score += cat_boost
            factors.append(f"Category priority boost: {category.value}")

        # Customer context boosts
        if customer_context:
            if customer_context.is_vip:
                priority_score += 25
                factors.append("VIP customer")
            if customer_context.is_at_risk:
                priority_score += 20
                factors.append("At-risk customer (churn risk)")
            if customer_context.mrr > 1000:
                priority_score += 15
                factors.append(f"High-value customer (MRR: ${customer_context.mrr:.0f})")
            if customer_context.plan == "enterprise":
                priority_score += 10
                factors.append("Enterprise plan")

        # Production/customers affected
        text_lower = text.lower()
        if "production" in text_lower and ("down" in text_lower or "broken" in text_lower):
            priority_score += 30
            factors.append("Production environment affected")

        if re.search(r"customers?\s+(are|is)\s+(affected|impacted|unable)", text_lower):
            priority_score += 25
            factors.append("Multiple customers affected")

        # Map score to priority
        if priority_score >= 70:
            priority = TriagePriority.CRITICAL
        elif priority_score >= 50:
            priority = TriagePriority.HIGH
        elif priority_score >= 30:
            priority = TriagePriority.MEDIUM
        elif priority_score >= 15:
            priority = TriagePriority.LOW
        else:
            priority = TriagePriority.INFORMATIONAL

        return priority, factors

    async def _find_similar_tickets(
        self,
        text: str,
        category: TriageCategory,
        limit: int = 5,
    ) -> list[SimilarTicket]:
        """Find similar historical tickets."""
        # In production, would use embeddings and vector search
        # For now, return empty list (would be populated from database)
        return []

    async def _determine_action(
        self,
        category: TriageCategory,
        priority: TriagePriority,
        sentiment: SentimentAnalysis,
        similar_tickets: list[SimilarTicket],
        has_articles: bool,
        customer_context: CustomerContext | None,
    ) -> tuple[TriageAction, str]:
        """Determine the best action to take."""

        # Critical always escalates
        if priority == TriagePriority.CRITICAL:
            if category == TriageCategory.SECURITY:
                return (
                    TriageAction.ESCALATE_SECURITY,
                    "Critical security issue requires immediate security team attention",
                )
            return (
                TriageAction.ESCALATE_TIER3,
                "Critical priority requires immediate engineering attention",
            )

        # Security issues escalate
        if category == TriageCategory.SECURITY:
            return (
                TriageAction.ESCALATE_SECURITY,
                "Security-related issues require security team review",
            )

        # Billing issues go to billing
        if category == TriageCategory.BILLING:
            return (
                TriageAction.ESCALATE_BILLING,
                "Billing-related issue requires billing team",
            )

        # Very frustrated customers need human touch
        if sentiment.frustration_level > 0.7:
            return (
                TriageAction.ESCALATE_TIER2,
                "High frustration level requires experienced agent",
            )

        # Check if similar tickets were resolved successfully
        successful_similar = [
            t for t in similar_tickets if t.was_successful and t.similarity_score > 0.8
        ]
        if successful_similar:
            return (
                TriageAction.AUTO_RESOLVE,
                f"High-confidence match with successfully resolved ticket ({successful_similar[0].similarity_score:.0%} similar)",
            )

        # Knowledge base can help
        if has_articles and priority in (TriagePriority.LOW, TriagePriority.INFORMATIONAL):
            return (
                TriageAction.SUGGEST_ARTICLE,
                "Relevant knowledge base articles found",
            )

        # Feature requests are low priority
        if category == TriageCategory.FEATURE_REQUEST:
            return (
                TriageAction.ESCALATE_TIER1,
                "Feature request requires acknowledgment and logging",
            )

        # Default escalation based on priority
        if priority == TriagePriority.HIGH:
            return (
                TriageAction.ESCALATE_TIER2,
                "High priority technical issue",
            )

        return (
            TriageAction.ESCALATE_TIER1,
            "Standard support queue",
        )

    async def _generate_responses(
        self,
        full_text: str,
        category: TriageCategory,
        action: TriageAction,
        similar_tickets: list[SimilarTicket],
        relevant_articles: list[UUID],
    ) -> list[SuggestedResponse]:
        """Generate suggested responses."""
        responses: list[SuggestedResponse] = []

        # Templates based on action
        templates = {
            TriageAction.SUGGEST_ARTICLE: (
                "Hi there,\n\n"
                "Thank you for reaching out. Based on your question, I found some resources "
                "that should help:\n\n"
                "[ARTICLE_LINKS]\n\n"
                "If these don't address your specific situation, please let me know and "
                "I'll be happy to assist further.\n\n"
                "Best regards,\n"
                "JiraFlow Support"
            ),
            TriageAction.AUTO_RESOLVE: (
                "Hi there,\n\n"
                "Thank you for contacting JiraFlow Support. I understand you're experiencing "
                "[ISSUE_SUMMARY].\n\n"
                "Based on similar cases, here's how to resolve this:\n\n"
                "[RESOLUTION_STEPS]\n\n"
                "Please let me know if this resolves your issue or if you need further assistance.\n\n"
                "Best regards,\n"
                "JiraFlow Support"
            ),
            TriageAction.NEED_MORE_INFO: (
                "Hi there,\n\n"
                "Thank you for contacting JiraFlow Support. To help you better, I need a few "
                "more details:\n\n"
                "1. [QUESTION_1]\n"
                "2. [QUESTION_2]\n"
                "3. [QUESTION_3]\n\n"
                "Once I have this information, I'll be able to assist you more effectively.\n\n"
                "Best regards,\n"
                "JiraFlow Support"
            ),
        }

        if action in templates:
            template = templates[action]
            placeholders = re.findall(r"\[([A-Z_]+)\]", template)

            responses.append(
                SuggestedResponse(
                    response_text=template,
                    confidence=0.8 if action == TriageAction.AUTO_RESOLVE else 0.9,
                    sources=[str(a) for a in relevant_articles] if relevant_articles else [],
                    requires_review=action != TriageAction.SUGGEST_ARTICLE,
                    placeholders=placeholders,
                )
            )

        return responses

    def _determine_routing(
        self,
        category: TriageCategory,
        priority: TriagePriority,
        action: TriageAction,
    ) -> tuple[str | None, list[str]]:
        """Determine team and skills for routing."""
        team_mapping = {
            TriageAction.ESCALATE_SECURITY: "security",
            TriageAction.ESCALATE_BILLING: "billing",
            TriageAction.ESCALATE_TIER3: "engineering",
            TriageAction.ESCALATE_TIER2: "technical_support",
            TriageAction.ESCALATE_TIER1: "support",
        }

        team = team_mapping.get(action)

        # Determine required skills
        skills: list[str] = []

        skill_mapping = {
            TriageCategory.INTEGRATION: ["integrations", "api"],
            TriageCategory.API: ["api", "technical"],
            TriageCategory.SECURITY: ["security", "compliance"],
            TriageCategory.BILLING: ["billing", "payments"],
            TriageCategory.PERFORMANCE: ["performance", "infrastructure"],
            TriageCategory.BUG_REPORT: ["debugging", "technical"],
            TriageCategory.COMPLIANCE: ["compliance", "security", "legal"],
        }

        skills = skill_mapping.get(category, ["general_support"])

        return team, skills

    async def _find_best_agent(self, required_skills: list[str]) -> UUID | None:
        """Find the best available agent based on skills."""
        best_match: tuple[int, UUID] | None = None

        for agent_id, agent_skills in self._agent_skills.items():
            matching_skills = len(set(required_skills) & set(agent_skills))
            if matching_skills > 0:
                if best_match is None or matching_skills > best_match[0]:
                    best_match = (matching_skills, agent_id)

        return best_match[1] if best_match else None

    def _apply_rules(
        self,
        subject: str,
        body: str,
        category: TriageCategory,
        priority: TriagePriority,
        action: TriageAction,
        assigned_team: str | None,
        customer_context: CustomerContext | None,
    ) -> tuple[TriageAction, str | None, TriagePriority]:
        """Apply custom rules to potentially override triage decisions."""
        for rule in self._rules:
            if not rule.is_active:
                continue

            # Check conditions
            conditions = rule.conditions
            matches = True

            if "category" in conditions and category != conditions["category"]:
                matches = False
            if "priority_min" in conditions and priority.value < conditions["priority_min"]:
                matches = False
            if "subject_contains" in conditions:
                if conditions["subject_contains"].lower() not in subject.lower():
                    matches = False
            if "body_contains" in conditions:
                if conditions["body_contains"].lower() not in body.lower():
                    matches = False
            if "plan" in conditions and customer_context:
                if customer_context.plan != conditions["plan"]:
                    matches = False

            # Apply actions if conditions match
            if matches:
                actions = rule.actions
                if "set_action" in actions:
                    action = TriageAction(actions["set_action"])
                if "set_team" in actions:
                    assigned_team = actions["set_team"]
                if "set_priority" in actions:
                    priority = TriagePriority(actions["set_priority"])

        return action, assigned_team, priority

    def _build_category_patterns(self) -> dict[TriageCategory, list[tuple[str, float]]]:
        """Build regex patterns for category classification."""
        return {
            TriageCategory.BILLING: [
                (r"\b(invoice|billing|payment|charge|subscription|plan|pricing)\b", 0.8),
                (r"\b(refund|credit|discount)\b", 0.7),
                (r"\b(upgrade|downgrade)\b", 0.5),
            ],
            TriageCategory.TECHNICAL: [
                (r"\b(error|exception|crash|bug|issue|problem)\b", 0.6),
                (r"\b(not working|broken|failed)\b", 0.7),
                (r"\b(how (to|do)|can i|help me)\b", 0.4),
            ],
            TriageCategory.INTEGRATION: [
                (r"\b(jira|github|gitlab|slack|webhook)\b", 0.8),
                (r"\b(integration|connect|sync|oauth)\b", 0.7),
                (r"\b(api|endpoint|authentication)\b", 0.5),
            ],
            TriageCategory.SECURITY: [
                (r"\b(security|vulnerability|breach|hack|unauthorized)\b", 0.9),
                (r"\b(password|credentials|access|permission)\b", 0.5),
                (r"\b(sso|saml|mfa|2fa)\b", 0.6),
            ],
            TriageCategory.BUG_REPORT: [
                (r"\b(bug|defect|regression)\b", 0.9),
                (r"\bexpected .* but (got|received|see)\b", 0.8),
                (r"\b(reproduce|steps to)\b", 0.7),
            ],
            TriageCategory.FEATURE_REQUEST: [
                (r"\b(feature request|suggestion|would be (great|nice))\b", 0.9),
                (r"\b(wish|hope|please add)\b", 0.6),
                (r"\b(missing|need|want)\b", 0.4),
            ],
            TriageCategory.API: [
                (r"\b(api|rest|graphql|endpoint)\b", 0.8),
                (r"\b(request|response|status code)\b", 0.6),
                (r"\b(rate limit|authentication|token)\b", 0.5),
            ],
            TriageCategory.PERFORMANCE: [
                (r"\b(slow|performance|latency|timeout)\b", 0.8),
                (r"\b(memory|cpu|resource)\b", 0.6),
                (r"\b(optimize|speed|fast)\b", 0.4),
            ],
            TriageCategory.ACCOUNT: [
                (r"\b(account|login|signup|register)\b", 0.7),
                (r"\b(profile|settings|preferences)\b", 0.6),
                (r"\b(email|password reset)\b", 0.5),
            ],
            TriageCategory.ONBOARDING: [
                (r"\b(getting started|onboarding|setup|first time)\b", 0.8),
                (r"\b(new (user|customer|team))\b", 0.7),
                (r"\b(trial|demo)\b", 0.5),
            ],
            TriageCategory.COMPLIANCE: [
                (r"\b(compliance|gdpr|hipaa|soc|audit)\b", 0.9),
                (r"\b(data (protection|privacy|retention))\b", 0.8),
                (r"\b(certification|regulation)\b", 0.6),
            ],
        }

    def _build_priority_indicators(self) -> dict[TriagePriority, list[str]]:
        """Build priority indicator patterns."""
        return {
            TriagePriority.CRITICAL: [
                r"\b(urgent|critical|emergency|asap|immediately)\b",
                r"\b(production|live|customers? (are|is) (affected|down))\b",
                r"\b(security breach|data leak)\b",
            ],
            TriagePriority.HIGH: [
                r"\b(important|blocking|cannot work)\b",
                r"\b(deadline|time.sensitive)\b",
            ],
        }

    def _initialize_default_rules(self) -> None:
        """Initialize default triage rules."""
        # VIP customer rule
        self._rules.append(
            TriageRule(
                id=uuid4(),
                name="VIP Customer Priority",
                description="Escalate VIP customer tickets to Tier 2",
                priority=1,
                conditions={"is_vip": True},
                actions={"set_action": "escalate_tier2"},
            )
        )

        # Security keyword rule
        self._rules.append(
            TriageRule(
                id=uuid4(),
                name="Security Keywords",
                description="Route security-related keywords to security team",
                priority=2,
                conditions={"body_contains": "security breach"},
                actions={
                    "set_action": "escalate_security",
                    "set_priority": "critical",
                },
            )
        )

        # Enterprise plan rule
        self._rules.append(
            TriageRule(
                id=uuid4(),
                name="Enterprise Priority",
                description="Boost priority for enterprise customers",
                priority=3,
                conditions={"plan": "enterprise"},
                actions={"set_team": "enterprise_support"},
            )
        )
