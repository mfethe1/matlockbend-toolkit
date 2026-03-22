"""
Monitoring and Alerting System.

Provides comprehensive monitoring and alerting:
- Real-time metrics collection
- Custom alert rules and thresholds
- Multi-channel alert delivery
- Alert aggregation and correlation
- On-call management
- Incident tracking
- Dashboard metrics
"""

import hashlib
import re
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any


class MetricType(Enum):
    """Types of metrics."""

    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    SUMMARY = "summary"
    TIMER = "timer"


class AlertSeverity(Enum):
    """Alert severity levels."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class AlertStatus(Enum):
    """Alert status."""

    FIRING = "firing"
    PENDING = "pending"
    RESOLVED = "resolved"
    ACKNOWLEDGED = "acknowledged"
    SILENCED = "silenced"


class ComparisonOperator(Enum):
    """Comparison operators for alert rules."""

    GREATER_THAN = "gt"
    GREATER_THAN_OR_EQUAL = "gte"
    LESS_THAN = "lt"
    LESS_THAN_OR_EQUAL = "lte"
    EQUAL = "eq"
    NOT_EQUAL = "neq"


class AggregationType(Enum):
    """Aggregation types for metrics."""

    SUM = "sum"
    AVG = "avg"
    MIN = "min"
    MAX = "max"
    COUNT = "count"
    P50 = "p50"
    P95 = "p95"
    P99 = "p99"


class AlertChannel(Enum):
    """Alert notification channels."""

    EMAIL = "email"
    SLACK = "slack"
    PAGERDUTY = "pagerduty"
    WEBHOOK = "webhook"
    SMS = "sms"
    OPSGENIE = "opsgenie"


@dataclass
class MetricLabel:
    """Label for a metric."""

    key: str
    value: str


@dataclass
class MetricPoint:
    """A single metric data point."""

    timestamp: datetime
    value: float
    labels: dict[str, str] = field(default_factory=dict)


@dataclass
class Metric:
    """A metric with its metadata and data points."""

    name: str
    metric_type: MetricType
    description: str = ""
    unit: str = ""
    labels: list[str] = field(default_factory=list)
    points: list[MetricPoint] = field(default_factory=list)
    retention_hours: int = 168  # 7 days default

    def add_point(self, value: float, labels: dict[str, str] | None = None) -> None:
        """Add a data point to the metric."""
        self.points.append(MetricPoint(timestamp=datetime.now(), value=value, labels=labels or {}))

        # Trim old points
        cutoff = datetime.now() - timedelta(hours=self.retention_hours)
        self.points = [p for p in self.points if p.timestamp > cutoff]

    def get_latest_value(self, labels: dict[str, str] | None = None) -> float | None:
        """Get the most recent value for the metric."""
        matching = self.points
        if labels:
            matching = [p for p in matching if all(p.labels.get(k) == v for k, v in labels.items())]

        if not matching:
            return None

        return max(matching, key=lambda p: p.timestamp).value

    def get_aggregated_value(
        self,
        aggregation: AggregationType,
        window_minutes: int = 5,
        labels: dict[str, str] | None = None,
    ) -> float | None:
        """Get aggregated value over a time window."""
        cutoff = datetime.now() - timedelta(minutes=window_minutes)
        matching = [p for p in self.points if p.timestamp > cutoff]

        if labels:
            matching = [p for p in matching if all(p.labels.get(k) == v for k, v in labels.items())]

        if not matching:
            return None

        values = [p.value for p in matching]

        if aggregation == AggregationType.SUM:
            return sum(values)
        elif aggregation == AggregationType.AVG:
            return sum(values) / len(values)
        elif aggregation == AggregationType.MIN:
            return min(values)
        elif aggregation == AggregationType.MAX:
            return max(values)
        elif aggregation == AggregationType.COUNT:
            return float(len(values))
        elif aggregation == AggregationType.P50:
            return self._percentile(values, 50)
        elif aggregation == AggregationType.P95:
            return self._percentile(values, 95)
        elif aggregation == AggregationType.P99:
            return self._percentile(values, 99)

        return None

    def _percentile(self, values: list[float], percentile: int) -> float:
        """Calculate percentile of values."""
        sorted_values = sorted(values)
        index = (percentile / 100) * (len(sorted_values) - 1)
        lower = int(index)
        upper = lower + 1

        if upper >= len(sorted_values):
            return sorted_values[-1]

        fraction = index - lower
        return sorted_values[lower] + fraction * (sorted_values[upper] - sorted_values[lower])


@dataclass
class AlertRule:
    """Rule for generating alerts."""

    rule_id: str
    name: str
    description: str
    metric_name: str
    operator: ComparisonOperator
    threshold: float
    severity: AlertSeverity
    aggregation: AggregationType = AggregationType.AVG
    window_minutes: int = 5
    evaluation_interval_seconds: int = 60
    for_duration_minutes: int = 0  # Alert must be true for this duration
    labels: dict[str, str] = field(default_factory=dict)
    annotations: dict[str, str] = field(default_factory=dict)
    notification_channels: list[AlertChannel] = field(default_factory=list)
    runbook_url: str = ""
    enabled: bool = True

    def evaluate(self, value: float) -> bool:
        """Evaluate the rule against a value."""
        if self.operator == ComparisonOperator.GREATER_THAN:
            return value > self.threshold
        elif self.operator == ComparisonOperator.GREATER_THAN_OR_EQUAL:
            return value >= self.threshold
        elif self.operator == ComparisonOperator.LESS_THAN:
            return value < self.threshold
        elif self.operator == ComparisonOperator.LESS_THAN_OR_EQUAL:
            return value <= self.threshold
        elif self.operator == ComparisonOperator.EQUAL:
            return value == self.threshold
        elif self.operator == ComparisonOperator.NOT_EQUAL:
            return value != self.threshold
        return False


@dataclass
class Alert:
    """An active alert instance."""

    alert_id: str
    rule: AlertRule
    status: AlertStatus
    current_value: float
    fired_at: datetime
    resolved_at: datetime | None = None
    acknowledged_at: datetime | None = None
    acknowledged_by: str | None = None
    silenced_until: datetime | None = None
    labels: dict[str, str] = field(default_factory=dict)
    annotations: dict[str, str] = field(default_factory=dict)
    notification_count: int = 0
    last_notification: datetime | None = None

    @property
    def is_firing(self) -> bool:
        """Check if alert is currently firing."""
        return self.status == AlertStatus.FIRING

    @property
    def duration(self) -> timedelta:
        """Get alert duration."""
        end_time = self.resolved_at or datetime.now()
        return end_time - self.fired_at


@dataclass
class AlertGroup:
    """Group of related alerts."""

    group_id: str
    group_key: str  # e.g., "service=api,environment=production"
    alerts: list[Alert] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)

    @property
    def severity(self) -> AlertSeverity:
        """Get highest severity in group."""
        severity_order = [
            AlertSeverity.CRITICAL,
            AlertSeverity.HIGH,
            AlertSeverity.MEDIUM,
            AlertSeverity.LOW,
            AlertSeverity.INFO,
        ]
        for sev in severity_order:
            if any(a.rule.severity == sev and a.is_firing for a in self.alerts):
                return sev
        return AlertSeverity.INFO


@dataclass
class SilenceRule:
    """Rule for silencing alerts."""

    silence_id: str
    created_by: str
    reason: str
    matchers: dict[str, str]  # Label matchers
    starts_at: datetime
    ends_at: datetime
    created_at: datetime = field(default_factory=datetime.now)

    def matches(self, alert: Alert) -> bool:
        """Check if alert matches silence rule."""
        if datetime.now() < self.starts_at or datetime.now() > self.ends_at:
            return False

        return all(
            alert.labels.get(k) == v or alert.rule.labels.get(k) == v
            for k, v in self.matchers.items()
        )


@dataclass
class OnCallSchedule:
    """On-call rotation schedule."""

    schedule_id: str
    name: str
    team: str
    rotation_type: str  # daily, weekly
    members: list[str]
    current_index: int = 0
    rotation_start: datetime = field(default_factory=datetime.now)
    escalation_minutes: int = 15

    def get_current_oncall(self) -> str:
        """Get current on-call person."""
        if not self.members:
            return ""
        return self.members[self.current_index % len(self.members)]

    def rotate(self) -> None:
        """Move to next person in rotation."""
        if self.members:
            self.current_index = (self.current_index + 1) % len(self.members)
            self.rotation_start = datetime.now()


@dataclass
class Incident:
    """An incident triggered by alerts."""

    incident_id: str
    title: str
    description: str
    severity: AlertSeverity
    status: str  # open, investigating, mitigating, resolved
    triggered_by: list[str] = field(default_factory=list)  # Alert IDs
    assigned_to: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    acknowledged_at: datetime | None = None
    resolved_at: datetime | None = None
    timeline: list[dict[str, Any]] = field(default_factory=list)
    labels: dict[str, str] = field(default_factory=dict)

    def add_timeline_event(self, event_type: str, message: str, user: str = "") -> None:
        """Add event to incident timeline."""
        self.timeline.append(
            {"timestamp": datetime.now(), "type": event_type, "message": message, "user": user}
        )

    @property
    def duration(self) -> timedelta | None:
        """Get incident duration."""
        if self.resolved_at:
            return self.resolved_at - self.created_at
        return None


@dataclass
class DashboardPanel:
    """A panel in a monitoring dashboard."""

    panel_id: str
    title: str
    panel_type: str  # graph, gauge, stat, table
    metrics: list[str]
    aggregation: AggregationType = AggregationType.AVG
    time_range_minutes: int = 60
    thresholds: list[tuple[float, str]] = field(default_factory=list)  # (value, color)
    labels: dict[str, str] = field(default_factory=dict)


@dataclass
class Dashboard:
    """A monitoring dashboard."""

    dashboard_id: str
    name: str
    description: str = ""
    panels: list[DashboardPanel] = field(default_factory=list)
    refresh_interval_seconds: int = 30
    time_range_hours: int = 1
    tags: list[str] = field(default_factory=list)
    created_by: str = ""
    created_at: datetime = field(default_factory=datetime.now)


class MetricRegistry:
    """Registry for all metrics."""

    def __init__(self) -> None:
        self._metrics: dict[str, Metric] = {}

    def register(
        self,
        name: str,
        metric_type: MetricType,
        description: str = "",
        unit: str = "",
        labels: list[str] | None = None,
    ) -> Metric:
        """Register a new metric."""
        if name in self._metrics:
            return self._metrics[name]

        metric = Metric(
            name=name,
            metric_type=metric_type,
            description=description,
            unit=unit,
            labels=labels or [],
        )
        self._metrics[name] = metric
        return metric

    def get(self, name: str) -> Metric | None:
        """Get a metric by name."""
        return self._metrics.get(name)

    def record(self, name: str, value: float, labels: dict[str, str] | None = None) -> None:
        """Record a value for a metric."""
        metric = self._metrics.get(name)
        if metric:
            metric.add_point(value, labels)

    def increment(
        self, name: str, labels: dict[str, str] | None = None, delta: float = 1.0
    ) -> None:
        """Increment a counter metric."""
        metric = self._metrics.get(name)
        if metric and metric.metric_type == MetricType.COUNTER:
            current = metric.get_latest_value(labels) or 0
            metric.add_point(current + delta, labels)

    def list_metrics(self, pattern: str | None = None) -> list[Metric]:
        """List all metrics, optionally filtered by pattern."""
        metrics = list(self._metrics.values())
        if pattern:
            regex = re.compile(pattern)
            metrics = [m for m in metrics if regex.match(m.name)]
        return metrics


class AlertManager:
    """Manages alert rules and active alerts."""

    def __init__(self) -> None:
        self._rules: dict[str, AlertRule] = {}
        self._alerts: dict[str, Alert] = {}
        self._pending_alerts: dict[str, datetime] = {}  # rule_id -> first_firing_time
        self._silences: dict[str, SilenceRule] = {}
        self._alert_history: list[Alert] = []

    def add_rule(self, rule: AlertRule) -> None:
        """Add an alert rule."""
        self._rules[rule.rule_id] = rule

    def remove_rule(self, rule_id: str) -> None:
        """Remove an alert rule."""
        self._rules.pop(rule_id, None)

    def get_rule(self, rule_id: str) -> AlertRule | None:
        """Get an alert rule by ID."""
        return self._rules.get(rule_id)

    def list_rules(self, enabled_only: bool = True) -> list[AlertRule]:
        """List all alert rules."""
        rules = list(self._rules.values())
        if enabled_only:
            rules = [r for r in rules if r.enabled]
        return rules

    def evaluate_rules(self, metric_registry: MetricRegistry) -> list[Alert]:
        """Evaluate all rules against current metrics."""
        new_alerts: list[Alert] = []

        for rule in self._rules.values():
            if not rule.enabled:
                continue

            metric = metric_registry.get(rule.metric_name)
            if not metric:
                continue

            value = metric.get_aggregated_value(rule.aggregation, rule.window_minutes, rule.labels)

            if value is None:
                continue

            is_firing = rule.evaluate(value)

            alert_key = f"{rule.rule_id}_{hash(frozenset(rule.labels.items()))}"

            if is_firing:
                if alert_key not in self._pending_alerts:
                    self._pending_alerts[alert_key] = datetime.now()

                pending_duration = datetime.now() - self._pending_alerts[alert_key]

                if pending_duration >= timedelta(minutes=rule.for_duration_minutes):
                    if alert_key not in self._alerts:
                        alert = self._create_alert(rule, value)
                        new_alerts.append(alert)
                        self._alerts[alert_key] = alert
                    else:
                        # Update existing alert
                        self._alerts[alert_key].current_value = value
            else:
                # Condition cleared
                self._pending_alerts.pop(alert_key, None)

                if alert_key in self._alerts:
                    alert = self._alerts[alert_key]
                    if alert.status == AlertStatus.FIRING:
                        alert.status = AlertStatus.RESOLVED
                        alert.resolved_at = datetime.now()
                        self._alert_history.append(alert)
                        del self._alerts[alert_key]

        return new_alerts

    def _create_alert(self, rule: AlertRule, value: float) -> Alert:
        """Create a new alert."""
        alert_id = f"alert_{datetime.now().strftime('%Y%m%d%H%M%S')}_{hashlib.md5(rule.rule_id.encode()).hexdigest()[:8]}"

        return Alert(
            alert_id=alert_id,
            rule=rule,
            status=AlertStatus.FIRING,
            current_value=value,
            fired_at=datetime.now(),
            labels={**rule.labels},
            annotations={**rule.annotations},
        )

    def acknowledge_alert(self, alert_id: str, user: str) -> bool:
        """Acknowledge an alert."""
        for alert in self._alerts.values():
            if alert.alert_id == alert_id:
                alert.status = AlertStatus.ACKNOWLEDGED
                alert.acknowledged_at = datetime.now()
                alert.acknowledged_by = user
                return True
        return False

    def silence_alert(self, alert_id: str, duration_minutes: int, user: str, reason: str) -> bool:
        """Silence an alert."""
        for alert in self._alerts.values():
            if alert.alert_id == alert_id:
                alert.status = AlertStatus.SILENCED
                alert.silenced_until = datetime.now() + timedelta(minutes=duration_minutes)
                return True
        return False

    def create_silence(
        self, matchers: dict[str, str], duration_minutes: int, user: str, reason: str
    ) -> SilenceRule:
        """Create a silence rule."""
        silence = SilenceRule(
            silence_id=f"silence_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            created_by=user,
            reason=reason,
            matchers=matchers,
            starts_at=datetime.now(),
            ends_at=datetime.now() + timedelta(minutes=duration_minutes),
        )
        self._silences[silence.silence_id] = silence
        return silence

    def get_active_alerts(self, severity: AlertSeverity | None = None) -> list[Alert]:
        """Get all active alerts."""
        alerts = [a for a in self._alerts.values() if a.is_firing]
        if severity:
            alerts = [a for a in alerts if a.rule.severity == severity]
        return alerts

    def get_alert_history(
        self, hours: int = 24, severity: AlertSeverity | None = None
    ) -> list[Alert]:
        """Get alert history."""
        cutoff = datetime.now() - timedelta(hours=hours)
        alerts = [a for a in self._alert_history if a.fired_at > cutoff]
        if severity:
            alerts = [a for a in alerts if a.rule.severity == severity]
        return alerts


class NotificationRouter:
    """Routes alert notifications to appropriate channels."""

    def __init__(self) -> None:
        self._handlers: dict[AlertChannel, Callable[[Alert, dict[str, Any]], None]] = {}
        self._rate_limits: dict[str, list[datetime]] = defaultdict(list)
        self._rate_limit_window = 300  # 5 minutes
        self._max_notifications_per_window = 10

    def register_handler(
        self, channel: AlertChannel, handler: Callable[[Alert, dict[str, Any]], None]
    ) -> None:
        """Register a notification handler for a channel."""
        self._handlers[channel] = handler

    def _check_rate_limit(self, key: str) -> bool:
        """Check if notification is rate limited."""
        now = datetime.now()
        cutoff = now - timedelta(seconds=self._rate_limit_window)

        # Clean old entries
        self._rate_limits[key] = [t for t in self._rate_limits[key] if t > cutoff]

        if len(self._rate_limits[key]) >= self._max_notifications_per_window:
            return True

        self._rate_limits[key].append(now)
        return False

    def send_notification(
        self, alert: Alert, config: dict[str, Any] | None = None
    ) -> list[AlertChannel]:
        """Send notification for an alert."""
        sent_channels: list[AlertChannel] = []

        # Check rate limit
        rate_key = f"{alert.rule.rule_id}_{alert.rule.severity.value}"
        if self._check_rate_limit(rate_key):
            return sent_channels

        for channel in alert.rule.notification_channels:
            if channel in self._handlers:
                try:
                    self._handlers[channel](alert, config or {})
                    sent_channels.append(channel)
                except Exception:
                    pass  # Log but don't fail

        alert.notification_count += 1
        alert.last_notification = datetime.now()

        return sent_channels

    def format_alert_message(self, alert: Alert) -> str:
        """Format alert for notification."""
        status_emoji = "🔴" if alert.status == AlertStatus.FIRING else "✅"
        severity_emoji = {
            AlertSeverity.CRITICAL: "🚨",
            AlertSeverity.HIGH: "⚠️",
            AlertSeverity.MEDIUM: "📢",
            AlertSeverity.LOW: "📝",
            AlertSeverity.INFO: "ℹ️",
        }.get(alert.rule.severity, "")

        message = f"{status_emoji} {severity_emoji} [{alert.rule.severity.value.upper()}] {alert.rule.name}\n"
        message += f"Status: {alert.status.value}\n"
        message += f"Value: {alert.current_value:.2f} (threshold: {alert.rule.threshold})\n"
        message += f"Duration: {alert.duration}\n"

        if alert.rule.description:
            message += f"\n{alert.rule.description}\n"

        if alert.rule.runbook_url:
            message += f"\nRunbook: {alert.rule.runbook_url}\n"

        return message


class OnCallManager:
    """Manages on-call schedules and escalations."""

    def __init__(self) -> None:
        self._schedules: dict[str, OnCallSchedule] = {}
        self._escalation_chains: dict[str, list[str]] = {}  # team -> [schedule_ids]

    def add_schedule(self, schedule: OnCallSchedule) -> None:
        """Add an on-call schedule."""
        self._schedules[schedule.schedule_id] = schedule

    def set_escalation_chain(self, team: str, schedule_ids: list[str]) -> None:
        """Set escalation chain for a team."""
        self._escalation_chains[team] = schedule_ids

    def get_current_oncall(self, team: str) -> str | None:
        """Get current on-call person for a team."""
        schedules = [self._schedules.get(sid) for sid in self._escalation_chains.get(team, [])]

        for schedule in schedules:
            if schedule:
                return schedule.get_current_oncall()

        return None

    def get_escalation_path(self, team: str) -> list[str]:
        """Get full escalation path for a team."""
        path: list[str] = []
        schedule_ids = self._escalation_chains.get(team, [])

        for sid in schedule_ids:
            schedule = self._schedules.get(sid)
            if schedule:
                oncall = schedule.get_current_oncall()
                if oncall and oncall not in path:
                    path.append(oncall)

        return path

    def rotate_schedule(self, schedule_id: str) -> None:
        """Rotate an on-call schedule."""
        schedule = self._schedules.get(schedule_id)
        if schedule:
            schedule.rotate()


class IncidentManager:
    """Manages incidents triggered by alerts."""

    def __init__(self) -> None:
        self._incidents: dict[str, Incident] = {}
        self._alert_to_incident: dict[str, str] = {}

    def create_incident(
        self,
        title: str,
        description: str,
        severity: AlertSeverity,
        triggered_by: list[str] | None = None,
    ) -> Incident:
        """Create a new incident."""
        incident = Incident(
            incident_id=f"inc_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            title=title,
            description=description,
            severity=severity,
            status="open",
            triggered_by=triggered_by or [],
        )

        incident.add_timeline_event("created", "Incident created")

        self._incidents[incident.incident_id] = incident

        # Link alerts to incident
        for alert_id in incident.triggered_by:
            self._alert_to_incident[alert_id] = incident.incident_id

        return incident

    def get_incident(self, incident_id: str) -> Incident | None:
        """Get incident by ID."""
        return self._incidents.get(incident_id)

    def get_incident_for_alert(self, alert_id: str) -> Incident | None:
        """Get incident associated with an alert."""
        incident_id = self._alert_to_incident.get(alert_id)
        if incident_id:
            return self._incidents.get(incident_id)
        return None

    def update_status(self, incident_id: str, status: str, user: str, message: str = "") -> bool:
        """Update incident status."""
        incident = self._incidents.get(incident_id)
        if not incident:
            return False

        old_status = incident.status
        incident.status = status

        if status == "acknowledged" and not incident.acknowledged_at:
            incident.acknowledged_at = datetime.now()

        if status == "resolved" and not incident.resolved_at:
            incident.resolved_at = datetime.now()

        incident.add_timeline_event(
            "status_change", f"Status changed from {old_status} to {status}. {message}", user
        )

        return True

    def assign_incident(self, incident_id: str, assignee: str) -> bool:
        """Assign incident to a person."""
        incident = self._incidents.get(incident_id)
        if not incident:
            return False

        incident.assigned_to = assignee
        incident.add_timeline_event("assigned", f"Assigned to {assignee}")

        return True

    def add_note(self, incident_id: str, note: str, user: str) -> bool:
        """Add note to incident timeline."""
        incident = self._incidents.get(incident_id)
        if not incident:
            return False

        incident.add_timeline_event("note", note, user)
        return True

    def list_incidents(
        self, status: str | None = None, severity: AlertSeverity | None = None
    ) -> list[Incident]:
        """List incidents with optional filters."""
        incidents = list(self._incidents.values())

        if status:
            incidents = [i for i in incidents if i.status == status]

        if severity:
            incidents = [i for i in incidents if i.severity == severity]

        # Sort by created_at, most recent first
        incidents.sort(key=lambda i: i.created_at, reverse=True)

        return incidents


class DashboardManager:
    """Manages monitoring dashboards."""

    def __init__(self) -> None:
        self._dashboards: dict[str, Dashboard] = {}

    def create_dashboard(self, name: str, description: str = "", created_by: str = "") -> Dashboard:
        """Create a new dashboard."""
        dashboard = Dashboard(
            dashboard_id=f"dash_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            name=name,
            description=description,
            created_by=created_by,
        )
        self._dashboards[dashboard.dashboard_id] = dashboard
        return dashboard

    def add_panel(
        self,
        dashboard_id: str,
        title: str,
        panel_type: str,
        metrics: list[str],
        aggregation: AggregationType = AggregationType.AVG,
        time_range_minutes: int = 60,
    ) -> DashboardPanel | None:
        """Add a panel to a dashboard."""
        dashboard = self._dashboards.get(dashboard_id)
        if not dashboard:
            return None

        panel = DashboardPanel(
            panel_id=f"panel_{len(dashboard.panels)}",
            title=title,
            panel_type=panel_type,
            metrics=metrics,
            aggregation=aggregation,
            time_range_minutes=time_range_minutes,
        )

        dashboard.panels.append(panel)
        return panel

    def get_dashboard(self, dashboard_id: str) -> Dashboard | None:
        """Get dashboard by ID."""
        return self._dashboards.get(dashboard_id)

    def list_dashboards(self, tag: str | None = None) -> list[Dashboard]:
        """List all dashboards."""
        dashboards = list(self._dashboards.values())
        if tag:
            dashboards = [d for d in dashboards if tag in d.tags]
        return dashboards

    def get_panel_data(
        self, dashboard_id: str, panel_id: str, metric_registry: MetricRegistry
    ) -> dict[str, Any] | None:
        """Get data for a dashboard panel."""
        dashboard = self._dashboards.get(dashboard_id)
        if not dashboard:
            return None

        panel = next((p for p in dashboard.panels if p.panel_id == panel_id), None)
        if not panel:
            return None

        data: dict[str, Any] = {
            "panel_id": panel.panel_id,
            "title": panel.title,
            "type": panel.panel_type,
            "metrics": {},
        }

        for metric_name in panel.metrics:
            metric = metric_registry.get(metric_name)
            if metric:
                value = metric.get_aggregated_value(
                    panel.aggregation, panel.time_range_minutes, panel.labels
                )
                data["metrics"][metric_name] = {"value": value, "unit": metric.unit}

        return data


class MonitoringSystem:
    """Main monitoring system orchestrator."""

    def __init__(self) -> None:
        self.metric_registry = MetricRegistry()
        self.alert_manager = AlertManager()
        self.notification_router = NotificationRouter()
        self.oncall_manager = OnCallManager()
        self.incident_manager = IncidentManager()
        self.dashboard_manager = DashboardManager()

        self._setup_default_metrics()

    def _setup_default_metrics(self) -> None:
        """Set up default system metrics."""
        self.metric_registry.register(
            "http_requests_total",
            MetricType.COUNTER,
            "Total HTTP requests",
            "requests",
            ["method", "path", "status"],
        )

        self.metric_registry.register(
            "http_request_duration_seconds",
            MetricType.HISTOGRAM,
            "HTTP request duration",
            "seconds",
            ["method", "path"],
        )

        self.metric_registry.register(
            "error_rate", MetricType.GAUGE, "Error rate percentage", "percent", ["service"]
        )

        self.metric_registry.register(
            "cpu_usage", MetricType.GAUGE, "CPU usage percentage", "percent", ["host"]
        )

        self.metric_registry.register(
            "memory_usage", MetricType.GAUGE, "Memory usage percentage", "percent", ["host"]
        )

        self.metric_registry.register(
            "disk_usage", MetricType.GAUGE, "Disk usage percentage", "percent", ["host", "mount"]
        )

    def record_metric(self, name: str, value: float, labels: dict[str, str] | None = None) -> None:
        """Record a metric value."""
        self.metric_registry.record(name, value, labels)

    def add_alert_rule(
        self,
        name: str,
        metric_name: str,
        operator: ComparisonOperator,
        threshold: float,
        severity: AlertSeverity,
        notification_channels: list[AlertChannel] | None = None,
        **kwargs: Any,
    ) -> AlertRule:
        """Add an alert rule."""
        rule = AlertRule(
            rule_id=f"rule_{datetime.now().strftime('%Y%m%d%H%M%S')}_{hashlib.md5(name.encode()).hexdigest()[:8]}",
            name=name,
            description=kwargs.get("description", ""),
            metric_name=metric_name,
            operator=operator,
            threshold=threshold,
            severity=severity,
            notification_channels=notification_channels or [],
            **{k: v for k, v in kwargs.items() if k != "description"},
        )
        self.alert_manager.add_rule(rule)
        return rule

    def check_alerts(self) -> list[Alert]:
        """Evaluate all alert rules and return new alerts."""
        new_alerts = self.alert_manager.evaluate_rules(self.metric_registry)

        # Send notifications for new alerts
        for alert in new_alerts:
            self.notification_router.send_notification(alert)

            # Auto-create incident for critical alerts
            if alert.rule.severity == AlertSeverity.CRITICAL:
                self.incident_manager.create_incident(
                    title=f"Critical: {alert.rule.name}",
                    description=alert.rule.description,
                    severity=alert.rule.severity,
                    triggered_by=[alert.alert_id],
                )

        return new_alerts

    def get_system_health(self) -> dict[str, Any]:
        """Get overall system health summary."""
        active_alerts = self.alert_manager.get_active_alerts()
        open_incidents = self.incident_manager.list_incidents(status="open")

        # Count alerts by severity
        alert_counts = {s.value: 0 for s in AlertSeverity}
        for alert in active_alerts:
            alert_counts[alert.rule.severity.value] += 1

        # Determine overall health status
        if alert_counts["critical"] > 0:
            health_status = "critical"
        elif alert_counts["high"] > 0:
            health_status = "degraded"
        elif alert_counts["medium"] > 0:
            health_status = "warning"
        else:
            health_status = "healthy"

        return {
            "status": health_status,
            "active_alerts": len(active_alerts),
            "alert_counts": alert_counts,
            "open_incidents": len(open_incidents),
            "timestamp": datetime.now().isoformat(),
        }


# Module-level instance
monitoring_system = MonitoringSystem()
