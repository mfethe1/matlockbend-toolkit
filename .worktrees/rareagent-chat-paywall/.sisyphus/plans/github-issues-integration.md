# GitHub Issues Integration into JiraFlow

> **STATUS: READY FOR IMPLEMENTATION**
> 
> Integrates GitHub issues into the existing JiraFlow triage system, allowing GitHub issues to be ingested, triaged, and processed by the same TriageEngine that handles Jira tickets.

---

## Context

### Original Request
Enable GitHub issues to be ingested into JiraFlow and triaged by the same system that handles Jira tickets.

### Interview Summary
**Key Discussions**:
- Same triage flow: GitHub issues → TicketModel → TriageEngine → scoring and automation
- Extend existing TicketModel with source_type, github fields
- Handle `opened` and `edited` webhook events
- Re-triage on edit (description changes may affect automation readiness)
- TDD approach for implementation

**Research Findings**:
- Current webhook handler handles `installation`, `pull_request`, `check_run` but NOT `issues`
- TicketModel is Jira-specific with `jira_key` field and unique constraint
- GitHubIntegrationModel maps `installation_id` to `organization_id`
- Jira flow: webhook → TicketModel → queue "process_ticket_created" → TriageEngine

### Metis Review
**Identified Gaps** (addressed in plan):
- Need ticket identifier format for GitHub (`repo#number` format)
- Repository-to-organization mapping via installation_id
- Keep `jira_key` field name, populate with `repo#number` for GitHub
- Create new unique constraint: `(organization_id, source_type, jira_key)`
- Handle edge cases: null body, oversized content, race conditions

---

## Work Objectives

### Core Objective
Extend JiraFlow to ingest GitHub issues via webhooks and triage them using the existing TriageEngine, treating GitHub issues as first-class tickets alongside Jira issues.

### Concrete Deliverables
1. Database migration adding `source_type`, `github_issue_number`, `github_repo` to TicketModel
2. GitHub webhook handler for `issues` events (opened, edited)
3. Repository-to-organization mapping logic
4. Re-triage behavior on issue edit
5. Comprehensive tests for all new functionality

### Definition of Done
- [ ] GitHub issue webhooks create TicketModel records with `source_type="github"`
- [ ] Tickets are triaged by TriageEngine successfully
- [ ] Issue edits update ticket content AND trigger re-triage
- [ ] All existing Jira webhook tests still pass (backward compatibility)
- [ ] All new tests pass: `pytest tests/integrations/test_github.py tests/api/test_webhooks.py`

### Must Have
- `source_type` field distinguishing "jira" vs "github"
- GitHub issue events create tickets in same table as Jira
- Same triage flow (process_ticket_created → TriageEngine)
- Deduplication via X-GitHub-Delivery header
- Proper error handling for unknown repositories

### Must NOT Have (Guardrails)
- NO renaming `jira_key` column (too many dependencies)
- NO separate GitHubTicketModel table (violates unified triage)
- NO modifying TriageEngine input schema
- NO handling `issue_comment`, `issue_label`, or other event types (Phase 2)
- NO bi-directional sync (GitHub → JiraFlow only)
- NO linked PR processing (separate feature)
- NO new required fields (all GitHub fields must be nullable)

---

## GitHub Issues Webhook Flow Specification

### Event Flow

```
1. GitHub sends webhook with X-GitHub-Event: issues
   └─ POST /api/v1/webhooks/github
      └─ Body contains: action, issue, repository, installation

2. Webhook handler validates signature (same as other GitHub events)
   └─ Uses X-Hub-Signature-256 header
   └─ Dedup via X-GitHub-Delivery header (24h cache)

3. If action == "opened":
   └─ Map repository → organization via installation_id
   └─ Create TicketModel with source_type="github"
   └─ Queue "process_ticket_created" task
   └─ TriageEngine runs and stores results

4. If action == "edited":
   └─ Find existing ticket by (org_id, source_type="github", jira_key)
   └─ Update summary/description
   └─ Queue "process_ticket_created" for re-triage
```

### Repository → Organization Mapping

```python
# Query to find org from incoming webhook
result = await session.execute(
    select(GitHubIntegrationModel).where(
        GitHubIntegrationModel.installation_id == webhook_installation_id,
        GitHubIntegrationModel.is_active == True
    )
)
integration = result.scalar_one_or_none()
if integration:
    org_id = integration.organization_id
```

### Ticket Identifier Format

| Source | jira_key Format | Example |
|--------|-----------------|---------|
| Jira | `PROJECT-123` | `TEST-456` |
| GitHub | `repo#number` | `webapp#42` |

