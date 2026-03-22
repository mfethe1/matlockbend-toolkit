"""
Database configuration with connection pooling and async support.
Designed for horizontal scaling with proper connection management.
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import structlog
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import AsyncAdaptedQueuePool, NullPool

from jiraflow.core.config import settings

logger = structlog.get_logger()


class Base(DeclarativeBase):
    """Base class for all database models."""

    pass


class DatabaseManager:
    """
    Manages database connections with pooling for scalability.

    Features:
    - Async connection pooling with configurable size
    - Connection health checks
    - Automatic reconnection on failure
    - Support for read replicas (future)
    - Connection metrics for monitoring
    """

    def __init__(self):
        self._engine: AsyncEngine | None = None
        self._session_factory: async_sessionmaker[AsyncSession] | None = None
        self._read_engine: AsyncEngine | None = None  # For read replicas

    @property
    def engine(self) -> AsyncEngine:
        """Get the database engine, creating if needed."""
        if self._engine is None:
            raise RuntimeError("Database not initialized. Call init() first.")
        return self._engine

    @property
    def session_factory(self) -> async_sessionmaker[AsyncSession]:
        """Get the session factory."""
        if self._session_factory is None:
            raise RuntimeError("Database not initialized. Call init() first.")
        return self._session_factory

    def init(
        self,
        database_url: str | None = None,
        pool_size: int = 20,
        max_overflow: int = 10,
        pool_timeout: float = 30.0,
        pool_recycle: int = 1800,
        echo: bool = False,
    ) -> None:
        """
        Initialize database engine with connection pooling.

        Args:
            database_url: Database connection URL
            pool_size: Number of connections to keep in pool
            max_overflow: Max connections above pool_size
            pool_timeout: Seconds to wait for connection from pool
            pool_recycle: Recycle connections after N seconds
            echo: Echo SQL statements for debugging
        """
        # Skip if already initialized (for tests and multi-init scenarios)
        if self._engine is not None:
            logger.debug("database_already_initialized_skipping")
            return

        if database_url:
            url = database_url
        elif hasattr(settings.database.url, "get_secret_value"):
            url = settings.database.url.get_secret_value()
        else:
            url = str(settings.database.url)

        # Convert to async URL if needed
        if url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+asyncpg://", 1)

        # Determine pool class based on environment
        if "sqlite" in url and ":memory:" in url:
            from sqlalchemy.pool import StaticPool

            poolclass = StaticPool
            pool_kwargs = {"connect_args": {"check_same_thread": False}}
        elif settings.environment == "test":
            # Use NullPool for testing to avoid connection issues
            poolclass = NullPool
            pool_kwargs = {}
        else:
            poolclass = AsyncAdaptedQueuePool
            pool_kwargs = {
                "pool_size": pool_size,
                "max_overflow": max_overflow,
                "pool_timeout": pool_timeout,
                "pool_recycle": pool_recycle,
                "pool_pre_ping": True,  # Verify connections before use
            }

        self._engine = create_async_engine(
            url,
            echo=echo,
            poolclass=poolclass,
            **pool_kwargs,
        )

        self._session_factory = async_sessionmaker(
            self._engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
        )

        # Set up connection event listeners for metrics
        self._setup_event_listeners()

        logger.info(
            "database_initialized",
            pool_size=pool_size,
            max_overflow=max_overflow,
        )

    def _setup_event_listeners(self) -> None:
        """Set up SQLAlchemy event listeners for monitoring."""
        sync_engine = self._engine.sync_engine

        @event.listens_for(sync_engine, "connect")
        def on_connect(dbapi_conn, connection_record):
            logger.debug("database_connection_created")

        @event.listens_for(sync_engine, "checkout")
        def on_checkout(dbapi_conn, connection_record, connection_proxy):
            logger.debug("database_connection_checkout")

        @event.listens_for(sync_engine, "checkin")
        def on_checkin(dbapi_conn, connection_record):
            logger.debug("database_connection_checkin")

    async def close(self) -> None:
        """Close all database connections."""
        if self._engine:
            await self._engine.dispose()
            self._engine = None
            self._session_factory = None
            logger.info("database_closed")

    @asynccontextmanager
    async def session(self) -> AsyncGenerator[AsyncSession, None]:
        """
        Get a database session with automatic cleanup.

        Usage:
            async with db.session() as session:
                result = await session.execute(query)
        """
        session = self.session_factory()
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

    async def health_check(self) -> dict[str, any]:
        """
        Check database health and return status.

        Returns:
            Dict with status and pool statistics
        """
        try:
            async with self.session() as session:
                await session.execute(text("SELECT 1"))

            pool = self._engine.pool
            return {
                "status": "healthy",
                "pool_size": pool.size() if hasattr(pool, "size") else 0,
                "checked_in": pool.checkedin() if hasattr(pool, "checkedin") else 0,
                "checked_out": pool.checkedout() if hasattr(pool, "checkedout") else 0,
                "overflow": pool.overflow() if hasattr(pool, "overflow") else 0,
            }
        except Exception as e:
            logger.error("database_health_check_failed", error=str(e))
            return {
                "status": "unhealthy",
                "error": str(e),
            }


# Global database manager instance
db = DatabaseManager()


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency for getting database sessions.

    Usage:
        @router.get("/items")
        async def get_items(session: AsyncSession = Depends(get_session)):
            ...
    """
    async with db.session() as session:
        yield session
