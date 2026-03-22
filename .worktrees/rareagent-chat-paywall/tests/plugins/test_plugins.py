"""
Tests for Plugin Architecture

Comprehensive tests for the plugin system including:
- Plugin registration and lifecycle
- Triage rule plugins
- Codegen template plugins
- Notification plugins
- Action plugins
"""

from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from jiraflow.plugins.base import Plugin, PluginType

# ============================================================================
# BASE PLUGIN TESTS
# ============================================================================


class TestPluginBase:
    """Tests for base Plugin class."""

    def test_plugin_metadata(self):
        """Plugin should provide metadata."""

        class TestPlugin(Plugin):
            name = "test-plugin"
            version = "1.0.0"
            description = "A test plugin"
            author = "Test Author"

        plugin = TestPlugin()
        metadata = plugin.get_metadata()

        assert metadata.name == "test-plugin"
        assert metadata.version == "1.0.0"
        assert metadata.description == "A test plugin"
        assert metadata.author == "Test Author"

    def test_plugin_enable_disable(self):
        """Plugin should support enable/disable."""

        class TestPlugin(Plugin):
            name = "toggle-plugin"
            version = "1.0.0"

        plugin = TestPlugin()
        assert plugin.enabled is True

        plugin.disable()
        assert plugin.enabled is False

        plugin.enable()
        assert plugin.enabled is True

    def test_plugin_configuration(self):
        """Plugin should accept configuration."""

        class TestPlugin(Plugin):
            name = "config-plugin"
            version = "1.0.0"

        plugin = TestPlugin(config={"key": "value"})
        assert plugin.get_config("key") == "value"
        assert plugin.get_config("missing", "default") == "default"

        plugin.configure({"new_key": "new_value"})
        assert plugin.get_config("new_key") == "new_value"

    @pytest.mark.asyncio
    async def test_plugin_lifecycle_hooks(self):
        """Plugin lifecycle hooks should be called."""
        registered = False
        shutdown = False

        class LifecyclePlugin(Plugin):
            name = "lifecycle-plugin"
            version = "1.0.0"

            async def on_register(self):
                nonlocal registered
                registered = True
                await super().on_register()

            async def on_shutdown(self):
                nonlocal shutdown
                shutdown = True
                await super().on_shutdown()

        plugin = LifecyclePlugin()

        await plugin.on_register()
        assert registered is True

        await plugin.on_shutdown()
        assert shutdown is True


# ============================================================================
# TRIAGE RULE PLUGIN TESTS
# ============================================================================


class TestTriageRulePlugins:
    """Tests for triage rule plugins."""

    @pytest.fixture
    def sample_ticket(self):
        from jiraflow.plugins.triage import TicketContext

        return TicketContext(
            id=str(uuid4()),
            external_id="PROJ-123",
            title="Critical security vulnerability in auth module",
            description="SQL injection found in login endpoint",
            source="jira",
            labels=["security", "critical"],
        )

    @pytest.mark.asyncio
    async def test_keyword_triage_rule(self, sample_ticket):
        """KeywordTriageRule should boost priority for matched keywords."""
        from jiraflow.plugins.triage import KeywordTriageRule

        plugin = KeywordTriageRule(
            config={
                "keywords": {
                    "security": {"boost": 30, "tags": ["security"]},
                    "vulnerability": {"boost": 20, "tags": ["vuln"]},
                    "critical": {"boost": 10, "tags": ["urgent"]},
                }
            }
        )

        score = await plugin.score(sample_ticket)

        assert score.priority_boost > 0
        assert "security" in score.tags

    @pytest.mark.asyncio
    async def test_label_triage_rule(self, sample_ticket):
        """LabelTriageRule should boost based on existing labels."""
        from jiraflow.plugins.triage import LabelTriageRule

        plugin = LabelTriageRule(
            config={
                "label_scores": {
                    "security": 40,
                    "critical": 30,
                    "low-priority": -20,
                }
            }
        )

        score = await plugin.score(sample_ticket)

        assert score.priority_boost == 70  # 40 + 30

    @pytest.mark.asyncio
    async def test_size_triage_rule(self, sample_ticket):
        """SizeTriageRule should estimate complexity."""
        from jiraflow.plugins.triage import SizeTriageRule

        plugin = SizeTriageRule()

        # Short description
        score = await plugin.score(sample_ticket)
        assert "needs-detail" in score.tags

        # Long description
        sample_ticket.description = "x" * 3000
        score = await plugin.score(sample_ticket)
        assert "detailed" in score.tags

    @pytest.mark.asyncio
    async def test_custom_triage_rule(self, sample_ticket):
        """Custom triage rules should work correctly."""
        from jiraflow.plugins.triage import TicketContext, TriageRulePlugin, TriageScore

        class CustomRule(TriageRulePlugin):
            name = "custom-rule"
            version = "1.0.0"

            async def score(self, ticket: TicketContext) -> TriageScore:
                if "sql" in ticket.description.lower():
                    return TriageScore(
                        priority_boost=50,
                        tags=["sql-related"],
                        confidence=0.9,
                    )
                return TriageScore()

        plugin = CustomRule()
        score = await plugin.score(sample_ticket)

        assert score.priority_boost == 50
        assert "sql-related" in score.tags

    @pytest.mark.asyncio
    async def test_triage_rule_should_run(self, sample_ticket):
        """should_run should filter tickets."""
        from jiraflow.plugins.triage import TicketContext, TriageRulePlugin, TriageScore

        class FilteredRule(TriageRulePlugin):
            name = "filtered-rule"
            version = "1.0.0"

            async def should_run(self, ticket: TicketContext) -> bool:
                return ticket.source == "github"

            async def score(self, ticket: TicketContext) -> TriageScore:
                return TriageScore(priority_boost=100)

        plugin = FilteredRule()

        # Jira ticket should be skipped
        result = await plugin.process(sample_ticket)
        assert result is None

        # GitHub ticket should be processed
        sample_ticket.source = "github"
        result = await plugin.process(sample_ticket)
        assert result.priority_boost == 100


