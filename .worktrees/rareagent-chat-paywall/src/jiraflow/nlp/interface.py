"""
Natural language interface for ticket management.
"""

import re
from collections.abc import Callable
from datetime import UTC, datetime
from enum import Enum
from typing import Any

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class IntentType(str, Enum):
    """Types of user intents."""

    # Ticket operations
    CREATE_TICKET = "create_ticket"
    UPDATE_TICKET = "update_ticket"
    CLOSE_TICKET = "close_ticket"
    ASSIGN_TICKET = "assign_ticket"
    COMMENT_TICKET = "comment_ticket"
    SEARCH_TICKETS = "search_tickets"
    LIST_TICKETS = "list_tickets"
    GET_TICKET = "get_ticket"

    # Triage operations
    TRIAGE_TICKET = "triage_ticket"
    GET_TRIAGE_RESULT = "get_triage_result"

    # Agent operations
    DISPATCH_AGENT = "dispatch_agent"
    AGENT_STATUS = "agent_status"

    # Analytics
    GET_METRICS = "get_metrics"
    GET_DASHBOARD = "get_dashboard"

    # Help
    HELP = "help"
    UNKNOWN = "unknown"


class Entity(BaseModel):
    """An extracted entity from natural language."""

    entity_type: str
    value: Any
    confidence: float = 1.0
    start_pos: int | None = None
    end_pos: int | None = None


class ParsedIntent(BaseModel):
    """Result of intent parsing."""

    intent: IntentType
    confidence: float
    entities: list[Entity] = Field(default_factory=list)
    raw_text: str
    processed_text: str = ""
    context: dict[str, Any] = Field(default_factory=dict)


class ActionResult(BaseModel):
    """Result of executing an action."""

    success: bool
    message: str
    data: dict[str, Any] = Field(default_factory=dict)
    suggestions: list[str] = Field(default_factory=list)


class ConversationContext(BaseModel):
    """Context for multi-turn conversations."""

    conversation_id: str
    user_id: str | None = None
    org_id: str | None = None
    history: list[dict[str, Any]] = Field(default_factory=list)
    current_ticket: str | None = None
    last_intent: IntentType | None = None
    slots: dict[str, Any] = Field(default_factory=dict)


