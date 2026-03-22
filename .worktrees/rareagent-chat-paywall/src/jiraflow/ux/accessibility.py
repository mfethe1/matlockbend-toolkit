"""
Accessibility and internationalization support.
"""

import json
import re
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class AccessibilityLevel(str, Enum):
    """WCAG accessibility compliance levels."""

    A = "A"
    AA = "AA"
    AAA = "AAA"


class ColorScheme(str, Enum):
    """Color schemes for accessibility."""

    LIGHT = "light"
    DARK = "dark"
    HIGH_CONTRAST = "high_contrast"
    REDUCED_MOTION = "reduced_motion"


class FontSize(str, Enum):
    """Font size options."""

    SMALL = "small"
    MEDIUM = "medium"
    LARGE = "large"
    EXTRA_LARGE = "extra_large"


class ScreenReaderSupport(BaseModel):
    """Screen reader accessibility settings."""

    enabled: bool = True
    announce_live_regions: bool = True
    announce_page_titles: bool = True
    description_verbosity: str = "normal"  # brief, normal, verbose
    landmarks_enabled: bool = True


class KeyboardNavigation(BaseModel):
    """Keyboard navigation settings."""

    enabled: bool = True
    skip_links: bool = True
    focus_visible: bool = True
    tab_cycling: bool = True
    shortcut_hints: bool = True
    custom_shortcuts: dict[str, str] = Field(default_factory=dict)


class AccessibilitySettings(BaseModel):
    """User accessibility settings."""

    user_id: str
    level: AccessibilityLevel = AccessibilityLevel.AA
    color_scheme: ColorScheme = ColorScheme.LIGHT
    font_size: FontSize = FontSize.MEDIUM
    reduced_motion: bool = False
    high_contrast: bool = False
    screen_reader: ScreenReaderSupport = Field(default_factory=ScreenReaderSupport)
    keyboard: KeyboardNavigation = Field(default_factory=KeyboardNavigation)
    captions_enabled: bool = False
    audio_descriptions: bool = False
    dyslexia_friendly_font: bool = False
    line_spacing: float = 1.5
    focus_indicator_size: int = 2


class AriaLabel(BaseModel):
    """ARIA label definition."""

    element_id: str
    label: str
    description: str | None = None
    role: str | None = None
    live_region: str | None = None  # polite, assertive, off


