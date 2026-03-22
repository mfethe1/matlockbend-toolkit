"""
Alerting System for Observability.

Provides alert definitions, routing, and notification:
- Alert rule definitions
- Threshold-based alerting
- Alert grouping and deduplication
- Multi-channel notifications
- Silence rules
"""

import hashlib
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any


class AlertSeverity(str, Enum):
    """Alert severity levels."""

    CRITICAL = "critical"
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class AlertState(str, Enum):
    """Alert lifecycle states."""

    PENDING = "pending"
    FIRING = "firing"
    RESOLVED = "resolved"
    SILENCED = "silenced"


class ComparisonOp(str, Enum):
    """Comparison operators for thresholds."""

    GT = "gt"  # Greater than
    GTE = "gte"  # Greater than or equal
    LT = "lt"  # Less than
    LTE = "lte"  # Less than or equal
    EQ = "eq"  # Equal
    NEQ = "neq"  # Not equal


@dataclass
class AlertRule:
    """Definition of an alert rule."""

    rule_id: str
    name: str
    description: str = ""
    severity: AlertSeverity = AlertSeverity.WARNING
    metric_name: str = ""
    threshold: float = 0
    comparison: ComparisonOp = ComparisonOp.GT
    duration_seconds: int = 60  # How long condition must persist
    labels: dict[str, str] = field(default_factory=dict)
    annotations: dict[str, str] = field(default_factory=dict)
    enabled: bool = True

    def evaluate(self, value: float) -> bool:
        """Evaluate if the rule condition is met."""
        if self.comparison == ComparisonOp.GT:
            return value > self.threshold
        elif self.comparison == ComparisonOp.GTE:
            return value >= self.threshold
        elif self.comparison == ComparisonOp.LT:
            return value < self.threshold
        elif self.comparison == ComparisonOp.LTE:
            return value <= self.threshold
        elif self.comparison == ComparisonOp.EQ:
            return value == self.threshold
        elif self.comparison == ComparisonOp.NEQ:
            return value != self.threshold
        return False

    def fingerprint(self) -> str:
        """Generate unique fingerprint for this rule."""
        source = f"{self.rule_id}:{self.metric_name}:{sorted(self.labels.items())}"
        return hashlib.sha256(source.encode()).hexdigest()[:16]


@dataclass
class Alert:
    """An active or historical alert."""

    alert_id: str
    rule_id: str
    name: str
    description: str = ""
    severity: AlertSeverity = AlertSeverity.WARNING
    state: AlertState = AlertState.PENDING
    labels: dict[str, str] = field(default_factory=dict)
    annotations: dict[str, str] = field(default_factory=dict)
    value: float = 0
    threshold: float = 0
    started_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    fired_at: datetime | None = None
    resolved_at: datetime | None = None
    last_evaluated: datetime = field(default_factory=lambda: datetime.now(UTC))
    notification_sent: bool = False
    fingerprint: str = ""

    def fire(self) -> None:
        """Transition alert to firing state."""
        self.state = AlertState.FIRING
        self.fired_at = datetime.now(UTC)

    def resolve(self) -> None:
        """Transition alert to resolved state."""
        self.state = AlertState.RESOLVED
        self.resolved_at = datetime.now(UTC)

    def silence(self) -> None:
        """Silence the alert."""
        self.state = AlertState.SILENCED

    @property
    def duration(self) -> timedelta:
        """Duration since alert started."""
        end = self.resolved_at or datetime.now(UTC)
        return end - self.started_at

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "alert_id": self.alert_id,
            "rule_id": self.rule_id,
            "name": self.name,
            "severity": self.severity.value,
            "state": self.state.value,
            "labels": self.labels,
            "value": self.value,
            "threshold": self.threshold,
            "started_at": self.started_at.isoformat(),
            "fired_at": self.fired_at.isoformat() if self.fired_at else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "duration_seconds": self.duration.total_seconds(),
        }


