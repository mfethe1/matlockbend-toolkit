# JiraFlow API Reference

Complete API documentation for the JiraFlow Agent REST API.

## Base URL

```
Production: https://api.jiraflow.io/api/v1
Development: http://localhost:8080/api/v1
```

## Authentication

All API endpoints (except public endpoints) require authentication via JWT Bearer token.

### Obtain Token

```http
POST /auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "your-password"
}
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 900
}
```

### Use Token

Include the access token in the Authorization header:

```http
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

### Refresh Token

```http
POST /auth/refresh
Content-Type: application/json

{
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

---

## Endpoints

### Health

#### Health Check

```http
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "version": "0.1.0",
  "timestamp": "2024-01-15T00:00:00Z"
}
```

#### Readiness Check

```http
GET /health/ready
```

**Response:**
```json
{
  "ready": true,
  "checks": {
    "database": "ok",
    "redis": "ok",
    "jira": "ok",
    "github": "ok"
  }
}
```

---

### Authentication

#### Register

```http
POST /auth/register
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "SecureP@ssw0rd123!",
  "name": "John Doe"
}
```

**Response:** `201 Created`
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "user@example.com",
  "name": "John Doe",
  "created_at": "2024-01-15T00:00:00Z"
}
```

#### Login

```http
POST /auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "your-password"
}
```

**Response:**
```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer",
  "expires_in": 900,
  "mfa_required": false
}
```

#### Login with MFA

```http
POST /auth/login/mfa
Content-Type: application/json

{
  "mfa_token": "temp-token-from-login",
  "code": "123456"
}
```

#### Enable MFA

```http
POST /auth/mfa/enable
Authorization: Bearer {token}
```

**Response:**
```json
{
  "secret": "JBSWY3DPEHPK3PXP",
  "qr_code": "data:image/png;base64,...",
  "backup_codes": ["a1b2c3d4", "e5f6g7h8", ...]
}
```

#### Password Reset Request

```http
POST /auth/password/reset
Content-Type: application/json

{
  "email": "user@example.com"
}
```

#### Password Reset Confirm

```http
POST /auth/password/reset/confirm
Content-Type: application/json

{
  "token": "reset-token",
  "new_password": "NewSecureP@ssw0rd123!"
}
```

---

### Organizations

#### List Organizations

```http
GET /organizations
Authorization: Bearer {token}
```

**Response:**
```json
{
  "organizations": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "name": "Acme Corp",
      "slug": "acme-corp",
      "role": "admin",
      "created_at": "2024-01-15T00:00:00Z"
    }
  ]
}
```

#### Create Organization

```http
POST /organizations
Authorization: Bearer {token}
Content-Type: application/json

{
  "name": "Acme Corp",
  "slug": "acme-corp"
}
```

#### Get Organization

```http
GET /organizations/{org_id}
Authorization: Bearer {token}
```

#### Update Organization

```http
PATCH /organizations/{org_id}
Authorization: Bearer {token}
Content-Type: application/json

{
  "name": "Acme Corporation"
}
```

#### Update AI Settings

```http
PATCH /organizations/{org_id}/ai-settings
Authorization: Bearer {token}
Content-Type: application/json

{
  "ai_enabled": true,
  "auto_dispatch_enabled": false,
  "require_approval": true,
  "disabled_projects": ["SENSITIVE-PROJECT"]
}
```

---

### Integrations

#### List Integrations

```http
GET /integrations?org_id={org_id}
Authorization: Bearer {token}
```

**Response:**
```json
[
  {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "type": "jira",
    "status": "connected",
    "display_name": "Jira Cloud",
    "connected_at": "2024-01-15T00:00:00Z"
  }
]
```

#### Get Jira Auth URL

```http
GET /integrations/jira/auth-url?org_id={org_id}&redirect_uri={uri}
Authorization: Bearer {token}
```

**Response:**
```json
{
  "url": "https://auth.atlassian.com/authorize?...",
  "state": "jira:org-id"
}
```

#### Handle Jira Callback

```http
POST /integrations/jira/callback
Authorization: Bearer {token}
Content-Type: application/json

{
  "code": "oauth-code",
  "state": "jira:org-id",
  "redirect_uri": "https://app.example.com/callback"
}
```

#### Get GitHub Install URL

```http
GET /integrations/github/install-url?org_id={org_id}
Authorization: Bearer {token}
```

#### Handle GitHub Callback

```http
POST /integrations/github/callback
Authorization: Bearer {token}
Content-Type: application/json

