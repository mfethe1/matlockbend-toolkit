"""
Feature toggles and kill switches for operational control.
"""

import asyncio
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class ToggleState(str, Enum):
    """State of a toggle."""

    ON = "on"
    OFF = "off"
    PERCENTAGE = "percentage"  # Gradual rollout


class ToggleType(str, Enum):
    """Type of toggle."""

    FEATURE = "feature"  # Feature flag
    KILL_SWITCH = "kill_switch"  # Emergency off switch
    EXPERIMENT = "experiment"  # A/B test
    OPS = "ops"  # Operational control


class Toggle(BaseModel):
    """A feature toggle or kill switch."""

    id: str
    name: str
    description: str = ""
    toggle_type: ToggleType = ToggleType.FEATURE
    state: ToggleState = ToggleState.OFF
    percentage: int = 0  # For gradual rollout (0-100)
    enabled_for: list[str] = Field(default_factory=list)  # Specific user/org IDs
    disabled_for: list[str] = Field(default_factory=list)  # Exclusion list
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime | None = None
    owner: str = ""
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ToggleEvaluation(BaseModel):
    """Result of evaluating a toggle."""

    toggle_id: str
    enabled: bool
    reason: str
    evaluated_at: datetime = Field(default_factory=datetime.utcnow)
    context: dict[str, Any] = Field(default_factory=dict)


class ToggleChangeEvent(BaseModel):
    """Event recording a toggle change."""

    toggle_id: str
    old_state: ToggleState
    new_state: ToggleState
    changed_by: str
    changed_at: datetime = Field(default_factory=datetime.utcnow)
    reason: str = ""


