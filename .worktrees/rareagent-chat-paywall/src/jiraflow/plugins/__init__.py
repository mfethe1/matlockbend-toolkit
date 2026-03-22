"""
JiraFlow Plugin Architecture

Provides extensible interfaces for:
- Custom triage rules
- PR generation templates
- Notification hooks
- Custom actions
"""

from jiraflow.plugins.base import Plugin, PluginMetadata, PluginType
from jiraflow.plugins.registry import (
    PluginRegistry,
    get_plugin,
    list_plugins,
    register_plugin,
    unregister_plugin,
)

__all__ = [
    # Base classes
    "Plugin",
    "PluginMetadata",
    "PluginType",
    # Registry functions
    "register_plugin",
    "unregister_plugin",
    "get_plugin",
    "list_plugins",
    "PluginRegistry",
]