{
  "installation_id": 12345678
}
```

#### Delete Integration

```http
DELETE /integrations/{integration_id}
Authorization: Bearer {token}
```

---

### Tickets

#### List Tickets

```http
GET /tickets?org_id={org_id}&status={status}&project={project}&page={page}&page_size={size}
Authorization: Bearer {token}
```

**Query Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| org_id | UUID | Required. Organization ID |
| status | string | Filter by status (pending, triaging, queued, etc.) |
| project | string | Filter by Jira project key |
| search | string | Search in title/description |
| page | int | Page number (default: 1) |
| page_size | int | Results per page (default: 25, max: 100) |
| sort_by | string | Sort field (default: updated_at) |
| sort_order | string | asc or desc (default: desc) |

**Response:**
```json
{
  "tickets": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "external_id": "PROJ-123",
      "source": "jira",
      "title": "Fix login button not working",
      "status": "queued",
      "jira_status": "In Progress",
      "priority": "High",
      "labels": ["bug", "frontend"],
      "triage_score": 75,
      "triage_recommendation": "review",
      "created_at": "2024-01-15T00:00:00Z",
      "updated_at": "2024-01-15T00:00:00Z"
    }
  ],
  "total": 150,
  "page": 1,
  "page_size": 25,
  "has_more": true
}
```

#### Get Ticket

```http
GET /tickets/{ticket_id}
Authorization: Bearer {token}
```

**Response:**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "external_id": "PROJ-123",
  "source": "jira",
  "title": "Fix login button not working",
  "description_full": "Full markdown description...",
  "status": "queued",
  "triage_details": {
    "overall_score": 75,
    "recommendation": "review",
    "score_breakdown": [...]
  },
  "comments": [...],
  "history": [...],
  "created_at": "2024-01-15T00:00:00Z"
}
```

#### Sync Ticket

```http
POST /tickets/{ticket_id}/sync
Authorization: Bearer {token}
```

#### Dispatch Ticket

```http
POST /tickets/{ticket_id}/dispatch
Authorization: Bearer {token}
Content-Type: application/json

{
  "force": false,
  "priority": "normal",
  "agent_config": {
    "max_iterations": 10,
    "timeout_minutes": 30
  }
}
```

**Response:**
```json
{
  "run_id": "550e8400-e29b-41d4-a716-446655440000",
  "ticket_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "queued",
  "queued_at": "2024-01-15T00:00:00Z",
  "estimated_start": "2024-01-15T00:05:00Z"
}
```

#### Skip Ticket

```http
POST /tickets/{ticket_id}/skip
Authorization: Bearer {token}
Content-Type: application/json

{
  "reason": "Requires manual database migration"
}
```

#### Approve Changes

```http
POST /tickets/{ticket_id}/approve
Authorization: Bearer {token}
```

#### Reject Changes

```http
POST /tickets/{ticket_id}/reject
Authorization: Bearer {token}
Content-Type: application/json

{
  "reason": "Code changes don't match requirements"
}
```

---

### Triage

#### Analyze Ticket

```http
POST /triage/analyze
Authorization: Bearer {token}
Content-Type: application/json

{
  "ticket_id": "PROJ-123",
  "project_key": "PROJ",
  "title": "Fix NullPointerException in UserService",
  "description": "When calling getUserById with invalid ID...",
  "issue_type": "Bug",
  "priority": "High",
  "labels": ["backend", "critical"],
  "components": ["user-service"]
}
```

**Response:**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "ticket_id": "PROJ-123",
  "overall_score": 75,
  "recommendation": "review",
  "confidence": 0.85,
  "risk_level": "low",
  "category": "bug_fix",
  "complexity": "moderate",
  "problem_summary": "NPE when invalid ID passed to getUserById",
  "automation_ready": true,
  "automation_blockers": [],
  "next_steps": [
    "Add null check in getUserById",
    "Return Optional.empty() for invalid IDs"
  ],
  "questions_for_requester": [],
  "processing_time_ms": 1500,
  "created_at": "2024-01-15T00:00:00Z"
}
```

#### Batch Analyze

```http
POST /triage/analyze/batch
Authorization: Bearer {token}
Content-Type: application/json

{
  "tickets": [
    {"ticket_id": "PROJ-1", "project_key": "PROJ", "title": "...", "description": "..."},
    {"ticket_id": "PROJ-2", "project_key": "PROJ", "title": "...", "description": "..."}
  ]
}
```

**Response:**
```json
{
  "results": [...],
  "total": 2,
  "successful": 2,
  "failed": 0
}
```

#### Get Triage Result

```http
GET /triage/{triage_id}
Authorization: Bearer {token}
```

#### Submit Feedback

```http
POST /triage/{triage_id}/feedback
Authorization: Bearer {token}
Content-Type: application/json

{
  "recommendation_accurate": true,
  "complexity_accurate": false,
  "actual_time_hours": 2.5,
  "comments": "Took longer than expected due to hidden dependencies"
}
```

#### Get Triage Config

```http
GET /triage/config
Authorization: Bearer {token}
```

#### Update Triage Config

```http
PATCH /triage/config
Authorization: Bearer {token}
Content-Type: application/json

