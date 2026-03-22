"""Tests for agent conversation memory."""

import pytest

from jiraflow.agents.memory import (
    ConversationMemory,
    Message,
    MessageRole,
    SlidingWindowMemory,
    StructuredMemory,
    TokenCounter,
    ToolCall,
)


class TestTokenCounter:
    """Tests for token counting."""

    def test_count_empty_string(self):
        """Empty string should have minimal tokens."""
        count = TokenCounter.count("")
        assert count == 1  # Minimum 1 token

    def test_count_short_text(self):
        """Short text should count correctly."""
        # "hello" = 5 chars = ~1-2 tokens
        count = TokenCounter.count("hello")
        assert count >= 1
        assert count <= 3

    def test_count_longer_text(self):
        """Longer text should scale linearly."""
        short = TokenCounter.count("hello")
        long = TokenCounter.count("hello " * 100)
        assert long > short * 50  # Should scale roughly linearly

    def test_count_message_adds_overhead(self):
        """Message counting should include overhead."""
        text = "hello world"
        text_tokens = TokenCounter.count(text)

        message = Message(role=MessageRole.USER, content=text)
        message_tokens = TokenCounter.count_message(message)

        assert message_tokens > text_tokens  # Should include overhead


class TestMessage:
    """Tests for Message dataclass."""

    def test_message_creation(self):
        """Message should be created with required fields."""
        msg = Message(role=MessageRole.USER, content="Hello")

        assert msg.role == MessageRole.USER
        assert msg.content == "Hello"
        assert msg.timestamp is not None

    def test_message_to_dict(self):
        """Message should convert to API format."""
        msg = Message(role=MessageRole.ASSISTANT, content="Hi there")
        d = msg.to_dict()

        assert d["role"] == "assistant"
        assert d["content"] == "Hi there"


class TestToolCall:
    """Tests for ToolCall dataclass."""

    def test_tool_call_creation(self):
        """ToolCall should capture execution details."""
        call = ToolCall(
            tool_name="search_jira",
            arguments={"query": "open bugs"},
            result={"count": 5},
            duration_ms=150.5,
            success=True,
        )

        assert call.tool_name == "search_jira"
        assert call.arguments["query"] == "open bugs"
        assert call.success is True

    def test_tool_call_to_message(self):
        """ToolCall should convert to message format."""
        call = ToolCall(
            tool_name="get_ticket",
            arguments={"id": "PROJ-123"},
            result={"status": "open"},
            success=True,
        )

        msg = call.to_message()
        assert msg.role == MessageRole.TOOL
        assert "get_ticket" in msg.content


class TestConversationMemory:
    """Tests for ConversationMemory."""

    @pytest.fixture
    def memory(self):
        """Create memory fixture."""
        return ConversationMemory(max_tokens=1000, max_messages=10)

    def test_add_message(self, memory):
        """Should add messages to history."""
        memory.add_user_message("Hello")
        memory.add_assistant_message("Hi there")

        assert memory.message_count == 2

    def test_token_tracking(self, memory):
        """Should track total tokens."""
        initial_tokens = memory.total_tokens
        memory.add_user_message("This is a test message")

        assert memory.total_tokens > initial_tokens

    def test_eviction_on_limit(self):
        """Should evict old messages when limit reached."""
        # Small token budget
        memory = ConversationMemory(max_tokens=100, max_messages=50)

        # Add many messages
        for i in range(20):
            memory.add_user_message(f"Message {i} with some content")

        # Should have evicted some
        assert memory.message_count < 20
        assert memory.total_tokens <= 100

    def test_message_limit(self):
        """Should respect max messages."""
        memory = ConversationMemory(max_tokens=10000, max_messages=5)

        for i in range(10):
            memory.add_user_message(f"Message {i}")

        assert memory.message_count <= 5

    def test_get_messages_format(self, memory):
        """Should return API-compatible format."""
        memory.add_user_message("Test")
        memory.add_assistant_message("Response")

        messages = memory.get_messages()

        assert isinstance(messages, list)
        assert all("role" in m and "content" in m for m in messages)

    def test_system_prompt_retained(self):
        """System prompt should always be retained."""
        memory = ConversationMemory(max_tokens=100, system_prompt="You are a helpful assistant.")

        # Add messages to trigger eviction
        for i in range(20):
            memory.add_user_message(f"Message {i}")

        messages = memory.get_messages()

        # System prompt should be first
        assert messages[0]["role"] == "system"
        assert "helpful assistant" in messages[0]["content"]

    def test_add_tool_result(self, memory):
        """Should record tool invocations."""
        call = memory.add_tool_result(
            tool_name="search",
            arguments={"q": "test"},
            result=["item1", "item2"],
            success=True,
        )

        assert call.tool_name == "search"
        assert memory.message_count == 1  # Tool result added as message

    def test_get_recent_messages(self, memory):
        """Should return most recent messages."""
        for i in range(10):
            memory.add_user_message(f"Message {i}")

        recent = memory.get_recent_messages(3)
        assert len(recent) == 3

    def test_clear(self, memory):
        """Should clear all history."""
        memory.add_user_message("Test")
        memory.clear()

        assert memory.message_count == 0

    def test_summarize(self, memory):
        """Should generate summary."""
        memory.add_user_message("Fix the login bug")
        memory.add_assistant_message("I'll investigate")

        summary = memory.summarize()
        assert "user" in summary.lower() or "message" in summary.lower()

    def test_compress(self):
        """Should compress history to target tokens."""
        memory = ConversationMemory(max_tokens=10000)

        # Add many messages with longer content to exceed target
        for i in range(50):
            memory.add_user_message(f"Message {i} with a lot of content to use tokens " * 5)

        initial_count = memory.message_count
        initial_tokens = memory.total_tokens
        memory.compress(target_tokens=100)

        # Should have removed messages to fit target
        assert memory.total_tokens <= initial_tokens
        assert memory.total_tokens <= 100


class TestSlidingWindowMemory:
    """Tests for SlidingWindowMemory with importance weighting."""

    @pytest.fixture
    def memory(self):
        """Create sliding window memory."""
        return SlidingWindowMemory(
            max_tokens=500,
            max_messages=10,
            important_message_count=3,
        )

    def test_important_messages_retained(self, memory):
        """Important (user) messages should be retained."""
        # Add user messages (important)
        memory.add_user_message("Important question 1")
        memory.add_user_message("Important question 2")

        # Add many assistant messages to trigger eviction
        for i in range(20):
            memory.add_assistant_message(f"Response {i}")

        messages = memory.get_messages()
        message_contents = [m["content"] for m in messages]

        # User messages should still be present
        assert any("Important" in c for c in message_contents)


class TestStructuredMemory:
    """Tests for StructuredMemory with short/working/long-term."""

    @pytest.fixture
    def memory(self):
        """Create structured memory."""
        return StructuredMemory()

    def test_set_task(self, memory):
        """Should set working task."""
        memory.set_task("task-123", "Fix login bug")

        context = memory.get_context()
        assert context["working_task"]["task_id"] == "task-123"

    def test_add_fact(self, memory):
        """Should store persistent facts."""
        memory.add_fact("user_timezone", "UTC")
        memory.add_fact("preferred_language", "Python")

        context = memory.get_context()
        assert context["facts"]["user_timezone"] == "UTC"

    def test_to_prompt_context(self, memory):
        """Should generate prompt context string."""
        memory.set_task("t1", "Implement feature X")
        memory.add_fact("api_version", "v2")

        context_str = memory.to_prompt_context()

        assert "feature X" in context_str
        assert "api_version" in context_str
