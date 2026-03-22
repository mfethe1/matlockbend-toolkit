"""add_github_issue_fields

Revision ID: 01df174c3fe3
Revises: b7c8d9e0f1a2
Create Date: 2026-01-30 17:27:58.981760

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "01df174c3fe3"
down_revision: Union[str, Sequence[str], None] = "b7c8d9e0f1a2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "tickets", sa.Column("source_type", sa.String(20), nullable=False, server_default="jira")
    )
    op.add_column("tickets", sa.Column("github_issue_number", sa.Integer(), nullable=True))
    op.add_column("tickets", sa.Column("github_repo", sa.String(255), nullable=True))

    op.drop_constraint("uq_org_jira_key", "tickets", type_="unique")
    op.create_unique_constraint(
        "uq_org_source_key", "tickets", ["organization_id", "source_type", "jira_key"]
    )


def downgrade() -> None:
    op.drop_constraint("uq_org_source_key", "tickets", type_="unique")
    op.create_unique_constraint("uq_org_jira_key", "tickets", ["organization_id", "jira_key"])

    op.drop_column("tickets", "github_repo")
    op.drop_column("tickets", "github_issue_number")
    op.drop_column("tickets", "source_type")
