"""
Security Orchestration, Automation, and Response (SOAR) System.

Provides automated security workflows, incident response automation,
threat intelligence integration, and case management capabilities.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

# =============================================================================
# Enums
# =============================================================================


class PlaybookStatus(str, Enum):
    """Playbook execution status."""

    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    WAITING_APPROVAL = "waiting_approval"


class ActionType(str, Enum):
    """Automated action types."""

    BLOCK_IP = "block_ip"
    BLOCK_USER = "block_user"
    ISOLATE_HOST = "isolate_host"
    DISABLE_ACCOUNT = "disable_account"
    RESET_PASSWORD = "reset_password"
    REVOKE_TOKENS = "revoke_tokens"
    QUARANTINE_FILE = "quarantine_file"
    COLLECT_EVIDENCE = "collect_evidence"
    SEND_NOTIFICATION = "send_notification"
    CREATE_TICKET = "create_ticket"
    ENRICH_DATA = "enrich_data"
    SCAN_ASSET = "scan_asset"
    UPDATE_FIREWALL = "update_firewall"
    RUN_SCRIPT = "run_script"
    WEBHOOK = "webhook"
    ESCALATE = "escalate"
    DOCUMENT = "document"


class ActionStatus(str, Enum):
    """Action execution status."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ROLLED_BACK = "rolled_back"


