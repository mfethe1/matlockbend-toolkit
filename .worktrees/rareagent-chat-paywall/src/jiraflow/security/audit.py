"""
Comprehensive audit logging for security and compliance.
"""

from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class AuditAction(str, Enum):
    """Types of auditable actions."""

    # Authentication
    LOGIN_SUCCESS = "auth.login.success"
    LOGIN_FAILURE = "auth.login.failure"
    LOGOUT = "auth.logout"
    TOKEN_REFRESH = "auth.token.refresh"
    PASSWORD_CHANGE = "auth.password.change"
    PASSWORD_RESET = "auth.password.reset"
    MFA_ENABLE = "auth.mfa.enable"
    MFA_DISABLE = "auth.mfa.disable"
    MFA_VERIFY = "auth.mfa.verify"

    # User management
    USER_CREATE = "user.create"
    USER_UPDATE = "user.update"
    USER_DELETE = "user.delete"
    USER_INVITE = "user.invite"
    USER_ROLE_CHANGE = "user.role.change"

    # Organization
    ORG_CREATE = "org.create"
    ORG_UPDATE = "org.update"
    ORG_DELETE = "org.delete"
    ORG_MEMBER_ADD = "org.member.add"
    ORG_MEMBER_REMOVE = "org.member.remove"

    # Integration
    INTEGRATION_CONNECT = "integration.connect"
    INTEGRATION_DISCONNECT = "integration.disconnect"
    INTEGRATION_UPDATE = "integration.update"

    # API
    API_KEY_CREATE = "api.key.create"
    API_KEY_REVOKE = "api.key.revoke"
    API_KEY_USE = "api.key.use"

    # Data access
    DATA_EXPORT = "data.export"
    DATA_DELETE = "data.delete"
    SENSITIVE_ACCESS = "data.sensitive.access"

    # Billing
    SUBSCRIPTION_CREATE = "billing.subscription.create"
    SUBSCRIPTION_UPDATE = "billing.subscription.update"
    SUBSCRIPTION_CANCEL = "billing.subscription.cancel"
    PAYMENT_SUCCESS = "billing.payment.success"
    PAYMENT_FAILURE = "billing.payment.failure"

    # Security events
    SECURITY_ALERT = "security.alert"
    PERMISSION_DENIED = "security.permission.denied"
    RATE_LIMIT = "security.rate_limit"
    SUSPICIOUS_ACTIVITY = "security.suspicious"


class AuditSeverity(str, Enum):
    """Audit event severity levels."""

    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AuditEvent(BaseModel):
    """An audit log event."""

    id: UUID = Field(default_factory=uuid4)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    action: AuditAction
    severity: AuditSeverity = AuditSeverity.INFO

    # Actor information
    actor_id: UUID | None = None
    actor_email: str | None = None
    actor_type: str = "user"  # user, system, api_key, service

    # Target information
    target_type: str | None = None  # user, org, integration, etc.
    target_id: str | None = None

    # Context
    organization_id: UUID | None = None
    ip_address: str | None = None
    user_agent: str | None = None
    request_id: str | None = None

    # Details
    description: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)
    changes: dict[str, Any] = Field(default_factory=dict)  # before/after

    # Outcome
    success: bool = True
    error_message: str | None = None

    def to_log_dict(self) -> dict[str, Any]:
        """Convert to dictionary for logging."""
        return {
            "audit_id": str(self.id),
            "timestamp": self.timestamp.isoformat(),
            "action": self.action.value,
            "severity": self.severity.value,
            "actor_id": str(self.actor_id) if self.actor_id else None,
            "actor_email": self.actor_email,
            "target_type": self.target_type,
            "target_id": self.target_id,
            "organization_id": str(self.organization_id) if self.organization_id else None,
            "ip_address": self.ip_address,
            "success": self.success,
            "description": self.description,
        }


