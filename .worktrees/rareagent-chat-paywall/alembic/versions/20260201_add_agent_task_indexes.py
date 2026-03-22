"""Add indexes on agent_tasks hot paths and merge alembic heads

Revision ID: 20260201_agent_tasks_idx
Revises: 20240131_perf, 20260131_usage
Create Date: 2026-02-01

"""

from alembic import op


# revision identifiers, used by Alembic.
revision = "20260201_agent_tasks_idx"
down_revision = "20240131_perf"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Hot path: webhook/task lookups by PR number
    op.create_index(
        "ix_agent_tasks_pr_number",
        "agent_tasks",
        ["pr_number"],
        unique=False,
    )

    # Hot path: filter by organization in dashboards / task runners
    op.create_index(
        "ix_agent_tasks_organization_id",
        "agent_tasks",
        ["organization_id"],
        unique=False,
    )

    # Hot path: join/filter by ticket
    op.create_index(
        "ix_agent_tasks_ticket_id",
        "agent_tasks",
        ["ticket_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_agent_tasks_ticket_id", table_name="agent_tasks")
    op.drop_index("ix_agent_tasks_organization_id", table_name="agent_tasks")
    op.drop_index("ix_agent_tasks_pr_number", table_name="agent_tasks")
