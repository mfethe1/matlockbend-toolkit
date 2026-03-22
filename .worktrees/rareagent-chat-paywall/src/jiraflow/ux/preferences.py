"""
User preferences and settings management.
"""

import json
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import Any

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class Theme(str, Enum):
    """UI themes."""

    LIGHT = "light"
    DARK = "dark"
    SYSTEM = "system"
    HIGH_CONTRAST = "high_contrast"


class DateFormat(str, Enum):
    """Date display formats."""

    ISO = "iso"  # 2024-01-15
    US = "us"  # 01/15/2024
    EU = "eu"  # 15/01/2024
    RELATIVE = "relative"  # 2 hours ago


class NotificationPreference(str, Enum):
    """Notification preferences."""

    ALL = "all"
    IMPORTANT = "important"
    NONE = "none"


class UserPreferences(BaseModel):
    """User preference settings."""

    # Display
    theme: Theme = Theme.SYSTEM
    language: str = "en"
    timezone: str = "UTC"
    date_format: DateFormat = DateFormat.ISO
    time_24h: bool = True
    compact_view: bool = False

    # Notifications
    email_notifications: NotificationPreference = NotificationPreference.IMPORTANT
    push_notifications: NotificationPreference = NotificationPreference.ALL
    slack_notifications: NotificationPreference = NotificationPreference.IMPORTANT
    notification_sound: bool = True
    notification_quiet_hours: tuple[int, int] | None = None  # Start/end hour

    # Editor
    default_editor: str = "monaco"
    font_size: int = 14
    tab_size: int = 2
    word_wrap: bool = True
    show_line_numbers: bool = True

    # Behavior
    auto_save: bool = True
    auto_save_interval: int = 30  # seconds
    confirm_destructive: bool = True
    remember_last_project: bool = True
    keyboard_shortcuts_enabled: bool = True

    # Privacy
    analytics_enabled: bool = True
    crash_reports_enabled: bool = True
    usage_hints_enabled: bool = True

    # Advanced
    debug_mode: bool = False
    experimental_features: bool = False
    api_timeout: int = 30
    max_retries: int = 3

    # Metadata
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class PreferenceCategory(BaseModel):
    """A category of preferences."""

    id: str
    name: str
    description: str = ""
    icon: str = ""
    order: int = 0
    settings: list[str] = Field(default_factory=list)


