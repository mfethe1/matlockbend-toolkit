# Database Migrations

## Overview

JiraFlow Agent uses [Alembic](https://alembic.sqlalchemy.org/) for database schema migrations. Alembic is a lightweight database migration tool for use with SQLAlchemy, providing version control for your database schema.

**Why Alembic?**
- **Version Control**: Track schema changes over time
- **Reproducibility**: Apply the same migrations across dev, staging, and production
- **Rollback Safety**: Downgrade to previous schema versions if needed
- **Auto-generation**: Generate migrations from SQLAlchemy model changes
- **Team Collaboration**: Merge and manage schema changes across team members

## Quick Reference

### Common Commands

```bash
# View current database version
alembic current

# View migration history
alembic history --verbose

# Upgrade to latest version
alembic upgrade head

# Downgrade one revision
alembic downgrade -1

# Downgrade to base (empty database)
alembic downgrade base

# Generate new migration from model changes
alembic revision --autogenerate -m "description of changes"

# Create empty migration file (for manual migrations)
alembic revision -m "description of changes"

# View SQL without executing (dry-run)
alembic upgrade head --sql

# Upgrade/downgrade to specific revision
alembic upgrade 965c874cf8d0
alembic downgrade 965c874cf8d0
```

## Setup

### First Time Setup

**For New Developers:**

1. **Install dependencies:**
   ```bash
   pip install alembic sqlalchemy asyncpg psycopg2-binary
   ```

2. **Configure database connection:**
   
   Create a `.env` file in the project root:
   ```env
   DB_URL=postgresql://postgres:postgres@localhost:5432/jiraflow
   ```
   
   Or set the environment variable directly:
   ```bash
   # Windows (PowerShell)
   $env:DB_URL = "postgresql://postgres:postgres@localhost:5432/jiraflow"
   
   # Windows (CMD)
   set DB_URL=postgresql://postgres:postgres@localhost:5432/jiraflow
   
   # Linux/Mac
   export DB_URL=postgresql://postgres:postgres@localhost:5432/jiraflow
   ```

3. **Verify Alembic configuration:**
   ```bash
   alembic current
   ```
   
   Should show: `INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.`

4. **Run migrations:**
   ```bash
   alembic upgrade head
   ```
   
   This creates all 7 tables with proper indexes and constraints.

5. **Verify database schema:**
   ```bash
   alembic current
   ```
   
   Should show: `965c874cf8d0 (head)`

### Environment Variables

Alembic reads the database URL from the `DB_URL` environment variable (with fallback to `DATABASE_URL`).

**Configuration in `alembic/env.py`:**
```python
config.set_main_option(
    "sqlalchemy.url",
    os.getenv("DB_URL") or os.getenv("DATABASE_URL") or ""
)
```

**Supported Formats:**
- PostgreSQL: `postgresql://user:password@host:port/database`
- PostgreSQL (async): `postgresql+asyncpg://user:password@host:port/database`

**Important:** Never hardcode database credentials in `alembic.ini` or commit them to version control.

## Creating Migrations

### Auto-generate from Models

When you modify SQLAlchemy models in `src/db/models.py`, automatically generate a migration:

```bash
alembic revision --autogenerate -m "add user preferences table"
```

**What happens:**
1. Alembic compares current models to database schema
2. Generates migration file in `alembic/versions/`
3. Creates both `upgrade()` and `downgrade()` functions

**Example output:**
```
INFO  [alembic.autogenerate.compare] Detected added table 'user_preferences'
INFO  [alembic.autogenerate.compare] Detected added index 'ix_user_preferences_user_id'
Generating migrations/versions/abc123def456_add_user_preferences_table.py ...  done
```

### Manual Migration Creation

For complex migrations that can't be auto-generated (data migrations, custom SQL):

```bash
alembic revision -m "migrate legacy user data"
```

Then edit the generated file manually:

```python
def upgrade() -> None:
    # Custom SQL for data migration
    op.execute("""
        UPDATE users 
        SET timezone = 'America/New_York' 
        WHERE timezone IS NULL
    """)

def downgrade() -> None:
    # Reverse the migration
    op.execute("""
        UPDATE users 
        SET timezone = NULL 
        WHERE timezone = 'America/New_York'
    """)
```

### Best Practices

**Always Review Auto-generated Migrations:**
- Alembic doesn't detect all changes (e.g., CHECK constraints, column reordering)
- Verify the generated SQL makes sense
- Test both upgrade and downgrade

**Use JSONB Instead of JSON:**
```python
# Good - supports indexing and efficient queries
settings = Column(postgresql.JSONB(), server_default="{}")

# Avoid - less efficient, no indexing support
settings = Column(JSON(), server_default="{}")
```

**Add server_default for Timestamps:**
```python
created_at = Column(DateTime(), server_default=sa.func.now(), nullable=False)
updated_at = Column(
    DateTime(),
    server_default=sa.func.now(),
    onupdate=sa.func.now(),
    nullable=False,
)
```

**Consider Composite Indexes:**
For common query patterns:
```python
# Good - optimizes common queries
op.create_index(
    "ix_tickets_org_automation_ready",
    "tickets",
    ["organization_id", "automation_ready"],
)

# Also consider queries with multiple filters
op.create_index(
    "ix_agent_tasks_org_type_status",
    "agent_tasks",
    ["organization_id", "task_type", "status"],
)
```

**Add CHECK Constraints for Data Integrity:**
```python
op.create_check_constraint(
    "ck_tickets_triage_score_range",
    "tickets",
    "triage_score IS NULL OR (triage_score >= 0 AND triage_score <= 100)",
)
```

**Name Foreign Keys Explicitly:**
```python
sa.ForeignKeyConstraint(
    ["organization_id"], 
    ["organizations.id"], 
    ondelete="CASCADE",  # Explicitly define deletion behavior
)
```

**Test Migrations Before Committing:**
```bash
# Test upgrade
alembic upgrade head

# Test downgrade
alembic downgrade -1

# Test re-upgrade
alembic upgrade head
```

## Running Migrations

### Development

**Standard workflow:**

1. **Check current version:**
   ```bash
   alembic current
   ```

2. **View pending migrations:**
   ```bash
   alembic history
   ```

3. **Run migrations:**
   ```bash
   alembic upgrade head
   ```

4. **Verify success:**
   ```bash
   alembic current
   # Should show latest revision ID
   ```

**Quick development cycle:**
```bash
# Make model changes in src/db/models.py
# Generate migration
alembic revision --autogenerate -m "add new field"

# Review generated file in alembic/versions/
# Apply migration
alembic upgrade head

# Test your application
# If issues found, rollback
alembic downgrade -1

# Fix migration file
# Re-apply
alembic upgrade head
```

### Production

**Production Migration Workflow:**

1. **Backup database first:**
   ```bash
   pg_dump -h localhost -U postgres -d jiraflow > backup_$(date +%Y%m%d_%H%M%S).sql
   ```

2. **Test migration on staging:**
   ```bash
   # On staging environment
   alembic upgrade head
   
   # Run application tests
   pytest tests/
   
   # Verify application health
   ```

3. **Generate SQL for review:**
   ```bash
   alembic upgrade head --sql > migration.sql
   # Review SQL before applying to production
   ```

4. **Apply to production during maintenance window:**
   ```bash
   # Production environment
   alembic current  # Note current version
   alembic upgrade head
   ```

5. **Monitor application:**
   - Check logs for database errors
   - Verify application functionality
   - Monitor performance metrics

**Production Safety Checklist:**
- [ ] Database backup completed
- [ ] Migration tested on staging
- [ ] SQL reviewed by team
- [ ] Rollback plan prepared
- [ ] Maintenance window scheduled
- [ ] Team notified
- [ ] Monitoring active

### Rollback Strategy

**If migration fails or causes issues:**

1. **Immediate rollback:**
   ```bash
   alembic downgrade -1
   ```

2. **Rollback to specific version:**
   ```bash
   alembic downgrade 965c874cf8d0
   ```

3. **Rollback to base (nuclear option):**
   ```bash
   alembic downgrade base
   # WARNING: This drops all tables!
   ```

4. **Restore from backup if needed:**
   ```bash
   psql -h localhost -U postgres -d jiraflow < backup_20260120_142000.sql
   ```

**Rollback Best Practices:**
- Always test downgrade() functions before deploying
- Document any data loss in downgrade operations
- Consider using `ondelete="SET NULL"` instead of `ondelete="CASCADE"` for sensitive data
- Keep backups for at least 30 days

## Database Schema

### Tables (7)

#### 1. organizations
Multi-tenant organization data.

**Columns:**
- `id` (UUID, PK) - Organization ID
- `name` (VARCHAR) - Organization name
- `slug` (VARCHAR, UNIQUE) - URL-friendly identifier
- `plan` (VARCHAR) - Subscription plan (default: "free")
- `plan_seats` (INTEGER) - Available seats (default: 10)
- `ai_enabled` (BOOLEAN) - AI features enabled (default: true)
- `ai_require_approval` (BOOLEAN) - Require human approval for AI actions (default: true)
- `settings` (JSONB) - Flexible settings storage (default: {})
- `created_at`, `updated_at` (TIMESTAMP)

**Indexes:**
- `ix_organizations_slug` (UNIQUE)

---

#### 2. users
Platform users.

**Columns:**
- `id` (UUID, PK) - User ID
- `email` (VARCHAR, UNIQUE) - User email
- `email_verified` (BOOLEAN) - Email verification status
- `full_name` (VARCHAR) - User's full name
- `avatar_url` (VARCHAR) - Profile picture URL
- `timezone` (VARCHAR) - User timezone (default: "UTC")
- `password_hash` (VARCHAR) - Hashed password
- `failed_login_attempts` (INTEGER) - Failed login counter
- `locked_until` (TIMESTAMP) - Account lock timestamp
- `last_login_at` (TIMESTAMP) - Last successful login
- `is_active` (BOOLEAN) - Account active status
- `is_superuser` (BOOLEAN) - Admin privileges
- `created_at`, `updated_at` (TIMESTAMP)

**Indexes:**
- `ix_users_email` (UNIQUE)

---

#### 3. organization_memberships
User-organization relationships (many-to-many).

**Columns:**
- `id` (UUID, PK)
- `user_id` (UUID, FK → users.id) - CASCADE delete
- `organization_id` (UUID, FK → organizations.id) - CASCADE delete
- `role` (VARCHAR) - Member role (default: "member")
- `is_active` (BOOLEAN) - Membership active status
- `created_at`, `updated_at` (TIMESTAMP)

**Constraints:**
- `uq_user_org_membership` - Unique (user_id, organization_id)

**Indexes:**
- `ix_organization_memberships_user_id`
- `ix_organization_memberships_organization_id`

---

#### 4. jira_integrations
Jira OAuth credentials and configuration (one-to-one with organizations).

**Columns:**
- `id` (UUID, PK)
- `organization_id` (UUID, FK → organizations.id, UNIQUE) - CASCADE delete
- `cloud_id` (VARCHAR) - Jira Cloud ID
- `site_url` (VARCHAR) - Jira site URL
- `access_token` (TEXT) - OAuth access token
- `refresh_token` (TEXT) - OAuth refresh token
- `token_expires_at` (TIMESTAMP) - Token expiration
- `scopes` (VARCHAR) - OAuth scopes
- `is_active` (BOOLEAN) - Integration active status
- `last_sync_at` (TIMESTAMP) - Last successful sync
- `sync_error` (TEXT) - Last sync error message
- `created_at`, `updated_at` (TIMESTAMP)

**Indexes:**
- `ix_jira_integrations_organization_id` (UNIQUE)

---

#### 5. github_integrations
GitHub App installation data (one-to-one with organizations).

**Columns:**
- `id` (UUID, PK)
- `organization_id` (UUID, FK → organizations.id, UNIQUE) - CASCADE delete
- `installation_id` (INTEGER) - GitHub App installation ID
- `account_login` (VARCHAR) - GitHub account name
- `account_type` (VARCHAR) - Account type (default: "Organization")
- `repositories` (JSONB) - Accessible repositories (default: [])
- `is_active` (BOOLEAN) - Integration active status
- `suspended_at` (TIMESTAMP) - Suspension timestamp
- `created_at`, `updated_at` (TIMESTAMP)

**Indexes:**
- `ix_github_integrations_organization_id` (UNIQUE)

---

#### 6. tickets
Jira tickets with AI triage results.

**Columns:**
- `id` (UUID, PK)
- `organization_id` (UUID, FK → organizations.id) - CASCADE delete
- `jira_key` (VARCHAR) - Jira ticket key (e.g., "PROJ-123")
- `jira_id` (VARCHAR) - Jira internal ID
- `project_key` (VARCHAR) - Jira project key
- `summary` (VARCHAR) - Ticket title
- `description` (TEXT) - Ticket description
- `issue_type` (VARCHAR) - Issue type (Bug, Story, Task, etc.)
- `status` (VARCHAR) - Current status
- `priority` (VARCHAR) - Priority level
- `triage_score` (INTEGER) - AI triage score (0-100)
- `triage_recommendation` (VARCHAR) - AI recommendation
- `triage_category` (VARCHAR) - Issue category
- `triage_complexity` (VARCHAR) - Complexity assessment
- `triage_risk_level` (VARCHAR) - Risk level
- `automation_ready` (BOOLEAN) - Ready for AI automation
- `automation_blockers` (JSONB) - Reasons blocking automation
- `triage_result` (JSONB) - Full triage result
- `jira_created_at`, `jira_updated_at` (TIMESTAMP) - Jira timestamps
- `triaged_at` (TIMESTAMP) - AI triage timestamp
- `created_at`, `updated_at` (TIMESTAMP)

**Constraints:**
- `uq_org_jira_key` - Unique (organization_id, jira_key)
- `ck_tickets_triage_score_range` - CHECK (triage_score IS NULL OR (triage_score >= 0 AND triage_score <= 100))

**Indexes:**
- `ix_tickets_organization_id`
- `ix_tickets_jira_key`
- `ix_tickets_project_key`
- `ix_tickets_automation_ready`
- `ix_tickets_org_automation_ready` (composite: organization_id, automation_ready)
- `ix_tickets_org_project` (composite: organization_id, project_key)

---

#### 7. agent_tasks
AI agent execution tracking and results.

**Columns:**
- `id` (UUID, PK)
- `organization_id` (UUID, FK → organizations.id) - CASCADE delete
- `ticket_id` (UUID, FK → tickets.id, nullable) - SET NULL on delete
- `jira_key` (VARCHAR) - Associated Jira key
- `task_type` (VARCHAR) - Task type
- `priority` (VARCHAR) - Task priority (default: "medium")
- `status` (VARCHAR) - Task status (default: "pending")
- `title` (VARCHAR) - Task title
- `description` (TEXT) - Task description
- `instructions` (TEXT) - Agent instructions
- `context` (JSONB) - Additional context (default: {})
- `repository_url` (VARCHAR) - Target repository
- `branch` (VARCHAR) - Target branch (default: "main")
- `base_branch` (VARCHAR) - Base branch (default: "main")
- `target_files` (JSONB) - Files to modify (default: [])
- `max_file_changes` (INTEGER) - Max files to change (default: 10)
- `max_lines_changed` (INTEGER) - Max lines to change (default: 500)
- `require_tests` (BOOLEAN) - Require tests (default: true)
- `require_review` (BOOLEAN) - Require review (default: true)
- `agent_id` (VARCHAR) - Assigned agent identifier
- `assigned_at`, `started_at`, `completed_at` (TIMESTAMP) - Lifecycle timestamps
- `result` (JSONB) - Task result (default: {})
- `files_modified` (JSONB) - Modified files list (default: [])
- `pr_url` (VARCHAR) - Pull request URL
- `pr_number` (INTEGER) - Pull request number
- `error` (TEXT) - Error message
- `progress` (FLOAT) - Progress percentage (0.0-1.0)
- `current_step` (VARCHAR) - Current execution step
- `steps_completed` (JSONB) - Completed steps (default: [])
- `logs` (JSONB) - Execution logs (default: [])
- `retry_count` (INTEGER) - Retry attempts (default: 0)
- `max_retries` (INTEGER) - Max retry limit (default: 3)
- `created_at`, `updated_at` (TIMESTAMP)
- `created_by` (UUID, nullable) - User who created task

**Constraints:**
- `ck_agent_tasks_progress_range` - CHECK (progress >= 0.0 AND progress <= 1.0)
- `ck_agent_tasks_retry_count` - CHECK (retry_count >= 0 AND retry_count <= max_retries)

**Indexes:**
- `ix_agent_tasks_organization_id`
- `ix_agent_tasks_ticket_id`
- `ix_agent_tasks_jira_key`
- `ix_agent_tasks_status`
- `ix_agent_tasks_task_type`
- `ix_agent_tasks_org_status` (composite: organization_id, status)
- `ix_agent_tasks_org_type_status` (composite: organization_id, task_type, status)

---

### Foreign Key Relationships

```
organizations (1) ──< (N) organization_memberships
users (1) ──< (N) organization_memberships
organizations (1) ──< (1) jira_integrations
organizations (1) ──< (1) github_integrations
organizations (1) ──< (N) tickets
organizations (1) ──< (N) agent_tasks
tickets (1) ──< (N) agent_tasks
```

**Deletion Behavior:**
- Most FKs use `CASCADE` - child records deleted when parent deleted
- `agent_tasks.ticket_id` uses `SET NULL` - task preserved when ticket deleted

### Performance Indexes

**Single-column indexes** for common lookups:
- Email lookups: `users.email`
- Ticket lookups: `tickets.jira_key`, `tickets.project_key`
- Task filtering: `agent_tasks.status`, `agent_tasks.task_type`

**Composite indexes** for common query patterns:
- Org tickets by automation: `tickets(organization_id, automation_ready)`
- Org tickets by project: `tickets(organization_id, project_key)`
- Org tasks by status: `agent_tasks(organization_id, status)`
- Org tasks by type and status: `agent_tasks(organization_id, task_type, status)`

## Troubleshooting

### Common Issues

#### 1. Connection Errors

**Error:**
```
sqlalchemy.exc.OperationalError: (psycopg2.OperationalError) connection to server at "localhost" (127.0.0.1), port 5432 failed
```

**Solutions:**
- Verify PostgreSQL is running: `pg_isready`
- Check DB_URL format: `postgresql://user:password@host:port/database`
- Verify database exists: `psql -l`
- Check firewall/network connectivity
- Verify credentials are correct

#### 2. Database Does Not Exist

**Error:**
```
sqlalchemy.exc.OperationalError: (psycopg2.OperationalError) FATAL:  database "jiraflow" does not exist
```

**Solution:**
```bash
# Create database
createdb -U postgres jiraflow

# Or via psql
psql -U postgres
CREATE DATABASE jiraflow;
```

#### 3. Migration Already Applied

**Error:**
```
alembic.util.exc.CommandError: Target database is not up to date.
```

**Solution:**
```bash
# Check current version
alembic current

# View history
alembic history

# Upgrade to head if behind
alembic upgrade head
```

#### 4. Migration Conflicts

**Error:**
```
alembic.util.exc.CommandError: Multiple head revisions are present
```

**Solution:**
```bash
# View heads
alembic heads

# Merge heads manually
alembic merge heads -m "merge conflicting migrations"

# Apply merge
alembic upgrade head
```

#### 5. Failed Migration (Partial Apply)

**Error:**
```
sqlalchemy.exc.ProgrammingError: (psycopg2.errors.DuplicateTable) relation "users" already exists
```

**Recovery Steps:**

1. **Check alembic_version table:**
   ```sql
   SELECT * FROM alembic_version;
   ```

2. **If version recorded but migration incomplete:**
   ```bash
   # Manually roll back partial changes
   psql -U postgres -d jiraflow
   
   # Drop partially created objects
   DROP TABLE IF EXISTS problematic_table;
   
   # Remove bad version record
   DELETE FROM alembic_version WHERE version_num = 'bad_version';
   
   # Re-run migration
   alembic upgrade head
   ```

3. **If version not recorded:**
   ```bash
   # Stamp database with previous version
   alembic stamp 965c874cf8d0
   
   # Try upgrade again
   alembic upgrade head
   ```

#### 6. Model-Database Mismatch

**Error:**
```
alembic.util.exc.AutogenerateDiffsDetected: Target database is not up to date
```

**Solution:**
```bash
# Generate migration for differences
alembic revision --autogenerate -m "sync schema differences"

# Review generated migration
# Apply if correct
alembic upgrade head
```

### Recovery Steps

**General Recovery Workflow:**

1. **Stop application** to prevent data corruption

2. **Check current state:**
   ```bash
   alembic current
   alembic history
   ```

3. **Backup database:**
   ```bash
   pg_dump -h localhost -U postgres -d jiraflow > emergency_backup.sql
   ```

4. **Choose recovery strategy:**
   
   **Option A - Rollback:**
   ```bash
   alembic downgrade -1  # or specific revision
   ```
   
   **Option B - Manual Fix:**
   ```bash
   psql -U postgres -d jiraflow
   # Manually fix schema
   # Update alembic_version if needed
   ```
   
   **Option C - Nuclear Option (dev only):**
   ```bash
   # Drop and recreate database
   dropdb jiraflow
   createdb jiraflow
   alembic upgrade head
   ```

5. **Verify fix:**
   ```bash
   alembic current
   # Should show expected version
   ```

6. **Restart application and test**

## Migration History

### Initial Schema (965c874cf8d0)
**Date:** 2026-01-20  
**Author:** System  
**Description:** Initial database schema for JiraFlow Agent

**Changes:**
- Created 7 core tables:
  - `organizations` - Multi-tenant organization data
  - `users` - Platform users with authentication
  - `organization_memberships` - User-org relationships
  - `jira_integrations` - Jira OAuth credentials
  - `github_integrations` - GitHub App installations
  - `tickets` - Jira tickets with AI triage results
  - `agent_tasks` - AI agent execution tracking

- Added foreign key constraints:
  - CASCADE delete for dependent data
  - SET NULL for agent_tasks.ticket_id (preserve task history)

- Added performance indexes:
  - Single-column indexes for common lookups
  - Composite indexes for multi-column queries:
    - `tickets(organization_id, automation_ready)`
    - `tickets(organization_id, project_key)`
    - `agent_tasks(organization_id, status)`
    - `agent_tasks(organization_id, task_type, status)`

- Added CHECK constraints for data integrity:
  - `tickets.triage_score` must be 0-100 or NULL
  - `agent_tasks.progress` must be 0.0-1.0
  - `agent_tasks.retry_count` must be <= max_retries

- Used JSONB for flexible data storage:
  - `organizations.settings`
  - `github_integrations.repositories`
  - `tickets.automation_blockers`
  - `tickets.triage_result`
  - `agent_tasks.context`, `result`, `files_modified`, `logs`

**Testing:**
- All tables created successfully
- Foreign keys enforced correctly
- Indexes created and performant
- CHECK constraints validated
- Downgrade tested and working

---

## Additional Resources

- [Alembic Documentation](https://alembic.sqlalchemy.org/)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [Project Architecture](./ARCHITECTURE.md)
- [Setup Guide](./SETUP.md)
- [API Documentation](./API.md)

---

**Last Updated:** 2026-01-20  
**Alembic Version:** 1.14.0  
**SQLAlchemy Version:** 2.0+