@dataclass
class SilenceRule:
    """Rule to silence alerts."""

    silence_id: str
    matchers: dict[str, str]  # Label matchers
    starts_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    ends_at: datetime | None = None
    created_by: str = ""
    comment: str = ""

    def matches(self, alert: Alert) -> bool:
        """Check if alert matches this silence rule."""
        if self.ends_at and datetime.now(UTC) > self.ends_at:
            return False

        for key, value in self.matchers.items():
            if alert.labels.get(key) != value:
                return False
        return True

    @property
    def is_active(self) -> bool:
        """Check if silence is currently active."""
        now = datetime.now(UTC)
        if now < self.starts_at:
            return False
        if self.ends_at and now > self.ends_at:
            return False
        return True


@dataclass
class AlertGroup:
    """Group of related alerts for batching notifications."""

    group_key: str
    alerts: list[Alert] = field(default_factory=list)
    labels: dict[str, str] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    last_notification: datetime | None = None

    def add_alert(self, alert: Alert) -> None:
        """Add alert to group."""
        # Deduplicate by fingerprint
        existing = {a.fingerprint for a in self.alerts}
        if alert.fingerprint not in existing:
            self.alerts.append(alert)

    @property
    def severity(self) -> AlertSeverity:
        """Get highest severity in group."""
        severity_order = [
            AlertSeverity.CRITICAL,
            AlertSeverity.ERROR,
            AlertSeverity.WARNING,
            AlertSeverity.INFO,
        ]
        for sev in severity_order:
            if any(a.severity == sev for a in self.alerts):
                return sev
        return AlertSeverity.INFO


class NotificationChannel(ABC):
    """Base class for notification channels."""

    @abstractmethod
    async def send(self, alert_group: AlertGroup) -> bool:
        """Send notification for alert group."""
        pass


class LogNotificationChannel(NotificationChannel):
    """Log-based notification channel for development."""

    def __init__(self, logger: Callable[[str], None] | None = None) -> None:
        self._logger = logger or print

    async def send(self, alert_group: AlertGroup) -> bool:
        """Log the alert group."""
        msg = f"[ALERT] {alert_group.severity.value.upper()}: {len(alert_group.alerts)} alerts in group {alert_group.group_key}"
        for alert in alert_group.alerts:
            msg += f"\n  - {alert.name}: {alert.value} (threshold: {alert.threshold})"
        self._logger(msg)
        return True


class WebhookNotificationChannel(NotificationChannel):
    """Webhook-based notification channel."""

    def __init__(self, url: str, headers: dict[str, str] | None = None) -> None:
        self._url = url
        self._headers = headers or {}

    async def send(self, alert_group: AlertGroup) -> bool:
        """Send webhook notification."""
        try:
            # Use aiohttp if available, otherwise httpx
            payload = {
                "group_key": alert_group.group_key,
                "severity": alert_group.severity.value,
                "alerts": [a.to_dict() for a in alert_group.alerts],
                "timestamp": datetime.now(UTC).isoformat(),
            }

            try:
                import aiohttp

                async with aiohttp.ClientSession() as session:
                    async with session.post(
                        self._url,
                        json=payload,
                        headers=self._headers,
                        timeout=aiohttp.ClientTimeout(total=10),
                    ) as response:
                        return response.status < 400
            except ImportError:
                import httpx

                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        self._url,
                        json=payload,
                        headers=self._headers,
                        timeout=10,
                    )
                    return response.status_code < 400
        except Exception:
            return False


