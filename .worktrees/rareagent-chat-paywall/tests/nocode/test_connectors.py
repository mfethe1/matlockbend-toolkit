# SPDX-License-Identifier: MIT
"""Tests for integration connectors."""

import pytest

from jiraflow.nocode.connectors import (
    AuthType,
    Connector,
    ConnectorAction,
    ConnectorCategory,
    ConnectorConfig,
    ConnectorField,
    ConnectorRegistry,
    ConnectorTrigger,
    FieldType,
)


class TestConnectorField:
    """Tests for ConnectorField."""

    def test_create_simple_field(self):
        """Test creating a simple field."""
        field = ConnectorField(
            name="api_key",
            label="API Key",
            type=FieldType.PASSWORD,
            description="Your API key",
        )

        assert field.name == "api_key"
        assert field.type == FieldType.PASSWORD
        assert field.required is True

    def test_field_with_options(self):
        """Test field with select options."""
        field = ConnectorField(
            name="method",
            label="HTTP Method",
            type=FieldType.SELECT,
            options=[
                {"value": "GET", "label": "GET"},
                {"value": "POST", "label": "POST"},
            ],
        )

        assert len(field.options) == 2

    def test_field_to_dict(self):
        """Test field serialization."""
        field = ConnectorField(
            name="url",
            label="URL",
            type=FieldType.URL,
            placeholder="https://example.com",
            required=True,
        )

        data = field.to_dict()

        assert data["name"] == "url"
        assert data["type"] == "url"
        assert data["placeholder"] == "https://example.com"


class TestConnectorAction:
    """Tests for ConnectorAction."""

    def test_create_action(self):
        """Test creating a connector action."""
        action = ConnectorAction(
            name="create_issue",
            label="Create Issue",
            description="Create a new issue",
            inputs=[
                ConnectorField(name="summary", label="Summary", type=FieldType.STRING),
                ConnectorField(
                    name="description",
                    label="Description",
                    type=FieldType.STRING,
                    required=False,
                ),
            ],
            outputs=[
                {"name": "issue_key", "type": "string"},
                {"name": "issue_url", "type": "url"},
            ],
        )

        assert action.name == "create_issue"
        assert len(action.inputs) == 2
        assert len(action.outputs) == 2

    def test_action_to_dict(self):
        """Test action serialization."""
        action = ConnectorAction(
            name="send_message",
            label="Send Message",
            description="Send a message",
            inputs=[],
            outputs=[{"name": "success", "type": "boolean"}],
            category="messaging",
        )

        data = action.to_dict()

        assert data["name"] == "send_message"
        assert data["category"] == "messaging"


class TestConnectorTrigger:
    """Tests for ConnectorTrigger."""

    def test_create_webhook_trigger(self):
        """Test creating a webhook trigger."""
        trigger = ConnectorTrigger(
            name="issue_created",
            label="Issue Created",
            description="Triggered when an issue is created",
            outputs=[{"name": "issue", "type": "object"}],
            webhook_path="/webhooks/jira/issue-created",
        )

        assert trigger.name == "issue_created"
        assert trigger.webhook_path is not None

    def test_create_polling_trigger(self):
        """Test creating a polling trigger."""
        trigger = ConnectorTrigger(
            name="new_items",
            label="New Items",
            description="Check for new items",
            outputs=[{"name": "items", "type": "array"}],
            polling_interval=300,
        )

        assert trigger.polling_interval == 300