class ToggleManager:
    """
    Feature toggle and kill switch management.

    Features:
    - Feature flags for gradual rollout
    - Kill switches for emergency shutoff
    - Percentage-based rollout
    - User/org targeting
    - Audit trail
    - Expiration support
    """

    def __init__(self):
        self._toggles: dict[str, Toggle] = {}
        self._changes: list[ToggleChangeEvent] = []
        self._callbacks: dict[str, list[Callable]] = {}

    def create(
        self,
        toggle_id: str,
        name: str,
        toggle_type: ToggleType = ToggleType.FEATURE,
        state: ToggleState = ToggleState.OFF,
        **kwargs,
    ) -> Toggle:
        """Create a new toggle."""
        toggle = Toggle(
            id=toggle_id,
            name=name,
            toggle_type=toggle_type,
            state=state,
            **kwargs,
        )

        self._toggles[toggle_id] = toggle

        logger.info(
            "toggle_created",
            toggle_id=toggle_id,
            toggle_type=toggle_type.value,
            state=state.value,
        )

        return toggle

    def get(self, toggle_id: str) -> Toggle | None:
        """Get a toggle by ID."""
        return self._toggles.get(toggle_id)

    def delete(self, toggle_id: str) -> None:
        """Delete a toggle."""
        self._toggles.pop(toggle_id, None)

    def set_state(
        self,
        toggle_id: str,
        state: ToggleState,
        changed_by: str = "system",
        reason: str = "",
    ) -> Toggle | None:
        """Set toggle state with audit trail."""
        toggle = self._toggles.get(toggle_id)
        if not toggle:
            return None

        old_state = toggle.state

        # Record change
        change = ToggleChangeEvent(
            toggle_id=toggle_id,
            old_state=old_state,
            new_state=state,
            changed_by=changed_by,
            reason=reason,
        )
        self._changes.append(change)

        # Update toggle
        toggle.state = state
        toggle.updated_at = datetime.now(UTC)

        logger.info(
            "toggle_state_changed",
            toggle_id=toggle_id,
            old_state=old_state.value,
            new_state=state.value,
            changed_by=changed_by,
        )

        # Notify callbacks
        self._notify_callbacks(toggle_id, toggle)

        return toggle

    def enable(self, toggle_id: str, changed_by: str = "system") -> Toggle | None:
        """Enable a toggle."""
        return self.set_state(toggle_id, ToggleState.ON, changed_by, "Enabled")

    def disable(self, toggle_id: str, changed_by: str = "system") -> Toggle | None:
        """Disable a toggle."""
        return self.set_state(toggle_id, ToggleState.OFF, changed_by, "Disabled")

    def set_percentage(
        self,
        toggle_id: str,
        percentage: int,
        changed_by: str = "system",
    ) -> Toggle | None:
        """Set percentage for gradual rollout."""
        toggle = self._toggles.get(toggle_id)
        if not toggle:
            return None

        toggle.state = ToggleState.PERCENTAGE
        toggle.percentage = max(0, min(100, percentage))
        toggle.updated_at = datetime.now(UTC)

        self._changes.append(
            ToggleChangeEvent(
                toggle_id=toggle_id,
                old_state=toggle.state,
                new_state=ToggleState.PERCENTAGE,
                changed_by=changed_by,
                reason=f"Set to {percentage}%",
            )
        )

        logger.info(
            "toggle_percentage_set",
            toggle_id=toggle_id,
            percentage=percentage,
        )

        return toggle

    def _compute_hash(self, value: str) -> int:
        """Compute consistent hash for percentage rollout."""
        import hashlib

        return int(hashlib.md5(value.encode()).hexdigest(), 16) % 100

    def is_enabled(
        self,
        toggle_id: str,
        context: dict[str, Any] | None = None,
    ) -> ToggleEvaluation:
        """
        Evaluate if a toggle is enabled for given context.

        Context can include:
        - user_id: User identifier
        - org_id: Organization identifier
        - environment: Current environment
        - Any other relevant context
        """
        toggle = self._toggles.get(toggle_id)
        context = context or {}

        if not toggle:
            return ToggleEvaluation(
                toggle_id=toggle_id,
                enabled=False,
                reason="Toggle not found",
                context=context,
            )

        # Check expiration
        if toggle.expires_at and toggle.expires_at < datetime.now(UTC):
            return ToggleEvaluation(
                toggle_id=toggle_id,
                enabled=False,
                reason="Toggle expired",
                context=context,
            )

        # Check explicit disable list
        user_id = context.get("user_id", "")
        org_id = context.get("org_id", "")

        if user_id in toggle.disabled_for or org_id in toggle.disabled_for:
            return ToggleEvaluation(
                toggle_id=toggle_id,
                enabled=False,
                reason="Explicitly disabled",
                context=context,
            )

        # Check explicit enable list
        if user_id in toggle.enabled_for or org_id in toggle.enabled_for:
            return ToggleEvaluation(
                toggle_id=toggle_id,
                enabled=True,
                reason="Explicitly enabled",
                context=context,
            )

        # Evaluate based on state
        if toggle.state == ToggleState.ON:
            return ToggleEvaluation(
                toggle_id=toggle_id,
                enabled=True,
                reason="Toggle is ON",
                context=context,
            )

        elif toggle.state == ToggleState.OFF:
            return ToggleEvaluation(
                toggle_id=toggle_id,
                enabled=False,
                reason="Toggle is OFF",
                context=context,
            )

        elif toggle.state == ToggleState.PERCENTAGE:
            # Use consistent hashing for percentage rollout
            hash_input = f"{toggle_id}:{user_id or org_id}"
            hash_value = self._compute_hash(hash_input)
            enabled = hash_value < toggle.percentage

            return ToggleEvaluation(
                toggle_id=toggle_id,
                enabled=enabled,
                reason=f"Percentage rollout ({toggle.percentage}%): {'in' if enabled else 'out'}",
                context=context,
            )

        return ToggleEvaluation(
            toggle_id=toggle_id,
            enabled=False,
            reason="Unknown state",
            context=context,
        )

    def register_callback(self, toggle_id: str, callback: Callable) -> None:
        """Register callback for toggle changes."""
        if toggle_id not in self._callbacks:
            self._callbacks[toggle_id] = []
        self._callbacks[toggle_id].append(callback)

    def _notify_callbacks(self, toggle_id: str, toggle: Toggle) -> None:
        """Notify registered callbacks of toggle change."""
        for callback in self._callbacks.get(toggle_id, []):
            try:
                if asyncio.iscoroutinefunction(callback):
                    asyncio.create_task(callback(toggle))
                else:
                    callback(toggle)
            except Exception as e:
                logger.error(
                    "toggle_callback_error",
                    toggle_id=toggle_id,
                    error=str(e),
                )

    def list_toggles(
        self,
        toggle_type: ToggleType | None = None,
        tag: str | None = None,
    ) -> list[Toggle]:
        """List toggles with optional filtering."""
        toggles = list(self._toggles.values())

        if toggle_type:
            toggles = [t for t in toggles if t.toggle_type == toggle_type]

        if tag:
            toggles = [t for t in toggles if tag in t.tags]

        return toggles

    def get_changes(
        self,
        toggle_id: str | None = None,
        limit: int = 100,
    ) -> list[ToggleChangeEvent]:
        """Get toggle change history."""
        changes = self._changes

        if toggle_id:
            changes = [c for c in changes if c.toggle_id == toggle_id]

        return changes[-limit:]


