"""SQLAlchemy ORM models for database persistence.

This module defines the SQLAlchemy ORM models that map to PostgreSQL tables.
These models form the core data layer for the JiraFlow application.

Data Model Architecture::

    Organization (tenant)
    ├── JiraIntegration (1:1) - OAuth tokens for Jira API
    ├── GitHubIntegration (1:1) - GitHub App installation
    ├── Tickets (1:N) - Synced Jira tickets with triage results
    └── AgentTasks (1:N) - AI agent execution records

Models:
    OrganizationModel: Multi-tenant organization (plan, seats, AI flags, settings)
    JiraIntegrationModel: Jira OAuth 2.0 (cloud ID, tokens, sync status)
    GitHubIntegrationModel: GitHub App (installation ID, repos, suspension)
    TicketModel: Jira ticket with triage (content, scores, recommendations)
    AgentTaskModel: AI task execution (definition, state, results, retries)

Usage::

    from jiraflow.core.database import db
    from jiraflow.core.models import OrganizationModel, TicketModel

    async with db.session() as session:
        # Query organization with integrations
        org = await session.get(OrganizationModel, org_id)
        print(f"Org: {org.name}, Plan: {org.plan}")

        # Query tickets with triage results
        from sqlalchemy import select
        result = await session.execute(
            select(TicketModel)
            .where(TicketModel.organization_id == org_id)
            .where(TicketModel.automation_ready == True)
        )
        ready_tickets = result.scalars().all()

See Also:
    jiraflow.core.database: Database connection and session management
    jiraflow.agents.task: In-memory task representation (AgentTask)
    jiraflow.triage.models: Triage result Pydantic models

"""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from jiraflow.core.database import Base


class OrganizationModel(Base):
    """Organization (tenant) table.

    Links to Jira and GitHub integrations for multi-tenant support.
    """

    __tablename__ = "organizations"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)

    # Subscription
    plan: Mapped[str] = mapped_column(String(50), default="free")
    plan_seats: Mapped[int] = mapped_column(Integer, default=10)
    stripe_customer_id: Mapped[str] = mapped_column(String(255), nullable=True)
    stripe_subscription_id: Mapped[str] = mapped_column(String(255), nullable=True)
    subscription_status: Mapped[str] = mapped_column(String(50), nullable=True)
    current_period_end: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    # AI Controls
    ai_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    ai_require_approval: Mapped[bool] = mapped_column(Boolean, default=True)

    # Settings stored as JSON
    settings: Mapped[dict] = mapped_column(JSON, default=dict)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Relationships
    jira_integration: Mapped["JiraIntegrationModel"] = relationship(
        back_populates="organization", uselist=False, cascade="all, delete-orphan"
    )
    github_integration: Mapped["GitHubIntegrationModel"] = relationship(
        back_populates="organization", uselist=False, cascade="all, delete-orphan"
    )
    tickets: Mapped[list["TicketModel"]] = relationship(
        back_populates="organization", cascade="all, delete-orphan"
    )
    tasks: Mapped[list["AgentTaskModel"]] = relationship(
        back_populates="organization", cascade="all, delete-orphan"
    )
    memberships: Mapped[list["OrganizationMembershipModel"]] = relationship(
        back_populates="organization", cascade="all, delete-orphan"
    )


class UserModel(Base):
    """User table.

    Platform users who can belong to multiple organizations.
    """

    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False)

    # Profile
    full_name: Mapped[str] = mapped_column(String(255), nullable=True)
    avatar_url: Mapped[str] = mapped_column(String(500), nullable=True)
    timezone: Mapped[str] = mapped_column(String(50), default="UTC")

    # Authentication
    password_hash: Mapped[str] = mapped_column(String(255), nullable=True)
    sso_provider: Mapped[str] = mapped_column(String(50), nullable=True)  # google, azure_ad, etc.

    # Security
    failed_login_attempts: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    last_login_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    # MFA
    mfa_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    mfa_secret: Mapped[str] = mapped_column(String(64), nullable=True)
    mfa_backup_codes: Mapped[list] = mapped_column(JSON, default=list)

    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Relationships
    memberships: Mapped[list["OrganizationMembershipModel"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class OrganizationMembershipModel(Base):
    """Link table between Users and Organizations.

    Stores role and permissions for a user within an organization.
    """

    __tablename__ = "organization_memberships"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    organization_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Role
    role: Mapped[str] = mapped_column(String(50), default="member")

    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Relationships
    user: Mapped["UserModel"] = relationship(back_populates="memberships")
    organization: Mapped["OrganizationModel"] = relationship(back_populates="memberships")

    __table_args__ = (
        UniqueConstraint("user_id", "organization_id", name="uq_user_org_membership"),
    )


class APIKeyModel(Base):
    """API Key for programmatic access."""

    __tablename__ = "api_keys"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    organization_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    key_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)

    scopes: Mapped[list] = mapped_column(JSON, default=list)

    last_used_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    revoked_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )


class JiraIntegrationModel(Base):
    """Jira OAuth 2.0 integration credentials.

    Stores OAuth tokens and cloud ID for Jira API access.
    """

    __tablename__ = "jira_integrations"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )

    # Jira Cloud ID (site identifier)
    cloud_id: Mapped[str] = mapped_column(String(255), nullable=False)
    site_url: Mapped[str] = mapped_column(String(500), nullable=True)

    # OAuth 2.0 Tokens (encrypted in production)
    access_token: Mapped[str] = mapped_column(Text, nullable=False)
    refresh_token: Mapped[str] = mapped_column(Text, nullable=False)
    token_expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    scopes: Mapped[str] = mapped_column(String(500), default="")

    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_sync_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    sync_error: Mapped[str] = mapped_column(Text, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Relationship
    organization: Mapped["OrganizationModel"] = relationship(back_populates="jira_integration")


class GitHubIntegrationModel(Base):
    """GitHub App installation credentials.

    Stores installation ID for GitHub API access.
    """

    __tablename__ = "github_integrations"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )

    # GitHub App Installation
    installation_id: Mapped[int] = mapped_column(Integer, nullable=False)
    account_login: Mapped[str] = mapped_column(String(255), nullable=True)
    account_type: Mapped[str] = mapped_column(String(50), default="Organization")

    # Configured repositories (empty = all repos in installation)
    repositories: Mapped[list] = mapped_column(JSON, default=list)

    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    suspended_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Relationship
    organization: Mapped["OrganizationModel"] = relationship(back_populates="github_integration")


class TicketModel(Base):
    """Ticket with triage results.

    Persists Jira tickets and their AI triage analysis.
    """

    __tablename__ = "tickets"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Source info
    source_type: Mapped[str] = mapped_column(String(20), nullable=False, default="jira")

    # Jira ticket info
    jira_key: Mapped[str] = mapped_column(String(50), nullable=False)
    jira_id: Mapped[str] = mapped_column(String(50), nullable=True)
    project_key: Mapped[str] = mapped_column(String(50), nullable=False)

    # GitHub issue info
    github_issue_number: Mapped[int] = mapped_column(Integer, nullable=True)
    github_repo: Mapped[str] = mapped_column(String(255), nullable=True)

    # Ticket content
    summary: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    issue_type: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=True)
    priority: Mapped[str] = mapped_column(String(50), nullable=True)

    # Triage results
    triage_score: Mapped[int] = mapped_column(Integer, nullable=True)
    triage_recommendation: Mapped[str] = mapped_column(String(50), nullable=True)
    triage_category: Mapped[str] = mapped_column(String(50), nullable=True)
    triage_complexity: Mapped[str] = mapped_column(String(50), nullable=True)
    triage_risk_level: Mapped[str] = mapped_column(String(50), nullable=True)
    automation_ready: Mapped[bool] = mapped_column(Boolean, default=False)
    automation_blockers: Mapped[list] = mapped_column(JSON, default=list)

    # Full triage result as JSON for detailed access
    triage_result: Mapped[dict] = mapped_column(JSON, nullable=True)

    # Timestamps
    jira_created_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    jira_updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    triaged_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    __table_args__ = (
        UniqueConstraint("organization_id", "source_type", "jira_key", name="uq_org_source_key"),
    )

    # Relationships
    organization: Mapped["OrganizationModel"] = relationship(back_populates="tickets")
    tasks: Mapped[list["AgentTaskModel"]] = relationship(
        back_populates="ticket", cascade="all, delete-orphan"
    )


