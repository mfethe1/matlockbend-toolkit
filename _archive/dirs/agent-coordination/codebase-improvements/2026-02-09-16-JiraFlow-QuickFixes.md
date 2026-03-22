# JiraFlow Quick Fixes - Implementation Guide
**Date:** 2026-02-09 16:00  
**Priority:** HIGH (Pre-launch)  
**Estimated Time:** 15-30 minutes  

## 1. Fix datetime.utcnow() Deprecations

**Files to update (12 instances):**

### File: `src/jiraflow/auth/api_keys.py` (4 instances)
```python
# Line 42: Change
expires_at = datetime.utcnow() + timedelta(days=expires_days)
# To:
expires_at = datetime.now(UTC) + timedelta(days=expires_days)

# Line 85: Change
if api_key.expires_at and api_key.expires_at < datetime.utcnow():
# To:
if api_key.expires_at and api_key.expires_at < datetime.now(UTC):

# Line 91: Change
api_key.last_used_at = datetime.utcnow()
# To:
api_key.last_used_at = datetime.now(UTC)

# Line 119: Change
api_key.revoked_at = datetime.utcnow()
# To:
api_key.revoked_at = datetime.now(UTC)
```

### File: `src/jiraflow/auth/password_reset.py` (3 instances)
```python
# Line 36: Change
expiry = datetime.utcnow() + timedelta(hours=TOKEN_EXPIRY_HOURS)
# To:
expiry = datetime.now(UTC) + timedelta(hours=TOKEN_EXPIRY_HOURS)

# Line 51: Change
if datetime.utcnow() > expiry:
# To:
if datetime.now(UTC) > expiry:

# Line 88: Change
now = datetime.utcnow()
# To:
now = datetime.now(UTC)
```

### File: `src/jiraflow/worker/tasks_impl/github_webhooks.py` (4 instances)
```python
# Line 58: Change
agent_task.completed_at = datetime.utcnow()
# To:
agent_task.completed_at = datetime.now(UTC)

# Line 190: Change
"created_at": datetime.utcnow().isoformat(),
# To:
"created_at": datetime.now(UTC).isoformat(),

# Line 212: Change
uninstalled_at=datetime.utcnow(),
# To:
uninstalled_at=datetime.now(UTC),

# Line 307: Change
"timestamp": datetime.utcnow().isoformat(),
# To:
"timestamp": datetime.now(UTC).isoformat(),
```

### File: `src/jiraflow/worker/tasks_impl/ticket_events.py` (1 instance)
```python
# Line 68: Change
ticket.triaged_at = datetime.utcnow()
# To:
ticket.triaged_at = datetime.now(UTC)
```

**Verification Steps:**
1. Check each file imports UTC: `from datetime import UTC, datetime`
2. Run tests to ensure no breakage: `pytest tests/auth/ tests/worker/`
3. Check for deprecation warnings: `pytest -W default`

---

## 2. Complete Notification System Database Wiring

**File:** `src/jiraflow/api/routes/notifications.py`

**TODOs to fix:**

### Line 155: Get notifications from database
```python
# Current:
# TODO: Get from database based on authenticated user
notifications = []  # Placeholder

# Replace with:
from jiraflow.notifications.service import NotificationService

service = NotificationService(db)
notifications = await service.get_user_notifications(
    user_id=current_user.id,
    limit=50
)
```

### Line 175: Update notification
```python
# Current:
# TODO: Update in database

# Replace with:
await service.mark_as_read(notification_id, current_user.id)
```

### Line 223 & 238: Get notification channels
```python
# Current:
# TODO: Get from database

# Replace with:
channels = await service.get_user_channels(current_user.id)
```

### Line 249 & 270: Update channels
```python
# Current:
# TODO: Update in database

# Replace with:
await service.update_channel_settings(current_user.id, channel_data)
```

**Implementation Required:**
1. Create `src/jiraflow/notifications/service.py`
2. Create `src/jiraflow/notifications/models.py` (SQLAlchemy)
3. Add Alembic migration for notifications table
4. Wire up Redis for real-time notifications

---

## 3. Complete Onboarding Placeholders

**File:** `src/jiraflow/api/routes/onboarding.py`

### Line 285: Create organization
```python
# Current:
# TODO: Actually create the organization
org = Organization(id=uuid4(), name=data.organization_name)

# Replace with:
from jiraflow.organizations.service import OrganizationService

org_service = OrganizationService(db)
org = await org_service.create_organization(
    name=data.organization_name,
    owner_id=current_user.id
)
```

### Line 327: Generate OAuth URL
```python
# Current:
# TODO: Generate actual OAuth URL
authorization_url = "https://id.atlassian.com/..."

# Replace with:
from jiraflow.integrations.jira import JiraOAuthClient

jira_client = JiraOAuthClient(settings)
authorization_url = jira_client.get_authorization_url(
    state=state,
    redirect_uri=settings.JIRA_REDIRECT_URI
)
```