### TicketModel Mapping

| GitHub Issue Field | TicketModel Field |
|--------------------|-------------------|
| `repository.name + "#" + issue.number` | `jira_key` |
| `repository.full_name` | `project_key` |
| `issue.title` | `summary` |
| `issue.body` | `description` |
| `"Issue"` | `issue_type` |
| `issue.state` (open/closed) | `status` |
| Based on labels or null | `priority` |
| `"github"` | `source_type` |
| `issue.number` | `github_issue_number` |
| `repository.full_name` | `github_repo` |

---

## Verification Strategy

### Test Decision
- **Infrastructure exists**: YES (pytest)
- **User wants tests**: YES (TDD)
- **Framework**: pytest with async support

### TDD Workflow
Each TODO follows RED-GREEN-REFACTOR:
1. **RED**: Write failing test first
2. **GREEN**: Implement minimum code to pass
3. **REFACTOR**: Clean up while keeping green

---

## Task Flow

```
[Phase 1: Database Migration]
     ↓
[Phase 2: Webhook Handler - Opened]
     ↓
[Phase 3: Webhook Handler - Edited + Re-triage]
     ↓
[Phase 4: Edge Cases & Error Handling]
     ↓
[Phase 5: Integration Tests]
```

**Task Summary:**
- Phase 1: 2 tasks (1.1, 1.2) - Database migration
- Phase 2: 4 tasks (2.1-2.4) - Handle opened event
- Phase 3: 2 tasks (3.1-3.2) - Handle edited event with re-triage
- Phase 4: 2 tasks (4.1-4.2) - Edge cases
- Phase 5: 2 tasks (5.1-5.2) - Integration tests
- **Total: 12 tasks**

---

## TODOs

### Phase 1: Database Migration

- [ ] 1.1. Write migration test for new TicketModel fields

  **What to do**:
  - Create test file `tests/migrations/test_github_fields.py`
  - Test that migration adds `source_type`, `github_issue_number`, `github_repo` columns
  - Test that existing data gets `source_type="jira"` default
  - Test that new unique constraint `(org_id, source_type, jira_key)` works

  **Must NOT do**:
  - Make any new fields required (nullable)
  - Remove existing unique constraint before adding new one

  **Parallelizable**: NO (first task)

  **References**:
  - `src/jiraflow/core/models.py:317-372` - TicketModel current schema
  - `alembic/versions/` - Existing migration patterns
  - `tests/migrations/` - If exists, follow patterns

  **Acceptance Criteria**:
  - [ ] Test file created: `tests/migrations/test_github_fields.py`
  - [ ] Test checks for new columns existence
  - [ ] `pytest tests/migrations/test_github_fields.py` → FAIL (RED)

  **Commit**: YES
  - Message: `test(db): add failing test for GitHub fields migration`
  - Files: `tests/migrations/test_github_fields.py`

---

- [ ] 1.2. Create Alembic migration for GitHub fields

  **What to do**:
  - Create migration `alembic revision -m "add_github_issue_fields"`
  - Add columns:
    ```python
    op.add_column('tickets', sa.Column('source_type', sa.String(20), nullable=False, server_default='jira'))
    op.add_column('tickets', sa.Column('github_issue_number', sa.Integer(), nullable=True))
    op.add_column('tickets', sa.Column('github_repo', sa.String(255), nullable=True))
    ```
  - Drop old constraint, add new:
    ```python
    op.drop_constraint('uq_org_jira_key', 'tickets')
    op.create_unique_constraint('uq_org_source_key', 'tickets', ['organization_id', 'source_type', 'jira_key'])
    ```
  - Update TicketModel in models.py with new fields

  **Must NOT do**:
  - Rename jira_key column
  - Make github fields required

  **Parallelizable**: NO (depends on 1.1)

  **References**:
  - `src/jiraflow/core/models.py:317-372` - TicketModel
  - `alembic/versions/` - Existing migrations
  - `src/jiraflow/core/models.py:366` - Current unique constraint

  **Acceptance Criteria**:
  - [ ] Migration file created in `alembic/versions/`
  - [ ] TicketModel updated with new fields
  - [ ] `alembic upgrade head` runs without error
  - [ ] `pytest tests/migrations/test_github_fields.py` → PASS
  - [ ] Existing tickets have `source_type="jira"`

  **Commit**: YES
  - Message: `feat(db): add source_type and GitHub fields to TicketModel`
  - Files: `alembic/versions/*_add_github_issue_fields.py`, `src/jiraflow/core/models.py`
  - Pre-commit: `alembic upgrade head && pytest tests/migrations/`

