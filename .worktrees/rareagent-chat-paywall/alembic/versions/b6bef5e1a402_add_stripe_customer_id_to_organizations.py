"""Add stripe_customer_id to organizations

Revision ID: b6bef5e1a402
Revises: 965c874cf8d0
Create Date: 2026-01-21 06:56:39.483865

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "b6bef5e1a402"
down_revision: Union[str, Sequence[str], None] = "965c874cf8d0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "organizations", sa.Column("stripe_customer_id", sa.String(length=255), nullable=True)
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("organizations", "stripe_customer_id")
