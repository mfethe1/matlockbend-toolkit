"""Pytest configuration and fixtures."""

import sys

print(f"SYS.PATH: {sys.path}")
print(f"SYS.EXECUTABLE: {sys.executable}")

import os
from collections.abc import AsyncGenerator
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
import pytest_asyncio
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient

# Set test environment before importing app modules
# Note: Environment variable names must match the config class prefixes:
#   - AUTH_ prefix for AuthSettings
#   - DB_ prefix for DatabaseSettings
#   - REDIS_ prefix for RedisSettings
#   - JIRA_ prefix for JiraSettings
#   - GITHUB_ prefix for GitHubSettings
#   - AI_ prefix for AISettings
#   - BILLING_ prefix for BillingSettings
os.environ["ENVIRONMENT"] = "development"
os.environ["DB_URL"] = "sqlite+aiosqlite:///./test.db"
os.environ["REDIS_URL"] = "redis://localhost:6379/1"
os.environ["AUTH_JWT_SECRET_KEY"] = "test-jwt-secret-key-for-testing-purposes-only!"
os.environ["JIRA_CLIENT_ID"] = "test-jira-client-id"
os.environ["JIRA_CLIENT_SECRET"] = "test-jira-client-secret"
os.environ["GITHUB_APP_ID"] = "123456"
os.environ["GITHUB_PRIVATE_KEY"] = "test-private-key"
os.environ["GITHUB_WEBHOOK_SECRET"] = "test-webhook-secret"
os.environ["BILLING_STRIPE_SECRET_KEY"] = "sk_test_fake"
os.environ["BILLING_STRIPE_PUBLISHABLE_KEY"] = "pk_test_fake"
os.environ["BILLING_STRIPE_WEBHOOK_SECRET"] = "whsec_test"
os.environ["BILLING_STRIPE_PRICE_PRO_MONTHLY"] = "price_pro_monthly_test"
os.environ["BILLING_STRIPE_PRICE_PRO_ANNUAL"] = "price_pro_annual_test"
os.environ["BILLING_STRIPE_PRICE_STARTER_MONTHLY"] = "price_starter_monthly_test"
os.environ["BILLING_STRIPE_PRICE_STARTER_ANNUAL"] = "price_starter_annual_test"
os.environ["BILLING_STRIPE_PRICE_TEAM_MONTHLY"] = "price_team_monthly_test"
os.environ["BILLING_STRIPE_PRICE_TEAM_ANNUAL"] = "price_team_annual_test"
os.environ["AI_ANTHROPIC_API_KEY"] = "test-anthropic-key"


_db_initialized = False
_cache_initialized = False


def _patch_worker_startup():
    """Patch worker startup to be a no-op in tests - must be called first!"""
    import jiraflow.worker.queue as queue_module

    class MockPool:
        async def close(self, *args, **kwargs):
            pass

        async def enqueue_job(self, *args, **kwargs):
            return "mock_job_id"

    async def patched_start_workers():
        queue_module._worker_pool = MockPool()

    async def patched_stop_workers():
        queue_module._worker_pool = None

    queue_module.start_workers = patched_start_workers
    queue_module.stop_workers = patched_stop_workers


def _patch_cache_manager():
    """Patch CacheManager.init to be a no-op at module load time."""
    from jiraflow.core.cache import CacheManager

    def patched_init(self, redis_url=None, max_connections=50, namespace="jiraflow"):
        self._namespace = namespace

    CacheManager.init = patched_init


# Patch worker startup first (before any jiraflow imports that might trigger queue loading)
_patch_worker_startup()
_patch_cache_manager()


@pytest_asyncio.fixture(scope="function", autouse=True)
async def init_cache():
    """Create fresh fakeredis instance for each test to avoid event loop issues."""
    import fakeredis.aioredis

    from jiraflow.core.cache import cache

    # Create a NEW fakeredis instance for this test's event loop
    fake_redis_instance = fakeredis.aioredis.FakeRedis(decode_responses=False)
    cache._client = fake_redis_instance
    cache._namespace = "jiraflow"

    yield

    # Clean up after test
    if cache._client:
        try:
            await cache._client.flushall()
            await cache._client.aclose()
        except Exception:
            pass
        cache._client = None


@pytest_asyncio.fixture(scope="function")
async def db_init():
    """Initialize database for each test function's event loop."""
    global _db_initialized

    # Import all models so they register with Base.metadata
    import jiraflow.core.models  # noqa: F401
    import jiraflow.auth.models  # noqa: F401
    from jiraflow.core.config import settings
    from jiraflow.core.database import Base, db

    # Force close any existing connection and reset state
    if db._engine is not None:
        await db.close()

    db.init(
        database_url=settings.database.url.get_secret_value(),
        pool_size=5,
        max_overflow=0,
    )

    # Always recreate tables for file-based SQLite to ensure clean state
    async with db.engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    _db_initialized = True

    yield

    # Clean up after test - close db connection
    await db.close()


