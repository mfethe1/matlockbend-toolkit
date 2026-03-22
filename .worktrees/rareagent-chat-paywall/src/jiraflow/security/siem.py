"""
Security Information and Event Management (SIEM).
"""

import re
from collections import defaultdict
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any
from uuid import uuid4

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class EventSeverity(str, Enum):
    """Security event severity levels."""

    DEBUG = "debug"
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class EventCategory(str, Enum):
    """Categories of security events."""

    AUTHENTICATION = "authentication"
    AUTHORIZATION = "authorization"
    DATA_ACCESS = "data_access"
    CONFIGURATION = "configuration"
    NETWORK = "network"
    SYSTEM = "system"
    APPLICATION = "application"
    COMPLIANCE = "compliance"
    THREAT = "threat"
    AUDIT = "audit"


class EventSource(str, Enum):
    """Sources of security events."""

    APPLICATION = "application"
    FIREWALL = "firewall"
    IDS = "ids"
    ANTIVIRUS = "antivirus"
    DATABASE = "database"
    WEB_SERVER = "web_server"
    AUTH_SERVICE = "auth_service"
    API_GATEWAY = "api_gateway"
    CLOUD_PROVIDER = "cloud_provider"
    ENDPOINT = "endpoint"


class SecurityEvent(BaseModel):
    """A security event/log entry."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    severity: EventSeverity
    category: EventCategory
    source: EventSource
    event_type: str
    message: str

    # Context
    user_id: str | None = None
    session_id: str | None = None
    source_ip: str | None = None
    destination_ip: str | None = None
    hostname: str | None = None

    # Details
    action: str | None = None
    outcome: str | None = None  # success, failure, unknown
    resource: str | None = None

    # Raw data
    raw_log: str | None = None
    parsed_fields: dict[str, Any] = Field(default_factory=dict)

    # Enrichment
    geo_location: dict[str, Any] | None = None
    threat_intel: dict[str, Any] | None = None

    # Correlation
    correlation_id: str | None = None
    related_events: list[str] = Field(default_factory=list)

    # Metadata
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class CorrelationRule(BaseModel):
    """Rule for correlating security events."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    description: str
    enabled: bool = True

    # Matching criteria
    event_types: list[str] = Field(default_factory=list)
    categories: list[EventCategory] = Field(default_factory=list)
    sources: list[EventSource] = Field(default_factory=list)
    severity_min: EventSeverity = EventSeverity.LOW

    # Correlation parameters
    time_window_seconds: int = 300
    threshold_count: int = 5
    group_by: list[str] = Field(default_factory=list)  # Fields to group by

    # Actions
    alert_severity: EventSeverity = EventSeverity.HIGH
    alert_message: str = ""

    # State
    last_triggered: datetime | None = None
    trigger_count: int = 0


class Alert(BaseModel):
    """A security alert generated from events."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    rule_id: str
    severity: EventSeverity
    title: str
    description: str

    # Related events
    event_ids: list[str] = Field(default_factory=list)
    event_count: int = 0

    # Context
    source_ips: list[str] = Field(default_factory=list)
    user_ids: list[str] = Field(default_factory=list)
    resources: list[str] = Field(default_factory=list)

    # Timing
    first_event: datetime | None = None
    last_event: datetime | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Status
    status: str = "open"  # open, investigating, resolved, false_positive
    assigned_to: str | None = None
    resolved_at: datetime | None = None
    resolution: str | None = None

    # Metadata
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class Dashboard(BaseModel):
    """SIEM dashboard configuration."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    description: str = ""
    widgets: list[dict[str, Any]] = Field(default_factory=list)
    filters: dict[str, Any] = Field(default_factory=dict)
    refresh_interval_seconds: int = 60
    created_at: datetime = Field(default_factory=datetime.utcnow)