class AccessibilityManager:
    """
    Accessibility management system.

    Features:
    - WCAG compliance
    - Screen reader support
    - Keyboard navigation
    - Color contrast checking
    - Focus management
    - ARIA labels
    """

    # WCAG 2.1 color contrast ratios
    CONTRAST_RATIO_AA_NORMAL = 4.5
    CONTRAST_RATIO_AA_LARGE = 3.0
    CONTRAST_RATIO_AAA_NORMAL = 7.0
    CONTRAST_RATIO_AAA_LARGE = 4.5

    def __init__(self):
        self._settings: dict[str, AccessibilitySettings] = {}
        self._aria_labels: dict[str, AriaLabel] = {}
        self._focus_order: list[str] = []

    def get_settings(self, user_id: str) -> AccessibilitySettings:
        """Get accessibility settings for a user."""
        if user_id not in self._settings:
            self._settings[user_id] = AccessibilitySettings(user_id=user_id)
        return self._settings[user_id]

    def update_settings(
        self,
        user_id: str,
        updates: dict[str, Any],
    ) -> AccessibilitySettings:
        """Update accessibility settings."""
        settings = self.get_settings(user_id)

        for key, value in updates.items():
            if hasattr(settings, key):
                setattr(settings, key, value)

        return settings

    def check_contrast_ratio(
        self,
        foreground: str,
        background: str,
    ) -> tuple[float, bool, bool]:
        """
        Check color contrast ratio.

        Returns (ratio, passes_AA, passes_AAA).
        """

        def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
            hex_color = hex_color.lstrip("#")
            return tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))

        def relative_luminance(rgb: tuple[int, int, int]) -> float:
            def channel_luminance(c: int) -> float:
                c = c / 255
                if c <= 0.03928:
                    return c / 12.92
                return ((c + 0.055) / 1.055) ** 2.4

            r, g, b = rgb
            return (
                0.2126 * channel_luminance(r)
                + 0.7152 * channel_luminance(g)
                + 0.0722 * channel_luminance(b)
            )

        fg_rgb = hex_to_rgb(foreground)
        bg_rgb = hex_to_rgb(background)

        fg_lum = relative_luminance(fg_rgb)
        bg_lum = relative_luminance(bg_rgb)

        lighter = max(fg_lum, bg_lum)
        darker = min(fg_lum, bg_lum)

        ratio = (lighter + 0.05) / (darker + 0.05)

        passes_aa = ratio >= self.CONTRAST_RATIO_AA_NORMAL
        passes_aaa = ratio >= self.CONTRAST_RATIO_AAA_NORMAL

        return ratio, passes_aa, passes_aaa

    def suggest_accessible_color(
        self,
        foreground: str,
        background: str,
        target_ratio: float = 4.5,
    ) -> str:
        """Suggest an accessible foreground color."""
        ratio, _, _ = self.check_contrast_ratio(foreground, background)

        if ratio >= target_ratio:
            return foreground

        # Darken or lighten the foreground
        def hex_to_rgb(hex_color: str) -> list[int]:
            hex_color = hex_color.lstrip("#")
            return [int(hex_color[i : i + 2], 16) for i in (0, 2, 4)]

        def rgb_to_hex(rgb: list[int]) -> str:
            return "#{:02x}{:02x}{:02x}".format(*rgb)

        fg_rgb = hex_to_rgb(foreground)
        bg_rgb = hex_to_rgb(background)

        # Determine if we need to darken or lighten
        bg_luminance = sum(bg_rgb) / 3
        darken = bg_luminance > 127

        for i in range(256):
            if darken:
                new_rgb = [max(0, c - i) for c in fg_rgb]
            else:
                new_rgb = [min(255, c + i) for c in fg_rgb]

            new_color = rgb_to_hex(new_rgb)
            new_ratio, _, _ = self.check_contrast_ratio(new_color, background)

            if new_ratio >= target_ratio:
                return new_color

        return "#000000" if darken else "#FFFFFF"

    def set_aria_label(self, label: AriaLabel) -> None:
        """Set ARIA label for an element."""
        self._aria_labels[label.element_id] = label

    def get_aria_label(self, element_id: str) -> AriaLabel | None:
        """Get ARIA label for an element."""
        return self._aria_labels.get(element_id)

    def generate_aria_attributes(self, element_id: str) -> dict[str, str]:
        """Generate ARIA attributes for an element."""
        label = self._aria_labels.get(element_id)
        if not label:
            return {}

        attrs = {}

        if label.label:
            attrs["aria-label"] = label.label

        if label.description:
            attrs["aria-describedby"] = f"{element_id}-description"

        if label.role:
            attrs["role"] = label.role

        if label.live_region:
            attrs["aria-live"] = label.live_region

        return attrs

    def set_focus_order(self, element_ids: list[str]) -> None:
        """Set the focus order for elements."""
        self._focus_order = element_ids

    def get_focus_order(self) -> list[str]:
        """Get the focus order."""
        return self._focus_order

    def validate_wcag(self, html_content: str) -> list[dict[str, Any]]:
        """
        Validate HTML content for WCAG compliance.

        Returns list of issues found.
        """
        issues = []

        # Check for images without alt text
        img_pattern = r"<img[^>]*>"
        for match in re.finditer(img_pattern, html_content):
            img_tag = match.group()
            if "alt=" not in img_tag:
                issues.append(
                    {
                        "type": "missing_alt",
                        "level": "A",
                        "message": "Image missing alt attribute",
                        "element": img_tag[:100],
                    }
                )

        # Check for form labels
        input_pattern = r'<input[^>]*id=["\']([^"\']+)["\'][^>]*>'
        label_pattern = r'<label[^>]*for=["\']([^"\']+)["\']'

        input_ids = set(re.findall(input_pattern, html_content))
        label_fors = set(re.findall(label_pattern, html_content))

        for input_id in input_ids:
            if input_id not in label_fors:
                issues.append(
                    {
                        "type": "missing_label",
                        "level": "A",
                        "message": f"Input '{input_id}' missing associated label",
                        "element": input_id,
                    }
                )

        # Check for heading hierarchy
        headings = re.findall(r"<h(\d)[^>]*>", html_content)
        if headings:
            prev_level = 0
            for level in headings:
                level = int(level)
                if level > prev_level + 1:
                    issues.append(
                        {
                            "type": "heading_skip",
                            "level": "AA",
                            "message": f"Heading level skipped from h{prev_level} to h{level}",
                        }
                    )
                prev_level = level

        # Check for empty links
        link_pattern = r"<a[^>]*>([^<]*)</a>"
        for match in re.finditer(link_pattern, html_content):
            link_text = match.group(1).strip()
            if not link_text:
                issues.append(
                    {
                        "type": "empty_link",
                        "level": "A",
                        "message": "Link with no text content",
                        "element": match.group()[:100],
                    }
                )

        return issues