class CasePriority(str, Enum):
    """Case priority levels."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class CaseStatus(str, Enum):
    """Case status."""

    NEW = "new"
    TRIAGED = "triaged"
    IN_PROGRESS = "in_progress"
    PENDING_ACTION = "pending_action"
    RESOLVED = "resolved"
    CLOSED = "closed"
    REOPENED = "reopened"


class ThreatIntelType(str, Enum):
    """Threat intelligence indicator types."""

    IP_ADDRESS = "ip_address"
    DOMAIN = "domain"
    URL = "url"
    FILE_HASH = "file_hash"
    EMAIL = "email"
    CVE = "cve"
    MALWARE = "malware"
    CAMPAIGN = "campaign"
    THREAT_ACTOR = "threat_actor"
    TTP = "ttp"  # Tactics, Techniques, Procedures


# =============================================================================
# Models
# =============================================================================


class AutomatedAction(BaseModel):
    """Automated security action."""

    action_id: str = Field(default_factory=lambda: str(uuid4()))
    action_type: ActionType
    name: str
    description: str = ""
    parameters: dict[str, Any] = Field(default_factory=dict)
    status: ActionStatus = ActionStatus.PENDING
    requires_approval: bool = False
    approved_by: str = ""
    approved_at: datetime | None = None
    timeout_seconds: int = 300
    retry_count: int = 0
    max_retries: int = 3
    started_at: datetime | None = None
    completed_at: datetime | None = None
    result: dict[str, Any] = Field(default_factory=dict)
    error_message: str = ""
    rollback_action: dict[str, Any] | None = None


class PlaybookStep(BaseModel):
    """Step in a security playbook."""

    step_id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    description: str = ""
    order: int = 0
    action: AutomatedAction
    conditions: list[dict[str, Any]] = Field(default_factory=list)
    on_success: str = ""  # Next step ID
    on_failure: str = ""  # Step ID or "abort"
    is_optional: bool = False
    wait_for_input: bool = False
    input_prompt: str = ""


class Playbook(BaseModel):
    """Security automation playbook."""

    playbook_id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    description: str = ""
    version: str = "1.0.0"
    trigger_conditions: list[dict[str, Any]] = Field(default_factory=list)
    steps: list[PlaybookStep] = Field(default_factory=list)
    variables: dict[str, Any] = Field(default_factory=dict)
    is_enabled: bool = True
    requires_approval: bool = False
    auto_execute: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    created_by: str = ""
    tags: list[str] = Field(default_factory=list)


class PlaybookExecution(BaseModel):
    """Playbook execution instance."""

    execution_id: str = Field(default_factory=lambda: str(uuid4()))
    playbook_id: str
    playbook_name: str = ""
    status: PlaybookStatus = PlaybookStatus.PENDING
    trigger_event: dict[str, Any] = Field(default_factory=dict)
    variables: dict[str, Any] = Field(default_factory=dict)
    current_step: int = 0
    completed_steps: list[str] = Field(default_factory=list)
    step_results: dict[str, dict[str, Any]] = Field(default_factory=dict)
    started_at: datetime | None = None
    completed_at: datetime | None = None
    executed_by: str = ""
    case_id: str = ""
    error_message: str = ""


class ThreatIntelIndicator(BaseModel):
    """Threat intelligence indicator."""

    indicator_id: str = Field(default_factory=lambda: str(uuid4()))
    indicator_type: ThreatIntelType
    value: str
    source: str = ""
    confidence: float = 0.0  # 0-100
    severity: str = "medium"
    first_seen: datetime = Field(default_factory=datetime.utcnow)
    last_seen: datetime = Field(default_factory=datetime.utcnow)
    expiration: datetime | None = None
    tags: list[str] = Field(default_factory=list)
    context: dict[str, Any] = Field(default_factory=dict)
    related_indicators: list[str] = Field(default_factory=list)
    mitre_tactics: list[str] = Field(default_factory=list)
    mitre_techniques: list[str] = Field(default_factory=list)


class SecurityCase(BaseModel):
    """Security case for investigation."""

    case_id: str = Field(default_factory=lambda: str(uuid4()))
    title: str
    description: str = ""
    priority: CasePriority = CasePriority.MEDIUM
    status: CaseStatus = CaseStatus.NEW
    assignee: str = ""
    created_by: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    resolved_at: datetime | None = None
    closed_at: datetime | None = None
    due_date: datetime | None = None
    alerts: list[str] = Field(default_factory=list)
    indicators: list[str] = Field(default_factory=list)
    artifacts: list[dict[str, Any]] = Field(default_factory=list)
    playbook_executions: list[str] = Field(default_factory=list)
    notes: list[dict[str, Any]] = Field(default_factory=list)
    timeline: list[dict[str, Any]] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    related_cases: list[str] = Field(default_factory=list)
    metrics: dict[str, Any] = Field(default_factory=dict)


class EnrichmentResult(BaseModel):
    """Data enrichment result."""

    enrichment_id: str = Field(default_factory=lambda: str(uuid4()))
    indicator_value: str
    indicator_type: str
    sources: list[str] = Field(default_factory=list)
    results: dict[str, Any] = Field(default_factory=dict)
    threat_score: float = 0.0
    is_malicious: bool = False
    enriched_at: datetime = Field(default_factory=datetime.utcnow)
    cache_expires: datetime = Field(
        default_factory=lambda: datetime.now(UTC) + timedelta(hours=24)
    )


# =============================================================================
# Action Executors
# =============================================================================


ActionExecutor = Callable[[AutomatedAction, dict[str, Any]], Awaitable[dict[str, Any]]]


async def block_ip_executor(action: AutomatedAction, context: dict[str, Any]) -> dict[str, Any]:
    """Execute IP blocking action."""
    ip_address = action.parameters.get("ip_address")
    duration = action.parameters.get("duration_hours", 24)

    # Simulate firewall rule creation
    return {
        "success": True,
        "ip_address": ip_address,
        "blocked_until": (datetime.now(UTC) + timedelta(hours=duration)).isoformat(),
        "rule_id": str(uuid4()),
    }


async def disable_account_executor(
    action: AutomatedAction, context: dict[str, Any]
) -> dict[str, Any]:
    """Execute account disable action."""
    user_id = action.parameters.get("user_id")
    reason = action.parameters.get("reason", "Security incident")

    return {
        "success": True,
        "user_id": user_id,
        "disabled_at": datetime.now(UTC).isoformat(),
        "reason": reason,
    }


async def send_notification_executor(
    action: AutomatedAction, context: dict[str, Any]
) -> dict[str, Any]:
    """Execute notification action."""
    recipients = action.parameters.get("recipients", [])
    action.parameters.get("message", "")
    channel = action.parameters.get("channel", "email")

    return {
        "success": True,
        "sent_to": recipients,
        "channel": channel,
        "sent_at": datetime.now(UTC).isoformat(),
    }


async def collect_evidence_executor(
    action: AutomatedAction, context: dict[str, Any]
) -> dict[str, Any]:
    """Execute evidence collection action."""
    evidence_types = action.parameters.get("evidence_types", ["logs", "screenshots"])

    return {
        "success": True,
        "evidence_collected": evidence_types,
        "evidence_id": str(uuid4()),
        "collected_at": datetime.now(UTC).isoformat(),
    }


async def enrich_data_executor(action: AutomatedAction, context: dict[str, Any]) -> dict[str, Any]:
    """Execute data enrichment action."""
    indicator = action.parameters.get("indicator")
    indicator_type = action.parameters.get("indicator_type")
    sources = action.parameters.get("sources", ["virustotal", "shodan"])

    # Simulate enrichment
    return {
        "success": True,
        "indicator": indicator,
        "type": indicator_type,
        "enrichment": {
            "threat_score": 65.0,
            "sources_checked": sources,
            "is_malicious": True,
        },
    }


DEFAULT_EXECUTORS: dict[ActionType, ActionExecutor] = {
    ActionType.BLOCK_IP: block_ip_executor,
    ActionType.DISABLE_ACCOUNT: disable_account_executor,
    ActionType.SEND_NOTIFICATION: send_notification_executor,
    ActionType.COLLECT_EVIDENCE: collect_evidence_executor,
    ActionType.ENRICH_DATA: enrich_data_executor,
}


# =============================================================================
# Playbook Engine
# =============================================================================


@dataclass
class PlaybookEngine:
    """Executes security automation playbooks."""

    playbooks: dict[str, Playbook] = field(default_factory=dict)
    executions: dict[str, PlaybookExecution] = field(default_factory=dict)
    executors: dict[ActionType, ActionExecutor] = field(
        default_factory=lambda: dict(DEFAULT_EXECUTORS)
    )

    def register_playbook(self, playbook: Playbook) -> None:
        """Register a playbook."""
        self.playbooks[playbook.playbook_id] = playbook

    def register_executor(self, action_type: ActionType, executor: ActionExecutor) -> None:
        """Register custom action executor."""
        self.executors[action_type] = executor

    async def execute_playbook(
        self,
        playbook_id: str,
        trigger_event: dict[str, Any],
        variables: dict[str, Any] | None = None,
        executed_by: str = "system",
        case_id: str = "",
    ) -> PlaybookExecution:
        """Execute a playbook."""
        if playbook_id not in self.playbooks:
            raise ValueError(f"Playbook not found: {playbook_id}")

        playbook = self.playbooks[playbook_id]

        if not playbook.is_enabled:
            raise ValueError(f"Playbook is disabled: {playbook.name}")

        execution = PlaybookExecution(
            playbook_id=playbook_id,
            playbook_name=playbook.name,
            trigger_event=trigger_event,
            variables={**playbook.variables, **(variables or {})},
            executed_by=executed_by,
            case_id=case_id,
            started_at=datetime.now(UTC),
            status=PlaybookStatus.RUNNING,
        )

        self.executions[execution.execution_id] = execution

        # Execute steps
        try:
            for i, step in enumerate(playbook.steps):
                execution.current_step = i

                # Check conditions
                if not self._evaluate_conditions(step.conditions, execution.variables):
                    execution.step_results[step.step_id] = {
                        "skipped": True,
                        "reason": "Conditions not met",
                    }
                    continue

                # Check for approval requirement
                if step.action.requires_approval and not step.action.approved_by:
                    execution.status = PlaybookStatus.WAITING_APPROVAL
                    return execution

                # Execute action
                result = await self._execute_action(step.action, execution.variables)

                execution.step_results[step.step_id] = result
                execution.completed_steps.append(step.step_id)

                # Update variables with result
                execution.variables[f"step_{i}_result"] = result

                if not result.get("success", False) and not step.is_optional:
                    execution.status = PlaybookStatus.FAILED
                    execution.error_message = result.get("error", "Step failed")
                    break

            if execution.status == PlaybookStatus.RUNNING:
                execution.status = PlaybookStatus.COMPLETED

        except Exception as e:
            execution.status = PlaybookStatus.FAILED
            execution.error_message = str(e)

        execution.completed_at = datetime.now(UTC)
        return execution

    def _evaluate_conditions(
        self,
        conditions: list[dict[str, Any]],
        variables: dict[str, Any],
    ) -> bool:
        """Evaluate step conditions."""
        if not conditions:
            return True

        for condition in conditions:
            field = condition.get("field", "")
            operator = condition.get("operator", "equals")
            value = condition.get("value")

            actual = variables.get(field)

            if operator == "equals" and actual != value:
                return False
            elif operator == "not_equals" and actual == value:
                return False
            elif operator == "contains" and value not in str(actual):
                return False
            elif operator == "greater_than" and not (actual and actual > value):
                return False
            elif operator == "less_than" and not (actual and actual < value):
                return False
            elif operator == "exists" and actual is None:
                return False

        return True

    async def _execute_action(
        self,
        action: AutomatedAction,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Execute a single action."""
        action.status = ActionStatus.RUNNING
        action.started_at = datetime.now(UTC)

        try:
            executor = self.executors.get(action.action_type)
            if not executor:
                return {
                    "success": False,
                    "error": f"No executor for action type: {action.action_type}",
                }

            # Execute with timeout
            result = await asyncio.wait_for(
                executor(action, context),
                timeout=action.timeout_seconds,
            )

            action.status = ActionStatus.COMPLETED
            action.result = result

            return result

        except TimeoutError:
            action.status = ActionStatus.FAILED
            action.error_message = "Action timed out"
            return {"success": False, "error": "Timeout"}

        except Exception as e:
            action.status = ActionStatus.FAILED
            action.error_message = str(e)
            return {"success": False, "error": str(e)}

        finally:
            action.completed_at = datetime.now(UTC)

    def get_execution(self, execution_id: str) -> PlaybookExecution | None:
        """Get playbook execution status."""
        return self.executions.get(execution_id)

    def approve_step(self, execution_id: str, step_id: str, approved_by: str) -> bool:
        """Approve a pending step."""
        execution = self.executions.get(execution_id)
        if not execution:
            return False

        playbook = self.playbooks.get(execution.playbook_id)
        if not playbook:
            return False

        for step in playbook.steps:
            if step.step_id == step_id:
                step.action.approved_by = approved_by
                step.action.approved_at = datetime.now(UTC)
                return True

        return False


