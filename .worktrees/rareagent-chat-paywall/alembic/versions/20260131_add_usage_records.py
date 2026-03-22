"""Add usage_records table

Revision ID: 20260131_usage
Revises: 
Create Date: 2026-01-31

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '20260131_usage'
down_revision = '01df174c3fe3'  # add_github_issue_fields
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create usage_records table for billing tracking."""
    op.create_table(
        'usage_records',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('organization_id', sa.Uuid(), nullable=False),
        sa.Column('usage_type', sa.String(50), nullable=False),
        sa.Column('quantity', sa.Integer(), nullable=False, default=1),
        sa.Column('period_start', sa.DateTime(timezone=True), nullable=False),
        sa.Column('period_end', sa.DateTime(timezone=True), nullable=False),
        sa.Column('recorded_at', sa.DateTime(timezone=True), nullable=False, 
                  server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('extra_data', sa.String(1024), nullable=True),
        sa.PrimaryKeyConstraint('id'),
    )
    
    # Create indexes for efficient querying
    op.create_index(
        'ix_usage_records_organization_id', 
        'usage_records', 
        ['organization_id']
    )
    op.create_index(
        'ix_usage_records_period_start', 
        'usage_records', 
        ['period_start']
    )
    op.create_index(
        'ix_usage_records_org_period',
        'usage_records',
        ['organization_id', 'period_start', 'usage_type']
    )


def downgrade() -> None:
    """Drop usage_records table."""
    op.drop_index('ix_usage_records_org_period', table_name='usage_records')
    op.drop_index('ix_usage_records_period_start', table_name='usage_records')
    op.drop_index('ix_usage_records_organization_id', table_name='usage_records')
    op.drop_table('usage_records')