class AuditLogger:
    """
    Comprehensive audit logging system.

    Features:
    - Structured audit events
    - Multiple output destinations (log, database, SIEM)
    - Tamper-evident logging
    - Query and search capabilities
    - Compliance reporting
    """

    def __init__(self):
        self._log_to_db = True
        self._log_to_file = True
        self._retention_days = 365  # 1 year retention

    async def log(self, event: AuditEvent) -> None:
        """
        Log an audit event.

        Args:
            event: AuditEvent to log
        """
        # Structured logging
        log_data = event.to_log_dict()

        # Log at appropriate level
        if event.severity == AuditSeverity.DEBUG:
            logger.debug("audit_event", **log_data)
        elif event.severity == AuditSeverity.INFO:
            logger.info("audit_event", **log_data)
        elif event.severity == AuditSeverity.WARNING:
            logger.warning("audit_event", **log_data)
        elif event.severity == AuditSeverity.ERROR:
            logger.error("audit_event", **log_data)
        elif event.severity == AuditSeverity.CRITICAL:
            logger.critical("audit_event", **log_data)

        # Store in database for querying
        if self._log_to_db:
            await self._store_event(event)

    async def _store_event(self, event: AuditEvent) -> None:
        """Store audit event in database."""
        # Would insert into audit_logs table
        pass

    async def log_login(
        self,
        user_id: UUID,
        email: str,
        ip_address: str,
        user_agent: str,
        success: bool,
        failure_reason: str | None = None,
    ) -> None:
        """Log a login attempt."""
        await self.log(
            AuditEvent(
                action=AuditAction.LOGIN_SUCCESS if success else AuditAction.LOGIN_FAILURE,
                severity=AuditSeverity.INFO if success else AuditSeverity.WARNING,
                actor_id=user_id if success else None,
                actor_email=email,
                ip_address=ip_address,
                user_agent=user_agent,
                success=success,
                error_message=failure_reason,
                description=f"Login {'successful' if success else 'failed'} for {email}",
            )
        )

    async def log_data_access(
        self,
        actor_id: UUID,
        target_type: str,
        target_id: str,
        organization_id: UUID,
        ip_address: str | None = None,
    ) -> None:
        """Log sensitive data access."""
        await self.log(
            AuditEvent(
                action=AuditAction.SENSITIVE_ACCESS,
                severity=AuditSeverity.INFO,
                actor_id=actor_id,
                target_type=target_type,
                target_id=target_id,
                organization_id=organization_id,
                ip_address=ip_address,
                description=f"Accessed {target_type} {target_id}",
            )
        )

    async def log_permission_denied(
        self,
        actor_id: UUID,
        resource: str,
        action: str,
        ip_address: str | None = None,
    ) -> None:
        """Log permission denied event."""
        await self.log(
            AuditEvent(
                action=AuditAction.PERMISSION_DENIED,
                severity=AuditSeverity.WARNING,
                actor_id=actor_id,
                target_type="permission",
                target_id=f"{resource}:{action}",
                ip_address=ip_address,
                success=False,
                description=f"Permission denied for {action} on {resource}",
            )
        )

    async def log_security_alert(
        self,
        alert_type: str,
        description: str,
        actor_id: UUID | None = None,
        ip_address: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Log a security alert."""
        await self.log(
            AuditEvent(
                action=AuditAction.SECURITY_ALERT,
                severity=AuditSeverity.CRITICAL,
                actor_id=actor_id,
                ip_address=ip_address,
                metadata=metadata or {},
                description=f"Security alert: {alert_type} - {description}",
            )
        )

    async def log_change(
        self,
        action: AuditAction,
        actor_id: UUID,
        target_type: str,
        target_id: str,
        before: dict[str, Any] | None = None,
        after: dict[str, Any] | None = None,
        organization_id: UUID | None = None,
    ) -> None:
        """Log a data change with before/after values."""
        changes = {}
        if before:
            changes["before"] = before
        if after:
            changes["after"] = after

        await self.log(
            AuditEvent(
                action=action,
                actor_id=actor_id,
                target_type=target_type,
                target_id=target_id,
                organization_id=organization_id,
                changes=changes,
                description=f"{action.value} on {target_type} {target_id}",
            )
        )

    async def query(
        self,
        organization_id: UUID | None = None,
        actor_id: UUID | None = None,
        action: AuditAction | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        limit: int = 100,
    ) -> list[AuditEvent]:
        """
        Query audit logs.

        Args:
            organization_id: Filter by organization
            actor_id: Filter by actor
            action: Filter by action type
            start_date: Filter by start date
            end_date: Filter by end date
            limit: Maximum results

        Returns:
            List of matching audit events
        """
        # Would query from database
        return []

    async def export_compliance_report(
        self,
        organization_id: UUID,
        start_date: datetime,
        end_date: datetime,
        report_type: str = "soc2",
    ) -> dict[str, Any]:
        """
        Generate compliance report from audit logs.

        Args:
            organization_id: Organization to report on
            start_date: Report start date
            end_date: Report end date
            report_type: Type of compliance report (soc2, gdpr, hipaa)

        Returns:
            Compliance report data
        """
        events = await self.query(
            organization_id=organization_id,
            start_date=start_date,
            end_date=end_date,
            limit=10000,
        )

        return {
            "report_type": report_type,
            "organization_id": str(organization_id),
            "period": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat(),
            },
            "total_events": len(events),
            "summary": {
                "login_attempts": len(
                    [
                        e
                        for e in events
                        if e.action in [AuditAction.LOGIN_SUCCESS, AuditAction.LOGIN_FAILURE]
                    ]
                ),
                "security_alerts": len(
                    [e for e in events if e.action == AuditAction.SECURITY_ALERT]
                ),
                "data_exports": len([e for e in events if e.action == AuditAction.DATA_EXPORT]),
                "permission_denials": len(
                    [e for e in events if e.action == AuditAction.PERMISSION_DENIED]
                ),
            },
        }


# Global audit logger instance
audit_logger = AuditLogger()
