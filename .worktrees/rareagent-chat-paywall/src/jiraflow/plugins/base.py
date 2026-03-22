"""
Base Plugin Classes

Provides the foundation for all JiraFlow plugins.
"""

from abc import ABC
from datetime import UTC, datetime
from enum import Enum
from typing import Any

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class PluginType(str, Enum):
    """Types of plugins supported by JiraFlow."""

    TRIAGE_RULE = "triage_rule"
    CODEGEN_TEMPLATE = "codegen_template"
    NOTIFICATION = "notification"
    ACTION = "action"


class PluginMetadata(BaseModel):
    """Metadata for a plugin."""

    name: str
    version: str
    description: str = ""
    author: str = ""
    plugin_type: PluginType

    # Optional fields
    homepage: str | None = None
    repository: str | None = None
    license: str = "MIT"

    # Runtime info
    registered_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    enabled: bool = True


class Plugin(ABC):
    """
    Base class for all JiraFlow plugins.

    All plugins must inherit from this class and implement
    the required abstract methods.

    Attributes:
        name: Unique plugin identifier
        version: Semantic version string
        description: Human-readable description
        plugin_type: Type of plugin (set by subclass)
        enabled: Whether plugin is active
        config: Plugin configuration
        logger: Structured logger for the plugin
    """

    # Required: Set in subclass
    name: str = "unnamed-plugin"
    version: str = "0.0.0"
    description: str = ""
    plugin_type: PluginType = PluginType.TRIAGE_RULE

    # Optional metadata
    author: str = ""
    homepage: str | None = None

    def __init__(self, config: dict[str, Any] | None = None):
        """
        Initialize the plugin.

        Args:
            config: Optional configuration dictionary
        """
        self.config = config or {}
        self.enabled = True
        self.logger = logger.bind(plugin=self.name, plugin_version=self.version)
        self._registered_at: datetime | None = None

    def get_metadata(self) -> PluginMetadata:
        """Get plugin metadata."""
        return PluginMetadata(
            name=self.name,
            version=self.version,
            description=self.description,
            author=self.author,
            plugin_type=self.plugin_type,
            homepage=self.homepage,
            registered_at=self._registered_at or datetime.now(UTC),
            enabled=self.enabled,
        )

    async def on_register(self) -> None:
        """
        Called when the plugin is registered.

        Override to perform initialization tasks.
        """
        self._registered_at = datetime.now(UTC)
        self.logger.info("plugin_registered")

    async def on_shutdown(self) -> None:
        """
        Called when the plugin is being unregistered.

        Override to perform cleanup tasks.
        """
        self.logger.info("plugin_shutdown")

    def enable(self) -> None:
        """Enable the plugin."""
        self.enabled = True
        self.logger.info("plugin_enabled")

    def disable(self) -> None:
        """Disable the plugin."""
        self.enabled = False
        self.logger.info("plugin_disabled")

    def configure(self, config: dict[str, Any]) -> None:
        """
        Update plugin configuration.

        Args:
            config: New configuration values
        """
        self.config.update(config)
        self.logger.info("plugin_configured", config_keys=list(config.keys()))

    def get_config(self, key: str, default: Any = None) -> Any:
        """
        Get a configuration value.

        Args:
            key: Configuration key
            default: Default value if key not found

        Returns:
            Configuration value or default
        """
        return self.config.get(key, default)

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}(name={self.name!r}, version={self.version!r})>"
