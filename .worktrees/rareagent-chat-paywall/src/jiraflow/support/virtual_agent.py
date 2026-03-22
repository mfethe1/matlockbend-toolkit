# SPDX-License-Identifier: MIT
"""
Virtual Support Agent

Conversational AI agent that provides first-line support through
natural language interactions. Learns from knowledge base and
historical resolutions.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4


class ResponseConfidence(str, Enum):
    """Confidence level in agent response."""

    HIGH = "high"  # >90% confident, can auto-send
    MEDIUM = "medium"  # 70-90%, suggest to user
    LOW = "low"  # <70%, needs human review
    UNCERTAIN = "uncertain"  # Cannot determine answer


class ConversationState(str, Enum):
    """State of the conversation."""

    GREETING = "greeting"
    UNDERSTANDING = "understanding"
    CLARIFYING = "clarifying"
    RESOLVING = "resolving"
    CONFIRMING = "confirming"
    ESCALATING = "escalating"
    CLOSED = "closed"


class IntentType(str, Enum):
    """User intent classification."""

    QUESTION = "question"
    PROBLEM = "problem"
    REQUEST = "request"
    FEEDBACK = "feedback"
    GREETING = "greeting"
    THANKS = "thanks"
    COMPLAINT = "complaint"
    CONFIRMATION = "confirmation"
    CLARIFICATION = "clarification"
    ESCALATION = "escalation"


@dataclass
class MessageIntent:
    """Detected intent from user message."""

    intent_type: IntentType
    confidence: float
    entities: dict[str, Any]
    topic: str | None = None
    sub_intents: list[IntentType] = field(default_factory=list)


@dataclass
class ConversationMessage:
    """A message in the conversation."""

    id: UUID
    role: str  # "user", "agent", "system"
    content: str
    timestamp: datetime
    intent: MessageIntent | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ConversationContext:
    """
    Full context for a support conversation.
    Tracks state, history, and customer information.
    """

    id: UUID
    customer_id: UUID | None
    organization_id: UUID | None
    started_at: datetime
    updated_at: datetime

    # Conversation state
    state: ConversationState = ConversationState.GREETING
    messages: list[ConversationMessage] = field(default_factory=list)

    # Understanding
    primary_topic: str | None = None
    detected_issues: list[str] = field(default_factory=list)
    required_info: list[str] = field(default_factory=list)
    collected_info: dict[str, Any] = field(default_factory=dict)

    # Resolution tracking
    suggested_solutions: list[str] = field(default_factory=list)
    tried_solutions: list[str] = field(default_factory=list)
    resolution_attempts: int = 0

    # Customer sentiment
    sentiment_history: list[float] = field(default_factory=list)
    frustration_level: float = 0.0

    # Related resources
    relevant_articles: list[UUID] = field(default_factory=list)
    similar_tickets: list[UUID] = field(default_factory=list)

    # Escalation
    should_escalate: bool = False
    escalation_reason: str | None = None
    escalated_at: datetime | None = None

    # Metadata
    channel: str = "chat"  # "chat", "email", "slack", "api"
    language: str = "en"
    customer_plan: str = "free"

    @property
    def message_count(self) -> int:
        """Get total message count."""
        return len(self.messages)

    @property
    def user_message_count(self) -> int:
        """Get user message count."""
        return len([m for m in self.messages if m.role == "user"])

    @property
    def average_sentiment(self) -> float:
        """Get average sentiment score."""
        if not self.sentiment_history:
            return 0.0
        return sum(self.sentiment_history) / len(self.sentiment_history)

    def add_message(
        self,
        role: str,
        content: str,
        intent: MessageIntent | None = None,
    ) -> ConversationMessage:
        """Add a message to the conversation."""
        message = ConversationMessage(
            id=uuid4(),
            role=role,
            content=content,
            timestamp=datetime.now(UTC),
            intent=intent,
        )
        self.messages.append(message)
        self.updated_at = datetime.now(UTC)
        return message


@dataclass
class AgentAction:
    """An action for the agent to take."""

    action_type: str  # "respond", "search_kb", "ask_clarification", "escalate", "create_ticket"
    parameters: dict[str, Any]
    reasoning: str


@dataclass
class AgentResponse:
    """Response from the virtual agent."""

    message: str
    confidence: ResponseConfidence
    actions_taken: list[AgentAction]

    # Supporting information
    sources: list[str]  # Article IDs, ticket IDs
    suggested_articles: list[UUID]

    # State updates
    new_state: ConversationState
    requires_human: bool

    # For multi-step responses
    follow_up_questions: list[str]
    quick_replies: list[str]  # Suggested quick response buttons

    # Metadata
    response_time_ms: int
    model_used: str


class VirtualSupportAgent:
    """
    Conversational AI support agent.

    Features:
    - Natural language understanding
    - Context-aware responses
    - Knowledge base integration
    - Sentiment tracking
    - Smart escalation
    - Multi-turn conversations
    - Learning from resolutions
    """

    def __init__(
        self,
        knowledge_base: Any = None,  # KnowledgeBase instance
        triage_engine: Any = None,  # SupportTriageEngine instance
        model: str = "gpt-4o-mini",
        max_resolution_attempts: int = 3,
        auto_escalate_threshold: float = 0.8,  # Frustration threshold
    ) -> None:
        self.knowledge_base = knowledge_base
        self.triage_engine = triage_engine
        self.model = model
        self.max_resolution_attempts = max_resolution_attempts
        self.auto_escalate_threshold = auto_escalate_threshold

        # Active conversations
        self._conversations: dict[UUID, ConversationContext] = {}

        # Response templates
        self._templates = self._load_templates()

        # Intent patterns
        self._intent_patterns = self._build_intent_patterns()

    async def start_conversation(
        self,
        customer_id: UUID | None = None,
        organization_id: UUID | None = None,
        channel: str = "chat",
        language: str = "en",
        customer_plan: str = "free",
        initial_context: dict[str, Any] | None = None,
    ) -> tuple[ConversationContext, AgentResponse]:
        """Start a new support conversation."""
        now = datetime.now(UTC)

        context = ConversationContext(
            id=uuid4(),
            customer_id=customer_id,
            organization_id=organization_id,
            started_at=now,
            updated_at=now,
            channel=channel,
            language=language,
            customer_plan=customer_plan,
        )

        if initial_context:
            context.collected_info.update(initial_context)

        self._conversations[context.id] = context

        # Generate greeting
        greeting = self._generate_greeting(context)
        context.add_message("agent", greeting)

        response = AgentResponse(
            message=greeting,
            confidence=ResponseConfidence.HIGH,
            actions_taken=[
                AgentAction(
                    action_type="respond",
                    parameters={"type": "greeting"},
                    reasoning="Starting new conversation",
                )
            ],
            sources=[],
            suggested_articles=[],
            new_state=ConversationState.GREETING,
            requires_human=False,
            follow_up_questions=[],
            quick_replies=[
                "I have a question",
                "I need help with an issue",
                "I want to report a bug",
            ],
            response_time_ms=50,
            model_used=self.model,
        )

        return context, response

    async def process_message(
        self,
        conversation_id: UUID,
        user_message: str,
    ) -> AgentResponse:
        """Process a user message and generate response."""
        start_time = datetime.now(UTC)

        context = self._conversations.get(conversation_id)
        if not context:
            raise ValueError(f"Conversation {conversation_id} not found")

        # 1. Detect intent
        intent = await self._detect_intent(user_message, context)

        # 2. Add user message to context
        context.add_message("user", user_message, intent)

        # 3. Analyze sentiment
        sentiment = await self._analyze_sentiment(user_message)
        context.sentiment_history.append(sentiment)
        context.frustration_level = max(
            context.frustration_level, -sentiment if sentiment < 0 else 0
        )

        # 4. Check for escalation triggers
        should_escalate, escalation_reason = self._check_escalation(context, intent)
        if should_escalate:
            return await self._handle_escalation(context, escalation_reason, start_time)

        # 5. Update conversation state
        new_state = self._determine_state(context, intent)
        context.state = new_state

        # 6. Generate response based on state
        response = await self._generate_response(context, intent)

        # 7. Add agent response to context
        context.add_message("agent", response.message)

        # Calculate response time
        response.response_time_ms = int(
            (datetime.now(UTC) - start_time).total_seconds() * 1000
        )

        return response

    async def end_conversation(
        self,
        conversation_id: UUID,
        resolution: str | None = None,
        was_resolved: bool = True,
        satisfaction_score: int | None = None,
    ) -> dict[str, Any]:
        """End a conversation and record outcome."""
        context = self._conversations.get(conversation_id)
        if not context:
            raise ValueError(f"Conversation {conversation_id} not found")

        context.state = ConversationState.CLOSED

        # Build summary
        summary = {
            "conversation_id": str(conversation_id),
            "duration_seconds": (datetime.now(UTC) - context.started_at).total_seconds(),
            "message_count": context.message_count,
            "user_message_count": context.user_message_count,
            "was_resolved": was_resolved,
            "resolution": resolution,
            "satisfaction_score": satisfaction_score,
            "was_escalated": context.should_escalate,
            "average_sentiment": context.average_sentiment,
            "primary_topic": context.primary_topic,
            "articles_suggested": len(context.relevant_articles),
            "resolution_attempts": context.resolution_attempts,
        }

        # Learn from this conversation
        if self.triage_engine and resolution:
            await self._learn_from_conversation(context, resolution, was_resolved)

        return summary

    def get_conversation(self, conversation_id: UUID) -> ConversationContext | None:
        """Get conversation context."""
        return self._conversations.get(conversation_id)

    # Private methods

    async def _detect_intent(
        self,
        message: str,
        context: ConversationContext,
    ) -> MessageIntent:
        """Detect user intent from message."""
        message_lower = message.lower()
        entities: dict[str, Any] = {}

        # Check patterns for each intent
        intent_scores: dict[IntentType, float] = dict.fromkeys(IntentType, 0.0)

        for intent, patterns in self._intent_patterns.items():
            for pattern, weight in patterns:
                if re.search(pattern, message_lower):
                    intent_scores[intent] += weight

        # Get top intent
        top_intent = max(intent_scores, key=intent_scores.get)  # type: ignore
        confidence = min(intent_scores[top_intent], 1.0)

        # Extract entities
        entities = self._extract_entities(message)

        # Detect topic
        topic = self._detect_topic(message, context)

        # Get sub-intents (secondary intents)
        sub_intents = [
            intent
            for intent, score in intent_scores.items()
            if score > 0.3 and intent != top_intent
        ]

        return MessageIntent(
            intent_type=top_intent,
            confidence=confidence,
            entities=entities,
            topic=topic,
            sub_intents=sub_intents,
        )

    def _extract_entities(self, message: str) -> dict[str, Any]:
        """Extract named entities from message."""
        entities: dict[str, Any] = {}

        # Error codes
        error_codes = re.findall(r"\b([A-Z]{2,5}[_-]?\d{3,5})\b", message)
        if error_codes:
            entities["error_codes"] = error_codes

        # URLs
        urls = re.findall(r"https?://[^\s]+", message)
        if urls:
            entities["urls"] = urls

        # Email addresses
        emails = re.findall(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b", message)
        if emails:
            entities["emails"] = emails

        # Integration names
        integrations = ["jira", "github", "gitlab", "slack", "bitbucket"]
        found_integrations = [i for i in integrations if i in message.lower()]
        if found_integrations:
            entities["integrations"] = found_integrations

        # Version numbers
        versions = re.findall(r"\bv?\d+\.\d+(?:\.\d+)?\b", message)
        if versions:
            entities["versions"] = versions

        return entities

    def _detect_topic(self, message: str, context: ConversationContext) -> str | None:
        """Detect the topic of the message."""
        message_lower = message.lower()

        topic_patterns = {
            "authentication": ["login", "logout", "sign in", "sign out", "sso", "password", "auth"],
            "billing": [
                "billing",
                "invoice",
                "payment",
                "subscription",
                "plan",
                "pricing",
                "charge",
            ],
            "integration": ["jira", "github", "gitlab", "slack", "webhook", "connect", "sync"],
            "api": ["api", "endpoint", "request", "response", "token", "rate limit"],
            "triage": ["triage", "automation", "ai", "agent", "routing"],
            "performance": ["slow", "fast", "performance", "speed", "latency", "timeout"],
            "security": ["security", "permission", "access", "role", "vulnerability"],
        }

        for topic, keywords in topic_patterns.items():
            if any(kw in message_lower for kw in keywords):
                return topic

        return context.primary_topic  # Keep existing topic if none detected

    async def _analyze_sentiment(self, message: str) -> float:
        """Analyze message sentiment (-1 to 1)."""
        message_lower = message.lower()

        positive_words = [
            "thank",
            "great",
            "excellent",
            "awesome",
            "helpful",
            "appreciate",
            "perfect",
            "works",
        ]
        negative_words = [
            "terrible",
            "awful",
            "horrible",
            "frustrated",
            "angry",
            "disappointed",
            "broken",
            "useless",
        ]

        positive_count = sum(1 for word in positive_words if word in message_lower)
        negative_count = sum(1 for word in negative_words if word in message_lower)

        # Check for strong indicators
        if "!!!" in message or "????" in message:
            negative_count += 1

        if negative_count > positive_count:
            return -min(negative_count * 0.3, 1.0)
        elif positive_count > negative_count:
            return min(positive_count * 0.3, 1.0)

        return 0.0

    def _check_escalation(
        self,
        context: ConversationContext,
        intent: MessageIntent,
    ) -> tuple[bool, str | None]:
        """Check if conversation should be escalated."""

        # Explicit escalation request
        if intent.intent_type == IntentType.ESCALATION:
            return True, "Customer requested human agent"

        # High frustration
        if context.frustration_level >= self.auto_escalate_threshold:
            return True, "High customer frustration detected"

        # Too many resolution attempts
        if context.resolution_attempts >= self.max_resolution_attempts:
            return True, f"Exceeded {self.max_resolution_attempts} resolution attempts"

        # Conversation too long without resolution
        if context.user_message_count > 10 and context.state != ConversationState.CONFIRMING:
            return True, "Extended conversation without resolution"

        # Sensitive topics
        sensitive_topics = ["security breach", "data leak", "legal", "lawyer", "sue"]
        last_message = context.messages[-1].content if context.messages else ""
        if any(topic in last_message.lower() for topic in sensitive_topics):
            return True, "Sensitive topic detected"

        return False, None

    async def _handle_escalation(
        self,
        context: ConversationContext,
        reason: str,
        start_time: datetime,
    ) -> AgentResponse:
        """Handle escalation to human agent."""
        context.should_escalate = True
        context.escalation_reason = reason
        context.escalated_at = datetime.now(UTC)
        context.state = ConversationState.ESCALATING

        message = self._templates["escalation"].format(reason=reason)
        context.add_message("agent", message)

        return AgentResponse(
            message=message,
            confidence=ResponseConfidence.HIGH,
            actions_taken=[
                AgentAction(
                    action_type="escalate",
                    parameters={"reason": reason},
                    reasoning=f"Escalating: {reason}",
                )
            ],
            sources=[],
            suggested_articles=[],
            new_state=ConversationState.ESCALATING,
            requires_human=True,
            follow_up_questions=[],
            quick_replies=[],
            response_time_ms=int((datetime.now(UTC) - start_time).total_seconds() * 1000),
            model_used=self.model,
        )

    def _determine_state(
        self,
        context: ConversationContext,
        intent: MessageIntent,
    ) -> ConversationState:
        """Determine the next conversation state."""
        current_state = context.state

        # Greeting -> Understanding
        if current_state == ConversationState.GREETING:
            return ConversationState.UNDERSTANDING

        # Need more info -> Clarifying
        if intent.intent_type == IntentType.CLARIFICATION:
            return ConversationState.CLARIFYING

        # Got clarification -> Resolving
        if current_state == ConversationState.CLARIFYING:
            return ConversationState.RESOLVING

        # Problem/Question -> Resolving
        if intent.intent_type in (IntentType.PROBLEM, IntentType.QUESTION):
            return ConversationState.RESOLVING

        # Positive confirmation -> Closed
        if intent.intent_type == IntentType.THANKS:
            return ConversationState.CONFIRMING

        # Confirmation successful -> Closed
        if current_state == ConversationState.CONFIRMING:
            return ConversationState.CLOSED

        return ConversationState.UNDERSTANDING

    async def _generate_response(
        self,
        context: ConversationContext,
        intent: MessageIntent,
    ) -> AgentResponse:
        """Generate response based on context and intent."""
        actions: list[AgentAction] = []
        sources: list[str] = []
        suggested_articles: list[UUID] = []
        follow_up_questions: list[str] = []
        quick_replies: list[str] = []
        confidence = ResponseConfidence.MEDIUM

        # Get the user's last message
        user_message = context.messages[-1].content if context.messages else ""

        # Update topic if detected
        if intent.topic:
            context.primary_topic = intent.topic

        # Search knowledge base
        if self.knowledge_base and context.state == ConversationState.RESOLVING:
            articles = await self.knowledge_base.get_suggestions(
                user_message,
                context={"current_page": context.primary_topic or ""},
            )
            if articles:
                suggested_articles = [a.id for a in articles[:3]]
                context.relevant_articles.extend(suggested_articles)
                sources.extend([str(a.id) for a in articles[:3]])
                actions.append(
                    AgentAction(
                        action_type="search_kb",
                        parameters={"query": user_message, "results": len(articles)},
                        reasoning="Searching knowledge base for relevant articles",
                    )
                )

        # Generate response based on state
        if context.state == ConversationState.UNDERSTANDING:
            message = self._generate_understanding_response(context, intent)
            follow_up_questions = self._get_clarifying_questions(intent)

        elif context.state == ConversationState.CLARIFYING:
            context.collected_info[intent.topic or "general"] = user_message
            message = self._generate_clarifying_response(context, intent)

        elif context.state == ConversationState.RESOLVING:
            context.resolution_attempts += 1
            message = self._generate_resolution_response(context, intent, suggested_articles)
            quick_replies = ["That helped!", "I still have issues", "I need more help"]
            if suggested_articles:
                confidence = ResponseConfidence.HIGH

        elif context.state == ConversationState.CONFIRMING:
            message = self._generate_confirmation_response(context)
            quick_replies = ["Yes, all set!", "No, I need more help"]
            confidence = ResponseConfidence.HIGH

        else:
            message = self._templates["default"]
            confidence = ResponseConfidence.LOW

        actions.append(
            AgentAction(
                action_type="respond",
                parameters={"state": context.state.value},
                reasoning=f"Generating response for state: {context.state.value}",
            )
        )

        return AgentResponse(
            message=message,
            confidence=confidence,
            actions_taken=actions,
            sources=sources,
            suggested_articles=suggested_articles,
            new_state=context.state,
            requires_human=confidence == ResponseConfidence.LOW,
            follow_up_questions=follow_up_questions,
            quick_replies=quick_replies,
            response_time_ms=0,  # Will be set by caller
            model_used=self.model,
        )

    def _generate_greeting(self, context: ConversationContext) -> str:
        """Generate greeting message."""
        if context.customer_id:
            return self._templates["greeting_known"]
        return self._templates["greeting_unknown"]

    def _generate_understanding_response(
        self,
        context: ConversationContext,
        intent: MessageIntent,
    ) -> str:
        """Generate response while understanding the issue."""
        if intent.intent_type == IntentType.PROBLEM:
            return self._templates["understanding_problem"].format(
                topic=intent.topic or "your issue"
            )
        elif intent.intent_type == IntentType.QUESTION:
            return self._templates["understanding_question"]
        return self._templates["understanding_general"]

    def _generate_clarifying_response(
        self,
        context: ConversationContext,
        intent: MessageIntent,
    ) -> str:
        """Generate response after clarification."""
        return self._templates["clarification_received"]

    def _generate_resolution_response(
        self,
        context: ConversationContext,
        intent: MessageIntent,
        articles: list[UUID],
    ) -> str:
        """Generate resolution response."""
        if articles:
            return self._templates["resolution_with_articles"]
        return self._templates["resolution_general"]

    def _generate_confirmation_response(self, context: ConversationContext) -> str:
        """Generate confirmation/closing response."""
        return self._templates["confirmation"]

    def _get_clarifying_questions(self, intent: MessageIntent) -> list[str]:
        """Get clarifying questions based on intent."""
        topic_questions = {
            "authentication": [
                "What authentication method are you using (SSO, username/password)?",
                "Are you seeing any error messages?",
            ],
            "billing": [
                "What is your current subscription plan?",
                "Can you share the invoice number or date?",
            ],
            "integration": [
                "Which integration are you having trouble with?",
                "When did this issue start?",
            ],
            "api": [
                "What endpoint are you calling?",
                "What error code or message are you receiving?",
            ],
        }

        return topic_questions.get(
            intent.topic or "",
            [
                "Can you provide more details about the issue?",
                "What steps have you already tried?",
            ],
        )

    async def _learn_from_conversation(
        self,
        context: ConversationContext,
        resolution: str,
        was_resolved: bool,
    ) -> None:
        """Learn from a resolved conversation."""
        if self.triage_engine and context.primary_topic:
            # Convert topic to category
            from jiraflow.support.triage import TriageCategory

            topic_to_category = {
                "authentication": TriageCategory.ACCOUNT,
                "billing": TriageCategory.BILLING,
                "integration": TriageCategory.INTEGRATION,
                "api": TriageCategory.API,
                "performance": TriageCategory.PERFORMANCE,
                "security": TriageCategory.SECURITY,
            }

            category = topic_to_category.get(context.primary_topic, TriageCategory.TECHNICAL)

            await self.triage_engine.learn_from_resolution(
                ticket_id=context.id,
                category=category,
                resolution=resolution,
                was_successful=was_resolved,
                resolution_time_hours=(context.updated_at - context.started_at).total_seconds()
                / 3600,
            )

    def _build_intent_patterns(self) -> dict[IntentType, list[tuple[str, float]]]:
        """Build patterns for intent detection."""
        return {
            IntentType.GREETING: [
                (r"^(hi|hello|hey|good (morning|afternoon|evening))\b", 0.9),
                (r"\bhow are you\b", 0.5),
            ],
            IntentType.THANKS: [
                (r"\b(thank(s| you)|appreciate|grateful)\b", 0.9),
                (r"\b(that (helped|works)|perfect|great)\b", 0.7),
            ],
            IntentType.PROBLEM: [
                (
                    r"\b(problem|issue|error|bug|broken|not working|can't|cannot|doesn't|won't)\b",
                    0.8,
                ),
                (r"\b(help|stuck|confused)\b", 0.6),
            ],
            IntentType.QUESTION: [
                (r"^(how|what|why|when|where|who|which|can|could|would|is|are|do|does)\b.*\?", 0.9),
                (r"\b(wondering|curious|question)\b", 0.7),
            ],
            IntentType.REQUEST: [
                (r"\b(please|could you|can you|would you|i need|i want)\b", 0.7),
                (r"\b(request|asking|need help)\b", 0.6),
            ],
            IntentType.FEEDBACK: [
                (r"\b(feedback|suggestion|idea|feature request)\b", 0.9),
                (r"\b(would be (nice|great)|should (add|have))\b", 0.6),
            ],
            IntentType.COMPLAINT: [
                (r"\b(frustrated|angry|upset|disappointed|unacceptable|terrible)\b", 0.9),
                (r"\b(worst|hate|ridiculous|pathetic)\b", 0.8),
            ],
            IntentType.CONFIRMATION: [
                (r"^(yes|yeah|yep|correct|right|exactly)\b", 0.8),
                (r"^(no|nope|wrong|incorrect)\b", 0.7),
            ],
            IntentType.CLARIFICATION: [
                (r"\b(mean|meant|referring to|talking about)\b", 0.7),
                (r"\b(clarify|explain|elaborate)\b", 0.6),
            ],
            IntentType.ESCALATION: [
                (r"\b(speak to|talk to|human|agent|manager|supervisor|real person)\b", 0.9),
                (r"\b(escalate|transfer)\b", 0.8),
            ],
        }

    def _load_templates(self) -> dict[str, str]:
        """Load response templates."""
        return {
            "greeting_known": (
                "Hi there! Welcome back to JiraFlow Support. "
                "I'm your AI assistant. How can I help you today?"
            ),
            "greeting_unknown": (
                "Hi! Welcome to JiraFlow Support. I'm your AI assistant. "
                "I can help you with questions about JiraFlow, troubleshoot issues, "
                "and guide you through our features. How can I assist you today?"
            ),
            "understanding_problem": (
                "I understand you're experiencing an issue with {topic}. "
                "Let me help you resolve this. Could you tell me a bit more about what's happening?"
            ),
            "understanding_question": (
                "Great question! Let me help you find the answer. "
                "Can you provide a bit more context about what you're trying to accomplish?"
            ),
            "understanding_general": (
                "I'd be happy to help! Could you tell me more about what you need assistance with?"
            ),
            "clarification_received": (
                "Thank you for that information. Let me look into this for you..."
            ),
            "resolution_with_articles": (
                "Based on your description, I found some resources that should help:\n\n"
                "I've also searched our knowledge base and found relevant articles "
                "that address this topic. Would you like me to share them?\n\n"
                "Let me know if this helps or if you need more specific guidance."
            ),
            "resolution_general": (
                "Thank you for the details. Based on what you've described, "
                "here's what I recommend:\n\n"
                "1. First, try [specific step based on context]\n"
                "2. If that doesn't work, [alternative approach]\n\n"
                "Let me know if this helps or if you need more assistance."
            ),
            "confirmation": (
                "I'm glad I could help! Is there anything else you'd like assistance with? "
                "If your issue is resolved, feel free to close this conversation. "
                "Your feedback helps us improve our support!"
            ),
            "escalation": (
                "I understand this requires more specialized attention. "
                "I'm connecting you with a support specialist who can help. "
                "Reason: {reason}\n\n"
                "A team member will be with you shortly. In the meantime, "
                "is there anything else I can help you with?"
            ),
            "default": (
                "I want to make sure I understand correctly. "
                "Could you rephrase or provide more details about your request?"
            ),
        }
