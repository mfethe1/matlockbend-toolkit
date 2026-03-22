"""
OpenAPI documentation configuration with enhanced descriptions and examples.
"""

from typing import Any

# API metadata
API_TITLE = "JiraFlow Agent API"
API_DESCRIPTION = """
# JiraFlow Agent API

AI-powered Jira ticket management and automation platform.

## Overview

JiraFlow Agent monitors your Jira projects, uses AI to analyze and triage tickets,
and can automatically dispatch Claude Code agents to implement fixes and create pull requests.

## Features

- 🎫 **Ticket Management** - Full CRUD operations on Jira issues
- 🤖 **AI Triage** - Automated ticket analysis and scoring
- 🔗 **GitHub Integration** - Automatic PR creation
- 💳 **Subscription Billing** - Stripe-powered billing
- 🔐 **Enterprise Auth** - SSO, MFA, and RBAC

## Authentication

Most endpoints require authentication via JWT Bearer token:

```
Authorization: Bearer <your-access-token>
```

To obtain a token:
1. POST to `/api/v1/auth/login` with credentials
2. Use the returned `access_token` in the Authorization header

Access tokens expire after 15 minutes. Use the `refresh_token` to obtain new access tokens.

## Rate Limits

Rate limits vary by subscription tier:

| Tier | Requests/min | Requests/hour |
|------|-------------|---------------|
| Free | 10 | 100 |
| Starter | 60 | 1,000 |
| Team | 120 | 5,000 |
| Enterprise | 300 | 20,000 |

Rate limit headers are included in all responses:
- `X-RateLimit-Limit` - Maximum requests per minute
- `X-RateLimit-Remaining` - Remaining requests in window
- `X-RateLimit-Reset` - Unix timestamp when limit resets

## Error Handling

All errors follow a consistent format:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Human-readable error message",
    "details": {},
    "request_id": "req_abc123"
  }
}
```

Common error codes:
- `validation_error` - Invalid request data
- `authentication_error` - Invalid or expired token
- `authorization_error` - Insufficient permissions
- `not_found` - Resource not found
- `rate_limit_exceeded` - Too many requests
- `internal_error` - Server error (we're on it!)

## Webhooks

Configure webhooks to receive real-time events:
- Jira issue events
- GitHub PR status changes
- Triage completion
- Agent task updates

See the Webhooks section for setup instructions.

## SDKs & Tools

- **Python SDK**: `pip install jiraflow-sdk`
- **CLI**: `pip install jiraflow-cli`
- **Postman Collection**: Available in the dashboard

## Support

- 📧 Email: support@jiraflow.dev
- 📖 Docs: https://docs.jiraflow.dev
- 💬 Discord: https://discord.gg/jiraflow
"""

API_VERSION = "1.0.0"

# Tag descriptions for grouping endpoints
TAGS_METADATA = [
    {
        "name": "Health",
        "description": "Health check and status endpoints for monitoring and Kubernetes probes.",
    },
    {
        "name": "Authentication",
        "description": """
Authentication endpoints for user login, registration, and token management.

Supports:
- Email/password authentication
- OAuth 2.0 (Google, GitHub, Okta)
- SAML SSO for enterprise
- Multi-factor authentication (TOTP, WebAuthn)
""",
    },
    {
        "name": "Organizations",
        "description": """
Organization management endpoints.

Organizations are the top-level container for projects, integrations, and team members.
Each organization has its own billing subscription.
""",
    },
    {
        "name": "Integrations",
        "description": """
External integration management for Jira and GitHub.

Connect your Jira Cloud instance and GitHub repositories to enable:
- Automatic ticket sync
- AI-powered triage
- Automated PR creation
""",
    },
    {
        "name": "Tickets",
        "description": """
Jira ticket management and operations.

View, create, update, and manage Jira issues through the API.
Includes batch operations and advanced filtering.
""",
    },
    {
        "name": "Triage",
        "description": """
AI-powered ticket triage and analysis.

The triage engine analyzes tickets and provides:
- Complexity estimation
- Automation readiness score
- Code localization hints
- Risk assessment
- Recommended actions
""",
    },
    {
        "name": "Billing",
        "description": """
Subscription and billing management.

Manage your subscription plan, view invoices, and update payment methods.
Powered by Stripe.
""",
    },
    {
        "name": "Webhooks",
        "description": """
Webhook configuration and event delivery.

Receive real-time notifications for:
- Jira issue events
- GitHub events
- Triage completions
- Agent status updates
""",
    },
    {
        "name": "Onboarding",
        "description": """
User and organization onboarding flow.

Guided setup for new users including:
- Organization creation
- Jira connection
- GitHub connection
- Initial configuration
""",
    },
]


# Response examples
EXAMPLE_RESPONSES: dict[str, dict[str, Any]] = {
    "triage_result": {
        "summary": "Triage Analysis Result",
        "value": {
            "ticket_id": "PROJ-123",
            "overall_score": 0.85,
            "complexity": {
                "score": 0.7,
                "level": "medium",
                "factors": ["multiple_components", "database_changes"],
            },
            "automation_readiness": {
                "ready": True,
                "score": 0.9,
                "blockers": [],
            },
            "risk_assessment": {
                "level": "low",
                "factors": [],
            },
            "recommendations": [
                "Add unit tests for the authentication module",
                "Consider splitting into smaller subtasks",
            ],
            "estimated_effort": "2-4 hours",
        },
    },
    "error_validation": {
        "summary": "Validation Error",
        "value": {
            "error": {
                "code": "validation_error",
                "message": "Request validation failed",
                "details": {
                    "email": ["Invalid email format"],
                    "password": ["Must be at least 12 characters"],
                },
                "request_id": "req_1234567890",
            },
        },
    },
    "error_auth": {
        "summary": "Authentication Error",
        "value": {
            "error": {
                "code": "authentication_error",
                "message": "Invalid or expired token",
                "details": {},
                "request_id": "req_1234567890",
            },
        },
    },
    "error_not_found": {
        "summary": "Not Found Error",
        "value": {
            "error": {
                "code": "not_found",
                "message": "The requested resource was not found",
                "details": {
                    "resource": "ticket",
                    "id": "PROJ-999",
                },
                "request_id": "req_1234567890",
            },
        },
    },
}


def get_openapi_config() -> dict[str, Any]:
    """Get OpenAPI configuration dictionary."""
    return {
        "title": API_TITLE,
        "description": API_DESCRIPTION,
        "version": API_VERSION,
        "openapi_tags": TAGS_METADATA,
        "contact": {
            "name": "JiraFlow Support",
            "url": "https://jiraflow.dev/support",
            "email": "support@jiraflow.dev",
        },
        "license_info": {
            "name": "Proprietary",
            "url": "https://jiraflow.dev/terms",
        },
        "servers": [
            {
                "url": "https://api.jiraflow.dev",
                "description": "Production",
            },
            {
                "url": "https://staging-api.jiraflow.dev",
                "description": "Staging",
            },
            {
                "url": "http://localhost:8000",
                "description": "Local Development",
            },
        ],
    }
