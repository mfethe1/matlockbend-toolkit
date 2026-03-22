# JiraFlow Setup Guide

Complete setup and deployment guide for JiraFlow Agent.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Local Development Setup](#local-development-setup)
3. [Configuration](#configuration)
4. [Jira Integration Setup](#jira-integration-setup)
5. [GitHub Integration Setup](#github-integration-setup)
6. [Database Setup](#database-setup)
7. [Running the Application](#running-the-application)
8. [Docker Deployment](#docker-deployment)
9. [Production Deployment](#production-deployment)
10. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### Required Software

| Software | Version | Purpose |
|----------|---------|---------|
| Python | 3.11+ | Runtime |
| PostgreSQL | 15+ | Primary database |
| Redis | 7+ | Caching and job queue |
| Git | 2.40+ | Version control |

### Optional Software

| Software | Version | Purpose |
|----------|---------|---------|
| Docker | 24+ | Containerization |
| Docker Compose | 2.20+ | Multi-container orchestration |

### Accounts Required

- **Jira Cloud** - Atlassian Developer account for OAuth app
- **GitHub** - Organization with admin access for GitHub App
- **Anthropic** - API key for Claude AI
- **Stripe** - Account for billing (optional)

---

## Local Development Setup

### 1. Clone Repository

```bash
git clone https://github.com/your-org/jiraflow-agent.git
cd jiraflow-agent
```

### 2. Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate (Linux/macOS)
source venv/bin/activate

# Activate (Windows)
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
# Install with dev dependencies
pip install -e ".[dev]"
```

### 4. Set Up Pre-commit Hooks

```bash
pre-commit install
```

---

## Configuration

### Environment Variables

Create a `.env` file in the project root:

```bash
# Application
JIRAFLOW_ENV=development
DEBUG=true
LOG_LEVEL=DEBUG

# Database
DATABASE_URL=postgresql://jiraflow:password@localhost:5432/jiraflow

# Redis
REDIS_URL=redis://localhost:6379/0

# Security (generate with: openssl rand -hex 32)
SECRET_KEY=your-secret-key-minimum-32-characters-long
JWT_SECRET_KEY=your-jwt-secret-key-minimum-32-chars

# Jira Integration
JIRA_CLIENT_ID=your-jira-oauth-client-id
JIRA_CLIENT_SECRET=your-jira-oauth-client-secret

# GitHub Integration
GITHUB_APP_ID=123456
GITHUB_PRIVATE_KEY_PATH=/path/to/github-private-key.pem
# Or inline key (escape newlines)
# GITHUB_PRIVATE_KEY="-----BEGIN RSA PRIVATE KEY-----\n..."
GITHUB_WEBHOOK_SECRET=your-github-webhook-secret

# AI Provider
ANTHROPIC_API_KEY=sk-ant-...

# Billing (optional)
STRIPE_SECRET_KEY=sk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...
STRIPE_PRICE_STARTER_MONTHLY=price_...
STRIPE_PRICE_STARTER_ANNUAL=price_...
STRIPE_PRICE_TEAM_MONTHLY=price_...
STRIPE_PRICE_TEAM_ANNUAL=price_...

# Sentry (optional)
SENTRY_DSN=https://...@sentry.io/...
```

### Configuration Files

#### `config/development.yaml`

```yaml
database:
  pool_size: 5
  echo: true

redis:
  max_connections: 10

auth:
  access_token_expire_minutes: 30
  refresh_token_expire_days: 7

triage:
  default_model: claude-sonnet-4-20250514
  max_tokens: 4096

agent:
  timeout_minutes: 30
  max_retries: 3
```

---

## Jira Integration Setup

### 1. Create Atlassian Developer App

1. Go to [Atlassian Developer Console](https://developer.atlassian.com/console/myapps/)
2. Click "Create" → "OAuth 2.0 integration"
3. Fill in:
   - **Name**: JiraFlow Agent
   - **Description**: Autonomous Jira ticket automation

### 2. Configure Permissions

Add these scopes:
- `read:jira-work`
- `write:jira-work`
- `read:jira-user`

### 3. Set Callback URL

```
https://your-domain.com/api/v1/integrations/jira/callback
```

For local development:
```
http://localhost:8080/api/v1/integrations/jira/callback
```

### 4. Configure Webhooks

In your Jira project settings:

1. Go to **Project Settings** → **Webhooks**
2. Add webhook with URL: `https://your-domain.com/api/v1/webhooks/jira`
3. Select events:
   - Issue: created, updated, deleted
   - Comment: created, updated

---

## GitHub Integration Setup

### 1. Create GitHub App

1. Go to **Settings** → **Developer settings** → **GitHub Apps**
2. Click "New GitHub App"
3. Fill in:
   - **App name**: JiraFlow Agent
   - **Homepage URL**: https://your-domain.com
   - **Callback URL**: `https://your-domain.com/api/v1/integrations/github/callback`
   - **Webhook URL**: `https://your-domain.com/api/v1/webhooks/github`
   - **Webhook secret**: Generate a secure secret

### 2. Configure Permissions

**Repository permissions:**
- Contents: Read & write
- Issues: Read & write
- Pull requests: Read & write
- Workflows: Read & write

**Subscribe to events:**
- Installation
- Pull request
- Pull request review
- Check run
- Push

### 3. Generate Private Key

1. In GitHub App settings, click "Generate a private key"
2. Save the `.pem` file securely
3. Set path in `GITHUB_PRIVATE_KEY_PATH`

### 4. Install App

1. Go to your GitHub App's public page
2. Click "Install App"
3. Select organization/repositories

---

## Database Setup

### PostgreSQL Setup

```bash
# Create database
createdb jiraflow

# Or using psql
psql -c "CREATE DATABASE jiraflow;"
psql -c "CREATE USER jiraflow WITH PASSWORD 'password';"
psql -c "GRANT ALL PRIVILEGES ON DATABASE jiraflow TO jiraflow;"
```

### Run Migrations

```bash
# Initialize Alembic
alembic init alembic

# Generate migration
alembic revision --autogenerate -m "Initial migration"

# Apply migrations
alembic upgrade head
```

### Redis Setup

```bash
# Start Redis (Docker)
docker run -d --name redis -p 6379:6379 redis:7-alpine

# Or start Redis server
redis-server
```

---

## Running the Application

### Development Server

```bash
# Start with hot reload
uvicorn jiraflow.api.app:create_app --factory --reload --port 8080
```

### With Background Workers

```bash
# Terminal 1: API server
uvicorn jiraflow.api.app:create_app --factory --reload

# Terminal 2: Worker (using arq)
arq jiraflow.worker.WorkerSettings
```

### Access Points

- API: http://localhost:8080
- OpenAPI Docs: http://localhost:8080/docs
- ReDoc: http://localhost:8080/redoc
- Health: http://localhost:8080/health

---

## Docker Deployment

### Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY pyproject.toml .
RUN pip install --no-cache-dir .

# Copy application
COPY src/ src/

# Run
EXPOSE 8080
CMD ["uvicorn", "jiraflow.api.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8080"]
```

### Docker Compose

```yaml
version: '3.8'

services:
  api:
    build: .
    ports:
      - "8080:8080"
    environment:
      - DATABASE_URL=postgresql://jiraflow:password@postgres:5432/jiraflow
      - REDIS_URL=redis://redis:6379/0
    env_file:
      - .env
    depends_on:
      - postgres
      - redis

  worker:
    build: .
    command: arq jiraflow.worker.WorkerSettings
    environment:
      - DATABASE_URL=postgresql://jiraflow:password@postgres:5432/jiraflow
      - REDIS_URL=redis://redis:6379/0
    env_file:
      - .env
    depends_on:
      - postgres
      - redis

  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_USER: jiraflow
      POSTGRES_PASSWORD: password
      POSTGRES_DB: jiraflow
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

volumes:
  postgres_data:
```

### Running with Docker Compose

```bash
# Build and start
docker-compose up -d

# View logs
docker-compose logs -f api

# Stop
docker-compose down
```

---

## Production Deployment

### Google Cloud Run

```bash
# Build and push image
gcloud builds submit --tag gcr.io/PROJECT_ID/jiraflow-agent

# Deploy API
gcloud run deploy jiraflow-api \
  --image gcr.io/PROJECT_ID/jiraflow-agent \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars "DATABASE_URL=..." \
  --set-secrets "SECRET_KEY=jiraflow-secret:latest"

# Deploy Worker
gcloud run deploy jiraflow-worker \
  --image gcr.io/PROJECT_ID/jiraflow-agent \
  --command "arq" \
  --args "jiraflow.worker.WorkerSettings" \
  --platform managed \
  --region us-central1 \
  --no-allow-unauthenticated
```

### AWS ECS

See `deploy/aws/` for Terraform configurations.

### Kubernetes

See `deploy/k8s/` for Kubernetes manifests.

---

## Troubleshooting

### Common Issues

#### Database Connection Failed

```
sqlalchemy.exc.OperationalError: could not connect to server
```

**Solution:**
- Verify PostgreSQL is running
- Check `DATABASE_URL` format
- Ensure database exists

#### Redis Connection Failed

```
redis.exceptions.ConnectionError: Connection refused
```

**Solution:**
- Verify Redis is running
- Check `REDIS_URL` format

#### Jira OAuth Error

```
HTTPException: 401 - Invalid OAuth credentials
```

**Solution:**
- Verify `JIRA_CLIENT_ID` and `JIRA_CLIENT_SECRET`
- Check callback URL matches configuration
- Ensure scopes are correctly configured

#### GitHub App Error

```
jwt.exceptions.InvalidSignatureError
```

**Solution:**
- Verify private key file path
- Check private key format (PEM)
- Ensure App ID is correct

### Logs

```bash
# View application logs
tail -f logs/jiraflow.log

# Docker logs
docker-compose logs -f api

# Cloud Run logs
gcloud run logs read jiraflow-api
```

### Health Checks

```bash
# Check API health
curl http://localhost:8080/health

# Check readiness
curl http://localhost:8080/health/ready
```

---

## Next Steps

1. [Configure SSO](./SSO.md) for enterprise authentication
2. [Set up Stripe](./BILLING.md) for subscription billing
3. [Configure webhooks](./WEBHOOKS.md) for real-time updates
4. [Review security](./SECURITY.md) best practices
