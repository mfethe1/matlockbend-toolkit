"""
Security incident response and forensics.
"""

import hashlib
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any
from uuid import uuid4

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class IncidentSeverity(str, Enum):
    """Incident severity levels."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IncidentStatus(str, Enum):
    """Incident status."""

    NEW = "new"
    TRIAGING = "triaging"
    INVESTIGATING = "investigating"
    CONTAINING = "containing"
    ERADICATING = "eradicating"
    RECOVERING = "recovering"
    CLOSED = "closed"


class IncidentCategory(str, Enum):
    """Categories of security incidents."""

    UNAUTHORIZED_ACCESS = "unauthorized_access"
    DATA_BREACH = "data_breach"
    MALWARE = "malware"
    DENIAL_OF_SERVICE = "denial_of_service"
    INSIDER_THREAT = "insider_threat"
    PHISHING = "phishing"
    RANSOMWARE = "ransomware"
    POLICY_VIOLATION = "policy_violation"
    SYSTEM_COMPROMISE = "system_compromise"
    OTHER = "other"


class EvidenceType(str, Enum):
    """Types of forensic evidence."""

    LOG = "log"
    NETWORK_CAPTURE = "network_capture"
    MEMORY_DUMP = "memory_dump"
    DISK_IMAGE = "disk_image"
    SCREENSHOT = "screenshot"
    FILE = "file"
    CONFIGURATION = "configuration"
    USER_ACTIVITY = "user_activity"
    API_REQUEST = "api_request"


class Evidence(BaseModel):
    """Forensic evidence."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    incident_id: str
    type: EvidenceType
    description: str
    content: str | None = None
    file_path: str | None = None
    hash_sha256: str | None = None
    collected_at: datetime = Field(default_factory=datetime.utcnow)
    collected_by: str = ""
    chain_of_custody: list[dict[str, Any]] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class TimelineEntry(BaseModel):
    """An entry in the incident timeline."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    incident_id: str
    timestamp: datetime
    event_type: str
    description: str
    source: str = ""
    actor: str | None = None
    affected_assets: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class Indicator(BaseModel):
    """Indicator of Compromise (IOC)."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    incident_id: str
    type: str  # ip, domain, hash, email, url, etc.
    value: str
    confidence: float = 0.5  # 0-1
    first_seen: datetime = Field(default_factory=datetime.utcnow)
    last_seen: datetime = Field(default_factory=datetime.utcnow)
    related_incidents: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class ContainmentAction(BaseModel):
    """An incident containment action."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    incident_id: str
    action_type: str  # block_ip, disable_account, isolate_system, etc.
    description: str
    target: str
    status: str = "pending"  # pending, in_progress, completed, failed
    executed_at: datetime | None = None
    executed_by: str = ""
    result: str = ""
    rollback_procedure: str = ""


class Incident(BaseModel):
    """A security incident."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    title: str
    description: str
    severity: IncidentSeverity
    category: IncidentCategory
    status: IncidentStatus = IncidentStatus.NEW

    # Timing
    detected_at: datetime = Field(default_factory=datetime.utcnow)
    reported_at: datetime | None = None
    acknowledged_at: datetime | None = None
    contained_at: datetime | None = None
    eradicated_at: datetime | None = None
    recovered_at: datetime | None = None
    closed_at: datetime | None = None

    # Scope
    affected_systems: list[str] = Field(default_factory=list)
    affected_users: list[str] = Field(default_factory=list)
    affected_data: list[str] = Field(default_factory=list)

    # Assignment
    assigned_to: str | None = None
    team: str | None = None

    # Impact
    data_compromised: bool = False
    service_disruption: bool = False
    financial_impact: float | None = None
    reputation_impact: str | None = None

    # Related
    related_incidents: list[str] = Field(default_factory=list)
    parent_incident: str | None = None

    # Metadata
    source: str = ""
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class PlaybookStep(BaseModel):
    """A step in an incident response playbook."""

    id: str
    name: str
    description: str
    order: int
    required: bool = True
    automated: bool = False
    automation_handler: str | None = None
    checklist: list[str] = Field(default_factory=list)
    estimated_duration_minutes: int = 30