class KillSwitch:
    """
    Emergency kill switch for critical operations.

    Usage:
        kill_switch = KillSwitch("external_api")

        if kill_switch.is_active():
            return fallback_response()

        # Normal operation
        result = await external_api.call()
    """

    def __init__(
        self,
        name: str,
        description: str = "",
        auto_enable_on_errors: int | None = None,
        auto_disable_after: timedelta | None = None,
    ):
        self.name = name
        self.description = description
        self.auto_enable_on_errors = auto_enable_on_errors
        self.auto_disable_after = auto_disable_after

        self._active = False
        self._activated_at: datetime | None = None
        self._error_count = 0
        self._last_error: datetime | None = None

        # Register with toggle manager
        toggle_manager.create(
            toggle_id=f"kill_switch_{name}",
            name=f"Kill Switch: {name}",
            description=description,
            toggle_type=ToggleType.KILL_SWITCH,
            state=ToggleState.OFF,
        )

    def is_active(self) -> bool:
        """Check if kill switch is active."""
        # Check auto-disable
        if self._active and self.auto_disable_after and self._activated_at:
            if datetime.now(UTC) - self._activated_at > self.auto_disable_after:
                self.deactivate("Auto-disabled after timeout")

        return self._active

    def activate(self, reason: str = "Manual activation") -> None:
        """Activate the kill switch."""
        self._active = True
        self._activated_at = datetime.now(UTC)

        toggle_manager.set_state(
            f"kill_switch_{self.name}",
            ToggleState.ON,
            reason=reason,
        )

        logger.warning(
            "kill_switch_activated",
            name=self.name,
            reason=reason,
        )

    def deactivate(self, reason: str = "Manual deactivation") -> None:
        """Deactivate the kill switch."""
        self._active = False
        self._activated_at = None
        self._error_count = 0

        toggle_manager.set_state(
            f"kill_switch_{self.name}",
            ToggleState.OFF,
            reason=reason,
        )

        logger.info(
            "kill_switch_deactivated",
            name=self.name,
            reason=reason,
        )

    def record_error(self, error: Exception | None = None) -> None:
        """Record an error, potentially triggering auto-enable."""
        self._error_count += 1
        self._last_error = datetime.now(UTC)

        if self.auto_enable_on_errors and self._error_count >= self.auto_enable_on_errors:
            self.activate(f"Auto-enabled after {self._error_count} errors")

    def reset_errors(self) -> None:
        """Reset error count."""
        self._error_count = 0


# Global toggle manager
toggle_manager = ToggleManager()

# Create common kill switches
external_api_kill_switch = KillSwitch(
    "external_api",
    "Kill switch for all external API calls",
    auto_enable_on_errors=10,
    auto_disable_after=timedelta(minutes=30),
)

ai_processing_kill_switch = KillSwitch(
    "ai_processing",
    "Kill switch for AI/ML processing",
    auto_enable_on_errors=5,
)

webhook_kill_switch = KillSwitch(
    "webhooks",
    "Kill switch for outgoing webhooks",
    auto_enable_on_errors=20,
)
