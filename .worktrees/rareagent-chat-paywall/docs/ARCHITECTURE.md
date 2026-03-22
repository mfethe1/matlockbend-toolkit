# JiraFlow Agent - Enterprise Architecture

## System Overview

JiraFlow Agent is an autonomous system that monitors Jira tickets, dispatches Claude Code agents to resolve issues, and creates pull requests for developer review.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              JiraFlow Agent                                  │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐                  │
│  │   Jira       │    │   GitHub     │    │   GitLab     │                  │
│  │   Cloud      │    │   API        │    │   API        │                  │
│  └──────┬───────┘    └──────┬───────┘    └──────┬───────┘                  │
│         │                   │                   │                           │
│         ▼                   ▼                   ▼                           │
│  ┌─────────────────────────────────────────────────────────────┐           │
│  │                    Integration Layer                         │           │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │           │
│  │  │ Jira        │  │ GitHub      │  │ GitLab      │         │           │
│  │  │ Connector   │  │ Connector   │  │ Connector   │         │           │
│  │  └─────────────┘  └─────────────┘  └─────────────┘         │           │
│  └─────────────────────────────────────────────────────────────┘           │
│                              │                                              │
│                              ▼                                              │
│  ┌─────────────────────────────────────────────────────────────┐           │
│  │                      Core Services                           │           │
│  │                                                               │           │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │           │
│  │  │ Ticket      │  │ AI Triage   │  │ Agent       │         │           │
│  │  │ Monitor     │  │ Engine      │  │ Dispatcher  │         │           │
│  │  └─────────────┘  └─────────────┘  └─────────────┘         │           │
│  │                                                               │           │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │           │
│  │  │ PR          │  │ Workflow    │  │ Notification│         │           │
│  │  │ Manager     │  │ Engine      │  │ Service     │         │           │
│  │  └─────────────┘  └─────────────┘  └─────────────┘         │           │
│  └─────────────────────────────────────────────────────────────┘           │
│                              │                                              │
│                              ▼                                              │
│  ┌─────────────────────────────────────────────────────────────┐           │
│  │                   Infrastructure Layer                       │           │
│  │                                                               │           │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │           │
│  │  │ PostgreSQL  │  │ Redis       │  │ S3/GCS      │         │           │
│  │  │ (Data)      │  │ (Queue)     │  │ (Artifacts) │         │           │
│  │  └─────────────┘  └─────────────┘  └─────────────┘         │           │
│  └─────────────────────────────────────────────────────────────┘           │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Component Details

### 1. Integration Layer

#### 1.1 Jira Connector
- **Protocol**: REST API + Webhooks
- **Authentication**: OAuth 2.0 (3LO)
- **Features**:
  - Webhook listener for issue events
  - Polling fallback for missed webhooks
  - Issue CRUD operations
  - Comment management
  - Status transitions
  - Custom field access

#### 1.2 GitHub Connector
- **Protocol**: REST API + GraphQL + Webhooks
- **Authentication**: GitHub App (installation tokens)
- **Features**:
  - Repository cloning
  - Branch management
  - PR creation and updates
  - PR review comments
  - Status checks integration
  - Webhook processing

#### 1.3 GitLab Connector
- **Protocol**: REST API + Webhooks
- **Authentication**: OAuth 2.0 / Personal Access Token
- **Features**:
  - Repository access
  - Merge request management
  - Pipeline integration

### 2. Core Services

#### 2.1 Ticket Monitor
```python
class TicketMonitor:
    """
    Monitors Jira for tickets matching automation criteria.

    Strategies:
    - Webhook-driven (primary): Real-time updates
    - Polling (fallback): Every 5 minutes for missed events

    Filters:
    - Project whitelist
    - Issue type (bug, task, story)
    - Labels (e.g., "auto-fix", "ai-ready")
    - Status transitions (e.g., "To Do" → "In Progress")
    """
```

#### 2.2 AI Triage Engine
```python
class TriageEngine:
    """
    Scores tickets for automation readiness.

    Scoring factors:
    - Description clarity (1-10)
    - Acceptance criteria presence (1-10)
    - Code location hints (1-10)
    - Historical similar ticket success rate (1-10)
    - Estimated complexity (1-10)

    Output:
    - Automation score (0-100)
    - Confidence level (low/medium/high)
    - Risk assessment
    - Recommended action (auto/review/manual)
    """
```