class AgentTaskModel(Base):
    """Agent task for persistent task execution tracking.

    Stores task state so tasks survive server restarts.
    """

    __tablename__ = "agent_tasks"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    ticket_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tickets.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # Task identification
    jira_key: Mapped[str] = mapped_column(String(50), nullable=False)
    task_type: Mapped[str] = mapped_column(String(50), nullable=False)
    priority: Mapped[str] = mapped_column(String(50), default="medium")
    status: Mapped[str] = mapped_column(String(50), default="pending")

    # Task details
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    instructions: Mapped[str] = mapped_column(Text, nullable=True)
    context: Mapped[dict] = mapped_column(JSON, default=dict)

    # Repository info
    repository_url: Mapped[str] = mapped_column(String(500), nullable=False)
    branch: Mapped[str] = mapped_column(String(255), default="main")
    base_branch: Mapped[str] = mapped_column(String(255), default="main")
    target_files: Mapped[list] = mapped_column(JSON, default=list)

    # Constraints
    max_file_changes: Mapped[int] = mapped_column(Integer, default=10)
    max_lines_changed: Mapped[int] = mapped_column(Integer, default=500)
    require_tests: Mapped[bool] = mapped_column(Boolean, default=True)
    require_review: Mapped[bool] = mapped_column(Boolean, default=True)

    # Execution details
    agent_id: Mapped[str] = mapped_column(String(100), nullable=True)
    assigned_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    # Results
    result: Mapped[dict] = mapped_column(JSON, default=dict)
    files_modified: Mapped[list] = mapped_column(JSON, default=list)
    pr_url: Mapped[str] = mapped_column(String(500), nullable=True)
    pr_number: Mapped[int] = mapped_column(Integer, nullable=True, index=True)
    error: Mapped[str] = mapped_column(Text, nullable=True)

    # Progress tracking
    progress: Mapped[float] = mapped_column(Float, default=0.0)
    current_step: Mapped[str] = mapped_column(String(255), default="")
    steps_completed: Mapped[list] = mapped_column(JSON, default=list)
    logs: Mapped[list] = mapped_column(JSON, default=list)

    # Retry tracking
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    max_retries: Mapped[int] = mapped_column(Integer, default=3)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )
    created_by: Mapped[UUID] = mapped_column(UUID(as_uuid=True), nullable=True)

    # Relationships
    organization: Mapped["OrganizationModel"] = relationship(back_populates="tasks")
    ticket: Mapped["TicketModel"] = relationship(back_populates="tasks")


class AuditLogModel(Base):
    """Audit log for tracking security-relevant events."""

    __tablename__ = "audit_logs"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    event_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    resource_type: Mapped[str] = mapped_column(String(100), nullable=True)
    resource_id: Mapped[str] = mapped_column(String(255), nullable=True)

    action: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="success")

    ip_address: Mapped[str] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str] = mapped_column(String(500), nullable=True)

    old_values: Mapped[dict] = mapped_column(JSON, nullable=True)
    new_values: Mapped[dict] = mapped_column(JSON, nullable=True)
    extra_data: Mapped[dict] = mapped_column(JSON, default=dict)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False, index=True
    )


class TriageFeedbackModel(Base):
    """Feedback on triage accuracy for model improvement."""

    __tablename__ = "triage_feedback"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    ticket_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tickets.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    triage_id: Mapped[str] = mapped_column(String(255), nullable=False)

    recommendation_accurate: Mapped[bool] = mapped_column(Boolean, nullable=False)
    complexity_accurate: Mapped[bool] = mapped_column(Boolean, nullable=False)
    actual_time_hours: Mapped[float] = mapped_column(Float, nullable=True)
    comments: Mapped[str] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (UniqueConstraint("ticket_id", "triage_id", name="uq_ticket_triage_feedback"),)


class RevokedTokenModel(Base):
    """Revoked JWT tokens for logout and security."""

    __tablename__ = "revoked_tokens"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    jti: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    token_type: Mapped[str] = mapped_column(String(20), nullable=False)
    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    revoked_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
