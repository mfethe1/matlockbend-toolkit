"""Initial schema

Revision ID: 965c874cf8d0
Revises:
Create Date: 2026-01-20 14:20:17.422747

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa



# revision identifiers, used by Alembic.
revision: str = "965c874cf8d0"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Create organizations table
    op.create_table(
        "organizations",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("slug", sa.String(100), unique=True, nullable=False),
        sa.Column("plan", sa.String(50), server_default="free"),
        sa.Column("plan_seats", sa.Integer(), server_default="10"),
        sa.Column("ai_enabled", sa.Boolean(), server_default="true"),
        sa.Column("ai_require_approval", sa.Boolean(), server_default="true"),
        sa.Column("settings", sa.JSON(), server_default="{}"),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index(op.f("ix_organizations_slug"), "organizations", ["slug"], unique=True)

    # Create users table
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("email", sa.String(255), unique=True, nullable=False),
        sa.Column("email_verified", sa.Boolean(), server_default="false"),
        sa.Column("full_name", sa.String(255), nullable=True),
        sa.Column("avatar_url", sa.String(500), nullable=True),
        sa.Column("timezone", sa.String(50), server_default="UTC"),
        sa.Column("password_hash", sa.String(255), nullable=True),
        sa.Column("failed_login_attempts", sa.Integer(), server_default="0"),
        sa.Column("locked_until", sa.DateTime(), nullable=True),
        sa.Column("last_login_at", sa.DateTime(), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default="true"),
        sa.Column("is_superuser", sa.Boolean(), server_default="false"),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)

    # Create organization_memberships table
    op.create_table(
        "organization_memberships",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(50), server_default="member"),
        sa.Column("is_active", sa.Boolean(), server_default="true"),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", "organization_id", name="uq_user_org_membership"),
    )
    op.create_index(
        op.f("ix_organization_memberships_user_id"), "organization_memberships", ["user_id"]
    )
    op.create_index(
        op.f("ix_organization_memberships_organization_id"),
        "organization_memberships",
        ["organization_id"],
    )

    # Create jira_integrations table
    op.create_table(
        "jira_integrations",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "organization_id",
            sa.Uuid(),
            unique=True,
            nullable=False,
        ),
        sa.Column("cloud_id", sa.String(255), nullable=False),
        sa.Column("site_url", sa.String(500), nullable=True),
        sa.Column("access_token", sa.Text(), nullable=False),
        sa.Column("refresh_token", sa.Text(), nullable=False),
        sa.Column("token_expires_at", sa.DateTime(), nullable=False),
        sa.Column("scopes", sa.String(500), server_default=""),
        sa.Column("is_active", sa.Boolean(), server_default="true"),
        sa.Column("last_sync_at", sa.DateTime(), nullable=True),
        sa.Column("sync_error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
    )
    op.create_index(
        op.f("ix_jira_integrations_organization_id"),
        "jira_integrations",
        ["organization_id"],
        unique=True,
    )

    # Create github_integrations table
    op.create_table(
        "github_integrations",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "organization_id",
            sa.Uuid(),
            unique=True,
            nullable=False,
        ),
        sa.Column("installation_id", sa.Integer(), nullable=False),
        sa.Column("account_login", sa.String(255), nullable=True),
        sa.Column("account_type", sa.String(50), server_default="Organization"),
        sa.Column("repositories", sa.JSON(), server_default="[]"),
        sa.Column("is_active", sa.Boolean(), server_default="true"),
        sa.Column("suspended_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
    )
    op.create_index(
        op.f("ix_github_integrations_organization_id"),
        "github_integrations",
        ["organization_id"],
        unique=True,
    )

    # Create tickets table
    op.create_table(
        "tickets",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("jira_key", sa.String(50), nullable=False),
        sa.Column("jira_id", sa.String(50), nullable=True),
        sa.Column("project_key", sa.String(50), nullable=False),
        sa.Column("summary", sa.String(500), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("issue_type", sa.String(50), nullable=False),
        sa.Column("status", sa.String(50), nullable=True),
        sa.Column("priority", sa.String(50), nullable=True),
        sa.Column("triage_score", sa.Integer(), nullable=True),
        sa.Column("triage_recommendation", sa.String(50), nullable=True),
        sa.Column("triage_category", sa.String(50), nullable=True),
        sa.Column("triage_complexity", sa.String(50), nullable=True),
        sa.Column("triage_risk_level", sa.String(50), nullable=True),
        sa.Column("automation_ready", sa.Boolean(), server_default="false"),
        sa.Column("automation_blockers", sa.JSON(), server_default="[]"),
        sa.Column("triage_result", sa.JSON(), nullable=True),
        sa.Column("jira_created_at", sa.DateTime(), nullable=True),
        sa.Column("jira_updated_at", sa.DateTime(), nullable=True),
        sa.Column("triaged_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("organization_id", "jira_key", name="uq_org_jira_key"),
    )
    op.create_index(op.f("ix_tickets_organization_id"), "tickets", ["organization_id"])
    op.create_index(op.f("ix_tickets_jira_key"), "tickets", ["jira_key"])
    op.create_index(op.f("ix_tickets_project_key"), "tickets", ["project_key"])
    op.create_index(op.f("ix_tickets_automation_ready"), "tickets", ["automation_ready"])

    # Composite indexes for tickets
    op.create_index(
        "ix_tickets_org_automation_ready",
        "tickets",
        ["organization_id", "automation_ready"],
    )
    op.create_index(
        "ix_tickets_org_project",
        "tickets",
        ["organization_id", "project_key"],
    )

    # CHECK constraints for tickets
    if op.get_bind().dialect.name != "sqlite":
        op.create_check_constraint(
            "ck_tickets_triage_score_range",
            "tickets",
            "triage_score IS NULL OR (triage_score >= 0 AND triage_score <= 100)",
        )

    # Create agent_tasks table
    op.create_table(
        "agent_tasks",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("ticket_id", sa.Uuid(), nullable=True),
        sa.Column("jira_key", sa.String(50), nullable=False),
        sa.Column("task_type", sa.String(50), nullable=False),
        sa.Column("priority", sa.String(50), server_default="medium"),
        sa.Column("status", sa.String(50), server_default="pending"),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("instructions", sa.Text(), nullable=True),
        sa.Column("context", sa.JSON(), server_default="{}"),
        sa.Column("repository_url", sa.String(500), nullable=False),
        sa.Column("branch", sa.String(255), server_default="main"),
        sa.Column("base_branch", sa.String(255), server_default="main"),
        sa.Column("target_files", sa.JSON(), server_default="[]"),
        sa.Column("max_file_changes", sa.Integer(), server_default="10"),
        sa.Column("max_lines_changed", sa.Integer(), server_default="500"),
        sa.Column("require_tests", sa.Boolean(), server_default="true"),
        sa.Column("require_review", sa.Boolean(), server_default="true"),
        sa.Column("agent_id", sa.String(100), nullable=True),
        sa.Column("assigned_at", sa.DateTime(), nullable=True),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("result", sa.JSON(), server_default="{}"),
        sa.Column("files_modified", sa.JSON(), server_default="[]"),
        sa.Column("pr_url", sa.String(500), nullable=True),
        sa.Column("pr_number", sa.Integer(), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("progress", sa.Float(), server_default="0.0"),
        sa.Column("current_step", sa.String(255), server_default=""),
        sa.Column("steps_completed", sa.JSON(), server_default="[]"),
        sa.Column("logs", sa.JSON(), server_default="[]"),
        sa.Column("retry_count", sa.Integer(), server_default="0"),
        sa.Column("max_retries", sa.Integer(), server_default="3"),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
            nullable=False,
        ),
        sa.Column("created_by", sa.Uuid(), nullable=True),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["ticket_id"], ["tickets.id"], ondelete="SET NULL"),
    )
    op.create_index(op.f("ix_agent_tasks_organization_id"), "agent_tasks", ["organization_id"])
    op.create_index(op.f("ix_agent_tasks_ticket_id"), "agent_tasks", ["ticket_id"])
    op.create_index(op.f("ix_agent_tasks_jira_key"), "agent_tasks", ["jira_key"])
    op.create_index(op.f("ix_agent_tasks_status"), "agent_tasks", ["status"])
    op.create_index(op.f("ix_agent_tasks_task_type"), "agent_tasks", ["task_type"])

    # Composite indexes for agent_tasks
    op.create_index(
        "ix_agent_tasks_org_status",
        "agent_tasks",
        ["organization_id", "status"],
    )
    op.create_index(
        "ix_agent_tasks_org_type_status",
        "agent_tasks",
        ["organization_id", "task_type", "status"],
    )

    # CHECK constraints for agent_tasks
    if op.get_bind().dialect.name != "sqlite":
        op.create_check_constraint(
            "ck_agent_tasks_progress_range",
            "agent_tasks",
            "progress >= 0.0 AND progress <= 1.0",
        )
        op.create_check_constraint(
            "ck_agent_tasks_retry_count",
            "agent_tasks",
            "retry_count >= 0 AND retry_count <= max_retries",
        )


def downgrade() -> None:
    """Downgrade schema."""
    # Drop tables in reverse order (respecting foreign key constraints)
    # CASCADE will handle indexes and constraints automatically
    op.drop_table("agent_tasks")
    op.drop_table("tickets")
    op.drop_table("github_integrations")
    op.drop_table("jira_integrations")
    op.drop_table("organization_memberships")
    op.drop_table("users")
    op.drop_table("organizations")