#### 2.3 Agent Dispatcher
```python
class AgentDispatcher:
    """
    Dispatches Claude Code agents to work on tickets.

    Workflow:
    1. Clone repository to isolated workspace
    2. Prepare context (ticket, codebase, history)
    3. Launch Claude Code agent with task prompt
    4. Monitor agent execution
    5. Collect artifacts (code changes, logs)
    6. Clean up workspace

    Isolation:
    - Docker containers per execution
    - Resource limits (CPU, memory, time)
    - Network isolation (only allowed endpoints)
    """
```

#### 2.4 PR Manager
```python
class PRManager:
    """
    Manages pull request lifecycle.

    Features:
    - Create PR with structured description
    - Link PR to Jira ticket
    - Request reviewers based on CODEOWNERS
    - Add labels and metadata
    - Monitor CI status
    - Handle merge conflicts
    - Auto-update Jira on merge
    """
```

#### 2.5 Workflow Engine
```python
class WorkflowEngine:
    """
    Orchestrates the end-to-end workflow.

    States:
    - PENDING: Ticket received, awaiting triage
    - TRIAGING: AI analyzing ticket
    - QUEUED: Ready for agent dispatch
    - IN_PROGRESS: Agent working
    - PR_CREATED: Awaiting review
    - REVIEW_APPROVED: Ready to merge
    - MERGED: Complete
    - FAILED: Error state

    Transitions:
    - State machine with retry logic
    - Human-in-loop gates (configurable)
    - Timeout handling
    """
```

### 3. Infrastructure Layer

#### 3.1 Database (PostgreSQL)
```sql
-- Core tables
CREATE TABLE organizations (
    id UUID PRIMARY KEY,
    name VARCHAR(255),
    slug VARCHAR(100) UNIQUE,
    plan VARCHAR(50),
    settings JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE integrations (
    id UUID PRIMARY KEY,
    org_id UUID REFERENCES organizations(id),
    type VARCHAR(50), -- jira, github, gitlab
    config JSONB, -- encrypted credentials
    status VARCHAR(50),
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE tickets (
    id UUID PRIMARY KEY,
    org_id UUID REFERENCES organizations(id),
    external_id VARCHAR(100),
    source VARCHAR(50),
    title TEXT,
    description TEXT,
    triage_score INTEGER,
    status VARCHAR(50),
    metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE agent_runs (
    id UUID PRIMARY KEY,
    ticket_id UUID REFERENCES tickets(id),
    status VARCHAR(50),
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    logs TEXT,
    artifacts JSONB,
    error TEXT
);

CREATE TABLE pull_requests (
    id UUID PRIMARY KEY,
    ticket_id UUID REFERENCES tickets(id),
    external_id VARCHAR(100),
    url TEXT,
    status VARCHAR(50),
    created_at TIMESTAMP DEFAULT NOW()
);
```

#### 3.2 Message Queue (Redis)
- Job queues for async processing
- Rate limiting
- Caching for API responses
- Pub/sub for real-time updates

#### 3.3 Object Storage (S3/GCS)
- Agent execution logs
- Code artifacts
- Audit trail storage

---

## Authentication & Authorization

### 1. User Authentication

```
┌─────────────────────────────────────────────────────┐
│              Authentication Flow                     │
├─────────────────────────────────────────────────────┤
│                                                      │
│   ┌─────────┐    ┌─────────┐    ┌─────────┐        │
│   │ User    │───▶│ Auth    │───▶│ IdP     │        │
│   │ Browser │◀───│ Service │◀───│ (SAML/  │        │
│   └─────────┘    └─────────┘    │  OIDC)  │        │
│                       │         └─────────┘        │
│                       ▼                             │
│               ┌─────────────┐                      │
│               │ JWT Token   │                      │
│               │ (access +   │                      │
│               │  refresh)   │                      │
│               └─────────────┘                      │
│                                                      │
└─────────────────────────────────────────────────────┘
```

**Supported IdPs**:
- Google Workspace
- Okta
- Azure AD
- OneLogin
- Generic SAML 2.0
- Generic OIDC

