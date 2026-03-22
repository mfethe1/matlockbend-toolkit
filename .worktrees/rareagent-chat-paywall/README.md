# JiraFlow Agent

Enterprise-grade autonomous Jira-to-PR agent powered by Claude AI. Automatically analyzes tickets, generates code fixes, and creates pull requests for developer review.

## Features

### Core Capabilities
- **AI-Powered Triage** - Scores tickets for automation readiness using multi-factor analysis
- **Autonomous Code Generation** - Claude AI agents analyze and fix issues
- **Automatic PR Creation** - Creates well-documented pull requests linked to Jira
- **Human-in-the-Loop** - Configurable review gates for quality control

### Enterprise Features
- **SSO/SAML Authentication** - Google, Okta, Azure AD, OneLogin, custom OIDC
- **Multi-Factor Authentication** - TOTP, SMS, WebAuthn support
- **Project-Level AI Control** - Disable AI for sensitive projects
- **Audit Logging** - Comprehensive compliance trail
- **Role-Based Access Control** - Granular permissions system
- **Self-Hosted Option** - Deploy on your infrastructure

### Integrations
- **Jira Cloud** - OAuth 2.0 integration with webhooks
- **GitHub** - GitHub App with installation tokens
- **GitLab** - OAuth 2.0 or Personal Access Tokens
- **Slack** - Notifications and approvals
- **Microsoft Teams** - Notifications (coming soon)

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        JiraFlow Agent                            │
├─────────────────────────────────────────────────────────────────┤
│  ┌───────────┐   ┌───────────┐   ┌───────────┐   ┌───────────┐ │
│  │   Jira    │   │  GitHub   │   │  GitLab   │   │   Slack   │ │
│  │  Webhook  │   │  Webhook  │   │  Webhook  │   │  Webhook  │ │
│  └─────┬─────┘   └─────┬─────┘   └─────┬─────┘   └─────┬─────┘ │
│        │               │               │               │        │
│        └───────────────┴───────┬───────┴───────────────┘        │
│                                │                                 │
│                    ┌───────────▼───────────┐                    │
│                    │     FastAPI Server    │                    │
│                    └───────────┬───────────┘                    │
│                                │                                 │
│  ┌──────────────┬──────────────┼──────────────┬──────────────┐  │
│  │              │              │              │              │  │
│  ▼              ▼              ▼              ▼              ▼  │
│ ┌────────┐ ┌─────────┐ ┌───────────┐ ┌────────┐ ┌──────────┐   │
│ │  Auth  │ │ Triage  │ │   Agent   │ │Billing │ │ Webhook  │   │
│ │Service │ │ Engine  │ │Dispatcher │ │Service │ │ Handler  │   │
│ └────────┘ └─────────┘ └───────────┘ └────────┘ └──────────┘   │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                    Infrastructure                         │   │
│  │   PostgreSQL    │    Redis    │    S3/GCS    │  Stripe   │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL 15+
- Redis 7+
- Jira Cloud account
- GitHub organization (for GitHub App)

### Installation

```bash
# Clone the repository
git clone https://github.com/your-org/jiraflow-agent.git
cd jiraflow-agent

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -e ".[dev]"

# Copy environment template
cp .env.example .env
# Edit .env with your configuration
```

### Database Migrations

Run database migrations to create the schema:

```bash
# Run migrations to create tables
alembic upgrade head

# Verify migration applied
alembic current
```

See [Database Migrations Documentation](docs/DATABASE_MIGRATIONS.md) for more details.

### Configuration

Create a `.env` file with the following:

```bash
# Database
DATABASE_URL=postgresql://user:pass@localhost:5432/jiraflow

# Redis
REDIS_URL=redis://localhost:6379/0

# Security
SECRET_KEY=your-secret-key-min-32-chars
JWT_SECRET_KEY=your-jwt-secret-key

# Jira Integration
JIRA_CLIENT_ID=your-jira-client-id
JIRA_CLIENT_SECRET=your-jira-client-secret

# GitHub Integration
GITHUB_APP_ID=123456
GITHUB_PRIVATE_KEY_PATH=/path/to/private-key.pem
GITHUB_WEBHOOK_SECRET=your-webhook-secret

# AI
ANTHROPIC_API_KEY=your-anthropic-api-key

# Billing (optional)
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...
```

### Running

```bash
# Development
uvicorn jiraflow.api.app:create_app --factory --reload

# Production
# Note: Ensure database migrations are applied first (alembic upgrade head)
uvicorn jiraflow.api.app:create_app --factory --host 0.0.0.0 --port 8080
```

## API Reference

### Authentication

All API endpoints (except `/health` and `/api/v1/auth/*`) require authentication.

```bash
# Login
curl -X POST /api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "..."}'

# Response
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer"
}

# Use token
curl /api/v1/tickets \
  -H "Authorization: Bearer eyJ..."
```

