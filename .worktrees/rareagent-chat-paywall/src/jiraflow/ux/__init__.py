"""
User experience components for JiraFlow.
"""

from jiraflow.ux.accessibility import (
    AccessibilityLevel,
    AccessibilityManager,
    AccessibilitySettings,
    AriaLabel,
    ColorScheme,
    FontSize,
    KeyboardNavigation,
    Locale,
    ScreenReaderSupport,
    TranslationManager,
    accessibility_manager,
    translation_manager,
)
from jiraflow.ux.cli import (
    Command,
    CommandCategory,
    CommandPalette,
    CommandResult,
    InteractiveCLI,
    cli_app,
)
from jiraflow.ux.help import (
    ContextualHelp,
    HelpArticle,
    HelpCategory,
    HelpSystem,
    HelpTopic,
    OnboardingFlow,
    OnboardingStep,
    Tooltip,
    help_system,
)
from jiraflow.ux.notifications import (
    Notification,
    NotificationAction,
    NotificationChannel,
    NotificationManager,
    NotificationPreferences,
    NotificationPriority,
    NotificationTemplate,
    NotificationType,
    notification_manager,
)
from jiraflow.ux.preferences import (
    DateFormat,
    NotificationPreference,
    PreferenceCategory,
    PreferencesManager,
    Theme,
    UserPreferences,
    preferences_manager,
)
from jiraflow.ux.progress import (
    MultiProgress,
    ProgressBar,
    ProgressManager,
    ProgressState,
    ProgressStyle,
    Spinner,
    TaskProgress,
    progress_manager,
)

__all__ = [
    # CLI
    "CommandCategory",
    "Command",
    "CommandResult",
    "CommandPalette",
    "InteractiveCLI",
    "cli_app",
    # Progress
    "ProgressStyle",
    "ProgressState",
    "ProgressBar",
    "Spinner",
    "TaskProgress",
    "MultiProgress",
    "ProgressManager",
    "progress_manager",
    # Preferences
    "Theme",
    "DateFormat",
    "NotificationPreference",
    "UserPreferences",
    "PreferenceCategory",
    "PreferencesManager",
    "preferences_manager",
    # Notifications
    "NotificationType",
    "NotificationPriority",
    "NotificationChannel",
    "NotificationAction",
    "Notification",
    "NotificationTemplate",
    "NotificationPreferences",
    "NotificationManager",
    "notification_manager",
    # Help
    "HelpCategory",
    "HelpTopic",
    "HelpArticle",
    "ContextualHelp",
    "Tooltip",
    "OnboardingStep",
    "OnboardingFlow",
    "HelpSystem",
    "help_system",
    # Accessibility
    "AccessibilityLevel",
    "ColorScheme",
    "FontSize",
    "ScreenReaderSupport",
    "KeyboardNavigation",
    "AccessibilitySettings",
    "AriaLabel",
    "AccessibilityManager",
    "Locale",
    "TranslationManager",
    "accessibility_manager",
    "translation_manager",
]