---

### Phase 2: GitHub Issues Webhook Handler - Opened

- [ ] 2.1. Write failing test for issue.opened webhook

  **What to do**:
  - Add test to `tests/api/test_webhooks.py`
  - Test GitHub webhook with `X-GitHub-Event: issues`, action: "opened"
  - Mock signature verification
  - Verify returns 200 with {"status": "processed"}
  - Verify TicketModel created with correct fields

  **Must NOT do**:
  - Test other event types yet
  - Hit real GitHub API

  **Parallelizable**: NO (depends on 1.2)

  **References**:
  - `tests/api/test_webhooks.py` - Existing webhook tests
  - `src/jiraflow/api/routes/webhooks.py:469-541` - Current GitHub handler

  **Acceptance Criteria**:
  - [ ] Test added to `tests/api/test_webhooks.py`
  - [ ] Test sends valid issue.opened payload
  - [ ] `pytest tests/api/test_webhooks.py -k github_issue_opened` → FAIL (RED)

  **Commit**: YES
  - Message: `test(webhooks): add failing test for GitHub issue.opened`
  - Files: `tests/api/test_webhooks.py`

---

- [ ] 2.2. Implement _handle_github_issue_opened handler

  **What to do**:
  - Add helper `_get_github_org_from_installation(session, installation_id)`:
    ```python
    result = await session.execute(
        select(GitHubIntegrationModel).where(
            GitHubIntegrationModel.installation_id == installation_id,
            GitHubIntegrationModel.is_active == True
        )
    )
    integration = result.scalar_one_or_none()
    return integration.organization_id if integration else None
    ```
  - Add handler `_handle_github_issue_opened(session, org_id, payload)`:
    - Extract issue data from payload
    - Check for duplicate (org_id, source_type="github", jira_key=f"{repo}#{number}")
    - Create TicketModel with source_type="github"
    - Queue "process_ticket_created" task
    - Return {"status": "success", "ticket_id": str(ticket.id)}

  **Must NOT do**:
  - Modify existing handlers
  - Create new worker task

  **Parallelizable**: NO (depends on 2.1)

  **References**:
  - `src/jiraflow/api/routes/webhooks.py:92-148` - `_handle_jira_issue_created` pattern
  - `src/jiraflow/api/routes/webhooks.py:66-89` - `_get_jira_org_and_integration` pattern
  - `src/jiraflow/core/models.py:279-314` - GitHubIntegrationModel

  **Acceptance Criteria**:
  - [ ] `_get_github_org_from_installation` helper added
  - [ ] `_handle_github_issue_opened` handler added
  - [ ] TicketModel created with source_type="github"
  - [ ] jira_key populated as `repo#number` format
  - [ ] `pytest tests/api/test_webhooks.py -k github_issue_opened` → PASS

  **Commit**: YES
  - Message: `feat(webhooks): add GitHub issue.opened handler`
  - Files: `src/jiraflow/api/routes/webhooks.py`

---

- [ ] 2.3. Route issues event to handler in webhook endpoint

  **What to do**:
  - In `handle_github_webhook` (line 534-541), add:
    ```python
    elif x_github_event == "issues":
        action = payload.get("action")
        if action == "opened":
            installation_id = payload.get("installation", {}).get("id")
            org_id = await _get_github_org_from_installation(session, installation_id)
            if not org_id:
                return {"status": "ignored", "reason": "no_integration"}
            return await _handle_github_issue_opened(session, org_id, payload)
    ```
  - Add `session: AsyncSession = Depends(get_session)` to function signature

  **Must NOT do**:
  - Break existing event handlers

  **Parallelizable**: NO (depends on 2.2)

  **References**:
  - `src/jiraflow/api/routes/webhooks.py:469-541` - Current handler
  - `src/jiraflow/api/routes/webhooks.py:534-540` - Event routing

  **Acceptance Criteria**:
  - [ ] `issues` event routed to handler
  - [ ] Session injected for database access
  - [ ] Existing events still work
  - [ ] All webhook tests pass

  **Commit**: YES
  - Message: `feat(webhooks): route GitHub issues event to handler`
  - Files: `src/jiraflow/api/routes/webhooks.py`
  - Pre-commit: `pytest tests/api/test_webhooks.py`

---