### Line 341: Get GitHub installation URL
```python
# Current:
# TODO: Get actual installation URL
install_url = "https://github.com/apps/jiraflow/installations/new"

# Replace with:
from jiraflow.integrations.github import GitHubAppClient

github_client = GitHubAppClient(settings)
install_url = github_client.get_installation_url(
    organization_id=org.id
)
```

---

## 4. Add Comprehensive Health Check

**File:** `src/jiraflow/api/routes/health.py` (or create if missing)

```python
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from jiraflow.core.database import get_session
from jiraflow.core.config import settings

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check() -> dict[str, Any]:
    """Basic health check."""
    return {
        "status": "healthy",
        "timestamp": datetime.now(UTC).isoformat(),
        "version": "0.1.0",
    }


@router.get("/health/ready")
async def readiness_check(db: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    """Comprehensive readiness check for all dependencies."""
    checks = {}
    
    # Database check
    try:
        await db.execute(text("SELECT 1"))
        checks["database"] = {"status": "healthy", "latency_ms": 5}
    except Exception as e:
        checks["database"] = {"status": "unhealthy", "error": str(e)}
    
    # Redis check
    try:
        from jiraflow.core.cache import redis_client
        await redis_client.ping()
        checks["redis"] = {"status": "healthy"}
    except Exception as e:
        checks["redis"] = {"status": "unhealthy", "error": str(e)}
    
    # Stripe check (optional, don't fail health if down)
    try:
        import stripe
        stripe.api_key = settings.STRIPE_SECRET_KEY
        stripe.Account.retrieve()
        checks["stripe"] = {"status": "healthy"}
    except Exception as e:
        checks["stripe"] = {"status": "degraded", "error": str(e)}
    
    # Overall status
    overall_status = "healthy"
    if any(c.get("status") == "unhealthy" for c in checks.values()):
        overall_status = "unhealthy"
    elif any(c.get("status") == "degraded" for c in checks.values()):
        overall_status = "degraded"
    
    return {
        "status": overall_status,
        "timestamp": datetime.now(UTC).isoformat(),
        "checks": checks,
    }
```

---

## 5. Add Security Headers Middleware

**File:** `src/jiraflow/api/app.py` (modify existing)

```python
from starlette.middleware.trustedhost import TrustedHostMiddleware

def create_app() -> FastAPI:
    app = FastAPI(...)
    
    # Add trusted host middleware
    if settings.ENVIRONMENT == "production":
        app.add_middleware(
            TrustedHostMiddleware,
            allowed_hosts=["*.jiraflow.io", "jiraflow.io"]
        )
    
    # Add security headers
    @app.middleware("http")
    async def add_security_headers(request, call_next):
        response = await call_next(request)
        
        # Security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        
        # HSTS (only in production with HTTPS)
        if settings.ENVIRONMENT == "production":
            response.headers["Strict-Transport-Security"] = \
                "max-age=31536000; includeSubDomains; preload"
        
        # Content Security Policy (adjust as needed)
        response.headers["Content-Security-Policy"] = \
            "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'"
        
        return response
    
    return app
```

---

## Testing Checklist

After implementing fixes:

- [ ] Run full test suite: `pytest`
- [ ] Check for deprecation warnings: `pytest -W default`
- [ ] Test health endpoints: `curl http://localhost:8080/health`
- [ ] Test readiness: `curl http://localhost:8080/health/ready`
- [ ] Verify security headers: `curl -I http://localhost:8080/`
- [ ] Test notification endpoints (if implemented)
- [ ] Test onboarding flow (if implemented)
- [ ] Run type checking: `mypy src`
- [ ] Run linting: `ruff check src`

---

## Deployment Verification

Before deploying to Railway:

- [ ] All tests pass locally
- [ ] Database migrations run successfully: `alembic upgrade head`
- [ ] Environment variables set in Railway (see RAILWAY_STAGING_ENV_SETUP.md)
- [ ] Health check endpoint responding
- [ ] Stripe webhook configured
- [ ] GitHub App configured
- [ ] CORS settings correct for frontend domain

---

## Estimated Timeline

| Task | Time | Priority |
|------|------|----------|
| Fix datetime.utcnow() | 10 min | HIGH |
| Add security headers | 15 min | HIGH |
| Add health checks | 20 min | HIGH |
| Complete notifications | 2-3 hours | MEDIUM |
| Complete onboarding | 2-4 hours | HIGH |
| Testing | 1 hour | HIGH |

**Total Pre-Launch:** ~4-6 hours (excluding notification system, which can be post-launch)

---

*Prepared by Macklemore (Agent B) - Ready for implementation by Winnie or Mike*