### Core Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/api/v1/auth/login` | POST | User login |
| `/api/v1/auth/register` | POST | User registration |
| `/api/v1/organizations` | GET/POST | Manage organizations |
| `/api/v1/integrations` | GET/POST | Manage integrations |
| `/api/v1/tickets` | GET | List tickets |
| `/api/v1/tickets/{id}/dispatch` | POST | Dispatch to AI agent |
| `/api/v1/triage/analyze` | POST | Analyze ticket |
| `/api/v1/billing/plans` | GET | List subscription plans |

### Webhooks

| Endpoint | Source | Events |
|----------|--------|--------|
| `/api/v1/webhooks/jira` | Jira | issue_created, issue_updated |
| `/api/v1/webhooks/github` | GitHub | installation, pull_request, check_run |
| `/api/v1/webhooks/gitlab` | GitLab | merge_request, pipeline |
| `/api/v1/webhooks/stripe` | Stripe | subscription.*, invoice.* |

## AI Triage System

The triage engine scores tickets on a 0-100 scale:

| Score | Recommendation | Action |
|-------|----------------|--------|
| 75-100 | AUTO | Fully autonomous processing |
| 50-74 | REVIEW | AI generates PR, human reviews |
| 25-49 | ASSIST | AI provides suggestions only |
| 0-24 | MANUAL | Not suitable for automation |

### Scoring Factors

| Factor | Weight | Description |
|--------|--------|-------------|
| Description Quality | 25% | Clarity, structure, reproducibility |
| Acceptance Criteria | 20% | Presence and testability |
| Code Localization | 20% | File/function hints, stack traces |
| Complexity | 20% | Scope and dependency analysis |
| Historical Success | 15% | Similar ticket outcomes |

## Pricing

| Plan | Price | Tickets/mo | Repos | Features |
|------|-------|------------|-------|----------|
| Free | $0 | 50 | 1 | Basic triage |
| Starter | $99/mo | 200 | 5 | Full automation |
| Team | $299/mo | 500 | Unlimited | SSO, audit logs |
| Enterprise | Custom | Unlimited | Unlimited | Self-hosted, SLA |

## Development

### Running Tests

Use the repo test wrapper so you always run inside a reproducible `uv` venv.

Why: this project targets **Python 3.11–3.13** (FastAPI/Pydantic are not fully reliable on 3.14+ yet), but many macOS machines now default to Python 3.14.

```bash
# Run all tests (recommended)
./scripts/test.sh

# Or call the underlying runner directly
./scripts/run_tests_uv.sh

# Pass args through to pytest
./scripts/test.sh -q tests/auth/test_jwt.py

# Coverage
./scripts/test.sh --cov=src --cov-report=html
```

Override the Python version if needed:

```bash
PYTHON_VERSION=3.13 ./scripts/test.sh
```

### Code Quality

```bash
# Linting
ruff check src tests

# Type checking
mypy src

# Format code
ruff format src tests
```

### Project Structure

```
src/jiraflow/
├── api/                 # FastAPI application
│   ├── app.py          # Application factory
│   └── routes/         # API endpoints
├── auth/               # Authentication
│   ├── jwt.py         # JWT handling
│   ├── password.py    # Password hashing
│   └── sso.py         # SSO providers
├── billing/            # Subscription management
│   ├── models.py      # Plan definitions
│   └── service.py     # Stripe integration
├── core/               # Core configuration
│   └── config.py      # Settings
├── integrations/       # External services
│   ├── jira.py        # Jira client
│   └── github.py      # GitHub client
└── triage/             # AI triage
    ├── engine.py      # Scoring engine
    └── models.py      # Data models
```

## Deployment

### Docker

```bash
# Build
docker build -t jiraflow-agent .

# Run
docker run -p 8080:8080 --env-file .env jiraflow-agent
```

### Docker Compose

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f api
```

### Google Cloud Run

```bash
# Build and push
gcloud builds submit --tag gcr.io/PROJECT/jiraflow-agent

# Deploy
gcloud run deploy jiraflow-agent \
  --image gcr.io/PROJECT/jiraflow-agent \
  --platform managed \
  --allow-unauthenticated
```

## Security

- All credentials encrypted at rest (AES-256)
- TLS 1.3 for all connections
- JWT tokens with short expiry (15 min access, 7 day refresh)
- Argon2id password hashing
- HMAC webhook signature verification
- Docker container isolation for agent execution

## License

MIT License - see [LICENSE](LICENSE) for details.

## Support

- Documentation: [docs.jiraflow.io](https://docs.jiraflow.io)
- Issues: [GitHub Issues](https://github.com/your-org/jiraflow-agent/issues)
- Email: support@jiraflow.io

# Built: 2026-02-05 11:27