@pytest_asyncio.fixture
async def app(db_init) -> FastAPI:
    """Create test FastAPI application with database initialized."""
    from jiraflow.api.app import create_app

    return create_app()


@pytest_asyncio.fixture
async def client(app: FastAPI) -> AsyncGenerator[TestClient, None]:
    """Create test client with database tables created."""
    with TestClient(app) as client:
        yield client


@pytest_asyncio.fixture
async def async_client(app: FastAPI, db_init) -> AsyncGenerator[AsyncClient, None]:
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        yield client


@pytest_asyncio.fixture
async def db_session(db_init):
    """Create database session for tests."""
    from jiraflow.core.database import db

    async with db.session() as session:
        yield session
        await session.rollback()


@pytest.fixture
def mock_user():
    """Create a mock user for testing."""
    from jiraflow.auth.models import User

    return User(
        id=uuid4(),
        email="test@example.com",
        full_name="Test User",
        password_hash="$argon2id$v=19$m=65536,t=3,p=4$test",
        is_active=True,
        email_verified=True,
        mfa_enabled=False,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )


@pytest.fixture
def mock_organization():
    """Create a mock organization for testing."""
    from jiraflow.auth.models import Organization

    return Organization(
        id=uuid4(),
        name="Test Organization",
        slug="test-org",
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )


@pytest.fixture
def mock_membership(mock_user, mock_organization):
    """Create a mock organization membership."""
    from jiraflow.auth.models import OrganizationMembership, UserRole

    return OrganizationMembership(
        id=uuid4(),
        user_id=mock_user.id,
        organization_id=mock_organization.id,
        role=UserRole.ADMIN,
    )


@pytest.fixture
def auth_headers(mock_user) -> dict[str, str]:
    """Create authorization headers with valid JWT."""
    from jiraflow.auth.jwt import create_access_token

    token = create_access_token(user_id=mock_user.id)
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def db_user(mock_user, db_init):
    """Ensure the mock user exists in the database."""
    from jiraflow.core.database import db
    from jiraflow.core.models import UserModel

    async with db.session() as session:
        # Check if user exists by email
        from sqlalchemy import select

        stmt = select(UserModel).where(UserModel.email == mock_user.email)
        result = await session.execute(stmt)
        existing_user = result.scalars().first()

        if not existing_user:
            user = UserModel(
                id=mock_user.id,
                email=mock_user.email,
                full_name=mock_user.full_name,
                password_hash=mock_user.password_hash,
                is_active=mock_user.is_active,
                email_verified=mock_user.email_verified,
            )
            session.add(user)
            await session.commit()
        else:
            # Update mock_user ID to match DB
            mock_user.id = existing_user.id

    return mock_user


@pytest.fixture
def mock_anthropic():
    """Mock Anthropic client for AI tests."""
    with patch("anthropic.AsyncAnthropic") as mock:
        client = AsyncMock()
        mock.return_value = client

        # Mock message response
        message = MagicMock()
        message.content = [MagicMock(text='{"category": "bug_fix", "complexity": "moderate"}')]
        message.usage = MagicMock(input_tokens=100, output_tokens=50)
        client.messages.create = AsyncMock(return_value=message)

        yield client


@pytest.fixture
def mock_stripe():
    """Mock Stripe client for billing tests."""
    with (
        patch("stripe.checkout.Session") as session_mock,
        patch("stripe.Subscription") as sub_mock,
        patch("stripe.Customer") as customer_mock,
    ):
        session_mock.create = MagicMock(
            return_value=MagicMock(url="https://checkout.stripe.com/test")
        )
        sub_mock.create = MagicMock(return_value=MagicMock(id="sub_test", status="active"))
        customer_mock.create = MagicMock(return_value=MagicMock(id="cus_test"))

        yield {
            "session": session_mock,
            "subscription": sub_mock,
            "customer": customer_mock,
        }


@pytest.fixture
def mock_jira_client():
    """Mock Jira client for integration tests."""
    with patch("jiraflow.integrations.jira.JiraClient") as mock:
        client = AsyncMock()
        mock.return_value = client

        client.get_issue = AsyncMock(
            return_value={
                "key": "TEST-123",
                "fields": {
                    "summary": "Test Issue",
                    "description": {"content": []},
                    "issuetype": {"name": "Bug"},
                    "priority": {"name": "High"},
                },
            }
        )

        yield client


@pytest.fixture
def mock_github_client():
    """Mock GitHub client for integration tests."""
    with patch("jiraflow.integrations.github.GitHubClient") as mock:
        client = AsyncMock()
        mock.return_value = client

        client.get_repository = AsyncMock(
            return_value=MagicMock(
                name="test-repo",
                full_name="org/test-repo",
                default_branch="main",
            )
        )

        yield client