class Playbook(BaseModel):
    """An incident response playbook."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    description: str
    category: IncidentCategory
    severity_levels: list[IncidentSeverity] = Field(default_factory=list)
    steps: list[PlaybookStep] = Field(default_factory=list)
    escalation_path: list[str] = Field(default_factory=list)
    communication_template: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class IncidentReport(BaseModel):
    """Post-incident report."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    incident_id: str
    title: str
    executive_summary: str = ""
    timeline_summary: str = ""
    root_cause: str = ""
    impact_assessment: str = ""
    containment_actions: str = ""
    eradication_actions: str = ""
    recovery_actions: str = ""
    lessons_learned: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    generated_by: str = ""


class IncidentManager:
    """
    Incident response management system.

    Features:
    - Incident lifecycle management
    - Evidence collection and chain of custody
    - Timeline reconstruction
    - IOC tracking
    - Playbook execution
    - Reporting and metrics
    """

    def __init__(self):
        self._incidents: dict[str, Incident] = {}
        self._evidence: dict[str, Evidence] = {}
        self._timeline: dict[str, list[TimelineEntry]] = {}  # incident_id -> entries
        self._indicators: dict[str, Indicator] = {}
        self._containment_actions: dict[str, list[ContainmentAction]] = {}
        self._playbooks: dict[str, Playbook] = {}
        self._reports: dict[str, IncidentReport] = {}
        self._handlers: dict[str, Callable] = {}
        self._notification_handlers: list[Callable] = []

        # Initialize default playbooks
        self._init_default_playbooks()

    def _init_default_playbooks(self) -> None:
        """Initialize default incident response playbooks."""
        # Data breach playbook
        data_breach_playbook = Playbook(
            id="data-breach",
            name="Data Breach Response",
            description="Standard response procedure for data breach incidents",
            category=IncidentCategory.DATA_BREACH,
            severity_levels=[IncidentSeverity.HIGH, IncidentSeverity.CRITICAL],
            steps=[
                PlaybookStep(
                    id="identify",
                    name="Identify and Assess",
                    description="Identify the scope and nature of the breach",
                    order=1,
                    checklist=[
                        "Determine what data was compromised",
                        "Identify affected systems",
                        "Assess number of affected users",
                        "Determine attack vector",
                    ],
                ),
                PlaybookStep(
                    id="contain",
                    name="Contain the Breach",
                    description="Stop ongoing data exfiltration",
                    order=2,
                    checklist=[
                        "Isolate affected systems",
                        "Revoke compromised credentials",
                        "Block malicious IPs",
                        "Disable compromised accounts",
                    ],
                ),
                PlaybookStep(
                    id="notify",
                    name="Notifications",
                    description="Notify relevant parties",
                    order=3,
                    checklist=[
                        "Notify legal team",
                        "Notify executive team",
                        "Prepare regulatory notifications (GDPR: 72h)",
                        "Prepare customer notifications",
                    ],
                ),
                PlaybookStep(
                    id="investigate",
                    name="Investigation",
                    description="Conduct thorough investigation",
                    order=4,
                    checklist=[
                        "Collect and preserve evidence",
                        "Analyze logs and audit trails",
                        "Interview involved parties",
                        "Document findings",
                    ],
                ),
                PlaybookStep(
                    id="remediate",
                    name="Remediation",
                    description="Fix vulnerabilities and restore systems",
                    order=5,
                    checklist=[
                        "Patch vulnerabilities",
                        "Reset all affected credentials",
                        "Restore systems from clean backups",
                        "Verify system integrity",
                    ],
                ),
                PlaybookStep(
                    id="review",
                    name="Post-Incident Review",
                    description="Document lessons learned",
                    order=6,
                    checklist=[
                        "Complete incident report",
                        "Conduct post-mortem meeting",
                        "Update security procedures",
                        "Implement preventive measures",
                    ],
                ),
            ],
            escalation_path=["Security Team", "CISO", "Legal", "Executive Team"],
        )
        self._playbooks[data_breach_playbook.id] = data_breach_playbook

        # Unauthorized access playbook
        unauth_access_playbook = Playbook(
            id="unauthorized-access",
            name="Unauthorized Access Response",
            description="Response procedure for unauthorized access incidents",
            category=IncidentCategory.UNAUTHORIZED_ACCESS,
            severity_levels=[IncidentSeverity.MEDIUM, IncidentSeverity.HIGH],
            steps=[
                PlaybookStep(
                    id="verify",
                    name="Verify Incident",
                    description="Confirm unauthorized access occurred",
                    order=1,
                    checklist=[
                        "Review authentication logs",
                        "Verify user activity",
                        "Check for impossible travel",
                        "Identify compromised account",
                    ],
                ),
                PlaybookStep(
                    id="contain",
                    name="Contain Access",
                    description="Prevent further unauthorized access",
                    order=2,
                    automated=True,
                    automation_handler="disable_account",
                    checklist=[
                        "Disable compromised account",
                        "Terminate active sessions",
                        "Block source IP",
                        "Require password reset",
                    ],
                ),
                PlaybookStep(
                    id="assess",
                    name="Assess Impact",
                    description="Determine what was accessed",
                    order=3,
                    checklist=[
                        "Review access logs",
                        "Identify accessed resources",
                        "Check for data exfiltration",
                        "Document accessed data",
                    ],
                ),
                PlaybookStep(
                    id="notify",
                    name="Notify User",
                    description="Inform the account owner",
                    order=4,
                    checklist=[
                        "Contact user through verified channel",
                        "Confirm if access was legitimate",
                        "Guide through password reset",
                        "Enable MFA if not already",
                    ],
                ),
            ],
            escalation_path=["Security Team", "Account Owner", "CISO"],
        )
        self._playbooks[unauth_access_playbook.id] = unauth_access_playbook

    def create_incident(
        self,
        title: str,
        description: str,
        severity: IncidentSeverity,
        category: IncidentCategory,
        source: str = "",
        **kwargs,
    ) -> Incident:
        """Create a new incident."""
        incident = Incident(
            title=title,
            description=description,
            severity=severity,
            category=category,
            source=source,
            **kwargs,
        )

        self._incidents[incident.id] = incident
        self._timeline[incident.id] = []
        self._containment_actions[incident.id] = []

        # Add creation to timeline
        self.add_timeline_entry(
            incident.id,
            datetime.now(UTC),
            "incident_created",
            f"Incident created: {title}",
            source=source,
        )

        logger.warning(
            "incident_created",
            incident_id=incident.id,
            severity=severity.value,
            category=category.value,
        )

        # Notify handlers
        self._notify_incident(incident)

        return incident

    def update_status(
        self,
        incident_id: str,
        status: IncidentStatus,
        updated_by: str = "",
    ) -> Incident | None:
        """Update incident status."""
        incident = self._incidents.get(incident_id)
        if not incident:
            return None

        old_status = incident.status
        incident.status = status

        # Update timestamps
        now = datetime.now(UTC)
        if status == IncidentStatus.TRIAGING:
            incident.acknowledged_at = now
        elif status == IncidentStatus.CONTAINING:
            pass
        elif status == IncidentStatus.ERADICATING:
            incident.contained_at = now
        elif status == IncidentStatus.RECOVERING:
            incident.eradicated_at = now
        elif status == IncidentStatus.CLOSED:
            incident.recovered_at = now
            incident.closed_at = now

        # Add to timeline
        self.add_timeline_entry(
            incident_id,
            now,
            "status_changed",
            f"Status changed from {old_status.value} to {status.value}",
            actor=updated_by,
        )

        logger.info(
            "incident_status_updated",
            incident_id=incident_id,
            old_status=old_status.value,
            new_status=status.value,
        )

        return incident

    def assign_incident(
        self,
        incident_id: str,
        assignee: str,
        team: str | None = None,
    ) -> Incident | None:
        """Assign incident to a person/team."""
        incident = self._incidents.get(incident_id)
        if not incident:
            return None

        incident.assigned_to = assignee
        incident.team = team

        self.add_timeline_entry(
            incident_id,
            datetime.now(UTC),
            "assigned",
            f"Incident assigned to {assignee}" + (f" ({team})" if team else ""),
        )

        return incident

    def add_evidence(self, evidence: Evidence) -> Evidence:
        """Add evidence to an incident."""
        # Calculate hash if content provided
        if evidence.content and not evidence.hash_sha256:
            evidence.hash_sha256 = hashlib.sha256(evidence.content.encode()).hexdigest()

        # Initialize chain of custody
        evidence.chain_of_custody.append(
            {
                "action": "collected",
                "timestamp": evidence.collected_at.isoformat(),
                "actor": evidence.collected_by,
                "notes": "Initial collection",
            }
        )

        self._evidence[evidence.id] = evidence

        # Add to timeline
        self.add_timeline_entry(
            evidence.incident_id,
            evidence.collected_at,
            "evidence_collected",
            f"Evidence collected: {evidence.type.value} - {evidence.description}",
            evidence_ids=[evidence.id],
        )

        logger.info(
            "evidence_collected",
            evidence_id=evidence.id,
            incident_id=evidence.incident_id,
            type=evidence.type.value,
        )

        return evidence

    def transfer_evidence(
        self,
        evidence_id: str,
        to_actor: str,
        notes: str = "",
    ) -> Evidence | None:
        """Transfer evidence custody."""
        evidence = self._evidence.get(evidence_id)
        if not evidence:
            return None

        evidence.chain_of_custody.append(
            {
                "action": "transferred",
                "timestamp": datetime.now(UTC).isoformat(),
                "actor": to_actor,
                "notes": notes,
            }
        )

        return evidence

    def add_timeline_entry(
        self,
        incident_id: str,
        timestamp: datetime,
        event_type: str,
        description: str,
        source: str = "",
        actor: str | None = None,
        affected_assets: list[str] | None = None,
        evidence_ids: list[str] | None = None,
    ) -> TimelineEntry:
        """Add an entry to the incident timeline."""
        entry = TimelineEntry(
            incident_id=incident_id,
            timestamp=timestamp,
            event_type=event_type,
            description=description,
            source=source,
            actor=actor,
            affected_assets=affected_assets or [],
            evidence_ids=evidence_ids or [],
        )

        if incident_id not in self._timeline:
            self._timeline[incident_id] = []

        self._timeline[incident_id].append(entry)

        # Sort by timestamp
        self._timeline[incident_id].sort(key=lambda e: e.timestamp)

        return entry

    def add_indicator(self, indicator: Indicator) -> Indicator:
        """Add an IOC."""
        self._indicators[indicator.id] = indicator

        self.add_timeline_entry(
            indicator.incident_id,
            indicator.first_seen,
            "ioc_identified",
            f"IOC identified: {indicator.type} = {indicator.value}",
        )

        logger.info(
            "indicator_added",
            indicator_id=indicator.id,
            type=indicator.type,
            value=indicator.value,
        )

        return indicator

    def add_containment_action(
        self,
        action: ContainmentAction,
    ) -> ContainmentAction:
        """Add a containment action."""
        if action.incident_id not in self._containment_actions:
            self._containment_actions[action.incident_id] = []

        self._containment_actions[action.incident_id].append(action)

        self.add_timeline_entry(
            action.incident_id,
            datetime.now(UTC),
            "containment_action",
            f"Containment action: {action.action_type} - {action.description}",
        )

        return action

    def execute_containment_action(
        self,
        action_id: str,
        incident_id: str,
        executor: str,
    ) -> ContainmentAction | None:
        """Execute a containment action."""
        actions = self._containment_actions.get(incident_id, [])
        action = next((a for a in actions if a.id == action_id), None)

        if not action:
            return None

        action.status = "in_progress"
        action.executed_at = datetime.now(UTC)
        action.executed_by = executor

        # Check for automation handler
        handler = self._handlers.get(action.action_type)
        if handler:
            try:
                result = handler(action)
                action.status = "completed"
                action.result = str(result)
            except Exception as e:
                action.status = "failed"
                action.result = f"Error: {str(e)}"
        else:
            action.status = "completed"
            action.result = "Manual execution"

        self.add_timeline_entry(
            incident_id,
            datetime.now(UTC),
            "containment_executed",
            f"Containment action executed: {action.action_type} - {action.result}",
            actor=executor,
        )

        return action

    def get_playbook(
        self,
        category: IncidentCategory,
        severity: IncidentSeverity | None = None,
    ) -> Playbook | None:
        """Get appropriate playbook for incident."""
        for playbook in self._playbooks.values():
            if playbook.category == category:
                if severity is None or severity in playbook.severity_levels:
                    return playbook
        return None

    def register_playbook(self, playbook: Playbook) -> None:
        """Register a custom playbook."""
        self._playbooks[playbook.id] = playbook

    def register_handler(self, action_type: str, handler: Callable) -> None:
        """Register an automation handler."""
        self._handlers[action_type] = handler

    def register_notification_handler(self, handler: Callable) -> None:
        """Register a notification handler."""
        self._notification_handlers.append(handler)

    def _notify_incident(self, incident: Incident) -> None:
        """Notify registered handlers of incident."""
        for handler in self._notification_handlers:
            try:
                handler(incident)
            except Exception as e:
                logger.error("notification_handler_error", error=str(e))

    def get_incident(self, incident_id: str) -> Incident | None:
        """Get incident by ID."""
        return self._incidents.get(incident_id)

    def get_timeline(self, incident_id: str) -> list[TimelineEntry]:
        """Get incident timeline."""
        return self._timeline.get(incident_id, [])

    def get_evidence(self, incident_id: str) -> list[Evidence]:
        """Get evidence for an incident."""
        return [e for e in self._evidence.values() if e.incident_id == incident_id]

    def get_indicators(self, incident_id: str) -> list[Indicator]:
        """Get IOCs for an incident."""
        return [i for i in self._indicators.values() if i.incident_id == incident_id]

    def generate_report(
        self,
        incident_id: str,
        generated_by: str = "",
    ) -> IncidentReport | None:
        """Generate post-incident report."""
        incident = self._incidents.get(incident_id)
        if not incident:
            return None

        timeline = self.get_timeline(incident_id)
        self.get_evidence(incident_id)
        self.get_indicators(incident_id)
        actions = self._containment_actions.get(incident_id, [])

        # Build timeline summary
        timeline_summary = "\n".join(
            [f"- {e.timestamp.isoformat()}: {e.description}" for e in timeline]
        )

        # Build containment summary
        containment_summary = "\n".join(
            [f"- {a.action_type}: {a.description} ({a.status})" for a in actions]
        )

        report = IncidentReport(
            incident_id=incident_id,
            title=f"Incident Report: {incident.title}",
            executive_summary=f"""
Security incident "{incident.title}" was detected on {incident.detected_at.isoformat()}.
Severity: {incident.severity.value}
Category: {incident.category.value}
Status: {incident.status.value}
Affected systems: {len(incident.affected_systems)}
Affected users: {len(incident.affected_users)}
            """.strip(),
            timeline_summary=timeline_summary,
            containment_actions=containment_summary,
            generated_by=generated_by,
        )

        self._reports[report.id] = report

        return report

    def get_metrics(self, days: int = 30) -> dict[str, Any]:
        """Get incident response metrics."""
        cutoff = datetime.now(UTC) - timedelta(days=days)
        recent = [i for i in self._incidents.values() if i.detected_at >= cutoff]

        by_severity = {s.value: 0 for s in IncidentSeverity}
        by_category = {c.value: 0 for c in IncidentCategory}
        by_status = {s.value: 0 for s in IncidentStatus}

        total_mttr = timedelta()
        closed_count = 0

        for incident in recent:
            by_severity[incident.severity.value] += 1
            by_category[incident.category.value] += 1
            by_status[incident.status.value] += 1

            if incident.closed_at and incident.detected_at:
                total_mttr += incident.closed_at - incident.detected_at
                closed_count += 1

        avg_mttr = total_mttr / closed_count if closed_count > 0 else timedelta()

        return {
            "period_days": days,
            "total_incidents": len(recent),
            "by_severity": by_severity,
            "by_category": by_category,
            "by_status": by_status,
            "mean_time_to_resolve_hours": avg_mttr.total_seconds() / 3600,
            "open_incidents": sum(1 for i in recent if i.status != IncidentStatus.CLOSED),
        }


# Global incident manager
incident_manager = IncidentManager()