class TestConnector:
    """Tests for Connector."""

    def test_create_connector(self):
        """Test creating a connector."""
        connector = Connector(
            id="test-connector",
            name="Test Connector",
            description="A test connector",
            category=ConnectorCategory.CUSTOM,
            icon="test",
            color="#000000",
            auth_type=AuthType.API_KEY,
            auth_fields=[ConnectorField(name="api_key", label="API Key", type=FieldType.PASSWORD)],
        )

        assert connector.id == "test-connector"
        assert connector.auth_type == AuthType.API_KEY
        assert connector.is_enabled is True

    def test_get_action(self):
        """Test getting an action by name."""
        connector = Connector(
            id="test",
            name="Test",
            description="",
            category=ConnectorCategory.CUSTOM,
            icon="",
            color="",
            actions=[
                ConnectorAction(
                    name="action1",
                    label="Action 1",
                    description="",
                    inputs=[],
                    outputs=[],
                ),
                ConnectorAction(
                    name="action2",
                    label="Action 2",
                    description="",
                    inputs=[],
                    outputs=[],
                ),
            ],
        )

        action = connector.get_action("action1")

        assert action is not None
        assert action.name == "action1"

    def test_get_nonexistent_action(self):
        """Test getting a nonexistent action."""
        connector = Connector(
            id="test",
            name="Test",
            description="",
            category=ConnectorCategory.CUSTOM,
            icon="",
            color="",
        )

        action = connector.get_action("nonexistent")

        assert action is None

    def test_get_trigger(self):
        """Test getting a trigger by name."""
        connector = Connector(
            id="test",
            name="Test",
            description="",
            category=ConnectorCategory.CUSTOM,
            icon="",
            color="",
            triggers=[
                ConnectorTrigger(
                    name="trigger1",
                    label="Trigger 1",
                    description="",
                    outputs=[],
                )
            ],
        )

        trigger = connector.get_trigger("trigger1")

        assert trigger is not None

    def test_connector_to_dict(self):
        """Test connector serialization."""
        connector = Connector(
            id="test",
            name="Test Connector",
            description="Description",
            category=ConnectorCategory.VERSION_CONTROL,
            icon="git",
            color="#24292e",
            is_beta=True,
            version="2.0.0",
        )

        data = connector.to_dict()

        assert data["id"] == "test"
        assert data["category"] == "version_control"
        assert data["isBeta"] is True
        assert data["version"] == "2.0.0"


class TestConnectorConfig:
    """Tests for ConnectorConfig."""

    def test_create_config(self):
        """Test creating a connector configuration."""
        config = ConnectorConfig(
            id="config-1",
            connector_id="jira",
            name="My Jira",
            auth_config={"email": "user@example.com", "api_token": "secret"},
            settings={"base_url": "https://company.atlassian.net"},
        )

        assert config.id == "config-1"
        assert config.connector_id == "jira"
        assert config.connected is False

    def test_config_to_dict_excludes_auth(self):
        """Test config serialization excludes sensitive auth data."""
        config = ConnectorConfig(
            id="config-1",
            connector_id="jira",
            name="My Jira",
            auth_config={"api_token": "super-secret"},
            settings={"base_url": "https://example.com"},
            connected=True,
        )

        data = config.to_dict()

        assert "auth_config" not in data
        assert "authConfig" not in data
        assert data["settings"]["base_url"] == "https://example.com"