# ============================================================================
# CODEGEN TEMPLATE PLUGIN TESTS
# ============================================================================


class TestCodegenTemplatePlugins:
    """Tests for code generation template plugins."""

    @pytest.fixture
    def codegen_context(self):
        from jiraflow.plugins.codegen import CodegenContext

        return CodegenContext(
            ticket_id="PROJ-123",
            ticket_title="Add user authentication",
            ticket_description="Implement OAuth2 login flow",
            repo_url="https://github.com/example/repo",
            repo_name="repo",
            language="python",
        )

    @pytest.mark.asyncio
    async def test_python_template_function(self, codegen_context):
        """PythonCodegenTemplate should generate valid function code."""
        from jiraflow.plugins.codegen import PythonCodegenTemplate

        template = PythonCodegenTemplate()

        result = await template.generate_function(
            context=codegen_context,
            function_name="authenticate_user",
            params=["username: str", "password: str"],
            return_type="bool",
        )

        assert "def authenticate_user" in result.content
        assert "username: str" in result.content
        assert "-> bool" in result.content
        assert "PROJ-123" in result.content

    @pytest.mark.asyncio
    async def test_python_template_class(self, codegen_context):
        """PythonCodegenTemplate should generate valid class code."""
        from jiraflow.plugins.codegen import PythonCodegenTemplate

        template = PythonCodegenTemplate()

        result = await template.generate_class(
            context=codegen_context,
            class_name="AuthService",
            base_classes=["BaseService"],
        )

        assert "class AuthService(BaseService)" in result.content
        assert "def __init__" in result.content

    @pytest.mark.asyncio
    async def test_python_template_test(self, codegen_context):
        """PythonCodegenTemplate should generate test code."""
        from jiraflow.plugins.codegen import PythonCodegenTemplate

        template = PythonCodegenTemplate()

        result = await template.generate_test(
            context=codegen_context,
            target_function="authenticate_user",
        )

        assert "import pytest" in result.content
        assert "TestAuthenticateUser" in result.content
        assert "test_authenticate_user" in result.content

    @pytest.mark.asyncio
    async def test_typescript_template(self, codegen_context):
        """TypeScriptCodegenTemplate should generate valid TS code."""
        from jiraflow.plugins.codegen import TypeScriptCodegenTemplate

        codegen_context.language = "typescript"
        template = TypeScriptCodegenTemplate()

        result = await template.generate_function(
            context=codegen_context,
            function_name="authenticateUser",
            params=["username: string", "password: string"],
            return_type="boolean",
        )

        assert "export function authenticateUser" in result.content
        assert ": boolean" in result.content

    def test_template_language_support(self):
        """Templates should correctly report language support."""
        from jiraflow.plugins.codegen import (
            PythonCodegenTemplate,
            TypeScriptCodegenTemplate,
        )

        python_template = PythonCodegenTemplate()
        ts_template = TypeScriptCodegenTemplate()

        assert python_template.supports_language("python")
        assert not python_template.supports_language("typescript")

        assert ts_template.supports_language("typescript")
        assert ts_template.supports_language("javascript")
        assert not ts_template.supports_language("python")


