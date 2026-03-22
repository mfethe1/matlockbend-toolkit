"""
Agent conversation memory with token-aware history management.

Provides sliding window memory for LLM agents that:
- Tracks conversation history
- Manages token budget
- Supports tool call recording
- Enables context compression
"""

from collections import deque
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any

import structlog

logger = structlog.get_logger()


class MessageRole(str, Enum):
    """Message roles in conversation."""

    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


@dataclass
class Message:
    """A single message in conversation history."""

    role: MessageRole
    content: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    token_count: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert to API-compatible dict."""
        return {
            "role": self.role.value,
            "content": self.content,
        }


@dataclass
class ToolCall:
    """Record of a tool invocation."""

    tool_name: str
    arguments: dict[str, Any]
    result: Any
    timestamp: datetime = field(default_factory=datetime.utcnow)
    duration_ms: float = 0
    success: bool = True
    error: str | None = None

    def to_message(self) -> Message:
        """Convert to assistant message format."""
        content = f"Called {self.tool_name}({self.arguments})"
        if self.success:
            content += f" -> {self.result}"
        else:
            content += f" -> Error: {self.error}"
        return Message(
            role=MessageRole.TOOL,
            content=content,
            metadata={"tool_name": self.tool_name, "success": self.success},
        )


class TokenCounter:
    """
    Approximate token counter for text.

    Uses character-based estimation (4 chars ~= 1 token).
    For production, use tiktoken for accurate counts.
    """

    CHARS_PER_TOKEN = 4

    @classmethod
    def count(cls, text: str) -> int:
        """Count approximate tokens in text."""
        return len(text) // cls.CHARS_PER_TOKEN + 1

    @classmethod
    def count_message(cls, message: Message) -> int:
        """Count tokens in a message (with overhead)."""
        # Base overhead for message structure
        overhead = 4
        return cls.count(message.content) + overhead


class ConversationMemory:
    """
    Token-aware conversation memory for LLM agents.

    Features:
    - Sliding window with max messages
    - Token budget enforcement
    - Automatic eviction of old messages
    - Tool call tracking
    - Summary generation for compressed context
    """

    def __init__(
        self,
        max_tokens: int = 4000,
        max_messages: int = 50,
        system_prompt: str | None = None,
    ):
        """
        Initialize conversation memory.

        Args:
            max_tokens: Maximum token budget for history
            max_messages: Maximum messages to retain
            system_prompt: Optional system prompt (always retained)
        """
        self.max_tokens = max_tokens
        self.max_messages = max_messages
        self._messages: deque[Message] = deque(maxlen=max_messages)
        self._tool_calls: list[ToolCall] = []
        self._total_tokens = 0
        self._system_prompt: Message | None = None

        if system_prompt:
            self._system_prompt = Message(
                role=MessageRole.SYSTEM,
                content=system_prompt,
                token_count=TokenCounter.count(system_prompt),
            )

    @property
    def total_tokens(self) -> int:
        """Current total token count."""
        base = self._system_prompt.token_count if self._system_prompt else 0
        return base + sum(m.token_count for m in self._messages)

    @property
    def message_count(self) -> int:
        """Number of messages in history."""
        return len(self._messages)

    def add_message(self, role: MessageRole, content: str) -> Message:
        """
        Add a message to history.

        Automatically evicts old messages if token budget exceeded.
        """
        token_count = TokenCounter.count(content)
        message = Message(
            role=role,
            content=content,
            token_count=token_count,
        )

        # Evict old messages if needed
        self._evict_if_needed(token_count)

        self._messages.append(message)

        logger.debug(
            "memory_message_added",
            role=role.value,
            tokens=token_count,
            total_tokens=self.total_tokens,
        )

        return message

    def add_user_message(self, content: str) -> Message:
        """Add a user message."""
        return self.add_message(MessageRole.USER, content)

    def add_assistant_message(self, content: str) -> Message:
        """Add an assistant message."""
        return self.add_message(MessageRole.ASSISTANT, content)

    def add_tool_result(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        result: Any,
        duration_ms: float = 0,
        success: bool = True,
        error: str | None = None,
    ) -> ToolCall:
        """
        Record a tool invocation.

        Adds to both tool history and message history.
        """
        tool_call = ToolCall(
            tool_name=tool_name,
            arguments=arguments,
            result=result,
            duration_ms=duration_ms,
            success=success,
            error=error,
        )

        self._tool_calls.append(tool_call)

        # Also add as message for context
        message = tool_call.to_message()
        message.token_count = TokenCounter.count_message(message)
        self._evict_if_needed(message.token_count)
        self._messages.append(message)

        return tool_call

    def get_messages(self) -> list[dict[str, Any]]:
        """
        Get messages in API-compatible format.

        Returns list with system prompt (if any) followed by history.
        """
        messages = []

        if self._system_prompt:
            messages.append(self._system_prompt.to_dict())

        messages.extend(m.to_dict() for m in self._messages)

        return messages

    def get_recent_messages(self, count: int = 10) -> list[Message]:
        """Get the most recent N messages."""
        return list(self._messages)[-count:]

    def get_tool_calls(self) -> list[ToolCall]:
        """Get all recorded tool calls."""
        return self._tool_calls.copy()

    def get_recent_tool_calls(self, count: int = 5) -> list[ToolCall]:
        """Get the most recent N tool calls."""
        return self._tool_calls[-count:]

    def clear(self) -> None:
        """Clear all history (keeps system prompt)."""
        self._messages.clear()
        self._tool_calls.clear()
        logger.info("memory_cleared")

    def summarize(self) -> str:
        """
        Generate a summary of the conversation.

        Useful for compressing context when approaching token limits.
        """
        if not self._messages:
            return "No conversation history."

        # Count message types
        user_count = sum(1 for m in self._messages if m.role == MessageRole.USER)
        assistant_count = sum(1 for m in self._messages if m.role == MessageRole.ASSISTANT)
        tool_count = len(self._tool_calls)

        # Get key topics from recent messages
        recent = list(self._messages)[-5:]
        topics = []
        for m in recent:
            if m.role == MessageRole.USER:
                # Extract first sentence as topic hint
                first_sentence = m.content.split(".")[0][:100]
                topics.append(first_sentence)

        summary = f"Conversation with {user_count} user messages, {assistant_count} assistant responses, and {tool_count} tool calls."
        if topics:
            summary += f" Recent topics: {'; '.join(topics)}"

        return summary

    def compress(self, target_tokens: int | None = None) -> str:
        """
        Compress history to fit within token budget.

        Returns summary of removed messages.
        """
        target = target_tokens or (self.max_tokens // 2)
        removed_count = 0

        while self.total_tokens > target and self._messages:
            self._messages.popleft()
            removed_count += 1

        if removed_count > 0:
            logger.info(
                "memory_compressed",
                removed_messages=removed_count,
                remaining_tokens=self.total_tokens,
            )

        return f"Compressed {removed_count} messages to fit token budget."

    def _evict_if_needed(self, incoming_tokens: int) -> None:
        """Evict old messages if adding incoming would exceed budget."""
        system_tokens = self._system_prompt.token_count if self._system_prompt else 0
        available = self.max_tokens - system_tokens - incoming_tokens

        while self._messages and self.total_tokens > available:
            evicted = self._messages.popleft()
            logger.debug(
                "memory_evicted",
                role=evicted.role.value,
                tokens=evicted.token_count,
            )


class SlidingWindowMemory(ConversationMemory):
    """
    Sliding window memory with importance weighting.

    Keeps recent messages plus important older ones based on:
    - User questions (high importance)
    - Tool results (medium importance)
    - Assistant responses (can be regenerated)
    """

    def __init__(
        self,
        max_tokens: int = 4000,
        max_messages: int = 50,
        important_message_count: int = 5,
        system_prompt: str | None = None,
    ):
        super().__init__(max_tokens, max_messages, system_prompt)
        self.important_message_count = important_message_count
        self._important_messages: list[Message] = []

    def add_message(self, role: MessageRole, content: str) -> Message:
        """Add message and track importance."""
        message = super().add_message(role, content)

        # User messages are important
        if role == MessageRole.USER:
            self._important_messages.append(message)
            # Keep only the most important
            if len(self._important_messages) > self.important_message_count:
                self._important_messages.pop(0)

        return message

    def get_messages(self) -> list[dict[str, Any]]:
        """
        Get messages with important ones preserved.

        Returns system prompt + important messages + recent messages.
        """
        messages = []

        if self._system_prompt:
            messages.append(self._system_prompt.to_dict())

        # Add important messages not in recent
        recent_set = {id(m) for m in self._messages}
        for important in self._important_messages:
            if id(important) not in recent_set:
                messages.append(important.to_dict())

        # Add recent messages
        messages.extend(m.to_dict() for m in self._messages)

        return messages


class StructuredMemory:
    """
    Structured memory for complex agent tasks.

    Organizes memory into:
    - Short-term: Recent conversation
    - Working: Current task context
    - Long-term: Persistent facts/learnings
    """

    def __init__(
        self,
        short_term_tokens: int = 2000,
        working_tokens: int = 1000,
    ):
        self.short_term = ConversationMemory(max_tokens=short_term_tokens)
        self.working: dict[str, Any] = {}
        self.long_term: dict[str, str] = {}

    def set_task(self, task_id: str, description: str) -> None:
        """Set the current working task."""
        self.working["task_id"] = task_id
        self.working["description"] = description
        self.working["started_at"] = datetime.now(UTC)

    def add_fact(self, key: str, value: str) -> None:
        """Add a persistent fact to long-term memory."""
        self.long_term[key] = value

    def get_context(self) -> dict[str, Any]:
        """Get full context for agent."""
        return {
            "conversation": self.short_term.get_messages(),
            "working_task": self.working,
            "facts": self.long_term,
        }

    def to_prompt_context(self) -> str:
        """Convert to string context for prompt."""
        parts = []

        if self.working:
            parts.append(f"Current task: {self.working.get('description', 'None')}")

        if self.long_term:
            facts = "\n".join(f"- {k}: {v}" for k, v in self.long_term.items())
            parts.append(f"Known facts:\n{facts}")

        return "\n\n".join(parts)
