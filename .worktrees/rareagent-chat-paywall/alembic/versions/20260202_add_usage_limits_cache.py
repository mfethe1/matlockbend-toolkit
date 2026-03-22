"""Add usage_limits cache table

Revision ID: 20260202_usage_limits
Revises: 20260201_agent_tasks_idx
Create Date: 2026-02-02

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "20260202_usage_limits"
down_revision = "20260201_agent_tasks_idx"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create usage_limits cache table for fast limit checking."""
    op.create_table(
        "usage_limits",
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("period_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("period_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("tickets_used", sa.Integer(), nullable=False, default=0),
        sa.Column("tickets_limit", sa.Integer(), nullable=False),
        sa.Column("agent_minutes_used", sa.Integer(), nullable=False, default=0),
        sa.Column("agent_minutes_limit", sa.Integer(), nullable=False),
        sa.Column("api_calls_used", sa.Integer(), nullable=False, default=0),
        sa.Column("api_calls_limit", sa.Integer(), nullable=False),
        sa.Column("pr_generations_used", sa.Integer(), nullable=False, default=0),
        sa.Column("pr_generations_limit", sa.Integer(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.PrimaryKeyConstraint("organization_id", "period_start"),
    )

    # Create index for efficient period lookups
    op.create_index("ix_usage_limits_period", "usage_limits", ["period_start", "period_end"])


def downgrade() -> None:
    """Drop usage_limits cache table."""
    op.drop_index("ix_usage_limits_period", table_name="usage_limits")
    op.drop_table("usage_limits")