# =============================================================================
# Threat Intelligence Manager
# =============================================================================


@dataclass
class ThreatIntelManager:
    """Manages threat intelligence indicators."""

    indicators: dict[str, ThreatIntelIndicator] = field(default_factory=dict)
    value_index: dict[str, str] = field(default_factory=dict)  # value -> indicator_id
    enrichment_cache: dict[str, EnrichmentResult] = field(default_factory=dict)

    def add_indicator(self, indicator: ThreatIntelIndicator) -> None:
        """Add threat indicator."""
        self.indicators[indicator.indicator_id] = indicator
        self.value_index[indicator.value] = indicator.indicator_id

    def lookup(self, value: str) -> ThreatIntelIndicator | None:
        """Lookup indicator by value."""
        indicator_id = self.value_index.get(value)
        if indicator_id:
            return self.indicators.get(indicator_id)
        return None

    def is_malicious(self, value: str) -> tuple[bool, float]:
        """Check if value is malicious and return confidence."""
        indicator = self.lookup(value)
        if indicator:
            # Check expiration
            if indicator.expiration and datetime.now(UTC) > indicator.expiration:
                return False, 0.0
            return indicator.severity in ("high", "critical"), indicator.confidence
        return False, 0.0

    def get_related_indicators(self, indicator_id: str) -> list[ThreatIntelIndicator]:
        """Get related indicators."""
        indicator = self.indicators.get(indicator_id)
        if not indicator:
            return []

        return [
            self.indicators[rid] for rid in indicator.related_indicators if rid in self.indicators
        ]

    def enrich_indicator(self, value: str, indicator_type: str) -> EnrichmentResult:
        """Enrich an indicator with external data."""
        cache_key = f"{indicator_type}:{value}"

        # Check cache
        if cache_key in self.enrichment_cache:
            cached = self.enrichment_cache[cache_key]
            if datetime.now(UTC) < cached.cache_expires:
                return cached

        # Simulate enrichment from multiple sources
        result = EnrichmentResult(
            indicator_value=value,
            indicator_type=indicator_type,
            sources=["virustotal", "shodan", "abuseipdb"],
            results={
                "virustotal": {"detected": True, "positives": 15, "total": 70},
                "shodan": {"open_ports": [22, 80, 443], "location": "Unknown"},
                "abuseipdb": {"confidence": 85, "reports": 12},
            },
            threat_score=75.0,
            is_malicious=True,
        )

        self.enrichment_cache[cache_key] = result
        return result

    def search(
        self,
        indicator_type: ThreatIntelType | None = None,
        tags: list[str] | None = None,
        min_confidence: float = 0.0,
    ) -> list[ThreatIntelIndicator]:
        """Search indicators."""
        results = []

        for indicator in self.indicators.values():
            if indicator_type and indicator.indicator_type != indicator_type:
                continue
            if tags and not any(t in indicator.tags for t in tags):
                continue
            if indicator.confidence < min_confidence:
                continue
            results.append(indicator)

        return results


