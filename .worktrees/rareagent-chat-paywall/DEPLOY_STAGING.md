# JiraFlow Staging Deployment Guide

This document outlines the steps to prepare and deploy JiraFlow (IssueFlow) to a staging environment on Railway.

## Prerequisites

- Railway account
- GitHub repository connected to Railway
- Stripe account (for billing)
- Jira OAuth credentials (for integration)
- GitHub App credentials (for integration)
- Anthropic API Key (for AI features)

## Project Structure

The project is structured as follows:

- **Backend (API)**: Located in root (`.`). Python/FastAPI.
- **Frontend (UI)**: Located in `frontend/`. Next.js.

## Configuration Files Prepared

- **Backend**:
  - `Dockerfile`: Defines the build process for the API.
  - `railway.toml`: Configures Railway deployment settings for the API service.
- **Frontend**:
  - `frontend/Dockerfile`: Defines the build process for the Next.js app (standalone mode).
  - `frontend/railway.toml`: Configures Railway deployment settings for the Frontend service.
  - `frontend/next.config.js`: Updated to `output: 'standalone'` for optimal Docker deployment.

## Deployment Steps

### 1. Create Project & Services in Railway

1.  Create a new project in Railway (or use existing `issueflow-backend`).
2.  Add a **PostgreSQL** database service.
3.  Add a **Redis** database service.
4.  Add a **GitHub Repo** service for the **Backend**:
    -   Select the repository.
    -   Set Root Directory: `.` (default).
    -   Railway will automatically detect `railway.toml` and `Dockerfile`.
5.  Add another **GitHub Repo** service for the **Frontend**:
    -   Select the repository.
    -   Set Root Directory: `frontend`.
    -   Railway will automatically detect `frontend/railway.toml` and `frontend/Dockerfile`.

### 2. Configure Environment Variables

#### Backend Service Variables

Set these in the Backend service settings (or use `backend.env.staging.template` as a reference):

| Variable | Description | Example / Default |
|----------|-------------|-------------------|
| `PORT` | Service Port | `8080` (Railway sets this automatically) |
| `ENVIRONMENT` | Environment | `staging` |
| `DEBUG` | Debug Mode | `true` (for staging) |
| `LOG_LEVEL` | Logging Level | `INFO` |
| `DB_URL` | Database URL | `${PostgreSQL.DATABASE_URL}` (Map Railway's var) |
| `REDIS_URL` | Redis Connection | `${Redis.REDIS_URL}` |
| `AUTH_JWT_SECRET_KEY` | JWT Signing Key | Generate a random 32-char string |
| `JIRA_CLIENT_ID` | Jira OAuth Client ID | From Atlassian Console |
| `JIRA_CLIENT_SECRET` | Jira OAuth Secret | From Atlassian Console |
| `GITHUB_APP_ID` | GitHub App ID | From GitHub App Settings |
| `GITHUB_PRIVATE_KEY` | GitHub App Private Key | The full PEM content |
| `GITHUB_WEBHOOK_SECRET` | GitHub Webhook Secret | From GitHub App Settings |
| `AI_ANTHROPIC_API_KEY` | Anthropic API Key | `sk-ant-...` |
| `BILLING_STRIPE_SECRET_KEY` | Stripe Secret Key | `sk_test_...` |
| `BILLING_STRIPE_PUBLISHABLE_KEY` | Stripe Public Key | `pk_test_...` |
| `BILLING_STRIPE_WEBHOOK_SECRET` | Stripe Webhook Secret | `whsec_...` |

#### Frontend Service Variables

Set these in the Frontend service settings (or use `frontend/env.staging.template`):

| Variable | Description | Example / Default |
|----------|-------------|-------------------|
| `PORT` | Service Port | `3000` (Railway sets this automatically) |
| `NEXT_PUBLIC_API_URL` | Backend URL | `https://<backend-service-domain>` |
| `NEXTAUTH_URL` | Frontend URL | `https://<frontend-service-domain>` |
| `NEXTAUTH_SECRET` | NextAuth Secret | Generate a random string |
| `NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY` | Stripe Public Key | `pk_test_...` |
| `GOOGLE_CLIENT_ID` | Google OAuth ID | (Optional) |
| `GOOGLE_CLIENT_SECRET` | Google OAuth Secret | (Optional) |

### 3. Deploy & Verify

1.  **Generated Domains (Staging)**:
    -   API: `https://api-staging-5871.up.railway.app`
    -   Frontend: `https://frontend-staging-13a7.up.railway.app`

2.  Deploy the Database services first.
3.  Deploy the Backend service.
    -   Check logs for successful startup.
4.  (Frontend Config Updated Automatically)
    -   `NEXT_PUBLIC_API_URL` is already set to the Staging API domain.
5.  Deploy the Frontend service.
    -   Check logs for successful build and startup.
    -   Access the frontend URL.

## Database Migration

The backend needs to run migrations. Railway can run a start command or you can use a separate migration service.

Recommended approach:
Update the Backend `railway.toml` or Start Command to run migrations before starting the app:

```bash
alembic upgrade head && uvicorn jiraflow.api.app:app --host 0.0.0.0 --port $PORT
```

Alternatively, use the `railway run` command locally to run migrations against the remote database.