# ============================================================================
# NOTIFICATION PLUGIN TESTS
# ============================================================================


class TestNotificationPlugins:
    """Tests for notification plugins."""

    @pytest.fixture
    def sample_event(self):
        from jiraflow.plugins.notifications import Event

        return Event(
            id=str(uuid4()),
            type="ticket.triaged",
            payload={
                "ticket_id": "PROJ-123",
                "priority": 85,
                "tags": ["security"],
            },
        )

    @pytest.mark.asyncio
    async def test_logging_notification_plugin(self, sample_event):
        """LoggingNotificationPlugin should log events."""
        from jiraflow.plugins.notifications import LoggingNotificationPlugin

        plugin = LoggingNotificationPlugin()

        # Should not raise
        await plugin.on_event(sample_event)

    @pytest.mark.asyncio
    async def test_webhook_notification_plugin(self, sample_event):
        """WebhookNotificationPlugin should send to webhook URL."""
        from jiraflow.plugins.notifications import WebhookNotificationPlugin

        plugin = WebhookNotificationPlugin(
            config={
                "webhook_url": "https://example.com/webhook",
            }
        )

        with patch("httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.raise_for_status = MagicMock()
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )

            await plugin.on_event(sample_event)

            mock_client.return_value.__aenter__.return_value.post.assert_called_once()

    @pytest.mark.asyncio
    async def test_notification_event_filtering(self, sample_event):
        """Notification plugins should filter events correctly."""
        from jiraflow.plugins.notifications import EventTypes, NotificationPlugin

        class SelectivePlugin(NotificationPlugin):
            name = "selective"
            version = "1.0.0"
            subscribed_events = [EventTypes.PR_CREATED, EventTypes.PR_MERGED]

            async def on_event(self, event):
                pass

        plugin = SelectivePlugin()

        # ticket.triaged should be filtered out
        assert await plugin.filter_event(sample_event) is False

        # PR events should pass
        sample_event.type = "pr.created"
        assert await plugin.filter_event(sample_event) is True

    @pytest.mark.asyncio
    async def test_notification_wildcard_subscription(self, sample_event):
        """Wildcard subscription should receive all events."""
        from jiraflow.plugins.notifications import EventTypes, NotificationPlugin

        class AllEventsPlugin(NotificationPlugin):
            name = "all-events"
            version = "1.0.0"
            subscribed_events = [EventTypes.ALL]

            async def on_event(self, event):
                pass

        plugin = AllEventsPlugin()

        assert await plugin.filter_event(sample_event) is True


# ============================================================================
# ACTION PLUGIN TESTS
# ============================================================================