class SavedSearch(BaseModel):
    """A saved search query."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    description: str = ""
    query: str
    filters: dict[str, Any] = Field(default_factory=dict)
    time_range: str = "24h"
    created_by: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)


class LogParser(BaseModel):
    """Log parsing configuration."""

    id: str
    name: str
    source: EventSource
    pattern: str  # Regex pattern
    field_mappings: dict[str, str] = Field(default_factory=dict)
    timestamp_format: str = "%Y-%m-%dT%H:%M:%S"
    enabled: bool = True


class SIEMEngine:
    """
    Security Information and Event Management engine.

    Features:
    - Event collection and normalization
    - Log parsing and enrichment
    - Real-time correlation
    - Alert generation
    - Search and analytics
    - Dashboards and reporting
    """

    def __init__(self, retention_days: int = 90):
        self.retention_days = retention_days

        self._events: dict[str, SecurityEvent] = {}
        self._events_by_time: list[tuple[datetime, str]] = []
        self._correlation_rules: dict[str, CorrelationRule] = {}
        self._alerts: dict[str, Alert] = {}
        self._parsers: dict[str, LogParser] = {}
        self._dashboards: dict[str, Dashboard] = {}
        self._saved_searches: dict[str, SavedSearch] = {}

        # Correlation state
        self._correlation_windows: dict[str, list[SecurityEvent]] = defaultdict(list)

        # Handlers
        self._alert_handlers: list[Callable[[Alert], None]] = []
        self._enrichers: list[Callable[[SecurityEvent], SecurityEvent]] = []

        # Initialize default parsers and rules
        self._init_default_parsers()
        self._init_default_rules()

    def _init_default_parsers(self) -> None:
        """Initialize default log parsers."""
        # Apache/Nginx access log parser
        self._parsers["web_access"] = LogParser(
            id="web_access",
            name="Web Access Log",
            source=EventSource.WEB_SERVER,
            pattern=r'(?P<ip>\S+) \S+ \S+ \[(?P<timestamp>[^\]]+)\] "(?P<method>\S+) (?P<path>\S+) \S+" (?P<status>\d+) (?P<size>\d+)',
            field_mappings={
                "ip": "source_ip",
                "method": "action",
                "path": "resource",
                "status": "outcome",
            },
            timestamp_format="%d/%b/%Y:%H:%M:%S %z",
        )

        # Auth log parser
        self._parsers["auth"] = LogParser(
            id="auth",
            name="Authentication Log",
            source=EventSource.AUTH_SERVICE,
            pattern=r"(?P<timestamp>\S+) (?P<level>\S+) (?P<event>\S+): user=(?P<user>\S+) ip=(?P<ip>\S+) result=(?P<result>\S+)",
            field_mappings={
                "user": "user_id",
                "ip": "source_ip",
                "event": "event_type",
                "result": "outcome",
            },
        )

    def _init_default_rules(self) -> None:
        """Initialize default correlation rules."""
        # Brute force detection
        self._correlation_rules["brute_force"] = CorrelationRule(
            id="brute_force",
            name="Brute Force Attack",
            description="Multiple failed login attempts from same IP",
            event_types=["login_failed", "auth_failed"],
            categories=[EventCategory.AUTHENTICATION],
            time_window_seconds=300,
            threshold_count=5,
            group_by=["source_ip"],
            alert_severity=EventSeverity.HIGH,
            alert_message="Possible brute force attack detected from {source_ip}",
        )

        # Privilege escalation
        self._correlation_rules["priv_esc"] = CorrelationRule(
            id="priv_esc",
            name="Privilege Escalation",
            description="Unauthorized privilege escalation attempt",
            event_types=["role_changed", "permission_granted", "sudo_used"],
            categories=[EventCategory.AUTHORIZATION],
            time_window_seconds=60,
            threshold_count=1,
            alert_severity=EventSeverity.CRITICAL,
            alert_message="Privilege escalation detected for user {user_id}",
        )

        # Data exfiltration
        self._correlation_rules["data_exfil"] = CorrelationRule(
            id="data_exfil",
            name="Potential Data Exfiltration",
            description="Large volume of data access in short time",
            event_types=["data_export", "bulk_download", "api_data_access"],
            categories=[EventCategory.DATA_ACCESS],
            time_window_seconds=600,
            threshold_count=10,
            group_by=["user_id"],
            alert_severity=EventSeverity.HIGH,
            alert_message="Potential data exfiltration by {user_id}",
        )

        # Suspicious activity
        self._correlation_rules["suspicious"] = CorrelationRule(
            id="suspicious",
            name="Suspicious Activity Pattern",
            description="Multiple high-severity events from same source",
            severity_min=EventSeverity.MEDIUM,
            time_window_seconds=300,
            threshold_count=3,
            group_by=["source_ip", "user_id"],
            alert_severity=EventSeverity.HIGH,
            alert_message="Suspicious activity pattern detected",
        )

    def register_parser(self, parser: LogParser) -> None:
        """Register a log parser."""
        self._parsers[parser.id] = parser

    def register_rule(self, rule: CorrelationRule) -> None:
        """Register a correlation rule."""
        self._correlation_rules[rule.id] = rule

    def register_alert_handler(self, handler: Callable[[Alert], None]) -> None:
        """Register an alert handler."""
        self._alert_handlers.append(handler)

    def register_enricher(self, enricher: Callable[[SecurityEvent], SecurityEvent]) -> None:
        """Register an event enricher."""
        self._enrichers.append(enricher)

    def parse_log(self, raw_log: str, parser_id: str) -> SecurityEvent | None:
        """Parse a raw log line into a security event."""
        parser = self._parsers.get(parser_id)
        if not parser or not parser.enabled:
            return None

        match = re.match(parser.pattern, raw_log)
        if not match:
            return None

        groups = match.groupdict()

        # Build event
        event = SecurityEvent(
            severity=EventSeverity.INFO,
            category=EventCategory.AUDIT,
            source=parser.source,
            event_type=groups.get("event", "unknown"),
            message=raw_log[:200],
            raw_log=raw_log,
            parsed_fields=groups,
        )

        # Apply field mappings
        for src_field, dest_field in parser.field_mappings.items():
            if src_field in groups:
                setattr(event, dest_field, groups[src_field])

        return event

    async def ingest(self, event: SecurityEvent) -> SecurityEvent:
        """Ingest a security event."""
        # Enrich event
        for enricher in self._enrichers:
            try:
                event = enricher(event)
            except Exception as e:
                logger.error("enricher_error", error=str(e))

        # Store event
        self._events[event.id] = event
        self._events_by_time.append((event.timestamp, event.id))

        # Run correlation
        await self._correlate(event)

        # Log
        logger.debug(
            "event_ingested",
            event_id=event.id,
            category=event.category.value,
            severity=event.severity.value,
        )

        return event

    async def ingest_batch(self, events: list[SecurityEvent]) -> list[SecurityEvent]:
        """Ingest multiple events."""
        results = []
        for event in events:
            result = await self.ingest(event)
            results.append(result)
        return results

    async def _correlate(self, event: SecurityEvent) -> None:
        """Run correlation rules against an event."""
        for rule in self._correlation_rules.values():
            if not rule.enabled:
                continue

            if not self._matches_rule(event, rule):
                continue

            # Build correlation key
            key_parts = [rule.id]
            for field in rule.group_by:
                value = getattr(event, field, None) or event.parsed_fields.get(field)
                key_parts.append(str(value) if value else "")

            correlation_key = ":".join(key_parts)

            # Add to correlation window
            self._correlation_windows[correlation_key].append(event)

            # Clean old events from window
            cutoff = datetime.now(UTC) - timedelta(seconds=rule.time_window_seconds)
            self._correlation_windows[correlation_key] = [
                e for e in self._correlation_windows[correlation_key] if e.timestamp > cutoff
            ]

            # Check threshold
            if len(self._correlation_windows[correlation_key]) >= rule.threshold_count:
                await self._generate_alert(rule, self._correlation_windows[correlation_key])
                self._correlation_windows[correlation_key] = []

    def _matches_rule(self, event: SecurityEvent, rule: CorrelationRule) -> bool:
        """Check if event matches correlation rule criteria."""
        # Check event type
        if rule.event_types and event.event_type not in rule.event_types:
            return False

        # Check category
        if rule.categories and event.category not in rule.categories:
            return False

        # Check source
        if rule.sources and event.source not in rule.sources:
            return False

        # Check severity
        severity_order = list(EventSeverity)
        if severity_order.index(event.severity) < severity_order.index(rule.severity_min):
            return False

        return True

    async def _generate_alert(
        self,
        rule: CorrelationRule,
        events: list[SecurityEvent],
    ) -> Alert:
        """Generate an alert from correlated events."""
        # Build context
        source_ips = list({e.source_ip for e in events if e.source_ip})
        user_ids = list({e.user_id for e in events if e.user_id})
        resources = list({e.resource for e in events if e.resource})

        # Format message
        message = rule.alert_message.format(
            source_ip=source_ips[0] if source_ips else "unknown",
            user_id=user_ids[0] if user_ids else "unknown",
            count=len(events),
        )

        alert = Alert(
            rule_id=rule.id,
            severity=rule.alert_severity,
            title=rule.name,
            description=message,
            event_ids=[e.id for e in events],
            event_count=len(events),
            source_ips=source_ips,
            user_ids=user_ids,
            resources=resources,
            first_event=min(e.timestamp for e in events),
            last_event=max(e.timestamp for e in events),
        )

        self._alerts[alert.id] = alert

        # Update rule state
        rule.last_triggered = datetime.now(UTC)
        rule.trigger_count += 1

        # Notify handlers
        for handler in self._alert_handlers:
            try:
                handler(alert)
            except Exception as e:
                logger.error("alert_handler_error", error=str(e))

        logger.warning(
            "alert_generated",
            alert_id=alert.id,
            rule_id=rule.id,
            severity=alert.severity.value,
            event_count=len(events),
        )

        return alert

    def search(
        self,
        query: str | None = None,
        category: EventCategory | None = None,
        severity: EventSeverity | None = None,
        source: EventSource | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        user_id: str | None = None,
        source_ip: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[SecurityEvent]:
        """Search security events."""
        results = []

        for event in self._events.values():
            # Apply filters
            if category and event.category != category:
                continue

            if severity and event.severity != severity:
                continue

            if source and event.source != source:
                continue

            if start_time and event.timestamp < start_time:
                continue

            if end_time and event.timestamp > end_time:
                continue

            if user_id and event.user_id != user_id:
                continue

            if source_ip and event.source_ip != source_ip:
                continue

            # Text search
            if query:
                query_lower = query.lower()
                searchable = f"{event.message} {event.event_type} {event.raw_log or ''}"
                if query_lower not in searchable.lower():
                    continue

            results.append(event)

        # Sort by timestamp descending
        results.sort(key=lambda e: e.timestamp, reverse=True)

        # Apply pagination
        return results[offset : offset + limit]

    def get_alerts(
        self,
        status: str | None = None,
        severity: EventSeverity | None = None,
        limit: int = 100,
    ) -> list[Alert]:
        """Get alerts with optional filtering."""
        alerts = list(self._alerts.values())

        if status:
            alerts = [a for a in alerts if a.status == status]

        if severity:
            alerts = [a for a in alerts if a.severity == severity]

        alerts.sort(key=lambda a: a.created_at, reverse=True)
        return alerts[:limit]

    def update_alert_status(
        self,
        alert_id: str,
        status: str,
        resolution: str | None = None,
        assigned_to: str | None = None,
    ) -> Alert | None:
        """Update alert status."""
        alert = self._alerts.get(alert_id)
        if not alert:
            return None

        alert.status = status
        if resolution:
            alert.resolution = resolution
        if assigned_to:
            alert.assigned_to = assigned_to
        if status == "resolved":
            alert.resolved_at = datetime.now(UTC)

        return alert

    def get_statistics(
        self,
        hours: int = 24,
    ) -> dict[str, Any]:
        """Get event statistics."""
        cutoff = datetime.now(UTC) - timedelta(hours=hours)

        recent_events = [e for e in self._events.values() if e.timestamp >= cutoff]

        by_severity = defaultdict(int)
        by_category = defaultdict(int)
        by_source = defaultdict(int)
        by_hour = defaultdict(int)

        for event in recent_events:
            by_severity[event.severity.value] += 1
            by_category[event.category.value] += 1
            by_source[event.source.value] += 1
            hour_key = event.timestamp.strftime("%Y-%m-%d %H:00")
            by_hour[hour_key] += 1

        recent_alerts = [a for a in self._alerts.values() if a.created_at >= cutoff]

        return {
            "period_hours": hours,
            "total_events": len(recent_events),
            "total_alerts": len(recent_alerts),
            "open_alerts": sum(1 for a in recent_alerts if a.status == "open"),
            "by_severity": dict(by_severity),
            "by_category": dict(by_category),
            "by_source": dict(by_source),
            "events_by_hour": dict(sorted(by_hour.items())),
        }

    def save_search(self, search: SavedSearch) -> SavedSearch:
        """Save a search query."""
        self._saved_searches[search.id] = search
        return search

    def create_dashboard(self, dashboard: Dashboard) -> Dashboard:
        """Create a dashboard."""
        self._dashboards[dashboard.id] = dashboard
        return dashboard

    def cleanup_old_events(self) -> int:
        """Remove events older than retention period."""
        cutoff = datetime.now(UTC) - timedelta(days=self.retention_days)
        removed = 0

        for event_id, event in list(self._events.items()):
            if event.timestamp < cutoff:
                del self._events[event_id]
                removed += 1

        self._events_by_time = [(ts, eid) for ts, eid in self._events_by_time if ts >= cutoff]

        return removed


# Global SIEM engine
siem_engine = SIEMEngine()