class NaturalLanguageProcessor:
    """
    Natural language processing for ticket management.

    Features:
    - Intent classification
    - Entity extraction
    - Multi-turn conversations
    - Context awareness
    - Action execution
    """

    # Intent patterns
    INTENT_PATTERNS = {
        IntentType.CREATE_TICKET: [
            r"create\s+(a\s+)?(new\s+)?ticket",
            r"open\s+(a\s+)?(new\s+)?ticket",
            r"file\s+(a\s+)?(new\s+)?ticket",
            r"new\s+ticket",
            r"report\s+(a\s+)?(new\s+)?bug",
            r"submit\s+(a\s+)?(new\s+)?issue",
        ],
        IntentType.UPDATE_TICKET: [
            r"update\s+ticket\s+(\S+)",
            r"modify\s+ticket\s+(\S+)",
            r"change\s+ticket\s+(\S+)",
            r"edit\s+ticket\s+(\S+)",
        ],
        IntentType.CLOSE_TICKET: [
            r"close\s+ticket\s+(\S+)",
            r"resolve\s+ticket\s+(\S+)",
            r"complete\s+ticket\s+(\S+)",
            r"done\s+with\s+(\S+)",
        ],
        IntentType.ASSIGN_TICKET: [
            r"assign\s+(\S+)\s+to\s+(\S+)",
            r"give\s+(\S+)\s+to\s+(\S+)",
            r"transfer\s+(\S+)\s+to\s+(\S+)",
        ],
        IntentType.COMMENT_TICKET: [
            r"comment\s+on\s+(\S+)",
            r"add\s+comment\s+to\s+(\S+)",
            r"note\s+on\s+(\S+)",
        ],
        IntentType.SEARCH_TICKETS: [
            r"search\s+(for\s+)?tickets?\s+(.+)",
            r"find\s+tickets?\s+(.+)",
            r"look\s+for\s+tickets?\s+(.+)",
        ],
        IntentType.LIST_TICKETS: [
            r"list\s+(all\s+)?tickets",
            r"show\s+(me\s+)?(all\s+)?tickets",
            r"what\s+tickets",
            r"my\s+tickets",
            r"open\s+tickets",
        ],
        IntentType.GET_TICKET: [
            r"(show|get|display)\s+(me\s+)?ticket\s+(\S+)",
            r"what\s+is\s+(\S+)",
            r"tell\s+me\s+about\s+(\S+)",
            r"details\s+(of|for)\s+(\S+)",
        ],
        IntentType.TRIAGE_TICKET: [
            r"triage\s+(\S+)",
            r"analyze\s+(\S+)",
            r"assess\s+(\S+)",
            r"prioritize\s+(\S+)",
        ],
        IntentType.DISPATCH_AGENT: [
            r"dispatch\s+agent\s+(for\s+)?(\S+)",
            r"send\s+agent\s+(to\s+)?(\S+)",
            r"fix\s+(\S+)\s+automatically",
            r"auto\s*fix\s+(\S+)",
        ],
        IntentType.GET_METRICS: [
            r"(show|get)\s+(me\s+)?metrics",
            r"how\s+are\s+we\s+doing",
            r"performance\s+stats",
            r"statistics",
        ],
        IntentType.GET_DASHBOARD: [
            r"(show|open)\s+(the\s+)?dashboard",
            r"overview",
            r"summary",
        ],
        IntentType.HELP: [
            r"help",
            r"what\s+can\s+you\s+do",
            r"commands",
            r"how\s+do\s+I",
        ],
    }

    # Entity patterns
    ENTITY_PATTERNS = {
        "ticket_id": r"([A-Z]+-\d+)",
        "email": r"([a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)",
        "priority": r"(critical|high|medium|low|p[0-4])",
        "status": r"(open|in\s*progress|done|closed|blocked|todo)",
        "date": r"(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4}|today|tomorrow|yesterday)",
        "number": r"(\d+)",
    }

    def __init__(self):
        self._action_handlers: dict[IntentType, Callable] = {}
        self._contexts: dict[str, ConversationContext] = {}

    async def parse(
        self,
        text: str,
        context: ConversationContext | None = None,
    ) -> ParsedIntent:
        """
        Parse natural language text into structured intent.

        Args:
            text: User input text
            context: Optional conversation context

        Returns:
            Parsed intent with entities
        """
        # Preprocess text
        processed = self._preprocess(text)

        # Classify intent
        intent, confidence = self._classify_intent(processed)

        # Extract entities
        entities = self._extract_entities(processed)

        # Apply context
        if context:
            # Use context to fill missing entities
            if context.current_ticket and not any(e.entity_type == "ticket_id" for e in entities):
                entities.append(
                    Entity(
                        entity_type="ticket_id",
                        value=context.current_ticket,
                        confidence=0.8,
                    )
                )

        result = ParsedIntent(
            intent=intent,
            confidence=confidence,
            entities=entities,
            raw_text=text,
            processed_text=processed,
            context=context.model_dump() if context else {},
        )

        logger.info(
            "intent_parsed",
            intent=intent.value,
            confidence=confidence,
            entity_count=len(entities),
        )

        return result

    def _preprocess(self, text: str) -> str:
        """Preprocess text for parsing."""
        # Lowercase
        text = text.lower().strip()
        # Remove extra whitespace
        text = re.sub(r"\s+", " ", text)
        # Remove punctuation except hyphens in ticket IDs
        text = re.sub(r"[^\w\s\-@.]", "", text)
        return text

    def _classify_intent(self, text: str) -> tuple[IntentType, float]:
        """Classify the intent of the text."""
        best_intent = IntentType.UNKNOWN
        best_confidence = 0.0

        for intent, patterns in self.INTENT_PATTERNS.items():
            for pattern in patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    # Calculate confidence based on match coverage
                    coverage = len(match.group(0)) / len(text)
                    confidence = min(0.9, 0.5 + coverage * 0.5)

                    if confidence > best_confidence:
                        best_intent = intent
                        best_confidence = confidence

        # Default confidence for unknown
        if best_intent == IntentType.UNKNOWN:
            best_confidence = 0.3

        return best_intent, best_confidence

    def _extract_entities(self, text: str) -> list[Entity]:
        """Extract entities from text."""
        entities = []

        for entity_type, pattern in self.ENTITY_PATTERNS.items():
            for match in re.finditer(pattern, text, re.IGNORECASE):
                value = match.group(1)

                # Normalize values
                if entity_type == "priority":
                    value = self._normalize_priority(value)
                elif entity_type == "status":
                    value = self._normalize_status(value)
                elif entity_type == "ticket_id":
                    value = value.upper()

                entities.append(
                    Entity(
                        entity_type=entity_type,
                        value=value,
                        start_pos=match.start(),
                        end_pos=match.end(),
                    )
                )

        return entities

    def _normalize_priority(self, value: str) -> str:
        """Normalize priority value."""
        mapping = {
            "p0": "critical",
            "p1": "high",
            "p2": "medium",
            "p3": "low",
            "p4": "low",
        }
        return mapping.get(value.lower(), value.lower())

    def _normalize_status(self, value: str) -> str:
        """Normalize status value."""
        value = value.lower().replace(" ", "_")
        mapping = {
            "inprogress": "in_progress",
            "in_progress": "in_progress",
            "todo": "open",
            "closed": "done",
        }
        return mapping.get(value, value)

    async def execute(
        self,
        parsed: ParsedIntent,
        context: ConversationContext | None = None,
    ) -> ActionResult:
        """
        Execute the parsed intent.

        Args:
            parsed: Parsed intent
            context: Conversation context

        Returns:
            Action result
        """
        handler = self._action_handlers.get(parsed.intent)

        if not handler:
            return await self._default_handler(parsed, context)

        try:
            result = await handler(parsed, context)
            return result
        except Exception as e:
            logger.error("action_execution_error", error=str(e))
            return ActionResult(
                success=False,
                message=f"Error executing action: {str(e)}",
            )

    async def _default_handler(
        self,
        parsed: ParsedIntent,
        context: ConversationContext | None,
    ) -> ActionResult:
        """Default handler for unregistered intents."""
        responses = {
            IntentType.HELP: ActionResult(
                success=True,
                message="I can help you with:\n"
                "- Creating tickets: 'create a new ticket'\n"
                "- Searching tickets: 'search for tickets about auth'\n"
                "- Triaging: 'triage PROJ-123'\n"
                "- Dispatching agents: 'dispatch agent for PROJ-123'\n"
                "- Getting metrics: 'show me metrics'\n"
                "Just tell me what you'd like to do!",
                suggestions=[
                    "Create a new bug ticket",
                    "Show my open tickets",
                    "Triage PROJ-123",
                ],
            ),
            IntentType.UNKNOWN: ActionResult(
                success=False,
                message="I'm not sure what you mean. Try 'help' to see what I can do.",
                suggestions=[
                    "help",
                    "list tickets",
                    "show dashboard",
                ],
            ),
        }

        return responses.get(
            parsed.intent,
            ActionResult(
                success=True,
                message=f"Understood: {parsed.intent.value}",
                data={
                    "intent": parsed.intent.value,
                    "entities": [e.model_dump() for e in parsed.entities],
                },
            ),
        )

    def register_handler(
        self,
        intent: IntentType,
        handler: Callable,
    ) -> None:
        """Register an action handler for an intent."""
        self._action_handlers[intent] = handler

    def get_or_create_context(
        self,
        conversation_id: str,
        user_id: str | None = None,
        org_id: str | None = None,
    ) -> ConversationContext:
        """Get or create a conversation context."""
        if conversation_id not in self._contexts:
            self._contexts[conversation_id] = ConversationContext(
                conversation_id=conversation_id,
                user_id=user_id,
                org_id=org_id,
            )
        return self._contexts[conversation_id]

    def update_context(
        self,
        context: ConversationContext,
        parsed: ParsedIntent,
        result: ActionResult,
    ) -> None:
        """Update context after an interaction."""
        # Add to history
        context.history.append(
            {
                "timestamp": datetime.now(UTC).isoformat(),
                "intent": parsed.intent.value,
                "entities": [e.model_dump() for e in parsed.entities],
                "success": result.success,
            }
        )

        # Update current ticket if mentioned
        ticket_entity = next(
            (e for e in parsed.entities if e.entity_type == "ticket_id"),
            None,
        )
        if ticket_entity:
            context.current_ticket = ticket_entity.value

        # Update last intent
        context.last_intent = parsed.intent

        # Keep history limited
        if len(context.history) > 50:
            context.history = context.history[-50:]

    async def generate_response(
        self,
        result: ActionResult,
        context: ConversationContext | None = None,
    ) -> str:
        """Generate a natural language response."""
        response_parts = [result.message]

        if result.suggestions:
            response_parts.append("\nYou might also want to:")
            for suggestion in result.suggestions[:3]:
                response_parts.append(f"  • {suggestion}")

        return "\n".join(response_parts)


# Global NLP processor
nlp = NaturalLanguageProcessor()