class AlertManager:
    """Manages alert lifecycle and notifications."""

    def __init__(
        self,
        group_wait: int = 30,
        group_interval: int = 300,
        repeat_interval: int = 3600,
    ) -> None:
        self._rules: dict[str, AlertRule] = {}
        self._alerts: dict[str, Alert] = {}
        self._silences: dict[str, SilenceRule] = {}
        self._groups: dict[str, AlertGroup] = {}
        self._channels: list[NotificationChannel] = []
        self._pending_conditions: dict[str, datetime] = {}

        # Timing configuration
        self._group_wait = group_wait  # Wait before first notification
        self._group_interval = group_interval  # Min interval between group notifications
        self._repeat_interval = repeat_interval  # Interval for repeating notifications

    def add_rule(self, rule: AlertRule) -> None:
        """Add an alert rule."""
        self._rules[rule.rule_id] = rule

    def remove_rule(self, rule_id: str) -> bool:
        """Remove an alert rule."""
        if rule_id in self._rules:
            del self._rules[rule_id]
            return True
        return False

    def add_channel(self, channel: NotificationChannel) -> None:
        """Add a notification channel."""
        self._channels.append(channel)

    def add_silence(self, silence: SilenceRule) -> None:
        """Add a silence rule."""
        self._silences[silence.silence_id] = silence

    def remove_silence(self, silence_id: str) -> bool:
        """Remove a silence rule."""
        if silence_id in self._silences:
            del self._silences[silence_id]
            return True
        return False

    def evaluate_rule(
        self, rule_id: str, value: float, labels: dict[str, str] | None = None
    ) -> Alert | None:
        """Evaluate a rule against a value."""
        rule = self._rules.get(rule_id)
        if not rule or not rule.enabled:
            return None

        fingerprint = rule.fingerprint()
        condition_met = rule.evaluate(value)

        if condition_met:
            # Check if condition has been pending long enough
            if fingerprint not in self._pending_conditions:
                self._pending_conditions[fingerprint] = datetime.now(UTC)

            pending_duration = (
                datetime.now(UTC) - self._pending_conditions[fingerprint]
            ).total_seconds()

            if pending_duration >= rule.duration_seconds:
                # Condition met for required duration, create or update alert
                if fingerprint in self._alerts:
                    alert = self._alerts[fingerprint]
                    alert.value = value
                    alert.last_evaluated = datetime.now(UTC)
                else:
                    import uuid

                    alert = Alert(
                        alert_id=uuid.uuid4().hex[:12],
                        rule_id=rule.rule_id,
                        name=rule.name,
                        description=rule.description,
                        severity=rule.severity,
                        state=AlertState.PENDING,
                        labels={**rule.labels, **(labels or {})},
                        annotations=rule.annotations,
                        value=value,
                        threshold=rule.threshold,
                        fingerprint=fingerprint,
                    )
                    alert.fire()
                    self._alerts[fingerprint] = alert
                    self._add_to_group(alert)

                return self._alerts[fingerprint]
        else:
            # Condition not met, clear pending and resolve any active alert
            if fingerprint in self._pending_conditions:
                del self._pending_conditions[fingerprint]

            if fingerprint in self._alerts:
                alert = self._alerts[fingerprint]
                if alert.state == AlertState.FIRING:
                    alert.resolve()
                    return alert

        return None

    def _add_to_group(self, alert: Alert) -> None:
        """Add alert to appropriate group."""
        # Group by severity and rule_id
        group_key = f"{alert.severity.value}:{alert.rule_id}"

        if group_key not in self._groups:
            self._groups[group_key] = AlertGroup(
                group_key=group_key,
                labels={"severity": alert.severity.value, "rule_id": alert.rule_id},
            )

        self._groups[group_key].add_alert(alert)

    def _is_silenced(self, alert: Alert) -> bool:
        """Check if alert is silenced."""
        for silence in self._silences.values():
            if silence.is_active and silence.matches(alert):
                return True
        return False

    async def process_notifications(self) -> int:
        """Process pending notifications, return count sent."""
        sent = 0
        now = datetime.now(UTC)

        for group in self._groups.values():
            # Filter out silenced alerts
            active_alerts = [
                a for a in group.alerts if not self._is_silenced(a) and a.state == AlertState.FIRING
            ]

            if not active_alerts:
                continue

            # Check timing
            if group.last_notification:
                since_last = (now - group.last_notification).total_seconds()
                if since_last < self._group_interval:
                    continue
            else:
                # First notification, check group_wait
                since_created = (now - group.created_at).total_seconds()
                if since_created < self._group_wait:
                    continue

            # Send to all channels
            notification_group = AlertGroup(
                group_key=group.group_key,
                alerts=active_alerts,
                labels=group.labels,
            )

            for channel in self._channels:
                try:
                    await channel.send(notification_group)
                    sent += 1
                except Exception:
                    pass

            group.last_notification = now

            # Mark alerts as notified
            for alert in active_alerts:
                alert.notification_sent = True

        return sent

    def get_active_alerts(self) -> list[Alert]:
        """Get all active (firing) alerts."""
        return [a for a in self._alerts.values() if a.state == AlertState.FIRING]

    def get_alert_by_id(self, alert_id: str) -> Alert | None:
        """Get alert by ID."""
        for alert in self._alerts.values():
            if alert.alert_id == alert_id:
                return alert
        return None

    def get_alerts_by_severity(self, severity: AlertSeverity) -> list[Alert]:
        """Get alerts by severity."""
        return [
            a
            for a in self._alerts.values()
            if a.severity == severity and a.state == AlertState.FIRING
        ]

    def get_alert_stats(self) -> dict[str, Any]:
        """Get alert statistics."""
        alerts = list(self._alerts.values())
        firing = [a for a in alerts if a.state == AlertState.FIRING]
        resolved = [a for a in alerts if a.state == AlertState.RESOLVED]

        return {
            "total": len(alerts),
            "firing": len(firing),
            "resolved": len(resolved),
            "silenced": len([a for a in alerts if a.state == AlertState.SILENCED]),
            "by_severity": {
                sev.value: len([a for a in firing if a.severity == sev]) for sev in AlertSeverity
            },
            "rules_count": len(self._rules),
            "silences_count": len([s for s in self._silences.values() if s.is_active]),
        }

    def clear_resolved(self, older_than_seconds: int = 86400) -> int:
        """Clear resolved alerts older than specified time."""
        cutoff = datetime.now(UTC) - timedelta(seconds=older_than_seconds)
        to_remove = [
            fp
            for fp, alert in self._alerts.items()
            if alert.state == AlertState.RESOLVED
            and alert.resolved_at
            and alert.resolved_at < cutoff
        ]

        for fp in to_remove:
            del self._alerts[fp]

        return len(to_remove)


