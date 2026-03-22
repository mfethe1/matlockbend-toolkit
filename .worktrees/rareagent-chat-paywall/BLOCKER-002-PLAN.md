# Plan: Complete End-to-End Automation Pipeline (BLOCKER-002)

## Goal

Implement the complete automation pipeline from Jira webhook receipt to PR creation, enabling autonomous ticket processing with AI agents.

## Acceptance Criteria

- [ ] Jira webhook creates/updates tickets in database
- [ ] High-scoring tickets automatically trigger triage
- [ ] Triage results stored and dispatch queued
- [ ] Agent executes with ticket context
- [ ] Agent creates PR with code changes
- [ ] GitHub webhook events update task status
- [ ] Full E2E test: Jira issue → Triage → Agent → PR passes
- [ ] Error handling and retries implemented

## Steps

### Phase 1: Webhook Processing (3 small tasks)

#### Step 1: Implement Jira webhook handler - issue:created event
**Test**: Webhook creates ticket record in database
**Implementation**: Parse webhook, create Ticket model, save to DB
**Done when**: POST /api/v1/webhooks/jira creates ticket in database

#### Step 2: Implement Jira webhook handler - issue:updated event
**Test**: Webhook updates existing ticket
**Implementation**: Find ticket by jira_key, update fields
**Done when**: Updates reflected in database

#### Step 3: Queue triage task on ticket creation
**Test**: Ticket creation triggers triage task in ARQ queue
**Implementation**: Enqueue process_ticket_created task
**Done when**: Task appears in ARQ queue

### Phase 2: Worker Task Handlers (4 small tasks)

#### Step 4: Implement process_ticket_created worker
**Test**: Worker fetches ticket and calls triage engine
**Implementation**: Fetch ticket, call triage, save result
**Done when**: Triage result stored in database

#### Step 5: Queue agent task for high-scoring tickets
**Test**: Score >= 75 triggers agent task
**Implementation**: Check score, enqueue run_autonomous_agent
**Done when**: High-score tickets queue agent runs

#### Step 6: Implement run_autonomous_agent worker
**Test**: Worker executes agent with ticket context
**Implementation**: Initialize agent, run with context, store results
**Done when**: Agent results stored in database

#### Step 7: Implement create_pull_request worker
**Test**: Worker creates PR with agent changes
**Implementation**: Format PR description, call GitHub API, link to ticket
**Done when**: PR created and URL stored

### Phase 3: GitHub Integration (2 small tasks)

#### Step 8: Implement GitHub webhook - PR events
**Test**: PR events update task status
**Implementation**: Parse PR webhook, update agent_tasks
**Done when**: Task status reflects PR state

#### Step 9: Update Jira ticket with PR link
**Test**: PR creation updates Jira ticket
**Implementation**: Add comment to Jira with PR link
**Done when**: Jira ticket shows PR link

### Phase 4: Error Handling (2 small tasks)

#### Step 10: Add retry logic to workers
**Test**: Failed tasks retry with exponential backoff
**Implementation**: Configure ARQ retries, handle transient failures
**Done when**: Tasks retry on failure

#### Step 11: Implement error notification
**Test**: Failed tasks send notification
**Implementation**: Log errors, notify via configured channel
**Done when**: Errors logged and notified

### Phase 5: Testing (1 task)

#### Step 12: End-to-end integration test
**Test**: Complete flow from webhook to PR
**Implementation**: Simulate Jira webhook, verify PR created
**Done when**: E2E test passes consistently
