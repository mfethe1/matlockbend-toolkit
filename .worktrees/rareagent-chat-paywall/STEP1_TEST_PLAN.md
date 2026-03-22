# Step 1 Test Plan: Jira Webhook Handler - issue:created

## Implementation Summary

### Changes Made

**File Modified:** `src/jiraflow/api/routes/webhooks.py`

**Changes:**
1. Added imports for database operations:
   - `datetime` for parsing Jira timestamps
   - `Depends` for FastAPI dependency injection
   - `select` from SQLAlchemy for queries
   - `AsyncSession` for database session type
   - `get_session` dependency from core.database
   - `JiraIntegrationModel` and `TicketModel` from core.models

2. Modified `handle_jira_webhook` function signature:
   - Added `session: AsyncSession = Depends(get_session)` parameter for database access

3. Implemented `jira:issue_created` event handling:
   - Parses webhook payload to extract issue data
   - Validates organization_id (required in webhook URL query param)
   - Looks up JiraIntegration to verify organization has Jira connected
   - Creates TicketModel instance with all required fields
   - Saves ticket to database
   - Returns success response with ticket_id
   - Logs creation event

4. Handled edge cases:
   - Returns `{"status": "ignored", "reason": "no_organization_id"}` when org_id missing
   - Returns `{"status": "ignored", "reason": "no_integration"}` when org has no Jira integration
   - Properly parses Jira ISO 8601 datetime format (handles "Z" suffix)

5. Updated GitHub webhook TODO comments with clarification

## Test Approach

### Prerequisites

1. **Database Setup:**
   ```bash
   # Ensure database is running and migrated
   alembic upgrade head
   ```

2. **Create Test Organization and Integration:**
   ```sql
   -- Create test organization
   INSERT INTO organizations (id, name, slug, plan)
   VALUES ('00000000-0000-0000-0000-000000000001', 'Test Org', 'test-org', 'free');

   -- Create Jira integration
   INSERT INTO jira_integrations (
       id, 
       organization_id, 
       cloud_id, 
       site_url, 
       access_token, 
       refresh_token, 
       token_expires_at
   )
   VALUES (
       '00000000-0000-0000-0000-000000000002',
       '00000000-0000-0000-0000-000000000001',
       'test-cloud-id',
       'https://test.atlassian.net',
       'test-access-token',
       'test-refresh-token',
       NOW() + INTERVAL '1 hour'
   );
   ```

### Test Cases

#### Test 1: Successful issue:created Event

**Request:**
```bash
curl -X POST "http://localhost:8000/webhooks/jira?organization_id=00000000-0000-0000-0000-000000000001" \
  -H "Content-Type: application/json" \
  -d '{
    "webhookEvent": "jira:issue_created",
    "issue": {
      "id": "10001",
      "key": "TEST-123",
      "fields": {
        "summary": "Test Issue",
        "description": "Test description",
        "issuetype": {"name": "Bug"},
        "status": {"name": "Open"},
        "priority": {"name": "High"},
        "project": {"key": "TEST"},
        "created": "2024-01-20T10:00:00.000Z",
        "updated": "2024-01-20T10:00:00.000Z"
      }
    }
  }'
```

**Expected Response:**
```json
{
  "status": "success",
  "ticket_id": "<uuid>"
}
```

**Verification:**
```sql
SELECT * FROM tickets WHERE jira_key = 'TEST-123';
```

**Expected Database Record:**
- organization_id: `00000000-0000-0000-0000-000000000001`
- jira_key: `TEST-123`
- jira_id: `10001`
- project_key: `TEST`
- summary: `Test Issue`
- description: `Test description`
- issue_type: `Bug`
- status: `Open`
- priority: `High`
- jira_created_at: `2024-01-20 10:00:00+00`
- jira_updated_at: `2024-01-20 10:00:00+00`

#### Test 2: Missing organization_id

**Request:**
```bash
curl -X POST "http://localhost:8000/webhooks/jira" \
  -H "Content-Type: application/json" \
  -d '{
    "webhookEvent": "jira:issue_created",
    "issue": {
      "id": "10002",
      "key": "TEST-124",
      "fields": {
        "summary": "Test Issue 2",
        "issuetype": {"name": "Task"},
        "status": {"name": "Open"},
        "project": {"key": "TEST"},
        "created": "2024-01-20T10:00:00.000Z",
        "updated": "2024-01-20T10:00:00.000Z"
      }
    }
  }'
```

**Expected Response:**
```json
{
  "status": "ignored",
  "reason": "no_organization_id"
}
```

**Verification:**
```sql
-- Should not exist
SELECT * FROM tickets WHERE jira_key = 'TEST-124';
```

#### Test 3: Organization Without Jira Integration

**Request:**
```bash
# First create org without integration
INSERT INTO organizations (id, name, slug, plan)
VALUES ('00000000-0000-0000-0000-000000000099', 'No Integration Org', 'no-int-org', 'free');

# Then send webhook
curl -X POST "http://localhost:8000/webhooks/jira?organization_id=00000000-0000-0000-0000-000000000099" \
  -H "Content-Type: application/json" \
  -d '{
    "webhookEvent": "jira:issue_created",
    "issue": {
      "id": "10003",
      "key": "TEST-125",
      "fields": {
        "summary": "Test Issue 3",
        "issuetype": {"name": "Task"},
        "status": {"name": "Open"},
        "project": {"key": "TEST"},
        "created": "2024-01-20T10:00:00.000Z",
        "updated": "2024-01-20T10:00:00.000Z"
      }
    }
  }'
```

