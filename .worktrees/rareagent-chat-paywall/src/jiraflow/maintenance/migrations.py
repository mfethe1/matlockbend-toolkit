"""
Database migrations management system.
"""

import asyncio
import hashlib
import importlib.util
import re
import time
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import Any

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class MigrationStatus(str, Enum):
    """Status of a migration."""

    PENDING = "pending"
    APPLIED = "applied"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


class MigrationHistory(BaseModel):
    """Record of a migration execution."""

    version: str
    name: str
    status: MigrationStatus
    checksum: str
    applied_at: datetime | None = None
    rolled_back_at: datetime | None = None
    execution_time_ms: float = 0
    error: str | None = None


class Migration(BaseModel):
    """A database migration."""

    version: str
    name: str
    description: str = ""
    checksum: str
    up_sql: str | None = None
    down_sql: str | None = None
    up_func: Any = None  # Callable for programmatic migrations
    down_func: Any = None
    dependencies: list[str] = Field(default_factory=list)

    class Config:
        arbitrary_types_allowed = True


class MigrationManager:
    """
    Database migration management system.

    Features:
    - Version-controlled migrations
    - Checksum verification
    - Rollback support
    - Dependency ordering
    - Dry-run mode
    - Migration history tracking
    """

    def __init__(
        self,
        migrations_dir: str | Path = "migrations",
        history_table: str = "migration_history",
    ):
        self.migrations_dir = Path(migrations_dir)
        self.history_table = history_table
        self._migrations: dict[str, Migration] = {}
        self._history: dict[str, MigrationHistory] = {}
        self._db_connection: Any = None

    def set_connection(self, connection: Any) -> None:
        """Set database connection for executing migrations."""
        self._db_connection = connection

    def _compute_checksum(self, content: str) -> str:
        """Compute checksum for migration content."""
        return hashlib.sha256(content.encode()).hexdigest()[:16]

    def _parse_version(self, filename: str) -> tuple[str, str]:
        """Parse version and name from filename."""
        # Expected format: V001_create_users_table.sql or V001_create_users_table.py
        match = re.match(r"V(\d+)_(.+)\.(sql|py)$", filename)
        if not match:
            raise ValueError(f"Invalid migration filename: {filename}")

        version = match.group(1).zfill(6)
        name = match.group(2)
        return version, name

    def load_migrations(self) -> list[Migration]:
        """Load all migrations from the migrations directory."""
        if not self.migrations_dir.exists():
            logger.warning("migrations_dir_not_found", path=str(self.migrations_dir))
            return []

        migrations = []

        for filepath in sorted(self.migrations_dir.glob("V*")):
            try:
                version, name = self._parse_version(filepath.name)

                if filepath.suffix == ".sql":
                    content = filepath.read_text()

                    # Split into up/down sections
                    up_sql = content
                    down_sql = None

                    if "-- DOWN" in content:
                        parts = content.split("-- DOWN")
                        up_sql = parts[0].replace("-- UP", "").strip()
                        down_sql = parts[1].strip() if len(parts) > 1 else None

                    migration = Migration(
                        version=version,
                        name=name,
                        checksum=self._compute_checksum(content),
                        up_sql=up_sql,
                        down_sql=down_sql,
                    )

                elif filepath.suffix == ".py":
                    # Load Python migration module
                    spec = importlib.util.spec_from_file_location(
                        f"migration_{version}",
                        filepath,
                    )
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)

                    content = filepath.read_text()
                    migration = Migration(
                        version=version,
                        name=name,
                        description=getattr(module, "DESCRIPTION", ""),
                        checksum=self._compute_checksum(content),
                        up_func=getattr(module, "up", None),
                        down_func=getattr(module, "down", None),
                        dependencies=getattr(module, "DEPENDENCIES", []),
                    )

                else:
                    continue

                self._migrations[version] = migration
                migrations.append(migration)

                logger.debug(
                    "migration_loaded",
                    version=version,
                    name=name,
                )

            except Exception as e:
                logger.error(
                    "migration_load_failed",
                    filepath=str(filepath),
                    error=str(e),
                )

        return migrations

    async def load_history(self) -> dict[str, MigrationHistory]:
        """Load migration history from database."""
        if not self._db_connection:
            return {}

        try:
            # This would query the actual database
            # For now, return empty dict as placeholder
            # results = await self._db_connection.fetch(query)
            # for row in results:
            #     self._history[row['version']] = MigrationHistory(**row)

            return self._history

        except Exception as e:
            logger.warning(
                "migration_history_load_failed",
                error=str(e),
            )
            return {}

    async def _record_history(self, history: MigrationHistory) -> None:
        """Record migration history to database."""
        self._history[history.version] = history

        if self._db_connection:
            # Insert/update history record
            pass

    def get_pending(self) -> list[Migration]:
        """Get list of pending migrations."""
        pending = []

        for version, migration in sorted(self._migrations.items()):
            history = self._history.get(version)
            if not history or history.status != MigrationStatus.APPLIED:
                pending.append(migration)

        return pending

    def _resolve_order(self, migrations: list[Migration]) -> list[Migration]:
        """Resolve migration order based on dependencies."""
        ordered = []
        resolved = set()

        def resolve(migration: Migration):
            if migration.version in resolved:
                return

            for dep in migration.dependencies:
                dep_migration = self._migrations.get(dep)
                if dep_migration:
                    resolve(dep_migration)

            ordered.append(migration)
            resolved.add(migration.version)

        for migration in migrations:
            resolve(migration)

        return ordered

    async def migrate(
        self,
        target_version: str | None = None,
        dry_run: bool = False,
    ) -> list[MigrationHistory]:
        """
        Run pending migrations.

        Args:
            target_version: Stop at this version (inclusive)
            dry_run: Preview changes without applying

        Returns:
            List of migration history records
        """
        await self.load_history()
        pending = self.get_pending()

        if target_version:
            pending = [m for m in pending if m.version <= target_version]

        pending = self._resolve_order(pending)
        results = []

        logger.info(
            "migration_starting",
            pending_count=len(pending),
            dry_run=dry_run,
        )

        for migration in pending:
            history = MigrationHistory(
                version=migration.version,
                name=migration.name,
                status=MigrationStatus.PENDING,
                checksum=migration.checksum,
            )

            if dry_run:
                logger.info(
                    "migration_dry_run",
                    version=migration.version,
                    name=migration.name,
                )
                results.append(history)
                continue

            start_time = time.time()

            try:
                # Execute migration
                if migration.up_sql:
                    if self._db_connection:
                        await self._db_connection.execute(migration.up_sql)
                elif migration.up_func:
                    if asyncio.iscoroutinefunction(migration.up_func):
                        await migration.up_func(self._db_connection)
                    else:
                        migration.up_func(self._db_connection)

                history.status = MigrationStatus.APPLIED
                history.applied_at = datetime.now(UTC)
                history.execution_time_ms = (time.time() - start_time) * 1000

                logger.info(
                    "migration_applied",
                    version=migration.version,
                    name=migration.name,
                    execution_time_ms=history.execution_time_ms,
                )

            except Exception as e:
                history.status = MigrationStatus.FAILED
                history.error = str(e)
                history.execution_time_ms = (time.time() - start_time) * 1000

                logger.error(
                    "migration_failed",
                    version=migration.version,
                    name=migration.name,
                    error=str(e),
                )

                await self._record_history(history)
                results.append(history)
                raise

            await self._record_history(history)
            results.append(history)

        return results

    async def rollback(
        self,
        target_version: str | None = None,
        steps: int = 1,
        dry_run: bool = False,
    ) -> list[MigrationHistory]:
        """
        Rollback applied migrations.

        Args:
            target_version: Rollback to this version (exclusive)
            steps: Number of migrations to rollback
            dry_run: Preview changes without applying

        Returns:
            List of migration history records
        """
        await self.load_history()

        # Get applied migrations in reverse order
        applied = [
            (v, h)
            for v, h in sorted(self._history.items(), reverse=True)
            if h.status == MigrationStatus.APPLIED
        ]

        if target_version:
            applied = [(v, h) for v, h in applied if v > target_version]
        else:
            applied = applied[:steps]

        results = []

        logger.info(
            "rollback_starting",
            count=len(applied),
            dry_run=dry_run,
        )

        for version, history in applied:
            migration = self._migrations.get(version)
            if not migration:
                logger.warning(
                    "migration_not_found_for_rollback",
                    version=version,
                )
                continue

            if dry_run:
                logger.info(
                    "rollback_dry_run",
                    version=version,
                    name=migration.name,
                )
                results.append(history)
                continue

            time.time()

            try:
                # Execute rollback
                if migration.down_sql:
                    if self._db_connection:
                        await self._db_connection.execute(migration.down_sql)
                elif migration.down_func:
                    if asyncio.iscoroutinefunction(migration.down_func):
                        await migration.down_func(self._db_connection)
                    else:
                        migration.down_func(self._db_connection)
                else:
                    logger.warning(
                        "no_rollback_available",
                        version=version,
                    )
                    continue

                history.status = MigrationStatus.ROLLED_BACK
                history.rolled_back_at = datetime.now(UTC)

                logger.info(
                    "migration_rolled_back",
                    version=version,
                    name=migration.name,
                )

            except Exception as e:
                logger.error(
                    "rollback_failed",
                    version=version,
                    error=str(e),
                )
                raise

            await self._record_history(history)
            results.append(history)

        return results

    def verify_checksums(self) -> list[tuple[str, str, str]]:
        """
        Verify that applied migrations haven't been modified.

        Returns:
            List of (version, expected, actual) for mismatched checksums
        """
        mismatches = []

        for version, history in self._history.items():
            if history.status != MigrationStatus.APPLIED:
                continue

            migration = self._migrations.get(version)
            if not migration:
                continue

            if migration.checksum != history.checksum:
                mismatches.append(
                    (
                        version,
                        history.checksum,
                        migration.checksum,
                    )
                )

                logger.warning(
                    "migration_checksum_mismatch",
                    version=version,
                    expected=history.checksum,
                    actual=migration.checksum,
                )

        return mismatches

    def get_status(self) -> dict[str, Any]:
        """Get migration status summary."""
        applied = sum(1 for h in self._history.values() if h.status == MigrationStatus.APPLIED)
        pending = len(self.get_pending())
        failed = sum(1 for h in self._history.values() if h.status == MigrationStatus.FAILED)

        return {
            "total_migrations": len(self._migrations),
            "applied": applied,
            "pending": pending,
            "failed": failed,
            "latest_version": max(self._history.keys()) if self._history else None,
            "checksum_mismatches": len(self.verify_checksums()),
        }

    def generate_migration(
        self,
        name: str,
        description: str = "",
        sql: bool = True,
    ) -> Path:
        """Generate a new migration file."""
        # Find next version number
        existing = list(self._migrations.keys())
        next_num = max(int(v) for v in existing) + 1 if existing else 1
        version = str(next_num).zfill(6)

        # Sanitize name
        safe_name = re.sub(r"[^a-z0-9_]", "_", name.lower())

        if sql:
            filename = f"V{version}_{safe_name}.sql"
            content = f"""-- Migration: {name}
-- Description: {description}
-- Created: {datetime.now(UTC).isoformat()}

-- UP
-- Add your forward migration SQL here

-- DOWN
-- Add your rollback migration SQL here
"""
        else:
            filename = f"V{version}_{safe_name}.py"
            content = f'''"""
Migration: {name}
Description: {description}
Created: {datetime.now(UTC).isoformat()}
"""

DESCRIPTION = "{description}"
DEPENDENCIES = []  # List of version numbers this depends on


async def up(connection):
    """Apply migration."""
    pass


async def down(connection):
    """Rollback migration."""
    pass
'''

        filepath = self.migrations_dir / filename
        self.migrations_dir.mkdir(parents=True, exist_ok=True)
        filepath.write_text(content)

        logger.info(
            "migration_generated",
            version=version,
            name=name,
            filepath=str(filepath),
        )

        return filepath


# Global migration manager
migration_manager = MigrationManager()
