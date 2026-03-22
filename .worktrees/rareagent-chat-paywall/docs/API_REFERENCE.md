# JiraFlow API Reference

**Version**: 1.0.0  
**Base URL**: `https://api.jiraflow.io/api/v1`  
**Authentication**: Bearer Token (JWT) or API Key

---

## Table of Contents

1. [Authentication](#authentication)
2. [Webhooks](#webhooks)
3. [Triage](#triage)
4. [Tickets](#tickets)
5. [Agent](#agent)
6. [Billing](#billing)
7. [Organizations](#organizations)
8. [Integrations](#integrations)
9. [Health & Status](#health--status)
10. [Error Handling](#error-handling)
11. [Rate Limits](#rate-limits)
12. [OpenAPI Schema](#openapi-schema)

---

## Authentication

JiraFlow supports two authentication methods:

### Bearer Token (JWT)

```http
Authorization: Bearer <your-jwt-token>
```

Tokens are obtained via OAuth 2.0 flow or SSO integration.

### API Key

```http
X-API-Key: <your-api-key>
```

API keys are generated in the dashboard under Settings → API Keys.

### Scopes

| Scope | Description |
|-------|-------------|
| `read:tickets` | Read ticket data |
| `write:tickets` | Create/update tickets |
| `read:triage` | View triage decisions |
| `write:triage` | Configure triage rules |
| `read:billing` | View billing information |
| `write:billing` | Manage subscriptions |
| `admin` | Full administrative access |

---

## Webhooks

### Receive Jira Webhook

Process incoming Jira webhook events.

```http
POST /webhooks/jira
Content-Type: application/json
X-Atlassian-Webhook-Signature: <hmac-signature>
```

**Request Body**:
```json
{
  "webhookEvent": "jira:issue_created",
  "timestamp": 1705312200000,
  "issue": {
    "key": "PROJ-123",
    "id": "10001",
    "fields": {
      "summary": "Bug in login flow",
      "description": "Users cannot login...",
      "issuetype": {"name": "Bug"},
      "priority": {"name": "High"},
      "labels": ["backend", "auth"],
      "project": {"key": "PROJ"}
    }
  },
  "user": {
    "name": "developer",
    "emailAddress": "dev@example.com"
  }
}
```

**Response** (200 OK):
```json
{
  "received": true,
  "event_id": "evt_abc123",
  "processing_status": "queued"
}
```

### Receive GitHub Webhook

Process incoming GitHub webhook events.

```http
POST /webhooks/github
Content-Type: application/json
X-Hub-Signature-256: sha256=<signature>
```

---

## Triage

### Triage a Ticket

Analyze a ticket and return triage decision.

```http
POST /triage
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body**:
```json
{
  "ticket_id": "PROJ-123",
  "summary": "Fix authentication bug",
  "description": "Users getting 401 errors on login",
  "issue_type": "Bug",
  "priority": "High",
  "labels": ["backend", "auth"],
  "metadata": {
    "reporter": "user@example.com",
    "created": "2024-01-15T10:30:00Z"
  }
}
```

**Response** (200 OK):
```json
{
  "ticket_id": "PROJ-123",
  "action": "automate",
  "confidence": 0.87,
  "reasons": [
    {
      "rule": "complexity_low",
      "score": 0.3,
      "description": "Issue appears to be a straightforward fix"
    },
    {
      "rule": "clear_description",
      "score": 0.25,
      "description": "Description clearly states the problem"
    }
  ],
  "suggested_labels": ["automated", "backend"],
  "estimated_effort_hours": 2.0,
  "similar_tickets": [
    {"key": "PROJ-98", "similarity": 0.82}
  ]
}
```

### Batch Triage

Triage multiple tickets in a single request.

```http
POST /triage/batch
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body**:
```json
{
  "tickets": [
    {
      "ticket_id": "PROJ-123",
      "summary": "Fix bug",
      "description": "..."
    },
    {
      "ticket_id": "PROJ-124",
      "summary": "Add feature",
      "description": "..."
    }
  ]
}
```

**Response** (200 OK):
```json
{
  "results": [
    {"ticket_id": "PROJ-123", "action": "automate", "confidence": 0.85},
    {"ticket_id": "PROJ-124", "action": "review", "confidence": 0.62}
  ],
  "processed": 2,
  "processing_time_ms": 450
}
```

### Get Triage Rules

```http
GET /triage/rules
Authorization: Bearer <token>
```

**Response** (200 OK):
```json
{
  "rules": [
    {
      "id": "rule_001",
      "name": "Low Complexity",
      "type": "keyword",
      "config": {
        "keywords": ["typo", "rename", "update text"],
        "score_boost": 0.2
      },
      "enabled": true
    }
  ]
}
```

### Create/Update Triage Rule

```http
POST /triage/rules
PUT /triage/rules/{rule_id}
Authorization: Bearer <token>
Content-Type: application/json
```

---

## Tickets

### List Tickets

```http
GET /tickets
Authorization: Bearer <token>
```

**Query Parameters**:
| Parameter | Type | Description |
|-----------|------|-------------|
| `status` | string | Filter by status (open, in_progress, closed) |
| `priority` | string | Filter by priority |
| `label` | string | Filter by label (repeatable) |
| `assigned` | boolean | Filter assigned/unassigned |
| `page` | integer | Page number (default: 1) |
| `limit` | integer | Items per page (default: 20, max: 100) |

**Response** (200 OK):
```json
{
  "tickets": [
    {
      "id": "PROJ-123",
      "summary": "Fix login bug",
      "status": "open",
      "priority": "high",
      "labels": ["backend"],
      "triage_status": "automated",
      "created_at": "2024-01-15T10:30:00Z"
    }
  ],
  "pagination": {
    "page": 1,
    "limit": 20,
    "total": 156,
    "pages": 8
  }
}
```

### Get Ticket

```http
GET /tickets/{ticket_id}
Authorization: Bearer <token>
```

**Response** (200 OK):
```json
{
  "id": "PROJ-123",
  "summary": "Fix login bug",
  "description": "Users cannot login...",
  "status": "in_progress",
  "priority": "high",
  "labels": ["backend", "automated"],
  "triage_decision": {
    "action": "automate",
    "confidence": 0.87,
    "decided_at": "2024-01-15T10:31:00Z"
  },
  "agent_run": {
    "status": "completed",
    "pr_url": "https://github.com/org/repo/pull/42",
    "started_at": "2024-01-15T10:32:00Z",
    "completed_at": "2024-01-15T10:35:00Z"
  },
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:35:00Z"
}
```

---

## Agent

### Dispatch Agent

Trigger the AI agent to work on a ticket.

```http
POST /agent/dispatch
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body**:
```json
{
  "ticket_id": "PROJ-123",
  "options": {
    "create_pr": true,
    "auto_merge": false,
    "notify_on_complete": true
  }
}
```

**Response** (202 Accepted):
```json
{
  "run_id": "run_abc123",
  "ticket_id": "PROJ-123",
  "status": "queued",
  "estimated_completion": "2024-01-15T10:45:00Z"
}
```

### Get Agent Run Status

```http
GET /agent/runs/{run_id}
Authorization: Bearer <token>
```

**Response** (200 OK):
```json
{
  "run_id": "run_abc123",
  "ticket_id": "PROJ-123",
  "status": "completed",
  "started_at": "2024-01-15T10:32:00Z",
  "completed_at": "2024-01-15T10:35:00Z",
  "steps": [
    {"name": "analyze", "status": "completed", "duration_ms": 1200},
    {"name": "generate_code", "status": "completed", "duration_ms": 45000},
    {"name": "create_pr", "status": "completed", "duration_ms": 3500}
  ],
  "result": {
    "pr_url": "https://github.com/org/repo/pull/42",
    "branch": "fix/PROJ-123-login-bug",
    "files_modified": 3,
    "lines_changed": 47
  }
}
```

### List Agent Runs

```http
GET /agent/runs
Authorization: Bearer <token>
```

**Query Parameters**:
| Parameter | Type | Description |
|-----------|------|-------------|
| `status` | string | Filter by status |
| `ticket_id` | string | Filter by ticket |
| `since` | datetime | Runs since timestamp |

---

## Billing

### Get Plans

```http
GET /billing/plans
```

**Response** (200 OK):
```json
{
  "plans": [
    {
      "id": "free",
      "name": "Free",
      "price_monthly": 0,
      "price_annual": 0,
      "limits": {
        "tickets_per_month": 50,
        "agent_minutes": 60,
        "repositories": 1,
        "seats": 1
      },
      "features": ["basic_triage", "email_support"]
    },
    {
      "id": "starter",
      "name": "Starter",
      "price_monthly": 4900,
      "price_annual": 47040,
      "limits": {
        "tickets_per_month": 500,
        "agent_minutes": 600,
        "repositories": 5,
        "seats": 5
      },
      "features": ["advanced_triage", "priority_support", "custom_rules"]
    },
    {
      "id": "professional",
      "name": "Professional",
      "price_monthly": 14900,
      "price_annual": 143040,
      "is_popular": true,
      "limits": {
        "tickets_per_month": 2000,
        "agent_minutes": 3000,
        "repositories": 20,
        "seats": 20
      },
      "features": ["sso", "audit_logs", "api_access", "integrations"]
    },
    {
      "id": "enterprise",
      "name": "Enterprise",
      "price_monthly": -1,
      "limits": {
        "tickets_per_month": -1,
        "agent_minutes": -1,
        "repositories": -1,
        "seats": -1
      },
      "features": ["self_hosted", "custom_ai", "sla", "dedicated_support"]
    }
  ]
}
```

### Get Subscription

```http
GET /billing/subscription
Authorization: Bearer <token>
```

**Response** (200 OK):
```json
{
  "id": "sub_abc123",
  "plan_type": "professional",
  "plan_name": "Professional",
  "billing_interval": "monthly",
  "status": "active",
  "quantity": 10,
  "current_period_start": "2024-01-01T00:00:00Z",
  "current_period_end": "2024-02-01T00:00:00Z",
  "cancel_at_period_end": false
}
```

### Create Checkout Session

```http
POST /billing/checkout
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body**:
```json
{
  "plan_type": "professional",
  "billing_interval": "monthly",
  "quantity": 10,
  "success_url": "https://app.jiraflow.io/billing/success",
  "cancel_url": "https://app.jiraflow.io/billing/cancel"
}
```

**Response** (200 OK):
```json
{
  "checkout_url": "https://checkout.stripe.com/c/pay/cs_..."
}
```

### Get Usage

```http
GET /billing/usage
Authorization: Bearer <token>
```

**Response** (200 OK):
```json
{
  "period_start": "2024-01-01T00:00:00Z",
  "period_end": "2024-01-31T23:59:59Z",
  "tickets_processed": 847,
  "tickets_limit": 2000,
  "tickets_percent": 42.4,
  "agent_minutes_used": 1234.5,
  "agent_minutes_limit": 3000,
  "agent_minutes_percent": 41.2,
  "api_calls": 15234,
  "api_calls_limit": 100000,
  "api_calls_percent": 15.2
}
```

### List Invoices

```http
GET /billing/invoices
Authorization: Bearer <token>
```

---

## Organizations

### Get Organization

```http
GET /organizations/current
Authorization: Bearer <token>
```

**Response** (200 OK):
```json
{
  "id": "org_abc123",
  "name": "Acme Corp",
  "slug": "acme-corp",
  "plan": "professional",
  "seats_used": 8,
  "seats_total": 10,
  "created_at": "2023-06-15T10:00:00Z",
  "settings": {
    "default_repository": "acme/main-app",
    "auto_triage": true,
    "auto_assign": false
  }
}
```

### Update Organization Settings

```http
PATCH /organizations/current/settings
Authorization: Bearer <token>
Content-Type: application/json
```

---

## Integrations

### List Integrations

```http
GET /integrations
Authorization: Bearer <token>
```

**Response** (200 OK):
```json
{
  "integrations": [
    {
      "id": "int_jira",
      "type": "jira",
      "name": "Jira Cloud",
      "status": "connected",
      "connected_at": "2024-01-01T10:00:00Z",
      "config": {
        "base_url": "https://acme.atlassian.net",
        "projects": ["PROJ", "DEV"]
      }
    },
    {
      "id": "int_github",
      "type": "github",
      "name": "GitHub",
      "status": "connected",
      "connected_at": "2024-01-01T10:05:00Z",
      "config": {
        "repositories": ["acme/main-app", "acme/api"]
      }
    }
  ]
}
```

### Connect Integration

```http
POST /integrations/{type}/connect
Authorization: Bearer <token>
```

### Disconnect Integration

```http
DELETE /integrations/{integration_id}
Authorization: Bearer <token>
```

---

## Health & Status

### Health Check (Liveness)

```http
GET /health
```

**Response** (200 OK):
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "environment": "production",
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### Readiness Check

```http
GET /ready
```

**Response** (200 OK):
```json
{
  "status": "ready",
  "checks": {
    "database": "healthy",
    "redis": "healthy",
    "jira": "healthy",
    "github": "healthy"
  }
}
```

### Detailed Status

```http
GET /status
```

**Response** (200 OK):
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "instance_id": "i-abc123",
  "timestamp": "2024-01-15T10:30:00Z",
  "checks": {
    "database": {
      "status": "healthy",
      "latency_ms": 2.5,
      "details": {"pool_size": 10, "active": 3}
    },
    "redis": {
      "status": "healthy",
      "latency_ms": 0.8,
      "details": {"memory_used_mb": 128}
    }
  }
}
```

### Metrics

```http
GET /metrics
```

Returns Prometheus-format metrics.

---

## Error Handling

### Error Response Format

All errors follow this format:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Invalid request body",
    "details": [
      {"field": "ticket_id", "message": "Required field missing"}
    ],
    "request_id": "req_abc123"
  }
}
```

### Error Codes

| HTTP Status | Code | Description |
|-------------|------|-------------|
| 400 | `bad_request` | Invalid request format |
| 400 | `validation_error` | Request validation failed |
| 401 | `unauthorized` | Missing or invalid authentication |
| 403 | `forbidden` | Insufficient permissions |
| 404 | `not_found` | Resource not found |
| 409 | `conflict` | Resource conflict |
| 422 | `unprocessable_entity` | Request understood but cannot process |
| 429 | `usage_limit_exceeded` | Plan usage limit exceeded |
| 429 | `rate_limited` | Too many requests |
| 500 | `internal_error` | Server error |
| 502 | `upstream_error` | External service error |
| 503 | `service_unavailable` | Service temporarily unavailable |

### Usage Limit Exceeded (429)

When plan limits are exceeded:

```json
{
  "error": "usage_limit_exceeded",
  "message": "Usage limit exceeded for tickets",
  "usage_type": "tickets",
  "current_usage": 2000,
  "limit": 2000,
  "upgrade_url": "/billing/plans"
}
```

Headers:
```http
Retry-After: 3600
X-RateLimit-Limit: 2000
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1705363200
```

---

## Rate Limits

### Default Limits

| Plan | Requests/minute | Requests/hour |
|------|-----------------|---------------|
| Free | 60 | 1,000 |
| Starter | 120 | 5,000 |
| Professional | 300 | 20,000 |
| Enterprise | Custom | Custom |

### Rate Limit Headers

All responses include:

```http
X-RateLimit-Limit: 300
X-RateLimit-Remaining: 295
X-RateLimit-Reset: 1705312260
```

### Rate Limit Exceeded (429)

```json
{
  "error": "rate_limited",
  "message": "Too many requests",
  "retry_after": 30
}
```

---

## OpenAPI Schema

The complete OpenAPI 3.0 specification is available at:

- **JSON**: `GET /openapi.json`
- **YAML**: `GET /openapi.yaml`
- **Interactive Docs**: `GET /docs` (Swagger UI)
- **ReDoc**: `GET /redoc`

### Example OpenAPI Snippet

```yaml
openapi: 3.0.3
info:
  title: JiraFlow API
  version: 1.0.0
  description: AI-powered Jira ticket triage and automation

servers:
  - url: https://api.jiraflow.io/api/v1
    description: Production

paths:
  /triage:
    post:
      summary: Triage a ticket
      operationId: triageTicket
      tags:
        - Triage
      security:
        - bearerAuth: []
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/TriageRequest'
      responses:
        '200':
          description: Triage decision
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/TriageDecision'
        '429':
          description: Usage limit exceeded
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/UsageLimitError'

components:
  securitySchemes:
    bearerAuth:
      type: http
      scheme: bearer
      bearerFormat: JWT
    apiKeyAuth:
      type: apiKey
      in: header
      name: X-API-Key

  schemas:
    TriageRequest:
      type: object
      required:
        - ticket_id
        - summary
      properties:
        ticket_id:
          type: string
          example: "PROJ-123"
        summary:
          type: string
          example: "Fix login bug"
        description:
          type: string
        issue_type:
          type: string
          example: "Bug"
        priority:
          type: string
          example: "High"
        labels:
          type: array
          items:
            type: string

    TriageDecision:
      type: object
      properties:
        ticket_id:
          type: string
        action:
          type: string
          enum: [automate, review, escalate, defer]
        confidence:
          type: number
          format: float
          minimum: 0
          maximum: 1
        reasons:
          type: array
          items:
            $ref: '#/components/schemas/TriageReason'
        suggested_labels:
          type: array
          items:
            type: string
        estimated_effort_hours:
          type: number

    TriageReason:
      type: object
      properties:
        rule:
          type: string
        score:
          type: number
        description:
          type: string

    UsageLimitError:
      type: object
      properties:
        error:
          type: string
          example: "usage_limit_exceeded"
        message:
          type: string
        usage_type:
          type: string
        current_usage:
          type: integer
        limit:
          type: integer
        upgrade_url:
          type: string
```

---

## SDKs

Official SDKs are available:

- **Python**: `pip install jiraflow`
- **JavaScript/TypeScript**: `npm install @jiraflow/sdk`
- **Go**: `go get github.com/jiraflow/jiraflow-go`

### Python Example

```python
from jiraflow import JiraFlowClient

client = JiraFlowClient(api_key="your-api-key")

# Triage a ticket
decision = client.triage.create(
    ticket_id="PROJ-123",
    summary="Fix login bug",
    description="Users cannot login...",
)

print(f"Action: {decision.action}, Confidence: {decision.confidence}")

# Dispatch agent
run = client.agent.dispatch(ticket_id="PROJ-123")
print(f"Run ID: {run.run_id}, Status: {run.status}")
```

---

## Changelog

### v1.0.0 (2024-01-15)

- Initial release
- Triage API with configurable rules
- Agent automation with PR generation
- Jira and GitHub integrations
- Billing and subscription management
- Health and monitoring endpoints

---

## Support

- **Documentation**: https://docs.jiraflow.io
- **Status Page**: https://status.jiraflow.io
- **Email**: support@jiraflow.io
- **Discord**: https://discord.gg/jiraflow