**Expected Response:**
```json
{
  "status": "ignored",
  "reason": "no_integration"
}
```

#### Test 4: Issue With Null/Missing Fields

**Request:**
```bash
curl -X POST "http://localhost:8000/webhooks/jira?organization_id=00000000-0000-0000-0000-000000000001" \
  -H "Content-Type: application/json" \
  -d '{
    "webhookEvent": "jira:issue_created",
    "issue": {
      "id": "10004",
      "key": "TEST-126",
      "fields": {
        "summary": "Minimal Issue",
        "issuetype": {"name": "Task"},
        "status": {"name": "Open"},
        "project": {"key": "TEST"},
        "created": "2024-01-20T10:00:00.000Z",
        "updated": "2024-01-20T10:00:00.000Z"
      }
    }
  }'
```

**Expected Response:**
```json
{
  "status": "success",
  "ticket_id": "<uuid>"
}
```

**Verification:**
```sql
SELECT * FROM tickets WHERE jira_key = 'TEST-126';
```

**Expected:**
- description: empty string
- priority: `Medium` (default)

#### Test 5: Other Event Types (should be skipped or queued)

**Request:**
```bash
curl -X POST "http://localhost:8000/webhooks/jira?organization_id=00000000-0000-0000-0000-000000000001" \
  -H "Content-Type: application/json" \
  -d '{
    "webhookEvent": "jira:issue_updated",
    "issue": {
      "id": "10001",
      "key": "TEST-123",
      "fields": {
        "summary": "Updated Issue",
        "status": {"name": "In Progress"}
      }
    }
  }'
```

**Expected Response:**
```json
{
  "status": "queued"
}
```

**Note:** This should go through the existing queue logic, not the issue:created handler.

### Integration Test

Create a Python test file:

```python
# tests/api/test_jira_webhook_issue_created.py

import pytest
from uuid import uuid4
from datetime import datetime, timezone

from sqlalchemy import select

from jiraflow.core.models import OrganizationModel, JiraIntegrationModel, TicketModel


@pytest.mark.asyncio
async def test_jira_webhook_issue_created(client, db_session):
    # Setup: Create organization and integration
    org = OrganizationModel(
        id=uuid4(),
        name="Test Org",
        slug="test-org",
    )
    db_session.add(org)
    
    integration = JiraIntegrationModel(
        id=uuid4(),
        organization_id=org.id,
        cloud_id="test-cloud-id",
        access_token="test-token",
        refresh_token="test-refresh",
        token_expires_at=datetime.now(timezone.utc),
    )
    db_session.add(integration)
    await db_session.commit()
    
    # Test: Send issue:created webhook
    payload = {
        "webhookEvent": "jira:issue_created",
        "issue": {
            "id": "10001",
            "key": "TEST-123",
            "fields": {
                "summary": "Test Issue",
                "description": "Test description",
                "issuetype": {"name": "Bug"},
                "status": {"name": "Open"},
                "priority": {"name": "High"},
                "project": {"key": "TEST"},
                "created": "2024-01-20T10:00:00.000Z",
                "updated": "2024-01-20T10:00:00.000Z"
            }
        }
    }
    
    response = await client.post(
        f"/webhooks/jira?organization_id={org.id}",
        json=payload
    )
    
    # Assert: Response
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert "ticket_id" in data
    
    # Assert: Database record
    result = await db_session.execute(
        select(TicketModel).where(TicketModel.jira_key == "TEST-123")
    )
    ticket = result.scalar_one()
    
    assert ticket.organization_id == org.id
    assert ticket.jira_key == "TEST-123"
    assert ticket.jira_id == "10001"
    assert ticket.project_key == "TEST"
    assert ticket.summary == "Test Issue"
    assert ticket.description == "Test description"
    assert ticket.issue_type == "Bug"
    assert ticket.status == "Open"
    assert ticket.priority == "High"
```

### Manual Testing with Jira

1. **Configure Jira Webhook:**
   - Go to Jira Project Settings > Webhooks
   - Add webhook URL: `https://your-domain.com/webhooks/jira?organization_id=<org_id>`
   - Select "Issue created" event
   - Save

2. **Create a Test Issue in Jira:**
   - Create a new issue in the connected project
   - Check application logs for webhook receipt
   - Verify ticket created in database

3. **Check Logs:**
   ```bash
   # Should see:
   # jira_webhook_received
   # jira_issue_created with ticket_id and jira_key
   ```

## Success Criteria

- ✅ issue:created events create Ticket records in database
- ✅ All required fields are properly extracted and stored
- ✅ Datetime fields are correctly parsed from ISO 8601 format
- ✅ Missing optional fields (description, priority) use sensible defaults
- ✅ Organization validation works (returns error if missing or no integration)
- ✅ Success response includes ticket_id
- ✅ No crashes or exceptions on valid payloads
- ✅ Other event types are not affected (continue to existing flow)

## Known Limitations

1. **Requires organization_id in URL:** The webhook URL must include `?organization_id=<uuid>` query parameter. This is because Jira webhook payloads don't include cloud_id directly, and we can't reverse-lookup the organization from the payload alone.

2. **No duplicate prevention:** If the same webhook is delivered twice, it will create duplicate tickets (violates unique constraint). This will be handled in a future step with upsert logic.

3. **Triage not queued:** The TODO comment indicates that triage task queueing is deferred to Step 3.

## Next Steps (Step 3)

After this step is verified, Step 3 will:
- Queue triage tasks when tickets are created
- Process tickets through AI triage
- Store triage results back to the ticket record
