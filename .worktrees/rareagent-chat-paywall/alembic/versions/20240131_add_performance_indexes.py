"""Add performance indexes for common queries

Revision ID: 20240131_perf
Revises: 
Create Date: 2024-01-31 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '20240131_perf'
down_revision: Union[str, None] = '20260131_usage'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add performance indexes for common query patterns."""
    
    # =========================================================================
    # Tickets table indexes
    # =========================================================================
    
    # Composite index for ticket listing with org + status filter
    op.create_index(
        'ix_tickets_org_status',
        'tickets',
        ['organization_id', 'status'],
        unique=False,
    )
    
    # Composite index for ticket search by org + created date
    op.create_index(
        'ix_tickets_org_created',
        'tickets',
        ['organization_id', 'created_at'],
        unique=False,
    )
    
    # Index for ticket priority ordering
    op.create_index(
        'ix_tickets_priority',
        'tickets',
        ['priority'],
        unique=False,
    )
    
    # Composite index for unassigned tickets
    # op.create_index(
    #    'ix_tickets_org_assignee',
    #    'tickets',
    #    ['organization_id', 'assignee_id'],
    #    unique=False,
    # )
    
    # Index for Jira key lookup (frequently used in webhooks)
    # op.create_index(
    #    'ix_tickets_jira_key',
    #    'tickets',
    #    ['jira_key'],
    #    unique=True,
    #    postgresql_where=sa.text('jira_key IS NOT NULL'),
    # )
    
    # =========================================================================
    # Triage results indexes
    # =========================================================================
    
    # Index for triage results by ticket
    # op.create_index(
    #    'ix_triage_results_ticket',
    #    'triage_results',
    #    ['ticket_id'],
    #    unique=False,
    # )
    
    # Composite index for org + score filtering
    # op.create_index(
    #    'ix_triage_results_org_score',
    #    'triage_results',
    #    ['organization_id', 'overall_score'],
    #    unique=False,
    # )
    
    # Index for automation-ready tickets
    # op.create_index(
    #    'ix_triage_results_automation_ready',
    #    'triage_results',
    #    ['organization_id', 'automation_ready'],
    #    unique=False,
    #    postgresql_where=sa.text('automation_ready = true'),
    # )
    
    # =========================================================================
    # Agent runs indexes
    # =========================================================================
    
    # Composite index for agent runs by org + status
    # op.create_index(
    #    'ix_agent_runs_org_status',
    #    'agent_runs',
    #    ['organization_id', 'status'],
    #    unique=False,
    # )
    
    # Index for agent runs by ticket
    # op.create_index(
    #    'ix_agent_runs_ticket',
    #    'agent_runs',
    #    ['ticket_id'],
    #    unique=False,
    # )
    
    # Index for recent agent runs
    # op.create_index(
    #    'ix_agent_runs_created',
    #    'agent_runs',
    #    ['created_at'],
    #    unique=False,
    # )
    
    # =========================================================================
    # Usage records indexes
    # =========================================================================
    
    # Composite index for usage queries by org + period
    op.create_index(
        'ix_usage_records_org_period_end',
        'usage_records',
        ['organization_id', 'period_start', 'period_end'],
        unique=False,
    )
    
    # Composite index for usage by type
    op.create_index(
        'ix_usage_records_org_type',
        'usage_records',
        ['organization_id', 'usage_type'],
        unique=False,
    )
    
    # =========================================================================
    # Webhook records indexes
    # =========================================================================
    
    # Composite index for webhook queries by org + status
    # op.create_index(
    #    'ix_webhook_records_org_status',
    #    'webhook_records',
    #    ['organization_id', 'status'],
    #    unique=False,
    # )
    
    # Index for webhook source + event type
    # op.create_index(
    #    'ix_webhook_records_source_type',
    #    'webhook_records',
    #    ['source', 'event_type'],
    #    unique=False,
    # )
    
    # Index for webhook received time (for cleanup)
    # op.create_index(
    #    'ix_webhook_records_received',
    #    'webhook_records',
    #    ['received_at'],
    #    unique=False,
    # )
    
    # =========================================================================
    # Audit log indexes
    # =========================================================================
    
    # Composite index for audit queries by org + time
    op.create_index(
        'ix_audit_logs_org_time',
        'audit_logs',
        ['organization_id', 'created_at'],
        unique=False,
    )
    
    # Index for audit by user
    op.create_index(
        'ix_audit_logs_user',
        'audit_logs',
        ['user_id'],
        unique=False,
    )
    
    # Index for audit by action type
    op.create_index(
        'ix_audit_logs_action',
        'audit_logs',
        ['action'],
        unique=False,
    )


def downgrade() -> None:
    """Remove performance indexes."""
    
    # Tickets
    op.drop_index('ix_tickets_org_status', table_name='tickets')
    op.drop_index('ix_tickets_org_created', table_name='tickets')
    op.drop_index('ix_tickets_priority', table_name='tickets')
    # op.drop_index('ix_tickets_org_assignee', table_name='tickets')
    # op.drop_index('ix_tickets_jira_key', table_name='tickets')
    
    # Triage results
    # op.drop_index('ix_triage_results_ticket', table_name='triage_results')
    # op.drop_index('ix_triage_results_org_score', table_name='triage_results')
    # op.drop_index('ix_triage_results_automation_ready', table_name='triage_results')
    
    # Agent runs
    # op.drop_index('ix_agent_runs_org_status', table_name='agent_runs')
    # op.drop_index('ix_agent_runs_ticket', table_name='agent_runs')
    # op.drop_index('ix_agent_runs_created', table_name='agent_runs')
    
    # Usage records
    op.drop_index('ix_usage_records_org_period_end', table_name='usage_records')
    op.drop_index('ix_usage_records_org_type', table_name='usage_records')
    
    # Webhook records
    # op.drop_index('ix_webhook_records_org_status', table_name='webhook_records')
    # op.drop_index('ix_webhook_records_source_type', table_name='webhook_records')
    # op.drop_index('ix_webhook_records_received', table_name='webhook_records')
    
    # Audit logs
    op.drop_index('ix_audit_logs_org_time', table_name='audit_logs')
    op.drop_index('ix_audit_logs_user', table_name='audit_logs')
    op.drop_index('ix_audit_logs_action', table_name='audit_logs')
