"""
Network security controls.
"""

from datetime import UTC, datetime, timedelta
from enum import Enum
from ipaddress import ip_address, ip_network
from typing import Any
from uuid import uuid4

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class RuleAction(str, Enum):
    """Firewall rule actions."""

    ALLOW = "allow"
    DENY = "deny"
    DROP = "drop"
    LOG = "log"
    RATE_LIMIT = "rate_limit"


class Protocol(str, Enum):
    """Network protocols."""

    TCP = "tcp"
    UDP = "udp"
    ICMP = "icmp"
    ANY = "any"


class Direction(str, Enum):
    """Traffic direction."""

    INBOUND = "inbound"
    OUTBOUND = "outbound"
    BOTH = "both"


class ZoneType(str, Enum):
    """Network zone types."""

    TRUSTED = "trusted"
    UNTRUSTED = "untrusted"
    DMZ = "dmz"
    INTERNAL = "internal"
    EXTERNAL = "external"
    MANAGEMENT = "management"


class FirewallRule(BaseModel):
    """A firewall rule."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    description: str = ""
    enabled: bool = True
    priority: int = 100  # Lower = higher priority

    # Matching criteria
    source_ips: list[str] = Field(default_factory=list)  # CIDR notation
    destination_ips: list[str] = Field(default_factory=list)
    source_ports: list[int] = Field(default_factory=list)
    destination_ports: list[int] = Field(default_factory=list)
    protocols: list[Protocol] = Field(default_factory=lambda: [Protocol.ANY])
    direction: Direction = Direction.INBOUND

    # Action
    action: RuleAction = RuleAction.DENY
    rate_limit: int | None = None  # Requests per minute if rate_limit action
    log: bool = True

    # Metadata
    source_zones: list[str] = Field(default_factory=list)
    destination_zones: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime | None = None


class NetworkZone(BaseModel):
    """A network security zone."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    type: ZoneType
    description: str = ""
    networks: list[str] = Field(default_factory=list)  # CIDR notation
    default_policy: RuleAction = RuleAction.DENY
    metadata: dict[str, Any] = Field(default_factory=dict)


class IPReputation(BaseModel):
    """IP reputation information."""

    ip: str
    score: float = 50.0  # 0-100, higher = more trusted
    category: str = "unknown"  # tor, vpn, proxy, hosting, residential, etc.
    threat_types: list[str] = Field(default_factory=list)
    country: str | None = None
    asn: str | None = None
    first_seen: datetime = Field(default_factory=datetime.utcnow)
    last_seen: datetime = Field(default_factory=datetime.utcnow)
    reports: int = 0


class NetworkConnection(BaseModel):
    """A tracked network connection."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    source_ip: str
    source_port: int
    destination_ip: str
    destination_port: int
    protocol: Protocol
    state: str = "new"  # new, established, related, invalid
    bytes_sent: int = 0
    bytes_received: int = 0
    packets_sent: int = 0
    packets_received: int = 0
    started_at: datetime = Field(default_factory=datetime.utcnow)
    last_activity: datetime = Field(default_factory=datetime.utcnow)


class IDSAlert(BaseModel):
    """Intrusion Detection System alert."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    signature_id: str
    signature_name: str
    severity: str = "medium"  # low, medium, high, critical
    source_ip: str
    source_port: int | None = None
    destination_ip: str
    destination_port: int | None = None
    protocol: Protocol
    payload_snippet: str | None = None
    detected_at: datetime = Field(default_factory=datetime.utcnow)
    false_positive: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)


class IDSSignature(BaseModel):
    """IDS detection signature."""

    id: str
    name: str
    description: str = ""
    severity: str = "medium"
    pattern: str  # Pattern to match
    protocol: Protocol = Protocol.ANY
    source_port: int | None = None
    destination_port: int | None = None
    enabled: bool = True
    category: str = "generic"