{
  "auto_threshold": 80,
  "max_auto_risk": "low",
  "excluded_categories": ["security", "infrastructure"]
}
```

#### Get Triage Stats

```http
GET /triage/stats?days=30
Authorization: Bearer {token}
```

---

### Billing

#### List Plans (Public)

```http
GET /billing/plans
```

**Response:**
```json
[
  {
    "id": "free",
    "name": "Free",
    "description": "Get started with basic features",
    "type": "free",
    "price_monthly": 0,
    "price_annual": 0,
    "is_popular": false,
    "tickets_per_month": 50,
    "repositories": 1,
    "seats_included": 1,
    "sso_enabled": false,
    "audit_logs": false,
    "priority_support": false,
    "self_hosted": false
  },
  ...
]
```

#### Get Subscription

```http
GET /billing/subscription
Authorization: Bearer {token}
```

#### Create Checkout Session

```http
POST /billing/checkout
Authorization: Bearer {token}
Content-Type: application/json

{
  "plan_type": "starter",
  "billing_interval": "monthly",
  "quantity": 1,
  "success_url": "https://app.example.com/billing/success",
  "cancel_url": "https://app.example.com/billing/cancel"
}
```

**Response:**
```json
{
  "checkout_url": "https://checkout.stripe.com/c/pay/cs_..."
}
```

#### Update Subscription

```http
PATCH /billing/subscription
Authorization: Bearer {token}
Content-Type: application/json

{
  "quantity": 10,
  "plan_type": "team"
}
```

#### Cancel Subscription

```http
POST /billing/subscription/cancel?immediately=false
Authorization: Bearer {token}
```

#### Reactivate Subscription

```http
POST /billing/subscription/reactivate
Authorization: Bearer {token}
```

#### Get Usage

```http
GET /billing/usage
Authorization: Bearer {token}
```

**Response:**
```json
{
  "period_start": "2024-01-01T00:00:00Z",
  "period_end": "2024-01-31T23:59:59Z",
  "tickets_processed": 150,
  "tickets_limit": 500,
  "tickets_percent": 30.0,
  "agent_minutes_used": 120.5,
  "agent_minutes_limit": 600,
  "agent_minutes_percent": 20.1,
  "api_calls": 5000,
  "api_calls_limit": 100000,
  "api_calls_percent": 5.0
}
```

#### List Invoices

```http
GET /billing/invoices?limit=10
Authorization: Bearer {token}
```

#### Get Invoice

```http
GET /billing/invoices/{invoice_id}
Authorization: Bearer {token}
```

#### List Payment Methods

```http
GET /billing/payment-methods
Authorization: Bearer {token}
```

#### Add Payment Method

```http
POST /billing/payment-methods?payment_method_id=pm_...&set_default=true
Authorization: Bearer {token}
```

#### Remove Payment Method

```http
DELETE /billing/payment-methods/{payment_method_id}
Authorization: Bearer {token}
```

#### Get Billing Portal URL

```http
GET /billing/portal?return_url=https://app.example.com/billing
Authorization: Bearer {token}
```

**Response:**
```json
{
  "portal_url": "https://billing.stripe.com/session/..."
}
```

---

### Webhooks

#### Jira Webhook

```http
POST /webhooks/jira
X-Hub-Signature-256: sha256=...
X-Atlassian-Webhook-Identifier: webhook-id

{
  "webhookEvent": "jira:issue_created",
  "issue": {...}
}
```

#### GitHub Webhook

```http
POST /webhooks/github
X-GitHub-Event: pull_request
X-Hub-Signature-256: sha256=...
X-GitHub-Delivery: delivery-id

{
  "action": "opened",
  "pull_request": {...}
}
```

#### Stripe Webhook

```http
POST /webhooks/stripe
Stripe-Signature: t=...,v1=...

{
  "type": "customer.subscription.created",
  "data": {...}
}
```

#### Slack Webhook

```http
POST /webhooks/slack

{
  "type": "url_verification",
  "challenge": "..."
}
```

---

## Error Responses

All errors follow this format:

```json
{
  "detail": "Error message",
  "code": "ERROR_CODE",
  "errors": [
    {
      "field": "email",
      "message": "Invalid email format"
    }
  ]
}
```

### HTTP Status Codes

| Code | Description |
|------|-------------|
| 200 | Success |
| 201 | Created |
| 400 | Bad Request |
| 401 | Unauthorized |
| 403 | Forbidden |
| 404 | Not Found |
| 422 | Validation Error |
| 429 | Rate Limited |
| 500 | Internal Server Error |

---

## Rate Limits

| Plan | Requests/min | Requests/day |
|------|-------------|--------------|
| Free | 60 | 1,000 |
| Starter | 120 | 10,000 |
| Team | 300 | 50,000 |
| Enterprise | 600 | Unlimited |

Rate limit headers are included in all responses:

```http
X-RateLimit-Limit: 60
X-RateLimit-Remaining: 45
X-RateLimit-Reset: 1705276800
```

---

## SDKs

Official SDKs coming soon:
- Python
- TypeScript/JavaScript
- Go