# =============================================================================
# Case Manager
# =============================================================================


@dataclass
class CaseManager:
    """Manages security cases."""

    cases: dict[str, SecurityCase] = field(default_factory=dict)

    def create_case(
        self,
        title: str,
        description: str = "",
        priority: CasePriority = CasePriority.MEDIUM,
        created_by: str = "",
        **kwargs: Any,
    ) -> SecurityCase:
        """Create a new security case."""
        case = SecurityCase(
            title=title,
            description=description,
            priority=priority,
            created_by=created_by,
            **kwargs,
        )

        # Add creation event to timeline
        case.timeline.append(
            {
                "timestamp": datetime.now(UTC).isoformat(),
                "event": "case_created",
                "actor": created_by,
                "details": {"title": title, "priority": priority.value},
            }
        )

        self.cases[case.case_id] = case
        return case

    def update_case(
        self,
        case_id: str,
        updates: dict[str, Any],
        updated_by: str = "",
    ) -> SecurityCase | None:
        """Update a case."""
        if case_id not in self.cases:
            return None

        case = self.cases[case_id]

        for key, value in updates.items():
            if hasattr(case, key):
                setattr(case, key, value)

        case.updated_at = datetime.now(UTC)

        # Add to timeline
        case.timeline.append(
            {
                "timestamp": datetime.now(UTC).isoformat(),
                "event": "case_updated",
                "actor": updated_by,
                "details": updates,
            }
        )

        return case

    def add_note(
        self,
        case_id: str,
        content: str,
        author: str,
    ) -> bool:
        """Add note to case."""
        if case_id not in self.cases:
            return False

        case = self.cases[case_id]
        case.notes.append(
            {
                "note_id": str(uuid4()),
                "content": content,
                "author": author,
                "created_at": datetime.now(UTC).isoformat(),
            }
        )

        case.timeline.append(
            {
                "timestamp": datetime.now(UTC).isoformat(),
                "event": "note_added",
                "actor": author,
            }
        )

        return True

    def add_artifact(
        self,
        case_id: str,
        artifact_type: str,
        value: str,
        metadata: dict[str, Any] | None = None,
    ) -> bool:
        """Add artifact to case."""
        if case_id not in self.cases:
            return False

        case = self.cases[case_id]
        case.artifacts.append(
            {
                "artifact_id": str(uuid4()),
                "type": artifact_type,
                "value": value,
                "metadata": metadata or {},
                "added_at": datetime.now(UTC).isoformat(),
            }
        )

        return True

    def link_playbook_execution(
        self,
        case_id: str,
        execution_id: str,
    ) -> bool:
        """Link playbook execution to case."""
        if case_id not in self.cases:
            return False

        case = self.cases[case_id]
        case.playbook_executions.append(execution_id)

        case.timeline.append(
            {
                "timestamp": datetime.now(UTC).isoformat(),
                "event": "playbook_executed",
                "details": {"execution_id": execution_id},
            }
        )

        return True

    def transition_status(
        self,
        case_id: str,
        new_status: CaseStatus,
        transitioned_by: str = "",
        reason: str = "",
    ) -> bool:
        """Transition case status."""
        if case_id not in self.cases:
            return False

        case = self.cases[case_id]
        old_status = case.status
        case.status = new_status
        case.updated_at = datetime.now(UTC)

        if new_status == CaseStatus.RESOLVED:
            case.resolved_at = datetime.now(UTC)
        elif new_status == CaseStatus.CLOSED:
            case.closed_at = datetime.now(UTC)

        case.timeline.append(
            {
                "timestamp": datetime.now(UTC).isoformat(),
                "event": "status_changed",
                "actor": transitioned_by,
                "details": {
                    "from": old_status.value,
                    "to": new_status.value,
                    "reason": reason,
                },
            }
        )

        return True

    def get_case_metrics(self, case_id: str) -> dict[str, Any]:
        """Get case metrics."""
        if case_id not in self.cases:
            return {}

        case = self.cases[case_id]
        now = datetime.now(UTC)

        metrics = {
            "total_notes": len(case.notes),
            "total_artifacts": len(case.artifacts),
            "total_playbooks": len(case.playbook_executions),
            "age_hours": (now - case.created_at).total_seconds() / 3600,
        }

        if case.resolved_at:
            metrics["time_to_resolution_hours"] = (
                case.resolved_at - case.created_at
            ).total_seconds() / 3600

        return metrics

    def search_cases(
        self,
        status: CaseStatus | None = None,
        priority: CasePriority | None = None,
        assignee: str = "",
        tags: list[str] | None = None,
    ) -> list[SecurityCase]:
        """Search cases."""
        results = []

        for case in self.cases.values():
            if status and case.status != status:
                continue
            if priority and case.priority != priority:
                continue
            if assignee and case.assignee != assignee:
                continue
            if tags and not any(t in case.tags for t in tags):
                continue
            results.append(case)

        return sorted(results, key=lambda c: c.created_at, reverse=True)