# Convenience functions
_alert_manager: AlertManager | None = None


def get_alert_manager() -> AlertManager:
    """Get or create global alert manager."""
    global _alert_manager
    if _alert_manager is None:
        _alert_manager = AlertManager()
    return _alert_manager


def set_alert_manager(manager: AlertManager) -> None:
    """Set global alert manager."""
    global _alert_manager
    _alert_manager = manager


def create_rule(
    rule_id: str,
    name: str,
    metric_name: str,
    threshold: float,
    comparison: ComparisonOp = ComparisonOp.GT,
    severity: AlertSeverity = AlertSeverity.WARNING,
    duration_seconds: int = 60,
    description: str = "",
    labels: dict[str, str] | None = None,
) -> AlertRule:
    """Create and register an alert rule."""
    rule = AlertRule(
        rule_id=rule_id,
        name=name,
        description=description,
        severity=severity,
        metric_name=metric_name,
        threshold=threshold,
        comparison=comparison,
        duration_seconds=duration_seconds,
        labels=labels or {},
    )
    get_alert_manager().add_rule(rule)
    return rule


def evaluate_metric(
    rule_id: str, value: float, labels: dict[str, str] | None = None
) -> Alert | None:
    """Evaluate a metric against a rule."""
    return get_alert_manager().evaluate_rule(rule_id, value, labels)