class TestActionPlugins:
    """Tests for action plugins."""

    @pytest.fixture
    def action_context(self):
        from jiraflow.plugins.actions import ActionContext

        return ActionContext(
            ticket_id=str(uuid4()),
            ticket_external_id="PROJ-123",
            ticket_title="Test Ticket",
            organization_id=str(uuid4()),
        )

    @pytest.mark.asyncio
    async def test_log_action(self, action_context):
        """LogAction should log messages."""
        from jiraflow.plugins.actions import LogAction

        action = LogAction()

        result = await action.execute(
            context=action_context,
            parameters={"message": "Test message", "level": "info"},
        )

        assert result.success is True
        assert "logged_message" in result.output

    @pytest.mark.asyncio
    async def test_wait_action(self, action_context):
        """WaitAction should delay execution."""
        from jiraflow.plugins.actions import WaitAction

        action = WaitAction()

        import time

        start = time.time()

        result = await action.execute(
            context=action_context,
            parameters={"seconds": 0.1},
        )

        duration = time.time() - start

        assert result.success is True
        assert duration >= 0.1

    @pytest.mark.asyncio
    async def test_http_request_action(self, action_context):
        """HttpRequestAction should make HTTP requests."""
        from jiraflow.plugins.actions import HttpRequestAction

        action = HttpRequestAction()

        with patch("httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.is_success = True
            mock_response.status_code = 200
            mock_response.headers = {}
            mock_response.text = '{"ok": true}'
            mock_client.return_value.__aenter__.return_value.request = AsyncMock(
                return_value=mock_response
            )

            result = await action.execute(
                context=action_context,
                parameters={
                    "url": "https://api.example.com/endpoint",
                    "method": "GET",
                },
            )

            assert result.success is True
            assert result.output["status_code"] == 200

    @pytest.mark.asyncio
    async def test_conditional_action(self, action_context):
        """ConditionalAction should branch based on conditions."""
        from jiraflow.plugins.actions import ConditionalAction

        action_context.metadata = {"priority": 85}
        action = ConditionalAction()

        result = await action.execute(
            context=action_context,
            parameters={
                "condition": {
                    "field": "priority",
                    "operator": "gte",
                    "value": 80,
                },
                "true_actions": ["notify_team"],
                "false_actions": ["log_only"],
            },
        )

        assert result.success is True
        assert result.output["condition_result"] is True
        assert "notify_team" in result.next_actions

    @pytest.mark.asyncio
    async def test_action_validation(self, action_context):
        """Action should validate parameters."""
        from jiraflow.plugins.actions import ActionPlugin, ActionResult

        class ValidatedAction(ActionPlugin):
            name = "validated"
            version = "1.0.0"
            action_id = "test.validated"

            async def validate_parameters(self, parameters):
                errors = []
                if "required_field" not in parameters:
                    errors.append("required_field is required")
                return errors

            async def execute(self, context, parameters):
                return ActionResult(success=True)

        action = ValidatedAction()

        # Missing required field
        result = await action.process(action_context, {})
        assert result.success is False
        assert "required_field" in result.error

        # With required field
        result = await action.process(action_context, {"required_field": "value"})
        assert result.success is True


# ============================================================================
# PLUGIN REGISTRY TESTS
# ============================================================================


class TestPluginRegistry:
    """Tests for plugin registry."""

    @pytest.fixture
    def registry(self):
        from jiraflow.plugins.registry import PluginRegistry

        return PluginRegistry()

    @pytest.mark.asyncio
    async def test_register_plugin(self, registry):
        """Should register a plugin."""
        from jiraflow.plugins.triage import KeywordTriageRule

        plugin = KeywordTriageRule()
        result = await registry.register(plugin)

        assert result is True
        assert registry.get("keyword-triage") is not None

    @pytest.mark.asyncio
    async def test_register_duplicate(self, registry):
        """Should not register duplicate plugins."""
        from jiraflow.plugins.triage import KeywordTriageRule

        plugin = KeywordTriageRule()
        await registry.register(plugin)
        result = await registry.register(plugin)

        assert result is False

    @pytest.mark.asyncio
    async def test_unregister_plugin(self, registry):
        """Should unregister a plugin."""
        from jiraflow.plugins.triage import KeywordTriageRule

        plugin = KeywordTriageRule()
        await registry.register(plugin)

        result = await registry.unregister("keyword-triage")
        assert result is True
        assert registry.get("keyword-triage") is None

    @pytest.mark.asyncio
    async def test_get_by_type(self, registry):
        """Should get plugins by type."""
        from jiraflow.plugins.actions import LogAction
        from jiraflow.plugins.triage import KeywordTriageRule

        await registry.register(KeywordTriageRule())
        await registry.register(LogAction())

        triage_plugins = registry.get_by_type(PluginType.TRIAGE_RULE)
        action_plugins = registry.get_by_type(PluginType.ACTION)

        assert len(triage_plugins) == 1
        assert len(action_plugins) == 1

    @pytest.mark.asyncio
    async def test_registry_shutdown(self, registry):
        """Should shutdown all plugins on registry shutdown."""
        from jiraflow.plugins.triage import KeywordTriageRule

        plugin = KeywordTriageRule()
        await registry.register(plugin)

        await registry.shutdown()

        assert registry.count() == 0


# ============================================================================
# EVENT EMISSION TESTS
# ============================================================================


class TestEventEmission:
    """Tests for event emission."""

    @pytest.mark.asyncio
    async def test_emit_event(self):
        """emit_event should notify all subscribed plugins."""
        from jiraflow.plugins.notifications import Event, NotificationPlugin
        from jiraflow.plugins.registry import emit_event, get_registry

        events_received = []

        class TestNotifier(NotificationPlugin):
            name = "test-notifier"
            version = "1.0.0"

            async def on_event(self, event: Event):
                events_received.append(event)

        registry = get_registry()
        plugin = TestNotifier()
        await registry.register(plugin)

        try:
            count = await emit_event(
                "ticket.created",
                {"ticket_id": "123", "title": "Test"},
            )

            assert count >= 1
            assert len(events_received) >= 1
            assert events_received[-1].type == "ticket.created"
        finally:
            await registry.unregister("test-notifier")
