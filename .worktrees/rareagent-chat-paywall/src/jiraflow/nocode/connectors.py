# SPDX-License-Identifier: MIT
"""
Integration Connectors

Visual configuration for external service integrations.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any
from urllib.parse import urlparse


class ConnectorCategory(str, Enum):
    """Categories of connectors."""

    PROJECT_MANAGEMENT = "project_management"
    VERSION_CONTROL = "version_control"
    CI_CD = "ci_cd"
    COMMUNICATION = "communication"
    DOCUMENTATION = "documentation"
    MONITORING = "monitoring"
    CLOUD = "cloud"
    DATABASE = "database"
    AI_ML = "ai_ml"
    CUSTOM = "custom"


class AuthType(str, Enum):
    """Authentication types for connectors."""

    NONE = "none"
    API_KEY = "api_key"
    BEARER_TOKEN = "bearer_token"
    BASIC_AUTH = "basic_auth"
    OAUTH2 = "oauth2"
    OAUTH2_CLIENT_CREDENTIALS = "oauth2_client_credentials"
    AWS_SIGNATURE = "aws_signature"
    CUSTOM_HEADER = "custom_header"


class FieldType(str, Enum):
    """Types of configuration fields."""

    STRING = "string"
    PASSWORD = "password"
    NUMBER = "number"
    BOOLEAN = "boolean"
    SELECT = "select"
    MULTISELECT = "multiselect"
    URL = "url"
    JSON = "json"
    CODE = "code"
    FILE = "file"


@dataclass
class ConnectorField:
    """A configuration field for a connector."""

    name: str
    label: str
    type: FieldType
    required: bool = True
    default: Any = None
    description: str = ""
    placeholder: str = ""
    options: list[dict[str, str]] = field(default_factory=list)

    # Validation
    min_length: int | None = None
    max_length: int | None = None
    pattern: str | None = None

    # UI hints
    group: str = "general"
    order: int = 0
    hidden: bool = False
    depends_on: str | None = None  # Field to show/hide based on

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "label": self.label,
            "type": self.type.value,
            "required": self.required,
            "default": self.default,
            "description": self.description,
            "placeholder": self.placeholder,
            "options": self.options,
            "group": self.group,
            "order": self.order,
            "hidden": self.hidden,
            "dependsOn": self.depends_on,
        }


@dataclass
class ConnectorAction:
    """An action provided by a connector."""

    name: str
    label: str
    description: str
    inputs: list[ConnectorField]
    outputs: list[dict[str, str]]  # name, type pairs

    # Metadata
    category: str = "general"
    requires_auth: bool = True

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "label": self.label,
            "description": self.description,
            "inputs": [f.to_dict() for f in self.inputs],
            "outputs": self.outputs,
            "category": self.category,
            "requiresAuth": self.requires_auth,
        }


@dataclass
class ConnectorTrigger:
    """A trigger provided by a connector."""

    name: str
    label: str
    description: str
    outputs: list[dict[str, str]]
    webhook_path: str | None = None
    polling_interval: int | None = None  # seconds

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "label": self.label,
            "description": self.description,
            "outputs": self.outputs,
            "webhookPath": self.webhook_path,
            "pollingInterval": self.polling_interval,
        }


@dataclass
class Connector:
    """A connector to an external service."""

    id: str
    name: str
    description: str
    category: ConnectorCategory

    # Branding
    icon: str
    color: str
    documentation_url: str = ""

    # Authentication
    auth_type: AuthType = AuthType.API_KEY
    auth_fields: list[ConnectorField] = field(default_factory=list)

    # Configuration
    config_fields: list[ConnectorField] = field(default_factory=list)

    # Capabilities
    actions: list[ConnectorAction] = field(default_factory=list)
    triggers: list[ConnectorTrigger] = field(default_factory=list)

    # Status
    is_enabled: bool = True
    is_beta: bool = False
    version: str = "1.0.0"

    def get_action(self, action_name: str) -> ConnectorAction | None:
        """Get action by name."""
        for action in self.actions:
            if action.name == action_name:
                return action
        return None

    def get_trigger(self, trigger_name: str) -> ConnectorTrigger | None:
        """Get trigger by name."""
        for trigger in self.triggers:
            if trigger.name == trigger_name:
                return trigger
        return None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "category": self.category.value,
            "icon": self.icon,
            "color": self.color,
            "documentationUrl": self.documentation_url,
            "authType": self.auth_type.value,
            "authFields": [f.to_dict() for f in self.auth_fields],
            "configFields": [f.to_dict() for f in self.config_fields],
            "actions": [a.to_dict() for a in self.actions],
            "triggers": [t.to_dict() for t in self.triggers],
            "isEnabled": self.is_enabled,
            "isBeta": self.is_beta,
            "version": self.version,
        }


@dataclass
class ConnectorConfig:
    """Configuration for a connector instance."""

    id: str
    connector_id: str
    name: str  # User-provided name for this instance

    # Authentication credentials (encrypted)
    auth_config: dict[str, Any]

    # Connection settings
    settings: dict[str, Any]

    # Status
    connected: bool = False
    last_tested: datetime | None = None
    error_message: str | None = None

    # Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    created_by: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary (without sensitive data)."""
        return {
            "id": self.id,
            "connectorId": self.connector_id,
            "name": self.name,
            "settings": self.settings,
            "connected": self.connected,
            "lastTested": self.last_tested.isoformat() if self.last_tested else None,
            "errorMessage": self.error_message,
            "createdAt": self.created_at.isoformat(),
            "updatedAt": self.updated_at.isoformat(),
        }