class TestConnectorRegistry:
    """Tests for ConnectorRegistry."""

    def test_builtin_connectors_loaded(self):
        """Test that built-in connectors are loaded."""
        registry = ConnectorRegistry()

        connectors = registry.list()

        assert len(connectors) > 0
        ids = [c.id for c in connectors]
        assert "jira" in ids
        assert "github" in ids
        assert "slack" in ids

    def test_get_connector(self):
        """Test getting a connector by ID."""
        registry = ConnectorRegistry()

        connector = registry.get("jira")

        assert connector is not None
        assert connector.name == "Jira"

    def test_get_nonexistent_connector(self):
        """Test getting a nonexistent connector."""
        registry = ConnectorRegistry()

        connector = registry.get("nonexistent")

        assert connector is None

    def test_list_by_category(self):
        """Test filtering connectors by category."""
        registry = ConnectorRegistry()

        pm_connectors = registry.list(category=ConnectorCategory.PROJECT_MANAGEMENT)
        vc_connectors = registry.list(category=ConnectorCategory.VERSION_CONTROL)

        assert all(c.category == ConnectorCategory.PROJECT_MANAGEMENT for c in pm_connectors)
        assert all(c.category == ConnectorCategory.VERSION_CONTROL for c in vc_connectors)

    def test_search_connectors(self):
        """Test searching connectors."""
        registry = ConnectorRegistry()

        results = registry.list(search="github")

        assert len(results) > 0
        assert any("github" in c.name.lower() for c in results)

    def test_list_excludes_disabled(self):
        """Test that list excludes disabled connectors."""
        registry = ConnectorRegistry()

        # Disable a connector
        connector = registry.get("slack")
        connector.is_enabled = False

        connectors = registry.list()

        assert "slack" not in [c.id for c in connectors]

        # Re-enable
        connector.is_enabled = True

    def test_get_categories(self):
        """Test getting categories with counts."""
        registry = ConnectorRegistry()

        categories = registry.get_categories()

        assert len(categories) > 0
        assert all("category" in c for c in categories)
        assert all("count" in c for c in categories)
        # Only includes categories with connectors
        assert all(c["count"] > 0 for c in categories)

    def test_register_custom_connector(self):
        """Test registering a custom connector."""
        registry = ConnectorRegistry()

        custom = Connector(
            id="custom-api",
            name="Custom API",
            description="A custom API connector",
            category=ConnectorCategory.CUSTOM,
            icon="api",
            color="#6366f1",
        )
        registry.register(custom)

        assert registry.get("custom-api") is not None

    def test_create_config(self):
        """Test creating a connector configuration."""
        registry = ConnectorRegistry()

        config = registry.create_config(
            connector_id="jira",
            name="Production Jira",
            auth_config={"email": "admin@example.com", "api_token": "token"},
            settings={"base_url": "https://prod.atlassian.net"},
            created_by="admin",
        )

        assert config.id is not None
        assert config.connector_id == "jira"
        assert config.created_by == "admin"

    def test_get_config(self):
        """Test getting a configuration by ID."""
        registry = ConnectorRegistry()

        created = registry.create_config(
            connector_id="github",
            name="My GitHub",
            auth_config={"token": "ghp_xxx"},
            settings={},
        )

        retrieved = registry.get_config(created.id)

        assert retrieved is not None
        assert retrieved.name == "My GitHub"

    def test_list_configs(self):
        """Test listing configurations."""
        registry = ConnectorRegistry()

        registry.create_config("jira", "Jira 1", {}, {})
        registry.create_config("jira", "Jira 2", {}, {})
        registry.create_config("github", "GitHub 1", {}, {})

        all_configs = registry.list_configs()
        jira_configs = registry.list_configs(connector_id="jira")

        assert len(all_configs) >= 3
        assert all(c.connector_id == "jira" for c in jira_configs)

    def test_update_config(self):
        """Test updating a configuration."""
        registry = ConnectorRegistry()

        config = registry.create_config(
            connector_id="slack",
            name="Slack",
            auth_config={"token": "old-token"},
            settings={"channel": "#old"},
        )

        updated = registry.update_config(
            config.id,
            settings={"channel": "#new"},
            auth_config={"token": "new-token"},
        )

        assert updated is not None
        assert updated.settings["channel"] == "#new"
        assert updated.auth_config["token"] == "new-token"

    def test_update_nonexistent_config(self):
        """Test updating a nonexistent configuration."""
        registry = ConnectorRegistry()

        result = registry.update_config("nonexistent", settings={})

        assert result is None

    def test_delete_config(self):
        """Test deleting a configuration."""
        registry = ConnectorRegistry()

        config = registry.create_config(
            connector_id="openai",
            name="OpenAI",
            auth_config={},
            settings={},
        )

        deleted = registry.delete_config(config.id)

        assert deleted is True
        assert registry.get_config(config.id) is None

    def test_delete_nonexistent_config(self):
        """Test deleting a nonexistent configuration."""
        registry = ConnectorRegistry()

        deleted = registry.delete_config("nonexistent")

        assert deleted is False

    @pytest.mark.asyncio
    async def test_test_connection_fails_when_required_fields_missing(self):
        """test_connection should fail when required auth/settings are missing."""
        registry = ConnectorRegistry()

        config = registry.create_config(
            connector_id="jira",
            name="Jira",
            auth_config={},
            settings={},
        )

        ok, err = await registry.test_connection(config.id)

        assert ok is False
        assert err is not None
        assert "Missing required auth field" in err
        assert "Missing required setting" in err

    @pytest.mark.asyncio
    async def test_test_connection_passes_with_valid_required_fields(self):
        """test_connection should pass when required auth/settings are present."""
        registry = ConnectorRegistry()

        config = registry.create_config(
            connector_id="jira",
            name="Jira",
            auth_config={"email": "test@example.com", "api_token": "token"},
            settings={"base_url": "https://example.atlassian.net"},
        )

        ok, err = await registry.test_connection(config.id)

        assert ok is True
        assert err is None