class Locale(BaseModel):
    """A supported locale."""

    code: str  # e.g., "en-US", "es-ES"
    name: str  # e.g., "English (US)"
    native_name: str  # e.g., "English"
    direction: str = "ltr"  # ltr or rtl
    date_format: str = "YYYY-MM-DD"
    time_format: str = "HH:mm"
    number_decimal: str = "."
    number_thousand: str = ","


class TranslationManager:
    """
    Internationalization and translation management.

    Features:
    - Multiple locale support
    - Translation lookup
    - Pluralization
    - Date/number formatting
    - RTL support
    """

    def __init__(self, translations_dir: Path | None = None):
        self.translations_dir = translations_dir or Path("translations")
        self._translations: dict[str, dict[str, str]] = {}
        self._locales: dict[str, Locale] = {}
        self._default_locale = "en-US"
        self._current_locale = "en-US"

        # Initialize default locales
        self._init_default_locales()

    def _init_default_locales(self) -> None:
        """Initialize default supported locales."""
        locales = [
            Locale(code="en-US", name="English (US)", native_name="English"),
            Locale(
                code="en-GB", name="English (UK)", native_name="English", date_format="DD/MM/YYYY"
            ),
            Locale(code="es-ES", name="Spanish", native_name="Español"),
            Locale(
                code="fr-FR",
                name="French",
                native_name="Français",
                number_decimal=",",
                number_thousand=" ",
            ),
            Locale(
                code="de-DE",
                name="German",
                native_name="Deutsch",
                number_decimal=",",
                number_thousand=".",
            ),
            Locale(code="ja-JP", name="Japanese", native_name="日本語"),
            Locale(code="zh-CN", name="Chinese (Simplified)", native_name="简体中文"),
            Locale(code="ar-SA", name="Arabic", native_name="العربية", direction="rtl"),
            Locale(code="he-IL", name="Hebrew", native_name="עברית", direction="rtl"),
            Locale(code="pt-BR", name="Portuguese (Brazil)", native_name="Português"),
        ]

        for locale in locales:
            self._locales[locale.code] = locale

        # Initialize default English translations
        self._translations["en-US"] = {
            "app.name": "JiraFlow",
            "app.tagline": "AI-Powered Jira Ticket Management",
            "common.save": "Save",
            "common.cancel": "Cancel",
            "common.delete": "Delete",
            "common.edit": "Edit",
            "common.create": "Create",
            "common.search": "Search",
            "common.loading": "Loading...",
            "common.error": "Error",
            "common.success": "Success",
            "tickets.title": "Tickets",
            "tickets.new": "New Ticket",
            "tickets.triage": "Triage",
            "tickets.assign": "Assign",
            "triage.score": "Triage Score",
            "triage.ready": "Ready for Automation",
            "settings.title": "Settings",
            "settings.save": "Save Settings",
        }

    def get_locale(self, code: str) -> Locale | None:
        """Get locale by code."""
        return self._locales.get(code)

    def get_supported_locales(self) -> list[Locale]:
        """Get list of supported locales."""
        return list(self._locales.values())

    def set_locale(self, code: str) -> bool:
        """Set current locale."""
        if code in self._locales:
            self._current_locale = code
            return True
        return False

    def load_translations(self, locale_code: str) -> bool:
        """Load translations for a locale from file."""
        filepath = self.translations_dir / f"{locale_code}.json"

        if not filepath.exists():
            return False

        try:
            with open(filepath) as f:
                self._translations[locale_code] = json.load(f)
            return True
        except Exception as e:
            logger.error(
                "translation_load_failed",
                locale=locale_code,
                error=str(e),
            )
            return False

    def t(
        self,
        key: str,
        locale: str | None = None,
        **kwargs,
    ) -> str:
        """
        Translate a key.

        Args:
            key: Translation key (e.g., "common.save")
            locale: Locale code (uses current if not specified)
            **kwargs: Interpolation values

        Returns:
            Translated string
        """
        locale = locale or self._current_locale

        # Get translation
        translations = self._translations.get(locale, {})
        text = translations.get(key)

        # Fallback to default locale
        if text is None and locale != self._default_locale:
            translations = self._translations.get(self._default_locale, {})
            text = translations.get(key)

        # Fallback to key
        if text is None:
            return key

        # Interpolate values
        if kwargs:
            try:
                text = text.format(**kwargs)
            except KeyError:
                pass

        return text

    def plural(
        self,
        key: str,
        count: int,
        locale: str | None = None,
        **kwargs,
    ) -> str:
        """
        Get pluralized translation.

        Expects keys like "items.zero", "items.one", "items.other"
        """
        locale = locale or self._current_locale

        if count == 0:
            plural_key = f"{key}.zero"
        elif count == 1:
            plural_key = f"{key}.one"
        else:
            plural_key = f"{key}.other"

        text = self.t(plural_key, locale, count=count, **kwargs)

        # Fallback to base key
        if text == plural_key:
            text = self.t(key, locale, count=count, **kwargs)

        return text

    def format_number(
        self,
        value: float,
        locale: str | None = None,
        decimals: int = 2,
    ) -> str:
        """Format number for locale."""
        locale_obj = self._locales.get(locale or self._current_locale)
        if not locale_obj:
            return str(value)

        # Format with locale-specific separators
        integer_part = int(value)
        decimal_part = abs(value - integer_part)

        # Add thousand separators
        int_str = ""
        int_digits = str(abs(integer_part))
        for i, digit in enumerate(reversed(int_digits)):
            if i > 0 and i % 3 == 0:
                int_str = locale_obj.number_thousand + int_str
            int_str = digit + int_str

        if integer_part < 0:
            int_str = "-" + int_str

        if decimals > 0:
            dec_str = f"{decimal_part:.{decimals}f}"[2:]
            return f"{int_str}{locale_obj.number_decimal}{dec_str}"

        return int_str

    def format_date(
        self,
        date: datetime,
        locale: str | None = None,
        format: str | None = None,
    ) -> str:
        """Format date for locale."""
        locale_obj = self._locales.get(locale or self._current_locale)
        if not locale_obj:
            return date.isoformat()

        fmt = format or locale_obj.date_format

        # Convert format string
        fmt = fmt.replace("YYYY", "%Y")
        fmt = fmt.replace("MM", "%m")
        fmt = fmt.replace("DD", "%d")
        fmt = fmt.replace("HH", "%H")
        fmt = fmt.replace("mm", "%M")
        fmt = fmt.replace("ss", "%S")

        return date.strftime(fmt)

    def is_rtl(self, locale: str | None = None) -> bool:
        """Check if locale uses RTL direction."""
        locale_obj = self._locales.get(locale or self._current_locale)
        return locale_obj.direction == "rtl" if locale_obj else False


# Global instances
accessibility_manager = AccessibilityManager()
translation_manager = TranslationManager()
