"""
Plugin Registry

Central registry for managing all JiraFlow plugins.
"""

import asyncio
from typing import Any, TypeVar

import structlog

from jiraflow.plugins.base import Plugin, PluginMetadata, PluginType

logger = structlog.get_logger()

T = TypeVar("T", bound=Plugin)


class PluginRegistry:
    """
    Central registry for all JiraFlow plugins.

    Manages plugin lifecycle, discovery, and access.
    Thread-safe for concurrent access.

    Usage:
        registry = PluginRegistry()

        # Register a plugin
        plugin = MyTriagePlugin()
        await registry.register(plugin)

        # Get plugins by type
        triage_plugins = registry.get_by_type(PluginType.TRIAGE_RULE)

        # Get a specific plugin
        plugin = registry.get("my-triage-plugin")
    """

    def __init__(self):
        self._plugins: dict[str, Plugin] = {}
        self._by_type: dict[PluginType, list[str]] = {t: [] for t in PluginType}
        self._lock = asyncio.Lock()
        self._initialized = False

    async def register(self, plugin: Plugin) -> bool:
        """
        Register a plugin.

        Args:
            plugin: Plugin instance to register

        Returns:
            True if registered successfully, False if already exists
        """
        async with self._lock:
            if plugin.name in self._plugins:
                logger.warning(
                    "plugin_already_registered",
                    plugin_name=plugin.name,
                )
                return False

            # Call lifecycle hook
            await plugin.on_register()

            # Store plugin
            self._plugins[plugin.name] = plugin
            self._by_type[plugin.plugin_type].append(plugin.name)

            logger.info(
                "plugin_registered",
                plugin_name=plugin.name,
                plugin_type=plugin.plugin_type.value,
                plugin_version=plugin.version,
            )

            return True

    async def unregister(self, name: str) -> bool:
        """
        Unregister a plugin by name.

        Args:
            name: Plugin name to unregister

        Returns:
            True if unregistered, False if not found
        """
        async with self._lock:
            plugin = self._plugins.get(name)
            if not plugin:
                return False

            # Call lifecycle hook
            await plugin.on_shutdown()

            # Remove from registry
            del self._plugins[name]
            self._by_type[plugin.plugin_type].remove(name)

            logger.info("plugin_unregistered", plugin_name=name)

            return True

    def get(self, name: str) -> Plugin | None:
        """
        Get a plugin by name.

        Args:
            name: Plugin name

        Returns:
            Plugin instance or None if not found
        """
        return self._plugins.get(name)

    def get_by_type(self, plugin_type: PluginType) -> list[Plugin]:
        """
        Get all plugins of a specific type.

        Args:
            plugin_type: Type of plugins to retrieve

        Returns:
            List of plugin instances
        """
        names = self._by_type.get(plugin_type, [])
        return [self._plugins[name] for name in names if name in self._plugins]

    def list_all(self) -> list[Plugin]:
        """Get all registered plugins."""
        return list(self._plugins.values())

    def list_metadata(self) -> list[PluginMetadata]:
        """Get metadata for all registered plugins."""
        return [p.get_metadata() for p in self._plugins.values()]

    def count(self, plugin_type: PluginType | None = None) -> int:
        """
        Count registered plugins.

        Args:
            plugin_type: Optional type to filter by

        Returns:
            Number of plugins
        """
        if plugin_type:
            return len(self._by_type.get(plugin_type, []))
        return len(self._plugins)

    async def enable(self, name: str) -> bool:
        """Enable a plugin by name."""
        plugin = self.get(name)
        if plugin:
            plugin.enable()
            return True
        return False

    async def disable(self, name: str) -> bool:
        """Disable a plugin by name."""
        plugin = self.get(name)
        if plugin:
            plugin.disable()
            return True
        return False

    async def configure(self, name: str, config: dict[str, Any]) -> bool:
        """Configure a plugin by name."""
        plugin = self.get(name)
        if plugin:
            plugin.configure(config)
            return True
        return False

    async def shutdown(self) -> None:
        """Shutdown all plugins (called on app shutdown)."""
        async with self._lock:
            for name in list(self._plugins.keys()):
                plugin = self._plugins[name]
                try:
                    await plugin.on_shutdown()
                except Exception as e:
                    logger.error(
                        "plugin_shutdown_error",
                        plugin_name=name,
                        error=str(e),
                    )

            self._plugins.clear()
            for plugin_type in self._by_type:
                self._by_type[plugin_type].clear()

            logger.info("plugin_registry_shutdown", plugin_count=0)

    async def initialize_builtin(self) -> None:
        """Initialize built-in plugins."""
        if self._initialized:
            return

        from jiraflow.plugins.actions import (
            ConditionalAction,
            HttpRequestAction,
            LogAction,
            WaitAction,
        )
        from jiraflow.plugins.notifications import (
            LoggingNotificationPlugin,
            WebhookNotificationPlugin,
        )
        from jiraflow.plugins.triage import (
            KeywordTriageRule,
            LabelTriageRule,
            SizeTriageRule,
        )

        builtin_plugins = [
            # Triage rules
            KeywordTriageRule(),
            LabelTriageRule(),
            SizeTriageRule(),
            # Notifications
            LoggingNotificationPlugin(),
            WebhookNotificationPlugin(),
            # Actions
            LogAction(),
            WaitAction(),
            HttpRequestAction(),
            ConditionalAction(),
        ]

        for plugin in builtin_plugins:
            await self.register(plugin)

        self._initialized = True
        logger.info(
            "builtin_plugins_initialized",
            count=len(builtin_plugins),
        )


# Global registry instance
_registry = PluginRegistry()


def get_registry() -> PluginRegistry:
    """Get the global plugin registry."""
    return _registry


async def register_plugin(plugin: Plugin) -> bool:
    """
    Register a plugin with the global registry.

    Args:
        plugin: Plugin instance to register

    Returns:
        True if registered successfully
    """
    return await _registry.register(plugin)


async def unregister_plugin(name: str) -> bool:
    """
    Unregister a plugin from the global registry.

    Args:
        name: Plugin name to unregister

    Returns:
        True if unregistered
    """
    return await _registry.unregister(name)


def get_plugin(name: str) -> Plugin | None:
    """
    Get a plugin by name from the global registry.

    Args:
        name: Plugin name

    Returns:
        Plugin instance or None
    """
    return _registry.get(name)


def list_plugins(plugin_type: PluginType | None = None) -> list[Plugin]:
    """
    List plugins from the global registry.

    Args:
        plugin_type: Optional type to filter by

    Returns:
        List of plugins
    """
    if plugin_type:
        return _registry.get_by_type(plugin_type)
    return _registry.list_all()


# Event emission for notification plugins


async def emit_event(
    event_type: str,
    payload: dict[str, Any],
    organization_id: str | None = None,
) -> int:
    """
    Emit an event to all notification plugins.

    Args:
        event_type: Type of event
        payload: Event payload
        organization_id: Optional organization ID for filtering

    Returns:
        Number of plugins that processed the event
    """
    from uuid import uuid4

    from jiraflow.plugins.notifications import Event

    event = Event(
        id=str(uuid4()),
        type=event_type,
        payload=payload,
        organization_id=organization_id,
    )

    notification_plugins = _registry.get_by_type(PluginType.NOTIFICATION)
    processed = 0

    for plugin in notification_plugins:
        try:
            if await plugin.process(event):
                processed += 1
        except Exception as e:
            logger.error(
                "event_emission_error",
                plugin_name=plugin.name,
                event_type=event_type,
                error=str(e),
            )

    return processed
