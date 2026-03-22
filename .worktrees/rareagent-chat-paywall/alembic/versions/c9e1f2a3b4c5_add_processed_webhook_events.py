"""Add processed_webhook_events table for Stripe idempotency

Revision ID: c9e1f2a3b4c5
Revises: 01df174c3fe3
Create Date: 2026-02-10 14:33:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c9e1f2a3b4c5"
down_revision: Union[str, Sequence[str], None] = "01df174c3fe3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "processed_webhook_events",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("event_id", sa.String(length=255), nullable=False),
        sa.Column("event_type", sa.String(length=255), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=True),
        sa.Column("received_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("processed_at", sa.DateTime(), nullable=True),
    )

    op.create_index(
        op.f("ix_processed_webhook_events_event_id"),
        "processed_webhook_events",
        ["event_id"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_processed_webhook_events_event_id"), table_name="processed_webhook_events")
    op.drop_table("processed_webhook_events")