class PreferencesManager:
    """
    User preferences management system.

    Features:
    - Per-user preferences
    - Persistence to file/database
    - Default values
    - Preference categories
    - Change notifications
    """

    CATEGORIES = [
        PreferenceCategory(
            id="display",
            name="Display",
            description="Visual appearance settings",
            icon="🎨",
            order=1,
            settings=["theme", "language", "timezone", "date_format", "time_24h", "compact_view"],
        ),
        PreferenceCategory(
            id="notifications",
            name="Notifications",
            description="Notification preferences",
            icon="🔔",
            order=2,
            settings=[
                "email_notifications",
                "push_notifications",
                "slack_notifications",
                "notification_sound",
                "notification_quiet_hours",
            ],
        ),
        PreferenceCategory(
            id="editor",
            name="Editor",
            description="Code editor settings",
            icon="📝",
            order=3,
            settings=["default_editor", "font_size", "tab_size", "word_wrap", "show_line_numbers"],
        ),
        PreferenceCategory(
            id="behavior",
            name="Behavior",
            description="Application behavior",
            icon="⚙️",
            order=4,
            settings=[
                "auto_save",
                "auto_save_interval",
                "confirm_destructive",
                "remember_last_project",
                "keyboard_shortcuts_enabled",
            ],
        ),
        PreferenceCategory(
            id="privacy",
            name="Privacy",
            description="Privacy and data settings",
            icon="🔒",
            order=5,
            settings=["analytics_enabled", "crash_reports_enabled", "usage_hints_enabled"],
        ),
        PreferenceCategory(
            id="advanced",
            name="Advanced",
            description="Advanced settings",
            icon="🔧",
            order=6,
            settings=["debug_mode", "experimental_features", "api_timeout", "max_retries"],
        ),
    ]

    def __init__(self, storage_path: Path | None = None):
        self.storage_path = storage_path or Path.home() / ".jiraflow" / "preferences"
        self.storage_path.mkdir(parents=True, exist_ok=True)

        self._preferences: dict[str, UserPreferences] = {}
        self._watchers: dict[str, list[Any]] = {}
        self._defaults = UserPreferences()

    def _get_user_file(self, user_id: str) -> Path:
        """Get preferences file path for a user."""
        return self.storage_path / f"{user_id}.json"

    def load(self, user_id: str) -> UserPreferences:
        """Load preferences for a user."""
        if user_id in self._preferences:
            return self._preferences[user_id]

        filepath = self._get_user_file(user_id)

        if filepath.exists():
            try:
                data = json.loads(filepath.read_text())
                prefs = UserPreferences(**data)
            except Exception as e:
                logger.error(
                    "preferences_load_failed",
                    user_id=user_id,
                    error=str(e),
                )
                prefs = UserPreferences()
        else:
            prefs = UserPreferences()

        self._preferences[user_id] = prefs
        return prefs

    def save(self, user_id: str) -> None:
        """Save preferences for a user."""
        prefs = self._preferences.get(user_id)
        if not prefs:
            return

        prefs.updated_at = datetime.now(UTC)
        filepath = self._get_user_file(user_id)

        try:
            filepath.write_text(prefs.model_dump_json(indent=2))
        except Exception as e:
            logger.error(
                "preferences_save_failed",
                user_id=user_id,
                error=str(e),
            )

    def get(self, user_id: str, key: str, default: Any = None) -> Any:
        """Get a specific preference value."""
        prefs = self.load(user_id)
        return getattr(prefs, key, default)

    def set(self, user_id: str, key: str, value: Any) -> None:
        """Set a specific preference value."""
        prefs = self.load(user_id)
        old_value = getattr(prefs, key, None)

        if hasattr(prefs, key):
            setattr(prefs, key, value)
            self.save(user_id)

            # Notify watchers
            self._notify_watchers(user_id, key, old_value, value)

            logger.info(
                "preference_changed",
                user_id=user_id,
                key=key,
            )

    def update(self, user_id: str, updates: dict[str, Any]) -> None:
        """Update multiple preferences."""
        prefs = self.load(user_id)

        for key, value in updates.items():
            if hasattr(prefs, key):
                setattr(prefs, key, value)

        self.save(user_id)

    def reset(self, user_id: str, key: str | None = None) -> None:
        """Reset preferences to defaults."""
        if key:
            # Reset single preference
            default_value = getattr(self._defaults, key, None)
            self.set(user_id, key, default_value)
        else:
            # Reset all preferences
            self._preferences[user_id] = UserPreferences()
            self.save(user_id)

    def export(self, user_id: str) -> dict[str, Any]:
        """Export preferences as dictionary."""
        prefs = self.load(user_id)
        return prefs.model_dump()

    def import_preferences(self, user_id: str, data: dict[str, Any]) -> None:
        """Import preferences from dictionary."""
        prefs = UserPreferences(**data)
        self._preferences[user_id] = prefs
        self.save(user_id)

    def watch(self, user_id: str, callback: Any) -> None:
        """Register callback for preference changes."""
        key = f"{user_id}"
        if key not in self._watchers:
            self._watchers[key] = []
        self._watchers[key].append(callback)

    def _notify_watchers(
        self,
        user_id: str,
        key: str,
        old_value: Any,
        new_value: Any,
    ) -> None:
        """Notify watchers of preference change."""
        watcher_key = f"{user_id}"
        for callback in self._watchers.get(watcher_key, []):
            try:
                callback(key, old_value, new_value)
            except Exception as e:
                logger.error(
                    "preference_watcher_error",
                    error=str(e),
                )

    def get_categories(self) -> list[PreferenceCategory]:
        """Get preference categories."""
        return sorted(self.CATEGORIES, key=lambda c: c.order)

    def get_schema(self) -> dict[str, Any]:
        """Get preferences JSON schema for UI generation."""
        return UserPreferences.model_json_schema()


# Global preferences manager
preferences_manager = PreferencesManager()
