"""
Threat detection and anomaly monitoring.
"""

import re
from collections import defaultdict
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from enum import Enum
from ipaddress import ip_address, ip_network
from typing import Any
from uuid import uuid4

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class ThreatSeverity(str, Enum):
    """Threat severity levels."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ThreatCategory(str, Enum):
    """Categories of threats."""

    AUTHENTICATION = "authentication"
    AUTHORIZATION = "authorization"
    INJECTION = "injection"
    XSS = "xss"
    CSRF = "csrf"
    RATE_LIMIT = "rate_limit"
    BRUTE_FORCE = "brute_force"
    DATA_EXFILTRATION = "data_exfiltration"
    ANOMALY = "anomaly"
    MALWARE = "malware"
    BOT = "bot"
    DDOS = "ddos"


class ThreatIndicator(BaseModel):
    """An indicator of compromise (IOC)."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    type: str  # ip, domain, hash, pattern, user_agent
    value: str
    category: ThreatCategory
    severity: ThreatSeverity
    description: str = ""
    source: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ThreatEvent(BaseModel):
    """A detected threat event."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    category: ThreatCategory
    severity: ThreatSeverity
    title: str
    description: str
    source_ip: str | None = None
    user_id: str | None = None
    session_id: str | None = None
    request_id: str | None = None
    endpoint: str | None = None
    method: str | None = None
    user_agent: str | None = None
    indicators: list[str] = Field(default_factory=list)
    evidence: dict[str, Any] = Field(default_factory=dict)
    mitigated: bool = False
    mitigation_action: str | None = None
    detected_at: datetime = Field(default_factory=datetime.utcnow)
    resolved_at: datetime | None = None


class AnomalyScore(BaseModel):
    """Anomaly detection score."""

    entity_id: str
    entity_type: str  # user, ip, session
    score: float  # 0-100, higher = more anomalous
    baseline_deviation: float
    factors: list[dict[str, Any]] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class BehaviorBaseline(BaseModel):
    """Baseline behavior for an entity."""

    entity_id: str
    entity_type: str
    metrics: dict[str, float] = Field(default_factory=dict)
    patterns: dict[str, Any] = Field(default_factory=dict)
    sample_count: int = 0
    last_updated: datetime = Field(default_factory=datetime.utcnow)


class ThreatRule(BaseModel):
    """A threat detection rule."""

    id: str
    name: str
    description: str
    category: ThreatCategory
    severity: ThreatSeverity
    enabled: bool = True
    conditions: dict[str, Any] = Field(default_factory=dict)
    actions: list[str] = Field(default_factory=list)
    cooldown_seconds: int = 60
    last_triggered: datetime | None = None


class ThreatDetector:
    """
    Real-time threat detection engine.

    Features:
    - Pattern-based detection
    - Behavioral anomaly detection
    - Rate-based detection
    - IP reputation
    - Bot detection
    - Signature matching
    """

    # Known malicious patterns
    SQL_INJECTION_PATTERNS = [
        r"(\b(union|select|insert|update|delete|drop|create|alter|exec|execute)\b.*\b(from|into|table|database)\b)",
        r"(--|#|/\*|\*/)",
        r"(\b(or|and)\b\s+\d+\s*=\s*\d+)",
        r"('\s*(or|and)\s*')",
    ]

    XSS_PATTERNS = [
        r"<script[^>]*>",
        r"javascript:",
        r"on(load|error|click|mouseover|submit|focus|blur)\s*=",
        r"<iframe[^>]*>",
        r"<object[^>]*>",
    ]

    PATH_TRAVERSAL_PATTERNS = [
        r"\.\./",
        r"\.\.\\",
        r"%2e%2e[/\\]",
        r"%252e%252e[/\\]",
    ]

    COMMAND_INJECTION_PATTERNS = [
        r"[;&|`$]",
        r"\$\([^)]+\)",
        r"`[^`]+`",
    ]

    def __init__(self):
        self._indicators: dict[str, ThreatIndicator] = {}
        self._events: dict[str, ThreatEvent] = {}
        self._rules: dict[str, ThreatRule] = {}
        self._baselines: dict[str, BehaviorBaseline] = {}
        self._request_history: dict[str, list[datetime]] = defaultdict(list)
        self._failed_auth: dict[str, list[datetime]] = defaultdict(list)
        self._blocked_ips: dict[str, datetime] = {}
        self._handlers: dict[ThreatSeverity, list[Callable]] = defaultdict(list)

        # Compile patterns
        self._sql_patterns = [re.compile(p, re.IGNORECASE) for p in self.SQL_INJECTION_PATTERNS]
        self._xss_patterns = [re.compile(p, re.IGNORECASE) for p in self.XSS_PATTERNS]
        self._path_patterns = [re.compile(p, re.IGNORECASE) for p in self.PATH_TRAVERSAL_PATTERNS]
        self._cmd_patterns = [re.compile(p) for p in self.COMMAND_INJECTION_PATTERNS]

        # Initialize default rules
        self._init_default_rules()

    def _init_default_rules(self) -> None:
        """Initialize default threat detection rules."""
        self._rules["brute_force"] = ThreatRule(
            id="brute_force",
            name="Brute Force Detection",
            description="Detect brute force login attempts",
            category=ThreatCategory.BRUTE_FORCE,
            severity=ThreatSeverity.HIGH,
            conditions={
                "failed_attempts": 5,
                "window_seconds": 300,
            },
            actions=["block_ip", "alert"],
        )

        self._rules["rate_limit"] = ThreatRule(
            id="rate_limit",
            name="Rate Limit Violation",
            description="Detect excessive request rates",
            category=ThreatCategory.RATE_LIMIT,
            severity=ThreatSeverity.MEDIUM,
            conditions={
                "requests_per_minute": 100,
            },
            actions=["throttle", "alert"],
        )

        self._rules["sql_injection"] = ThreatRule(
            id="sql_injection",
            name="SQL Injection Attempt",
            description="Detect SQL injection patterns",
            category=ThreatCategory.INJECTION,
            severity=ThreatSeverity.CRITICAL,
            actions=["block_request", "alert", "log_evidence"],
        )

        self._rules["xss"] = ThreatRule(
            id="xss",
            name="XSS Attempt",
            description="Detect cross-site scripting patterns",
            category=ThreatCategory.XSS,
            severity=ThreatSeverity.HIGH,
            actions=["block_request", "alert"],
        )

    def add_indicator(self, indicator: ThreatIndicator) -> None:
        """Add a threat indicator."""
        self._indicators[indicator.id] = indicator
        logger.info(
            "threat_indicator_added",
            indicator_id=indicator.id,
            type=indicator.type,
            category=indicator.category.value,
        )

    def add_rule(self, rule: ThreatRule) -> None:
        """Add a detection rule."""
        self._rules[rule.id] = rule

    def register_handler(
        self,
        severity: ThreatSeverity,
        handler: Callable[[ThreatEvent], None],
    ) -> None:
        """Register a handler for threat events."""
        self._handlers[severity].append(handler)

    def block_ip(self, ip: str, duration_hours: int = 24) -> None:
        """Block an IP address."""
        self._blocked_ips[ip] = datetime.now(UTC) + timedelta(hours=duration_hours)
        logger.warning("ip_blocked", ip=ip, duration_hours=duration_hours)

    def unblock_ip(self, ip: str) -> None:
        """Unblock an IP address."""
        self._blocked_ips.pop(ip, None)
        logger.info("ip_unblocked", ip=ip)

    def is_ip_blocked(self, ip: str) -> bool:
        """Check if an IP is blocked."""
        if ip in self._blocked_ips:
            if datetime.now(UTC) < self._blocked_ips[ip]:
                return True
            else:
                del self._blocked_ips[ip]
        return False

    def check_ip_reputation(self, ip: str) -> tuple[bool, list[ThreatIndicator]]:
        """Check IP against threat indicators."""
        matches = []

        for indicator in self._indicators.values():
            if indicator.type != "ip":
                continue

            if indicator.expires_at and indicator.expires_at < datetime.now(UTC):
                continue

            # Check exact match
            if indicator.value == ip:
                matches.append(indicator)
                continue

            # Check CIDR match
            try:
                if "/" in indicator.value:
                    if ip_address(ip) in ip_network(indicator.value, strict=False):
                        matches.append(indicator)
            except ValueError:
                pass

        return len(matches) == 0, matches

    def detect_sql_injection(self, input_str: str) -> tuple[bool, str | None]:
        """Detect SQL injection patterns."""
        for pattern in self._sql_patterns:
            match = pattern.search(input_str)
            if match:
                return True, match.group()
        return False, None

    def detect_xss(self, input_str: str) -> tuple[bool, str | None]:
        """Detect XSS patterns."""
        for pattern in self._xss_patterns:
            match = pattern.search(input_str)
            if match:
                return True, match.group()
        return False, None

    def detect_path_traversal(self, input_str: str) -> tuple[bool, str | None]:
        """Detect path traversal patterns."""
        for pattern in self._path_patterns:
            match = pattern.search(input_str)
            if match:
                return True, match.group()
        return False, None

    def detect_command_injection(self, input_str: str) -> tuple[bool, str | None]:
        """Detect command injection patterns."""
        for pattern in self._cmd_patterns:
            match = pattern.search(input_str)
            if match:
                return True, match.group()
        return False, None

    def record_failed_auth(self, ip: str, user_id: str | None = None) -> ThreatEvent | None:
        """Record a failed authentication attempt."""
        key = f"{ip}:{user_id or 'unknown'}"
        now = datetime.now(UTC)

        # Clean old entries
        cutoff = now - timedelta(seconds=300)
        self._failed_auth[key] = [t for t in self._failed_auth[key] if t > cutoff]

        # Add new attempt
        self._failed_auth[key].append(now)

        # Check threshold
        rule = self._rules.get("brute_force")
        if rule and rule.enabled:
            threshold = rule.conditions.get("failed_attempts", 5)
            if len(self._failed_auth[key]) >= threshold:
                event = ThreatEvent(
                    category=ThreatCategory.BRUTE_FORCE,
                    severity=ThreatSeverity.HIGH,
                    title="Brute Force Attack Detected",
                    description=f"Multiple failed auth attempts from {ip}",
                    source_ip=ip,
                    user_id=user_id,
                    evidence={
                        "attempt_count": len(self._failed_auth[key]),
                        "window_seconds": 300,
                    },
                )

                self._record_event(event)

                if "block_ip" in rule.actions:
                    self.block_ip(ip)
                    event.mitigated = True
                    event.mitigation_action = "ip_blocked"

                return event

        return None

    def record_request(self, ip: str) -> ThreatEvent | None:
        """Record a request for rate limiting."""
        now = datetime.now(UTC)

        # Clean old entries
        cutoff = now - timedelta(minutes=1)
        self._request_history[ip] = [t for t in self._request_history[ip] if t > cutoff]

        # Add new request
        self._request_history[ip].append(now)

        # Check rate limit
        rule = self._rules.get("rate_limit")
        if rule and rule.enabled:
            threshold = rule.conditions.get("requests_per_minute", 100)
            if len(self._request_history[ip]) > threshold:
                event = ThreatEvent(
                    category=ThreatCategory.RATE_LIMIT,
                    severity=ThreatSeverity.MEDIUM,
                    title="Rate Limit Exceeded",
                    description=f"Excessive requests from {ip}",
                    source_ip=ip,
                    evidence={
                        "request_count": len(self._request_history[ip]),
                        "threshold": threshold,
                    },
                )

                self._record_event(event)
                return event

        return None

    async def analyze_request(
        self,
        ip: str,
        method: str,
        path: str,
        headers: dict[str, str],
        body: str | None = None,
        user_id: str | None = None,
    ) -> list[ThreatEvent]:
        """Analyze a request for threats."""
        events = []

        # Check IP block
        if self.is_ip_blocked(ip):
            events.append(
                ThreatEvent(
                    category=ThreatCategory.AUTHORIZATION,
                    severity=ThreatSeverity.HIGH,
                    title="Blocked IP Attempt",
                    description=f"Request from blocked IP: {ip}",
                    source_ip=ip,
                    mitigated=True,
                    mitigation_action="request_blocked",
                )
            )
            return events

        # Check IP reputation
        safe, indicators = self.check_ip_reputation(ip)
        if not safe:
            event = ThreatEvent(
                category=indicators[0].category,
                severity=indicators[0].severity,
                title="Malicious IP Detected",
                description=f"IP {ip} matches threat indicators",
                source_ip=ip,
                indicators=[i.id for i in indicators],
            )
            events.append(event)
            self._record_event(event)

        # Check rate limit
        rate_event = self.record_request(ip)
        if rate_event:
            events.append(rate_event)

        # Analyze inputs
        inputs_to_check = [path]
        if body:
            inputs_to_check.append(body)

        for header_value in headers.values():
            inputs_to_check.append(header_value)

        for input_str in inputs_to_check:
            # SQL injection
            detected, match = self.detect_sql_injection(input_str)
            if detected:
                event = ThreatEvent(
                    category=ThreatCategory.INJECTION,
                    severity=ThreatSeverity.CRITICAL,
                    title="SQL Injection Attempt",
                    description="SQL injection pattern detected",
                    source_ip=ip,
                    user_id=user_id,
                    endpoint=path,
                    method=method,
                    evidence={"pattern": match, "input": input_str[:200]},
                )
                events.append(event)
                self._record_event(event)

            # XSS
            detected, match = self.detect_xss(input_str)
            if detected:
                event = ThreatEvent(
                    category=ThreatCategory.XSS,
                    severity=ThreatSeverity.HIGH,
                    title="XSS Attempt",
                    description="XSS pattern detected",
                    source_ip=ip,
                    user_id=user_id,
                    endpoint=path,
                    method=method,
                    evidence={"pattern": match, "input": input_str[:200]},
                )
                events.append(event)
                self._record_event(event)

            # Path traversal
            detected, match = self.detect_path_traversal(input_str)
            if detected:
                event = ThreatEvent(
                    category=ThreatCategory.INJECTION,
                    severity=ThreatSeverity.HIGH,
                    title="Path Traversal Attempt",
                    description="Path traversal pattern detected",
                    source_ip=ip,
                    user_id=user_id,
                    endpoint=path,
                    method=method,
                    evidence={"pattern": match},
                )
                events.append(event)
                self._record_event(event)

        # Bot detection
        user_agent = headers.get("user-agent", "")
        if self._detect_bot(user_agent):
            event = ThreatEvent(
                category=ThreatCategory.BOT,
                severity=ThreatSeverity.LOW,
                title="Bot Detected",
                description="Automated client detected",
                source_ip=ip,
                user_agent=user_agent,
            )
            events.append(event)
            self._record_event(event)

        return events

    def _detect_bot(self, user_agent: str) -> bool:
        """Detect if user agent is a bot."""
        bot_patterns = [
            r"bot",
            r"crawler",
            r"spider",
            r"scraper",
            r"curl",
            r"wget",
            r"python-requests",
            r"headless",
            r"phantom",
            r"selenium",
        ]

        ua_lower = user_agent.lower()
        return any(pattern in ua_lower for pattern in bot_patterns)

    def _record_event(self, event: ThreatEvent) -> None:
        """Record a threat event and notify handlers."""
        self._events[event.id] = event

        logger.warning(
            "threat_detected",
            event_id=event.id,
            category=event.category.value,
            severity=event.severity.value,
            title=event.title,
            source_ip=event.source_ip,
        )

        # Notify handlers
        for handler in self._handlers.get(event.severity, []):
            try:
                handler(event)
            except Exception as e:
                logger.error("threat_handler_error", error=str(e))

    def update_baseline(
        self,
        entity_id: str,
        entity_type: str,
        metrics: dict[str, float],
    ) -> None:
        """Update behavioral baseline for an entity."""
        key = f"{entity_type}:{entity_id}"

        if key not in self._baselines:
            self._baselines[key] = BehaviorBaseline(
                entity_id=entity_id,
                entity_type=entity_type,
            )

        baseline = self._baselines[key]

        # Update metrics with exponential moving average
        alpha = 0.1  # Learning rate
        for metric, value in metrics.items():
            if metric in baseline.metrics:
                baseline.metrics[metric] = alpha * value + (1 - alpha) * baseline.metrics[metric]
            else:
                baseline.metrics[metric] = value

        baseline.sample_count += 1
        baseline.last_updated = datetime.now(UTC)

    def calculate_anomaly_score(
        self,
        entity_id: str,
        entity_type: str,
        current_metrics: dict[str, float],
    ) -> AnomalyScore:
        """Calculate anomaly score for current behavior."""
        key = f"{entity_type}:{entity_id}"
        baseline = self._baselines.get(key)

        factors = []
        total_deviation = 0.0

        if baseline and baseline.sample_count >= 10:
            for metric, value in current_metrics.items():
                if metric in baseline.metrics:
                    expected = baseline.metrics[metric]
                    if expected > 0:
                        deviation = abs(value - expected) / expected
                        total_deviation += deviation

                        if deviation > 0.5:  # 50% deviation threshold
                            factors.append(
                                {
                                    "metric": metric,
                                    "expected": expected,
                                    "actual": value,
                                    "deviation": deviation,
                                }
                            )

            # Normalize score to 0-100
            score = min(100, total_deviation * 50)
        else:
            score = 0.0

        return AnomalyScore(
            entity_id=entity_id,
            entity_type=entity_type,
            score=score,
            baseline_deviation=total_deviation,
            factors=factors,
        )

    def get_events(
        self,
        category: ThreatCategory | None = None,
        severity: ThreatSeverity | None = None,
        since: datetime | None = None,
        limit: int = 100,
    ) -> list[ThreatEvent]:
        """Get threat events with optional filtering."""
        events = list(self._events.values())

        if category:
            events = [e for e in events if e.category == category]

        if severity:
            events = [e for e in events if e.severity == severity]

        if since:
            events = [e for e in events if e.detected_at >= since]

        events.sort(key=lambda e: e.detected_at, reverse=True)
        return events[:limit]

    def get_threat_summary(self) -> dict[str, Any]:
        """Get summary of current threat status."""
        now = datetime.now(UTC)
        last_24h = now - timedelta(hours=24)

        recent_events = [e for e in self._events.values() if e.detected_at >= last_24h]

        by_severity = defaultdict(int)
        by_category = defaultdict(int)

        for event in recent_events:
            by_severity[event.severity.value] += 1
            by_category[event.category.value] += 1

        return {
            "total_events_24h": len(recent_events),
            "by_severity": dict(by_severity),
            "by_category": dict(by_category),
            "blocked_ips": len(self._blocked_ips),
            "active_indicators": len(self._indicators),
            "active_rules": sum(1 for r in self._rules.values() if r.enabled),
        }


# Global threat detector
threat_detector = ThreatDetector()