### 2. Service-to-Service Authentication

- **Jira**: OAuth 2.0 (3-legged)
- **GitHub**: GitHub App (JWT + Installation tokens)
- **GitLab**: OAuth 2.0 / Personal Access Tokens
- **Internal**: mTLS between services

### 3. Authorization Model

```python
# Role-Based Access Control
ROLES = {
    "owner": ["*"],  # Full access
    "admin": ["manage:integrations", "manage:settings", "view:*"],
    "member": ["view:*", "manage:tickets"],
    "viewer": ["view:*"]
}

# Resource-level permissions
PERMISSIONS = {
    "integrations:create",
    "integrations:delete",
    "integrations:update",
    "tickets:assign",
    "tickets:approve",
    "settings:modify",
    "billing:manage"
}
```

---

## AI Triage System

### Scoring Algorithm

```python
def calculate_triage_score(ticket: Ticket) -> TriageResult:
    """
    Multi-factor scoring for automation readiness.
    """
    scores = {}

    # 1. Description Quality (0-25 points)
    scores['description'] = analyze_description_quality(
        ticket.description,
        factors=['length', 'structure', 'code_references', 'steps_to_reproduce']
    )

    # 2. Acceptance Criteria (0-20 points)
    scores['acceptance'] = score_acceptance_criteria(
        ticket.acceptance_criteria,
        factors=['presence', 'testability', 'clarity']
    )

    # 3. Code Localization (0-20 points)
    scores['localization'] = score_code_hints(
        ticket,
        factors=['file_mentions', 'function_mentions', 'stack_traces']
    )

    # 4. Complexity Estimate (0-20 points)
    scores['complexity'] = estimate_complexity(
        ticket,
        factors=['scope', 'dependencies', 'test_requirements']
    )

    # 5. Historical Success (0-15 points)
    scores['history'] = calculate_historical_score(
        ticket,
        similar_tickets=find_similar_tickets(ticket)
    )

    total = sum(scores.values())

    return TriageResult(
        score=total,
        confidence=calculate_confidence(scores),
        recommendation=get_recommendation(total),
        breakdown=scores
    )

def get_recommendation(score: int) -> str:
    if score >= 75:
        return "AUTO"  # Fully autonomous
    elif score >= 50:
        return "REVIEW"  # Auto with human review
    elif score >= 25:
        return "ASSIST"  # AI assists, human leads
    else:
        return "MANUAL"  # Not suitable for automation
```

---

## Security Considerations

### 1. Data Protection
- All credentials encrypted at rest (AES-256)
- TLS 1.3 for all connections
- No source code stored long-term
- Workspace cleanup after execution

### 2. Isolation
- Docker containers for agent execution
- Network policies restricting egress
- Resource quotas per execution
- Timeout enforcement

### 3. Audit Logging
```python
class AuditLog:
    """
    Comprehensive audit trail for compliance.

    Events:
    - Authentication events
    - Authorization decisions
    - Configuration changes
    - Agent executions
    - PR creations
    - Data access
    """

    def log(self, event: AuditEvent):
        # Immutable append-only log
        # Shipped to SIEM for enterprise
        pass
```

### 4. Compliance Roadmap
- [ ] SOC 2 Type I (Q2)
- [ ] SOC 2 Type II (Q4)
- [ ] ISO 27001 (Year 2)
- [ ] GDPR compliance (Launch)
- [ ] HIPAA BAA option (Enterprise)

---

## Deployment Architecture

### Cloud Deployment (Primary)

