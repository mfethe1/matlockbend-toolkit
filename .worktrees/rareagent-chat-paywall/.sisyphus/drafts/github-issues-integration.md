# Draft: GitHub Issues Integration into JiraFlow

## Current State Analysis

### What EXISTS (Complete):

**1. Jira Issue Flow (WORKING):**
```
Jira Webhook (issue:created)
    ↓
_handle_jira_issue_created() in webhooks.py
    ↓
Create TicketModel record
    ↓
Queue "process_ticket_created" task
    ↓
TriageEngine analyzes ticket
    ↓
Store triage results (score, recommendation, category, complexity, risk)
```

**2. GitHub OAuth/Installation (WORKING):**
- GitHub App setup guide exists: `docs/GITHUB_APP_SETUP.md`
- Installation callback persists to `GitHubIntegrationModel`
- Repository listing endpoint works
- PR creation endpoint works

**3. GitHub Webhook Handler (PARTIAL):**
- Handles: `installation`, `pull_request`, `check_run`
- **DOES NOT handle**: `issues` event

### What's MISSING:

**1. GitHub Issues Webhook Handler:**
- No `issues` event handling in `webhooks.py`
- Need: `_handle_github_issue_opened()`, `_handle_github_issue_updated()`

**2. Database Schema Changes:**
- `TicketModel` is Jira-specific:
  - Has `jira_key`, `jira_id`, `jira_created_at`, `jira_updated_at`
  - Unique constraint on `(organization_id, jira_key)`
- Need: GitHub-specific fields or source abstraction

**3. Repository-to-Organization Mapping:**
- When GitHub issue webhook arrives, need to determine which org it belongs to
- `GitHubIntegrationModel` has `installation_id` and `repositories` JSON
- Need: Query logic to map repo full_name → organization_id

**4. GitHub App Permissions:**
- Current permissions may not include Issues
- Need to verify/update GitHub App settings

---

## Decisions Made

### 1. Triage Flow
- **Decision**: YES, same flow as Jira
- GitHub issues → TicketModel → TriageEngine → same scoring and automation
- Rationale: Unified experience, reuse existing infrastructure

### 2. Data Model
- **Decision**: Extend existing TicketModel
- Add fields: `source_type`, `github_issue_number`, `github_repo`
- Make `jira_key` nullable (since GitHub issues won't have one)
- Add new unique constraint for GitHub: `(organization_id, github_repo, github_issue_number)`

### 3. Events
- **Decision**: Handle `opened` + `edited` events
- `opened`: Create new TicketModel, queue triage
- `edited`: Update existing TicketModel AND re-triage

### 4. Re-triage Behavior
- **Decision**: YES, re-triage on edit
- Rationale: Description changes may significantly affect automation readiness

### 5. Testing Strategy
- **Decision**: TDD approach
- Write failing tests first, then implement
- Same pattern used for OAuth integration work

## Open Questions

- [x] All questions resolved - ready for plan generation

---

## Research Findings

### TicketModel Schema (current):
```python
jira_key: str (required, nullable=False)
jira_id: str (nullable=True)
project_key: str (required)
summary: str (required)
description: str (nullable)
issue_type: str (required)
status: str (nullable)
priority: str (nullable)
# ... triage fields
# Unique: (organization_id, jira_key)
```

### GitHubIntegrationModel:
```python
organization_id: UUID (FK, unique)
installation_id: int
account_login: str
repositories: list[str]  # JSON - configured repos
is_active: bool
```

### Webhook Handler Pattern (from Jira):
```python
async def _handle_jira_issue_created(session, org_id, issue_data, fields):
    # Check duplicate
    # Create TicketModel
    # session.add(), commit()
    # Queue "process_ticket_created"
```