# =============================================================================
# SOAR Orchestrator
# =============================================================================


@dataclass
class SOAROrchestrator:
    """Main SOAR orchestration system."""

    playbook_engine: PlaybookEngine = field(default_factory=PlaybookEngine)
    threat_intel: ThreatIntelManager = field(default_factory=ThreatIntelManager)
    case_manager: CaseManager = field(default_factory=CaseManager)
    alert_handlers: dict[str, Callable[[dict[str, Any]], Awaitable[None]]] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:
        """Initialize with default playbooks."""
        self._register_default_playbooks()

    def _register_default_playbooks(self) -> None:
        """Register default response playbooks."""
        # Brute Force Response Playbook
        brute_force_playbook = Playbook(
            name="Brute Force Response",
            description="Automated response to brute force attacks",
            trigger_conditions=[{"event_type": "brute_force_detected"}],
            tags=["authentication", "automated"],
            steps=[
                PlaybookStep(
                    name="Block attacker IP",
                    order=0,
                    action=AutomatedAction(
                        action_type=ActionType.BLOCK_IP,
                        name="Block attacker IP",
                        parameters={"duration_hours": 24},
                    ),
                ),
                PlaybookStep(
                    name="Notify security team",
                    order=1,
                    action=AutomatedAction(
                        action_type=ActionType.SEND_NOTIFICATION,
                        name="Alert security team",
                        parameters={
                            "channel": "slack",
                            "message": "Brute force attack detected and blocked",
                        },
                    ),
                ),
                PlaybookStep(
                    name="Collect evidence",
                    order=2,
                    action=AutomatedAction(
                        action_type=ActionType.COLLECT_EVIDENCE,
                        name="Collect attack evidence",
                        parameters={"evidence_types": ["logs", "network_traffic"]},
                    ),
                ),
            ],
        )
        self.playbook_engine.register_playbook(brute_force_playbook)

        # Malware Detection Response
        malware_playbook = Playbook(
            name="Malware Response",
            description="Automated response to malware detection",
            trigger_conditions=[{"event_type": "malware_detected"}],
            tags=["malware", "critical"],
            steps=[
                PlaybookStep(
                    name="Isolate affected host",
                    order=0,
                    action=AutomatedAction(
                        action_type=ActionType.ISOLATE_HOST,
                        name="Network isolation",
                        requires_approval=True,
                    ),
                ),
                PlaybookStep(
                    name="Disable compromised account",
                    order=1,
                    action=AutomatedAction(
                        action_type=ActionType.DISABLE_ACCOUNT,
                        name="Disable user account",
                    ),
                ),
                PlaybookStep(
                    name="Collect forensic evidence",
                    order=2,
                    action=AutomatedAction(
                        action_type=ActionType.COLLECT_EVIDENCE,
                        name="Forensic collection",
                        parameters={"evidence_types": ["memory_dump", "disk_image", "logs"]},
                    ),
                ),
                PlaybookStep(
                    name="Escalate to IR team",
                    order=3,
                    action=AutomatedAction(
                        action_type=ActionType.ESCALATE,
                        name="Escalate incident",
                        parameters={"team": "incident_response", "priority": "critical"},
                    ),
                ),
            ],
        )
        self.playbook_engine.register_playbook(malware_playbook)

        # Data Exfiltration Response
        exfil_playbook = Playbook(
            name="Data Exfiltration Response",
            description="Response to potential data exfiltration",
            trigger_conditions=[{"event_type": "data_exfiltration_suspected"}],
            tags=["dlp", "critical"],
            steps=[
                PlaybookStep(
                    name="Block outbound connection",
                    order=0,
                    action=AutomatedAction(
                        action_type=ActionType.UPDATE_FIREWALL,
                        name="Block destination",
                        parameters={"action": "block_outbound"},
                    ),
                ),
                PlaybookStep(
                    name="Revoke user tokens",
                    order=1,
                    action=AutomatedAction(
                        action_type=ActionType.REVOKE_TOKENS,
                        name="Revoke access",
                    ),
                ),
                PlaybookStep(
                    name="Create incident case",
                    order=2,
                    action=AutomatedAction(
                        action_type=ActionType.CREATE_TICKET,
                        name="Create case",
                        parameters={"priority": "critical", "type": "data_breach"},
                    ),
                ),
            ],
        )
        self.playbook_engine.register_playbook(exfil_playbook)

    async def handle_alert(self, alert: dict[str, Any]) -> dict[str, Any]:
        """Handle incoming security alert."""
        event_type = alert.get("event_type", "")
        results: dict[str, Any] = {"alert": alert, "actions_taken": []}

        # Check threat intelligence
        for ioc_field in ["ip_address", "domain", "file_hash", "url"]:
            if ioc_field in alert:
                value = alert[ioc_field]
                is_malicious, confidence = self.threat_intel.is_malicious(value)
                if is_malicious:
                    results["threat_intel_match"] = {
                        "field": ioc_field,
                        "value": value,
                        "confidence": confidence,
                    }

        # Find matching playbooks
        matching_playbooks = []
        for playbook in self.playbook_engine.playbooks.values():
            if not playbook.is_enabled:
                continue
            for condition in playbook.trigger_conditions:
                if condition.get("event_type") == event_type:
                    matching_playbooks.append(playbook)
                    break

        # Execute auto-execute playbooks
        for playbook in matching_playbooks:
            if playbook.auto_execute:
                execution = await self.playbook_engine.execute_playbook(
                    playbook.playbook_id,
                    trigger_event=alert,
                )
                results["actions_taken"].append(
                    {
                        "playbook": playbook.name,
                        "execution_id": execution.execution_id,
                        "status": execution.status.value,
                    }
                )

        # Create case for significant alerts
        if alert.get("severity") in ("high", "critical"):
            case = self.case_manager.create_case(
                title=f"Alert: {event_type}",
                description=str(alert),
                priority=CasePriority.HIGH
                if alert.get("severity") == "high"
                else CasePriority.CRITICAL,
                created_by="soar_system",
            )
            results["case_id"] = case.case_id

        return results

    def register_alert_handler(
        self,
        event_type: str,
        handler: Callable[[dict[str, Any]], Awaitable[None]],
    ) -> None:
        """Register custom alert handler."""
        self.alert_handlers[event_type] = handler


# =============================================================================
# Global Instances
# =============================================================================


playbook_engine = PlaybookEngine()
threat_intel_manager = ThreatIntelManager()
case_manager = CaseManager()
soar_orchestrator = SOAROrchestrator(
    playbook_engine=playbook_engine,
    threat_intel=threat_intel_manager,
    case_manager=case_manager,
)


__all__ = [
    # Enums
    "PlaybookStatus",
    "ActionType",
    "ActionStatus",
    "CasePriority",
    "CaseStatus",
    "ThreatIntelType",
    # Models
    "AutomatedAction",
    "PlaybookStep",
    "Playbook",
    "PlaybookExecution",
    "ThreatIntelIndicator",
    "SecurityCase",
    "EnrichmentResult",
    # Managers
    "PlaybookEngine",
    "ThreatIntelManager",
    "CaseManager",
    "SOAROrchestrator",
    # Global instances
    "playbook_engine",
    "threat_intel_manager",
    "case_manager",
    "soar_orchestrator",
]