```
┌─────────────────────────────────────────────────────────────┐
│                    Google Cloud Platform                     │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────────────────────────────────────────────┐       │
│  │              Cloud Run (Managed)                  │       │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐            │       │
│  │  │ API     │ │ Worker  │ │ Agent   │            │       │
│  │  │ Server  │ │ Service │ │ Runner  │            │       │
│  │  └─────────┘ └─────────┘ └─────────┘            │       │
│  └──────────────────────────────────────────────────┘       │
│                          │                                   │
│  ┌──────────────────────────────────────────────────┐       │
│  │              Managed Services                     │       │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐            │       │
│  │  │ Cloud   │ │ Memory  │ │ Cloud   │            │       │
│  │  │ SQL     │ │ Store   │ │ Storage │            │       │
│  │  │ (PG)    │ │ (Redis) │ │ (GCS)   │            │       │
│  │  └─────────┘ └─────────┘ └─────────┘            │       │
│  └──────────────────────────────────────────────────┘       │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### Self-Hosted Deployment (Enterprise)

```yaml
# docker-compose.yml (simplified)
version: '3.8'
services:
  api:
    image: jiraflow/api:latest
    environment:
      - DATABASE_URL=postgres://...
      - REDIS_URL=redis://...
    ports:
      - "8080:8080"

  worker:
    image: jiraflow/worker:latest
    environment:
      - DATABASE_URL=postgres://...
      - REDIS_URL=redis://...

  agent-runner:
    image: jiraflow/agent-runner:latest
    privileged: true  # For Docker-in-Docker
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock

  postgres:
    image: postgres:15
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
```

---

## API Design

### REST API Endpoints

```
# Organizations
POST   /api/v1/organizations
GET    /api/v1/organizations/:id
PATCH  /api/v1/organizations/:id

# Integrations
POST   /api/v1/organizations/:id/integrations
GET    /api/v1/organizations/:id/integrations
DELETE /api/v1/organizations/:id/integrations/:integrationId

# Tickets
GET    /api/v1/tickets
GET    /api/v1/tickets/:id
POST   /api/v1/tickets/:id/triage
POST   /api/v1/tickets/:id/dispatch

# Agent Runs
GET    /api/v1/runs
GET    /api/v1/runs/:id
GET    /api/v1/runs/:id/logs
POST   /api/v1/runs/:id/cancel

# Webhooks
POST   /api/v1/webhooks/jira
POST   /api/v1/webhooks/github
POST   /api/v1/webhooks/gitlab
```

### Webhook Events

```json
// Jira webhook payload
{
  "webhookEvent": "jira:issue_updated",
  "issue": {
    "key": "PROJ-123",
    "fields": {
      "summary": "Fix login button not working",
      "description": "...",
      "status": {"name": "In Progress"},
      "labels": ["auto-fix"]
    }
  }
}
```

---

## Subscription & Billing

### Plan Features

| Feature | Starter | Team | Enterprise |
|---------|---------|------|------------|
| Repositories | 1 | 10 | Unlimited |
| Tickets/month | 50 | 500 | Unlimited |
| VCS Support | GitHub | All | All |
| SSO/SAML | ❌ | ❌ | ✅ |
| Self-hosted | ❌ | ❌ | ✅ |
| Audit logs | ❌ | 30 days | Unlimited |
| SLA | Community | 24h | 4h |
| Price | $99/mo | $299/mo | Custom |

### Usage Metering

```python
class UsageMeter:
    """
    Track usage for billing and limits.
    """

    def record_ticket_processed(self, org_id: str):
        self.increment(f"usage:{org_id}:tickets", 1)

    def record_agent_minutes(self, org_id: str, minutes: float):
        self.increment(f"usage:{org_id}:agent_minutes", minutes)

    def check_limit(self, org_id: str, resource: str) -> bool:
        current = self.get(f"usage:{org_id}:{resource}")
        limit = self.get_plan_limit(org_id, resource)
        return current < limit
```

---

## Development Roadmap

### Phase 1: MVP (Weeks 1-4)
- [x] Project setup
- [ ] Jira OAuth integration
- [ ] GitHub App integration
- [ ] Basic ticket monitoring
- [ ] Claude Code dispatcher
- [ ] PR creation
- [ ] Simple web dashboard

### Phase 2: Intelligence (Weeks 5-8)
- [ ] AI triage engine
- [ ] Complexity scoring
- [ ] Human-in-loop gates
- [ ] Slack notifications
- [ ] GitLab support

### Phase 3: Enterprise (Weeks 9-12)
- [ ] SSO/SAML
- [ ] Audit logging
- [ ] Usage metering
- [ ] Self-hosted option
- [ ] API documentation

### Phase 4: Scale (Weeks 13+)
- [ ] SOC 2 preparation
- [ ] Multi-region deployment
- [ ] Advanced analytics
- [ ] Custom AI models
- [ ] White-label option