class ConnectorRegistry:
    """
    Registry of available connectors.

    Features:
    - Browse available connectors
    - Configure connector instances
    - Test connections
    - Manage credentials
    """

    def __init__(self) -> None:
        self._connectors: dict[str, Connector] = {}
        self._configs: dict[str, ConnectorConfig] = {}
        self._load_builtin_connectors()

    def _load_builtin_connectors(self) -> None:
        """Load built-in connectors."""

        # Jira Connector
        self.register(
            Connector(
                id="jira",
                name="Jira",
                description="Atlassian Jira project management",
                category=ConnectorCategory.PROJECT_MANAGEMENT,
                icon="jira",
                color="#0052CC",
                documentation_url="https://developer.atlassian.com/cloud/jira/platform/rest/v3/",
                auth_type=AuthType.BASIC_AUTH,
                auth_fields=[
                    ConnectorField(
                        name="email",
                        label="Email",
                        type=FieldType.STRING,
                        description="Your Atlassian account email",
                    ),
                    ConnectorField(
                        name="api_token",
                        label="API Token",
                        type=FieldType.PASSWORD,
                        description="API token from Atlassian account settings",
                    ),
                ],
                config_fields=[
                    ConnectorField(
                        name="base_url",
                        label="Jira URL",
                        type=FieldType.URL,
                        placeholder="https://your-domain.atlassian.net",
                    ),
                    ConnectorField(
                        name="default_project",
                        label="Default Project",
                        type=FieldType.STRING,
                        required=False,
                    ),
                ],
                actions=[
                    ConnectorAction(
                        name="create_issue",
                        label="Create Issue",
                        description="Create a new Jira issue",
                        inputs=[
                            ConnectorField(
                                name="project_key", label="Project", type=FieldType.STRING
                            ),
                            ConnectorField(name="summary", label="Summary", type=FieldType.STRING),
                            ConnectorField(
                                name="description",
                                label="Description",
                                type=FieldType.STRING,
                                required=False,
                            ),
                            ConnectorField(
                                name="issue_type",
                                label="Issue Type",
                                type=FieldType.SELECT,
                                options=[
                                    {"value": "Bug", "label": "Bug"},
                                    {"value": "Story", "label": "Story"},
                                    {"value": "Task", "label": "Task"},
                                ],
                            ),
                        ],
                        outputs=[
                            {"name": "issue_key", "type": "string"},
                            {"name": "issue_url", "type": "url"},
                        ],
                    ),
                    ConnectorAction(
                        name="update_issue",
                        label="Update Issue",
                        description="Update an existing issue",
                        inputs=[
                            ConnectorField(
                                name="issue_key", label="Issue Key", type=FieldType.STRING
                            ),
                            ConnectorField(name="fields", label="Fields", type=FieldType.JSON),
                        ],
                        outputs=[{"name": "success", "type": "boolean"}],
                    ),
                    ConnectorAction(
                        name="transition_issue",
                        label="Transition Issue",
                        description="Change issue status",
                        inputs=[
                            ConnectorField(
                                name="issue_key", label="Issue Key", type=FieldType.STRING
                            ),
                            ConnectorField(
                                name="transition", label="Transition", type=FieldType.STRING
                            ),
                        ],
                        outputs=[{"name": "success", "type": "boolean"}],
                    ),
                    ConnectorAction(
                        name="add_comment",
                        label="Add Comment",
                        description="Add a comment to an issue",
                        inputs=[
                            ConnectorField(
                                name="issue_key", label="Issue Key", type=FieldType.STRING
                            ),
                            ConnectorField(name="body", label="Comment", type=FieldType.STRING),
                        ],
                        outputs=[{"name": "comment_id", "type": "string"}],
                    ),
                ],
                triggers=[
                    ConnectorTrigger(
                        name="issue_created",
                        label="Issue Created",
                        description="Triggered when a new issue is created",
                        outputs=[
                            {"name": "issue", "type": "object"},
                            {"name": "project", "type": "object"},
                        ],
                        webhook_path="/webhooks/jira/issue-created",
                    ),
                    ConnectorTrigger(
                        name="issue_updated",
                        label="Issue Updated",
                        description="Triggered when an issue is updated",
                        outputs=[
                            {"name": "issue", "type": "object"},
                            {"name": "changelog", "type": "object"},
                        ],
                        webhook_path="/webhooks/jira/issue-updated",
                    ),
                ],
            )
        )

        # GitHub Connector
        self.register(
            Connector(
                id="github",
                name="GitHub",
                description="GitHub version control and CI/CD",
                category=ConnectorCategory.VERSION_CONTROL,
                icon="github",
                color="#24292e",
                documentation_url="https://docs.github.com/en/rest",
                auth_type=AuthType.BEARER_TOKEN,
                auth_fields=[
                    ConnectorField(
                        name="token",
                        label="Personal Access Token",
                        type=FieldType.PASSWORD,
                        description="GitHub PAT with required scopes",
                    ),
                ],
                config_fields=[
                    ConnectorField(
                        name="default_owner",
                        label="Default Owner/Org",
                        type=FieldType.STRING,
                        required=False,
                    ),
                    ConnectorField(
                        name="default_repo",
                        label="Default Repository",
                        type=FieldType.STRING,
                        required=False,
                    ),
                ],
                actions=[
                    ConnectorAction(
                        name="create_pr",
                        label="Create Pull Request",
                        description="Create a new pull request",
                        inputs=[
                            ConnectorField(name="owner", label="Owner", type=FieldType.STRING),
                            ConnectorField(name="repo", label="Repository", type=FieldType.STRING),
                            ConnectorField(name="title", label="Title", type=FieldType.STRING),
                            ConnectorField(name="head", label="Head Branch", type=FieldType.STRING),
                            ConnectorField(
                                name="base",
                                label="Base Branch",
                                type=FieldType.STRING,
                                default="main",
                            ),
                            ConnectorField(
                                name="body",
                                label="Description",
                                type=FieldType.STRING,
                                required=False,
                            ),
                        ],
                        outputs=[
                            {"name": "pr_number", "type": "number"},
                            {"name": "pr_url", "type": "url"},
                        ],
                    ),
                    ConnectorAction(
                        name="create_branch",
                        label="Create Branch",
                        description="Create a new branch",
                        inputs=[
                            ConnectorField(name="owner", label="Owner", type=FieldType.STRING),
                            ConnectorField(name="repo", label="Repository", type=FieldType.STRING),
                            ConnectorField(
                                name="branch_name", label="Branch Name", type=FieldType.STRING
                            ),
                            ConnectorField(
                                name="from_branch",
                                label="From Branch",
                                type=FieldType.STRING,
                                default="main",
                            ),
                        ],
                        outputs=[{"name": "ref", "type": "string"}],
                    ),
                    ConnectorAction(
                        name="add_pr_comment",
                        label="Add PR Comment",
                        description="Add a comment to a pull request",
                        inputs=[
                            ConnectorField(name="owner", label="Owner", type=FieldType.STRING),
                            ConnectorField(name="repo", label="Repository", type=FieldType.STRING),
                            ConnectorField(
                                name="pr_number", label="PR Number", type=FieldType.NUMBER
                            ),
                            ConnectorField(name="body", label="Comment", type=FieldType.STRING),
                        ],
                        outputs=[{"name": "comment_id", "type": "number"}],
                    ),
                ],
                triggers=[
                    ConnectorTrigger(
                        name="pr_opened",
                        label="Pull Request Opened",
                        description="Triggered when a PR is opened",
                        outputs=[
                            {"name": "pull_request", "type": "object"},
                            {"name": "repository", "type": "object"},
                        ],
                        webhook_path="/webhooks/github/pr-opened",
                    ),
                    ConnectorTrigger(
                        name="pr_merged",
                        label="Pull Request Merged",
                        description="Triggered when a PR is merged",
                        outputs=[
                            {"name": "pull_request", "type": "object"},
                            {"name": "merge_commit", "type": "object"},
                        ],
                        webhook_path="/webhooks/github/pr-merged",
                    ),
                ],
            )
        )

        # Slack Connector
        self.register(
            Connector(
                id="slack",
                name="Slack",
                description="Slack team communication",
                category=ConnectorCategory.COMMUNICATION,
                icon="slack",
                color="#4A154B",
                documentation_url="https://api.slack.com/",
                auth_type=AuthType.OAUTH2,
                auth_fields=[
                    ConnectorField(
                        name="bot_token",
                        label="Bot Token",
                        type=FieldType.PASSWORD,
                        description="Slack bot token (xoxb-...)",
                    ),
                ],
                config_fields=[
                    ConnectorField(
                        name="default_channel",
                        label="Default Channel",
                        type=FieldType.STRING,
                        required=False,
                        placeholder="#general",
                    ),
                ],
                actions=[
                    ConnectorAction(
                        name="send_message",
                        label="Send Message",
                        description="Send a message to a channel",
                        inputs=[
                            ConnectorField(name="channel", label="Channel", type=FieldType.STRING),
                            ConnectorField(name="text", label="Message", type=FieldType.STRING),
                            ConnectorField(
                                name="blocks",
                                label="Blocks (JSON)",
                                type=FieldType.JSON,
                                required=False,
                            ),
                        ],
                        outputs=[
                            {"name": "ts", "type": "string"},
                            {"name": "channel", "type": "string"},
                        ],
                    ),
                    ConnectorAction(
                        name="send_dm",
                        label="Send Direct Message",
                        description="Send a direct message to a user",
                        inputs=[
                            ConnectorField(name="user", label="User", type=FieldType.STRING),
                            ConnectorField(name="text", label="Message", type=FieldType.STRING),
                        ],
                        outputs=[{"name": "ts", "type": "string"}],
                    ),
                    ConnectorAction(
                        name="add_reaction",
                        label="Add Reaction",
                        description="Add an emoji reaction to a message",
                        inputs=[
                            ConnectorField(name="channel", label="Channel", type=FieldType.STRING),
                            ConnectorField(
                                name="timestamp", label="Message Timestamp", type=FieldType.STRING
                            ),
                            ConnectorField(name="name", label="Emoji Name", type=FieldType.STRING),
                        ],
                        outputs=[{"name": "ok", "type": "boolean"}],
                    ),
                ],
                triggers=[
                    ConnectorTrigger(
                        name="message_received",
                        label="Message Received",
                        description="Triggered when a message is received",
                        outputs=[
                            {"name": "message", "type": "object"},
                            {"name": "user", "type": "object"},
                            {"name": "channel", "type": "object"},
                        ],
                        webhook_path="/webhooks/slack/message",
                    ),
                ],
            )
        )

        # OpenAI Connector
        self.register(
            Connector(
                id="openai",
                name="OpenAI",
                description="OpenAI GPT and other AI models",
                category=ConnectorCategory.AI_ML,
                icon="openai",
                color="#00A67E",
                documentation_url="https://platform.openai.com/docs",
                auth_type=AuthType.BEARER_TOKEN,
                auth_fields=[
                    ConnectorField(
                        name="api_key",
                        label="API Key",
                        type=FieldType.PASSWORD,
                        description="OpenAI API key",
                    ),
                ],
                config_fields=[
                    ConnectorField(
                        name="default_model",
                        label="Default Model",
                        type=FieldType.SELECT,
                        default="gpt-4",
                        options=[
                            {"value": "gpt-4", "label": "GPT-4"},
                            {"value": "gpt-4-turbo", "label": "GPT-4 Turbo"},
                            {"value": "gpt-3.5-turbo", "label": "GPT-3.5 Turbo"},
                        ],
                    ),
                    ConnectorField(
                        name="organization_id",
                        label="Organization ID",
                        type=FieldType.STRING,
                        required=False,
                    ),
                ],
                actions=[
                    ConnectorAction(
                        name="chat_completion",
                        label="Chat Completion",
                        description="Generate a chat completion",
                        inputs=[
                            ConnectorField(name="messages", label="Messages", type=FieldType.JSON),
                            ConnectorField(
                                name="model", label="Model", type=FieldType.STRING, required=False
                            ),
                            ConnectorField(
                                name="temperature",
                                label="Temperature",
                                type=FieldType.NUMBER,
                                default=0.7,
                            ),
                            ConnectorField(
                                name="max_tokens",
                                label="Max Tokens",
                                type=FieldType.NUMBER,
                                required=False,
                            ),
                        ],
                        outputs=[
                            {"name": "content", "type": "string"},
                            {"name": "usage", "type": "object"},
                        ],
                    ),
                    ConnectorAction(
                        name="embedding",
                        label="Create Embedding",
                        description="Generate embeddings for text",
                        inputs=[
                            ConnectorField(name="input", label="Text", type=FieldType.STRING),
                            ConnectorField(
                                name="model",
                                label="Model",
                                type=FieldType.STRING,
                                default="text-embedding-3-small",
                            ),
                        ],
                        outputs=[{"name": "embedding", "type": "array"}],
                    ),
                ],
                triggers=[],
            )
        )

        # Webhook Connector (generic)
        self.register(
            Connector(
                id="webhook",
                name="Webhook",
                description="Generic HTTP webhooks",
                category=ConnectorCategory.CUSTOM,
                icon="globe",
                color="#6366f1",
                auth_type=AuthType.CUSTOM_HEADER,
                auth_fields=[
                    ConnectorField(
                        name="header_name",
                        label="Header Name",
                        type=FieldType.STRING,
                        default="Authorization",
                        required=False,
                    ),
                    ConnectorField(
                        name="header_value",
                        label="Header Value",
                        type=FieldType.PASSWORD,
                        required=False,
                    ),
                ],
                config_fields=[],
                actions=[
                    ConnectorAction(
                        name="http_request",
                        label="HTTP Request",
                        description="Make an HTTP request",
                        inputs=[
                            ConnectorField(name="url", label="URL", type=FieldType.URL),
                            ConnectorField(
                                name="method",
                                label="Method",
                                type=FieldType.SELECT,
                                options=[
                                    {"value": "GET", "label": "GET"},
                                    {"value": "POST", "label": "POST"},
                                    {"value": "PUT", "label": "PUT"},
                                    {"value": "PATCH", "label": "PATCH"},
                                    {"value": "DELETE", "label": "DELETE"},
                                ],
                            ),
                            ConnectorField(
                                name="headers", label="Headers", type=FieldType.JSON, required=False
                            ),
                            ConnectorField(
                                name="body", label="Body", type=FieldType.JSON, required=False
                            ),
                        ],
                        outputs=[
                            {"name": "status", "type": "number"},
                            {"name": "body", "type": "object"},
                            {"name": "headers", "type": "object"},
                        ],
                    ),
                ],
                triggers=[
                    ConnectorTrigger(
                        name="webhook_received",
                        label="Webhook Received",
                        description="Triggered when a webhook is received",
                        outputs=[
                            {"name": "body", "type": "object"},
                            {"name": "headers", "type": "object"},
                            {"name": "query", "type": "object"},
                        ],
                        webhook_path="/webhooks/custom/{webhook_id}",
                    ),
                ],
            )
        )

    def register(self, connector: Connector) -> None:
        """Register a connector."""
        self._connectors[connector.id] = connector

    def get(self, connector_id: str) -> Connector | None:
        """Get connector by ID."""
        return self._connectors.get(connector_id)

    def list(
        self,
        category: ConnectorCategory | None = None,
        search: str | None = None,
    ) -> list[Connector]:
        """List available connectors."""
        connectors = list(self._connectors.values())

        if category:
            connectors = [c for c in connectors if c.category == category]

        if search:
            search_lower = search.lower()
            connectors = [
                c
                for c in connectors
                if search_lower in c.name.lower() or search_lower in c.description.lower()
            ]

        return [c for c in connectors if c.is_enabled]

    def get_categories(self) -> list[dict[str, Any]]:
        """Get all categories with counts."""
        counts: dict[ConnectorCategory, int] = {}
        for connector in self._connectors.values():
            if connector.is_enabled:
                counts[connector.category] = counts.get(connector.category, 0) + 1

        return [
            {
                "category": cat.value,
                "name": cat.name.replace("_", " ").title(),
                "count": counts.get(cat, 0),
            }
            for cat in ConnectorCategory
            if counts.get(cat, 0) > 0
        ]

    def create_config(
        self,
        connector_id: str,
        name: str,
        auth_config: dict[str, Any],
        settings: dict[str, Any],
        created_by: str = "",
    ) -> ConnectorConfig:
        """Create a new connector configuration."""
        config = ConnectorConfig(
            id=str(uuid.uuid4()),
            connector_id=connector_id,
            name=name,
            auth_config=auth_config,
            settings=settings,
            created_by=created_by,
        )
        self._configs[config.id] = config
        return config

    def get_config(self, config_id: str) -> ConnectorConfig | None:
        """Get connector configuration by ID."""
        return self._configs.get(config_id)

    def list_configs(
        self,
        connector_id: str | None = None,
    ) -> list[ConnectorConfig]:
        """List connector configurations."""
        configs = list(self._configs.values())
        if connector_id:
            configs = [c for c in configs if c.connector_id == connector_id]
        return configs

    def update_config(
        self,
        config_id: str,
        settings: dict[str, Any] | None = None,
        auth_config: dict[str, Any] | None = None,
    ) -> ConnectorConfig | None:
        """Update a connector configuration."""
        config = self._configs.get(config_id)
        if not config:
            return None

        if settings:
            config.settings.update(settings)
        if auth_config:
            config.auth_config.update(auth_config)

        config.updated_at = datetime.now(UTC)
        return config

    def delete_config(self, config_id: str) -> bool:
        """Delete a connector configuration."""
        if config_id in self._configs:
            del self._configs[config_id]
            return True
        return False

    async def test_connection(
        self,
        config_id: str,
    ) -> tuple[bool, str | None]:
        """Test a connector connection."""
        config = self._configs.get(config_id)
        if not config:
            return False, "Configuration not found"

        connector = self._connectors.get(config.connector_id)
        if not connector:
            return False, "Connector not found"

        errors: list[str] = []

        # Validate required auth fields
        for f in connector.auth_fields:
            if f.required and not config.auth_config.get(f.name):
                errors.append(f"Missing required auth field: {f.name}")

        # Validate required config/settings fields
        for f in connector.config_fields:
            if f.required and not config.settings.get(f.name):
                errors.append(f"Missing required setting: {f.name}")

            # Basic URL sanity check
            if f.type == FieldType.URL:
                value = config.settings.get(f.name)
                if value:
                    parsed = urlparse(str(value))
                    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                        errors.append(f"Invalid URL for setting {f.name}: {value}")

        config.last_tested = datetime.now(UTC)

        if errors:
            config.connected = False
            config.error_message = "; ".join(errors)
            return False, config.error_message

        config.connected = True
        config.error_message = None
        return True, None


# Global connector registry
connector_registry = ConnectorRegistry()