class TestBuiltinConnectors:
    """Tests for built-in connector definitions."""

    def test_jira_connector(self):
        """Test Jira connector definition."""
        registry = ConnectorRegistry()
        jira = registry.get("jira")

        assert jira is not None
        assert jira.auth_type == AuthType.BASIC_AUTH
        assert len(jira.auth_fields) == 2
        assert len(jira.actions) > 0
        assert len(jira.triggers) > 0

        # Check actions
        action_names = [a.name for a in jira.actions]
        assert "create_issue" in action_names
        assert "update_issue" in action_names

    def test_github_connector(self):
        """Test GitHub connector definition."""
        registry = ConnectorRegistry()
        github = registry.get("github")

        assert github is not None
        assert github.auth_type == AuthType.BEARER_TOKEN
        assert github.category == ConnectorCategory.VERSION_CONTROL

        action_names = [a.name for a in github.actions]
        assert "create_pr" in action_names

    def test_slack_connector(self):
        """Test Slack connector definition."""
        registry = ConnectorRegistry()
        slack = registry.get("slack")

        assert slack is not None
        assert slack.auth_type == AuthType.OAUTH2
        assert slack.category == ConnectorCategory.COMMUNICATION

        action_names = [a.name for a in slack.actions]
        assert "send_message" in action_names

    def test_openai_connector(self):
        """Test OpenAI connector definition."""
        registry = ConnectorRegistry()
        openai = registry.get("openai")

        assert openai is not None
        assert openai.category == ConnectorCategory.AI_ML

        action_names = [a.name for a in openai.actions]
        assert "chat_completion" in action_names

    def test_webhook_connector(self):
        """Test generic webhook connector."""
        registry = ConnectorRegistry()
        webhook = registry.get("webhook")

        assert webhook is not None
        assert webhook.auth_type == AuthType.CUSTOM_HEADER

        action_names = [a.name for a in webhook.actions]
        assert "http_request" in action_names


class TestAuthType:
    """Tests for AuthType enum."""

    def test_auth_types(self):
        """Test all auth types exist."""
        expected = [
            "NONE",
            "API_KEY",
            "BEARER_TOKEN",
            "BASIC_AUTH",
            "OAUTH2",
            "OAUTH2_CLIENT_CREDENTIALS",
        ]
        for auth in expected:
            assert hasattr(AuthType, auth)


class TestConnectorCategory:
    """Tests for ConnectorCategory enum."""

    def test_categories(self):
        """Test all categories exist."""
        expected = [
            "PROJECT_MANAGEMENT",
            "VERSION_CONTROL",
            "CI_CD",
            "COMMUNICATION",
            "AI_ML",
            "CUSTOM",
        ]
        for cat in expected:
            assert hasattr(ConnectorCategory, cat)