class GeoBlock(BaseModel):
    """Geographic blocking rule."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    country_codes: list[str] = Field(default_factory=list)
    action: RuleAction = RuleAction.DENY
    enabled: bool = True
    exceptions: list[str] = Field(default_factory=list)  # Allowed IPs


class NetworkSecurityManager:
    """
    Network security management system.

    Features:
    - Firewall rule management
    - Network segmentation/zones
    - IP reputation checking
    - Connection tracking
    - Intrusion detection (IDS)
    - Geographic blocking
    - Rate limiting
    """

    def __init__(self):
        self._rules: dict[str, FirewallRule] = {}
        self._zones: dict[str, NetworkZone] = {}
        self._ip_reputation: dict[str, IPReputation] = {}
        self._connections: dict[str, NetworkConnection] = {}
        self._ids_signatures: dict[str, IDSSignature] = {}
        self._ids_alerts: dict[str, IDSAlert] = {}
        self._geo_blocks: dict[str, GeoBlock] = {}
        self._rate_counters: dict[str, list[datetime]] = {}

        # Blocked IPs with expiration
        self._blocked_ips: dict[str, datetime] = {}

        # Initialize defaults
        self._init_default_zones()
        self._init_default_rules()
        self._init_default_signatures()

    def _init_default_zones(self) -> None:
        """Initialize default network zones."""
        self._zones["trusted"] = NetworkZone(
            id="trusted",
            name="Trusted Internal",
            type=ZoneType.TRUSTED,
            networks=["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"],
            default_policy=RuleAction.ALLOW,
        )

        self._zones["dmz"] = NetworkZone(
            id="dmz",
            name="DMZ",
            type=ZoneType.DMZ,
            networks=[],
            default_policy=RuleAction.DENY,
        )

        self._zones["external"] = NetworkZone(
            id="external",
            name="External/Internet",
            type=ZoneType.EXTERNAL,
            networks=["0.0.0.0/0"],
            default_policy=RuleAction.DENY,
        )

    def _init_default_rules(self) -> None:
        """Initialize default firewall rules."""
        # Allow localhost
        self.add_rule(
            FirewallRule(
                id="allow_localhost",
                name="Allow Localhost",
                source_ips=["127.0.0.0/8", "::1/128"],
                action=RuleAction.ALLOW,
                priority=1,
            )
        )

        # Block private IPs from external
        self.add_rule(
            FirewallRule(
                id="block_spoofed_internal",
                name="Block Spoofed Internal IPs",
                source_ips=["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"],
                source_zones=["external"],
                action=RuleAction.DROP,
                priority=5,
            )
        )

        # Rate limit SSH
        self.add_rule(
            FirewallRule(
                id="rate_limit_ssh",
                name="Rate Limit SSH",
                destination_ports=[22],
                protocols=[Protocol.TCP],
                action=RuleAction.RATE_LIMIT,
                rate_limit=10,  # 10 connections per minute
                priority=50,
            )
        )

        # Default deny
        self.add_rule(
            FirewallRule(
                id="default_deny",
                name="Default Deny",
                action=RuleAction.DENY,
                priority=9999,
            )
        )

    def _init_default_signatures(self) -> None:
        """Initialize default IDS signatures."""
        # SQL injection
        self._ids_signatures["sqli_basic"] = IDSSignature(
            id="sqli_basic",
            name="SQL Injection Attempt",
            description="Basic SQL injection pattern",
            severity="high",
            pattern=r"(?i)(\bunion\b.*\bselect\b|\bor\b\s+\d+\s*=\s*\d+|\binsert\b.*\binto\b)",
            protocol=Protocol.TCP,
            destination_port=80,
            category="injection",
        )

        # XSS
        self._ids_signatures["xss_basic"] = IDSSignature(
            id="xss_basic",
            name="XSS Attempt",
            description="Basic XSS pattern",
            severity="high",
            pattern=r"(?i)(<script|javascript:|on\w+\s*=)",
            protocol=Protocol.TCP,
            destination_port=80,
            category="xss",
        )

        # Port scan
        self._ids_signatures["port_scan"] = IDSSignature(
            id="port_scan",
            name="Port Scan Detected",
            description="Multiple ports accessed from same source",
            severity="medium",
            pattern="",  # Detected by behavior
            category="reconnaissance",
        )

    def add_rule(self, rule: FirewallRule) -> FirewallRule:
        """Add a firewall rule."""
        self._rules[rule.id] = rule
        logger.info("firewall_rule_added", rule_id=rule.id, name=rule.name)
        return rule

    def remove_rule(self, rule_id: str) -> bool:
        """Remove a firewall rule."""
        if rule_id in self._rules:
            del self._rules[rule_id]
            return True
        return False

    def add_zone(self, zone: NetworkZone) -> NetworkZone:
        """Add a network zone."""
        self._zones[zone.id] = zone
        return zone

    def add_signature(self, signature: IDSSignature) -> IDSSignature:
        """Add an IDS signature."""
        self._ids_signatures[signature.id] = signature
        return signature

    def set_ip_reputation(self, reputation: IPReputation) -> None:
        """Set IP reputation."""
        self._ip_reputation[reputation.ip] = reputation

    def get_ip_reputation(self, ip: str) -> IPReputation:
        """Get IP reputation, creating default if not exists."""
        if ip not in self._ip_reputation:
            self._ip_reputation[ip] = IPReputation(ip=ip)
        return self._ip_reputation[ip]

    def block_ip(
        self,
        ip: str,
        duration_hours: int = 24,
        reason: str = "",
    ) -> None:
        """Block an IP address."""
        expires = datetime.now(UTC) + timedelta(hours=duration_hours)
        self._blocked_ips[ip] = expires

        # Update reputation
        rep = self.get_ip_reputation(ip)
        rep.score = max(0, rep.score - 20)
        rep.reports += 1

        logger.warning(
            "ip_blocked",
            ip=ip,
            duration_hours=duration_hours,
            reason=reason,
        )

    def unblock_ip(self, ip: str) -> None:
        """Unblock an IP address."""
        self._blocked_ips.pop(ip, None)
        logger.info("ip_unblocked", ip=ip)

    def is_ip_blocked(self, ip: str) -> bool:
        """Check if an IP is blocked."""
        if ip not in self._blocked_ips:
            return False

        if datetime.now(UTC) > self._blocked_ips[ip]:
            del self._blocked_ips[ip]
            return False

        return True

    def _ip_matches_cidr(self, ip: str, cidr: str) -> bool:
        """Check if IP matches CIDR range."""
        try:
            return ip_address(ip) in ip_network(cidr, strict=False)
        except ValueError:
            return False

    def _check_rate_limit(self, key: str, limit: int) -> bool:
        """Check rate limit, returns True if allowed."""
        now = datetime.now(UTC)
        cutoff = now - timedelta(minutes=1)

        if key not in self._rate_counters:
            self._rate_counters[key] = []

        # Clean old entries
        self._rate_counters[key] = [t for t in self._rate_counters[key] if t > cutoff]

        if len(self._rate_counters[key]) >= limit:
            return False

        self._rate_counters[key].append(now)
        return True

    def evaluate_traffic(
        self,
        source_ip: str,
        destination_ip: str,
        source_port: int,
        destination_port: int,
        protocol: Protocol,
        direction: Direction = Direction.INBOUND,
        payload: str | None = None,
    ) -> tuple[RuleAction, FirewallRule | None, list[IDSAlert]]:
        """
        Evaluate network traffic against security rules.

        Returns (action, matched_rule, ids_alerts)
        """
        alerts = []

        # Check if source IP is blocked
        if self.is_ip_blocked(source_ip):
            return RuleAction.DROP, None, alerts

        # Check IP reputation
        rep = self.get_ip_reputation(source_ip)
        if rep.score < 10:
            logger.warning("low_reputation_ip", ip=source_ip, score=rep.score)
            return RuleAction.DROP, None, alerts

        # Check IDS signatures
        if payload:
            for sig in self._ids_signatures.values():
                if not sig.enabled:
                    continue

                if sig.protocol != Protocol.ANY and sig.protocol != protocol:
                    continue

                if sig.destination_port and sig.destination_port != destination_port:
                    continue

                import re

                if sig.pattern and re.search(sig.pattern, payload):
                    alert = IDSAlert(
                        signature_id=sig.id,
                        signature_name=sig.name,
                        severity=sig.severity,
                        source_ip=source_ip,
                        source_port=source_port,
                        destination_ip=destination_ip,
                        destination_port=destination_port,
                        protocol=protocol,
                        payload_snippet=payload[:100] if payload else None,
                    )
                    self._ids_alerts[alert.id] = alert
                    alerts.append(alert)

                    logger.warning(
                        "ids_alert",
                        signature=sig.name,
                        source_ip=source_ip,
                        severity=sig.severity,
                    )

        # Evaluate firewall rules
        sorted_rules = sorted(
            self._rules.values(),
            key=lambda r: r.priority,
        )

        for rule in sorted_rules:
            if not rule.enabled:
                continue

            # Check expiration
            if rule.expires_at and rule.expires_at < datetime.now(UTC):
                continue

            # Check direction
            if rule.direction != Direction.BOTH and rule.direction != direction:
                continue

            # Check source IPs
            if rule.source_ips:
                if not any(self._ip_matches_cidr(source_ip, cidr) for cidr in rule.source_ips):
                    continue

            # Check destination IPs
            if rule.destination_ips:
                if not any(
                    self._ip_matches_cidr(destination_ip, cidr) for cidr in rule.destination_ips
                ):
                    continue

            # Check source ports
            if rule.source_ports and source_port not in rule.source_ports:
                continue

            # Check destination ports
            if rule.destination_ports and destination_port not in rule.destination_ports:
                continue

            # Check protocols
            if Protocol.ANY not in rule.protocols and protocol not in rule.protocols:
                continue

            # Rule matches
            if rule.log:
                logger.debug(
                    "firewall_rule_matched",
                    rule=rule.name,
                    action=rule.action.value,
                    source_ip=source_ip,
                )

            # Handle rate limiting
            if rule.action == RuleAction.RATE_LIMIT and rule.rate_limit:
                rate_key = f"{source_ip}:{destination_port}"
                if not self._check_rate_limit(rate_key, rule.rate_limit):
                    return RuleAction.DROP, rule, alerts
                return RuleAction.ALLOW, rule, alerts

            return rule.action, rule, alerts

        # Default deny
        return RuleAction.DENY, None, alerts

    def add_geo_block(self, geo_block: GeoBlock) -> GeoBlock:
        """Add geographic blocking rule."""
        self._geo_blocks[geo_block.id] = geo_block
        return geo_block

    def check_geo_block(self, country_code: str, ip: str) -> bool:
        """Check if traffic from country is blocked."""
        for block in self._geo_blocks.values():
            if not block.enabled:
                continue

            if country_code.upper() in [c.upper() for c in block.country_codes]:
                # Check exceptions
                if ip in block.exceptions:
                    return False
                return True

        return False

    def track_connection(self, conn: NetworkConnection) -> None:
        """Track a network connection."""
        self._connections[conn.id] = conn

    def get_connections(
        self,
        source_ip: str | None = None,
        destination_ip: str | None = None,
        state: str | None = None,
    ) -> list[NetworkConnection]:
        """Get tracked connections."""
        conns = list(self._connections.values())

        if source_ip:
            conns = [c for c in conns if c.source_ip == source_ip]

        if destination_ip:
            conns = [c for c in conns if c.destination_ip == destination_ip]

        if state:
            conns = [c for c in conns if c.state == state]

        return conns

    def get_ids_alerts(
        self,
        severity: str | None = None,
        source_ip: str | None = None,
        limit: int = 100,
    ) -> list[IDSAlert]:
        """Get IDS alerts."""
        alerts = list(self._ids_alerts.values())

        if severity:
            alerts = [a for a in alerts if a.severity == severity]

        if source_ip:
            alerts = [a for a in alerts if a.source_ip == source_ip]

        alerts.sort(key=lambda a: a.detected_at, reverse=True)
        return alerts[:limit]

    def get_statistics(self) -> dict[str, Any]:
        """Get network security statistics."""
        return {
            "rules_count": len(self._rules),
            "zones_count": len(self._zones),
            "blocked_ips": len(self._blocked_ips),
            "active_connections": len(self._connections),
            "ids_alerts_total": len(self._ids_alerts),
            "ids_signatures": len(self._ids_signatures),
            "geo_blocks_active": sum(1 for g in self._geo_blocks.values() if g.enabled),
        }

    def cleanup_expired(self) -> int:
        """Cleanup expired blocks and connections."""
        now = datetime.now(UTC)
        removed = 0

        # Clean expired IP blocks
        for ip in list(self._blocked_ips.keys()):
            if self._blocked_ips[ip] < now:
                del self._blocked_ips[ip]
                removed += 1

        # Clean old connections
        cutoff = now - timedelta(hours=1)
        for conn_id, conn in list(self._connections.items()):
            if conn.last_activity < cutoff:
                del self._connections[conn_id]
                removed += 1

        return removed


# Global network security manager
network_security = NetworkSecurityManager()
