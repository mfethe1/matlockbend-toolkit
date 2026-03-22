"""Add missing ticket performance indexes

Revision ID: 20260208_ticket_idx
Revises: 20260202_add_usage_limits_cache
Create Date: 2026-02-08 00:00:00.000000

Adds critical missing indexes on TicketModel for:
- automation_ready filtering
- triage_score sorting/filtering
- project_key filtering
- Composite indexes for common query patterns

These indexes are essential for production performance with large ticket volumes.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '20260208_ticket_idx'
down_revision: Union[str, None] = '20260202_usage_limits'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add missing ticket performance indexes."""
    
    # =========================================================================
    # Single-column indexes
    # =========================================================================
    
    # Base index on organization_id (most common filter)
    op.create_index(
        'ix_tickets_organization_id',
        'tickets',
        ['organization_id'],
        unique=False,
    )
    
    # Index for automation-ready filtering
    op.create_index(
        'ix_tickets_automation_ready',
        'tickets',
        ['automation_ready'],
        unique=False,
        postgresql_where=sa.text('automation_ready = true'),
    )
    
    # Index for triage score sorting/filtering
    op.create_index(
        'ix_tickets_triage_score',
        'tickets',
        ['triage_score'],
        unique=False,
        postgresql_where=sa.text('triage_score IS NOT NULL'),
    )
    
    # Index for project filtering
    op.create_index(
        'ix_tickets_project_key',
        'tickets',
        ['project_key'],
        unique=False,
    )
    
    # Index for source type filtering
    op.create_index(
        'ix_tickets_source_type',
        'tickets',
        ['source_type'],
        unique=False,
    )
    
    # Index for updated_at sorting (common for "recent tickets" queries)
    op.create_index(
        'ix_tickets_updated_at',
        'tickets',
        ['updated_at'],
        unique=False,
    )
    
    # =========================================================================
    # Composite indexes for common query patterns
    # =========================================================================
    
    # Common pattern: org + automation_ready filtering
    op.create_index(
        'ix_tickets_org_automation_ready',
        'tickets',
        ['organization_id', 'automation_ready'],
        unique=False,
    )
    
    # Common pattern: org + triage score (for high-score automation candidates)
    op.create_index(
        'ix_tickets_org_triage_score',
        'tickets',
        ['organization_id', 'triage_score'],
        unique=False,
        postgresql_where=sa.text('triage_score IS NOT NULL'),
    )
    
    # Common pattern: org + project filtering
    op.create_index(
        'ix_tickets_org_project',
        'tickets',
        ['organization_id', 'project_key'],
        unique=False,
    )
    
    # Common pattern: org + status + automation_ready (for dashboard queries)
    op.create_index(
        'ix_tickets_org_status_automation',
        'tickets',
        ['organization_id', 'status', 'automation_ready'],
        unique=False,
    )
    
    # Common pattern: org + updated_at (for "recent tickets" with org filter)
    op.create_index(
        'ix_tickets_org_updated_at',
        'tickets',
        ['organization_id', 'updated_at'],
        unique=False,
    )


def downgrade() -> None:
    """Remove ticket performance indexes."""
    
    # Drop single-column indexes
    op.drop_index('ix_tickets_organization_id', table_name='tickets')
    op.drop_index('ix_tickets_automation_ready', table_name='tickets')
    op.drop_index('ix_tickets_triage_score', table_name='tickets')
    op.drop_index('ix_tickets_project_key', table_name='tickets')
    op.drop_index('ix_tickets_source_type', table_name='tickets')
    op.drop_index('ix_tickets_updated_at', table_name='tickets')
    
    # Drop composite indexes
    op.drop_index('ix_tickets_org_automation_ready', table_name='tickets')
    op.drop_index('ix_tickets_org_triage_score', table_name='tickets')
    op.drop_index('ix_tickets_org_project', table_name='tickets')
    op.drop_index('ix_tickets_org_status_automation', table_name='tickets')
    op.drop_index('ix_tickets_org_updated_at', table_name='tickets')