- [ ] 2.4. Write test verifying triage runs on new GitHub issue

  **What to do**:
  - Add integration test that verifies:
    1. GitHub issue.opened webhook received
    2. TicketModel created
    3. `process_ticket_created` job queued
    4. (Mock) TriageEngine called with correct ticket
  - Use existing worker test patterns

  **Must NOT do**:
  - Actually call Claude API (mock TriageEngine)

  **Parallelizable**: NO (depends on 2.3)

  **References**:
  - `tests/worker/test_tasks.py` - Worker task test patterns
  - `src/jiraflow/worker/tasks.py:113-190` - process_ticket_created task

  **Acceptance Criteria**:
  - [ ] Test verifies full flow: webhook → ticket → triage queue
  - [ ] TriageEngine mocked
  - [ ] `pytest tests/integrations/test_github.py -k issue_triage` → PASS

  **Commit**: YES
  - Message: `test(github): verify triage runs on new GitHub issue`
  - Files: `tests/integrations/test_github.py`

---

### Phase 3: GitHub Issues Webhook Handler - Edited + Re-triage

- [ ] 3.1. Write failing test for issue.edited webhook with re-triage

  **What to do**:
  - Add test to `tests/api/test_webhooks.py`
  - Create existing ticket for issue first
  - Send issue.edited webhook with changed body
  - Verify ticket description updated
  - Verify `process_ticket_created` queued again (re-triage)

  **Must NOT do**:
  - Test issue.opened again

  **Parallelizable**: NO (depends on 2.4)

  **References**:
  - `tests/api/test_webhooks.py` - Existing patterns
  - `src/jiraflow/api/routes/webhooks.py:189-230` - `_handle_jira_issue_updated` pattern

  **Acceptance Criteria**:
  - [ ] Test sends issue.edited payload
  - [ ] Test verifies ticket updated
  - [ ] Test verifies re-triage queued
  - [ ] `pytest tests/api/test_webhooks.py -k github_issue_edited` → FAIL (RED)

  **Commit**: YES
  - Message: `test(webhooks): add failing test for GitHub issue.edited with re-triage`
  - Files: `tests/api/test_webhooks.py`

---

- [ ] 3.2. Implement _handle_github_issue_edited with re-triage

  **What to do**:
  - Add handler `_handle_github_issue_edited(session, org_id, payload)`:
    - Find existing ticket by (org_id, source_type="github", jira_key)
    - If not found, call `_handle_github_issue_opened` (handle out-of-order)
    - Update ticket fields (summary, description, status)
    - Queue "process_ticket_created" for re-triage
    - Return {"status": "success", "ticket_id": str(ticket.id), "retriaged": True}
  - Add routing in webhook handler for action="edited"

  **Must NOT do**:
  - Skip re-triage (user explicitly requested it)
  - Create new worker task

  **Parallelizable**: NO (depends on 3.1)

  **References**:
  - `src/jiraflow/api/routes/webhooks.py:189-230` - `_handle_jira_issue_updated` pattern
  - `src/jiraflow/worker/tasks.py:113-190` - Reuse same task

  **Acceptance Criteria**:
  - [ ] `_handle_github_issue_edited` handler added
  - [ ] Ticket updated with new content
  - [ ] `process_ticket_created` queued for re-triage
  - [ ] `pytest tests/api/test_webhooks.py -k github_issue_edited` → PASS

  **Commit**: YES
  - Message: `feat(webhooks): add GitHub issue.edited handler with re-triage`
  - Files: `src/jiraflow/api/routes/webhooks.py`
  - Pre-commit: `pytest tests/api/test_webhooks.py`

---

### Phase 4: Edge Cases & Error Handling

- [ ] 4.1. Handle unknown repository (no integration)

  **What to do**:
  - Add test for webhook with unknown installation_id
  - Verify returns {"status": "ignored", "reason": "no_integration"}
  - No TicketModel created
  - Log warning with repository info

  **Must NOT do**:
  - Raise exception (should be graceful)

  **Parallelizable**: YES (with 4.2)

  **References**:
  - `src/jiraflow/api/routes/webhooks.py:307-310` - Jira "no_integration" pattern

  **Acceptance Criteria**:
  - [ ] Test added for unknown installation
  - [ ] Returns correct status
  - [ ] No database changes
  - [ ] `pytest tests/api/test_webhooks.py -k unknown_installation` → PASS

  **Commit**: YES
  - Message: `feat(webhooks): handle unknown GitHub installation gracefully`
  - Files: `src/jiraflow/api/routes/webhooks.py`, `tests/api/test_webhooks.py`

---

- [ ] 4.2. Handle null/oversized issue body

  **What to do**:
  - Add test for issue with null body
  - Add test for issue with >10KB body
  - Null body → empty string for description
  - Oversized body → truncate at 10KB with "[truncated]" suffix
  - Handle title > 500 chars (truncate with ellipsis)

  **Must NOT do**:
  - Reject the issue entirely

  **Parallelizable**: YES (with 4.1)

  **References**:
  - `src/jiraflow/core/models.py:338-339` - Summary/description columns

  **Acceptance Criteria**:
  - [ ] Null body → empty string
  - [ ] >10KB body → truncated
  - [ ] >500 char title → truncated
  - [ ] Tests pass for all edge cases

  **Commit**: YES
  - Message: `feat(webhooks): handle edge cases for GitHub issue content`
  - Files: `src/jiraflow/api/routes/webhooks.py`, `tests/api/test_webhooks.py`

---

### Phase 5: Integration Tests & Backward Compatibility

- [ ] 5.1. Verify all existing Jira webhook tests pass

  **What to do**:
  - Run full webhook test suite
  - Verify no regressions in Jira flow
  - Fix any breaking tests

  **Must NOT do**:
  - Skip tests

  **Parallelizable**: NO (depends on all previous)

  **References**:
  - `tests/api/test_webhooks.py` - All webhook tests

  **Acceptance Criteria**:
  - [ ] All Jira webhook tests pass
  - [ ] All GitHub webhook tests pass
  - [ ] `pytest tests/api/test_webhooks.py` → ALL PASS

  **Commit**: YES (if fixes needed)
  - Message: `fix(webhooks): ensure backward compatibility with Jira flow`

---

- [ ] 5.2. Add end-to-end integration test

  **What to do**:
  - Create comprehensive test:
    1. Create organization with GitHubIntegrationModel
    2. Send issue.opened webhook
    3. Verify TicketModel created with source_type="github"
    4. Mock TriageEngine, verify called
    5. Verify triage results stored
    6. Send issue.edited webhook
    7. Verify re-triage occurred
  - Document test as example flow

  **Must NOT do**:
  - Call real GitHub API
  - Call real Claude API

  **Parallelizable**: NO (final task)

  **References**:
  - Existing integration test patterns in `tests/integrations/`

  **Acceptance Criteria**:
  - [ ] E2E test covers full flow
  - [ ] Both opened and edited events tested
  - [ ] `pytest tests/integrations/test_github.py -k e2e` → PASS

  **Commit**: YES
  - Message: `test(github): add end-to-end integration test for issue flow`
  - Files: `tests/integrations/test_github.py`
  - Pre-commit: `pytest tests/`

---

## Commit Strategy

| After Task | Message | Files | Verification |
|------------|---------|-------|--------------|
| 1.1 | `test(db): add failing test for GitHub fields migration` | tests/migrations/* | pytest (FAIL expected) |
| 1.2 | `feat(db): add source_type and GitHub fields to TicketModel` | alembic/*, models.py | alembic upgrade head |
| 2.1 | `test(webhooks): add failing test for GitHub issue.opened` | tests/api/* | pytest (FAIL expected) |
| 2.2 | `feat(webhooks): add GitHub issue.opened handler` | webhooks.py | pytest |
| 2.3 | `feat(webhooks): route GitHub issues event to handler` | webhooks.py | pytest |
| 2.4 | `test(github): verify triage runs on new GitHub issue` | tests/integrations/* | pytest |
| 3.1 | `test(webhooks): add failing test for GitHub issue.edited` | tests/api/* | pytest (FAIL expected) |
| 3.2 | `feat(webhooks): add GitHub issue.edited handler with re-triage` | webhooks.py | pytest |
| 4.1 | `feat(webhooks): handle unknown GitHub installation` | webhooks.py, tests/* | pytest |
| 4.2 | `feat(webhooks): handle edge cases for GitHub issue content` | webhooks.py, tests/* | pytest |
| 5.1 | `fix(webhooks): ensure backward compatibility` (if needed) | various | pytest |
| 5.2 | `test(github): add end-to-end integration test` | tests/integrations/* | pytest |

---

## Success Criteria

### Verification Commands
```bash
# Run all tests
pytest tests/

# Run specific GitHub tests
pytest tests/api/test_webhooks.py -k github
pytest tests/integrations/test_github.py

# Verify migration
alembic upgrade head
alembic current

# Check existing Jira flow still works
pytest tests/api/test_webhooks.py -k jira
```

### Final Checklist
- [ ] All "Must Have" present
- [ ] All "Must NOT Have" absent
- [ ] All tests pass
- [ ] Migration runs without error
- [ ] Backward compatibility verified
- [ ] GitHub App permissions updated (USER ACTION)
