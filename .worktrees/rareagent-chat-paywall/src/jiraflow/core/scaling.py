"""
Horizontal scaling support for distributed deployment.
Handles instance registration, leader election, and distributed coordination.
"""

import asyncio
import os
import socket
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

import structlog

from jiraflow.core.cache import cache

logger = structlog.get_logger()


class InstanceRegistry:
    """
    Manages instance registration for horizontal scaling.

    Features:
    - Instance heartbeat and health tracking
    - Automatic deregistration on failure
    - Instance metadata storage
    - Leader election support
    """

    def __init__(
        self,
        namespace: str = "jiraflow",
        heartbeat_interval: int = 10,
        instance_ttl: int = 30,
    ):
        self.namespace = namespace
        self.heartbeat_interval = heartbeat_interval
        self.instance_ttl = instance_ttl
        self.instance_id = self._generate_instance_id()
        self._heartbeat_task: asyncio.Task | None = None
        self._running = False

    def _generate_instance_id(self) -> str:
        """Generate unique instance identifier."""
        hostname = socket.gethostname()
        pid = os.getpid()
        unique = uuid4().hex[:8]
        return f"{hostname}-{pid}-{unique}"

    def _make_key(self, key: str) -> str:
        """Create namespaced key."""
        return f"{self.namespace}:scaling:{key}"

    async def register(self, metadata: dict[str, Any] | None = None) -> None:
        """
        Register this instance with the cluster.

        Args:
            metadata: Additional instance metadata
        """
        instance_data = {
            "id": self.instance_id,
            "hostname": socket.gethostname(),
            "pid": os.getpid(),
            "registered_at": datetime.now(UTC).isoformat(),
            "last_heartbeat": datetime.now(UTC).isoformat(),
            **(metadata or {}),
        }

        # Register instance
        instances_key = self._make_key("instances")
        await cache.client.hset(
            instances_key,
            self.instance_id,
            str(instance_data),
        )

        # Set instance TTL key for automatic cleanup
        ttl_key = self._make_key(f"instance:{self.instance_id}:alive")
        await cache.client.setex(ttl_key, self.instance_ttl, "1")

        # Start heartbeat
        self._running = True
        self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())

        logger.info(
            "instance_registered",
            instance_id=self.instance_id,
            hostname=socket.gethostname(),
        )

    async def deregister(self) -> None:
        """Deregister this instance from the cluster."""
        self._running = False

        if self._heartbeat_task:
            self._heartbeat_task.cancel()
            try:
                await self._heartbeat_task
            except asyncio.CancelledError:
                pass

        # Remove from instances
        instances_key = self._make_key("instances")
        await cache.client.hdel(instances_key, self.instance_id)

        # Remove TTL key
        ttl_key = self._make_key(f"instance:{self.instance_id}:alive")
        await cache.client.delete(ttl_key)

        # Release leader if held
        await self._release_leadership()

        logger.info("instance_deregistered", instance_id=self.instance_id)

    async def _heartbeat_loop(self) -> None:
        """Send periodic heartbeats."""
        while self._running:
            try:
                await self._send_heartbeat()
                await asyncio.sleep(self.heartbeat_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("heartbeat_error", error=str(e))
                await asyncio.sleep(self.heartbeat_interval)

    async def _send_heartbeat(self) -> None:
        """Send heartbeat to indicate instance is alive."""
        ttl_key = self._make_key(f"instance:{self.instance_id}:alive")
        await cache.client.setex(ttl_key, self.instance_ttl, "1")

        # Update last heartbeat time
        instances_key = self._make_key("instances")
        instance_data = await cache.client.hget(instances_key, self.instance_id)
        if instance_data:
            data = eval(instance_data)  # Safe since we control the data
            data["last_heartbeat"] = datetime.now(UTC).isoformat()
            await cache.client.hset(instances_key, self.instance_id, str(data))

    async def get_active_instances(self) -> list[dict[str, Any]]:
        """Get list of active instances."""
        instances_key = self._make_key("instances")
        all_instances = await cache.client.hgetall(instances_key)

        active = []
        for instance_id, data in all_instances.items():
            if isinstance(instance_id, bytes):
                instance_id = instance_id.decode()
            if isinstance(data, bytes):
                data = data.decode()

            ttl_key = self._make_key(f"instance:{instance_id}:alive")
            is_alive = await cache.client.exists(ttl_key)

            if is_alive:
                active.append(eval(data))
            else:
                # Clean up dead instance
                await cache.client.hdel(instances_key, instance_id)

        return active

    async def acquire_leadership(self, role: str = "primary") -> bool:
        """
        Attempt to acquire leadership for a role.

        Uses Redis SETNX for distributed lock-based leader election.

        Args:
            role: Leadership role name

        Returns:
            True if leadership acquired
        """
        leader_key = self._make_key(f"leader:{role}")

        # Try to acquire leadership
        acquired = await cache.client.set(
            leader_key,
            self.instance_id,
            nx=True,  # Only set if not exists
            ex=self.instance_ttl * 2,  # Leader TTL
        )

        if acquired:
            logger.info(
                "leadership_acquired",
                instance_id=self.instance_id,
                role=role,
            )
            return True

        # Check if we already hold leadership
        current_leader = await cache.client.get(leader_key)
        if current_leader:
            if isinstance(current_leader, bytes):
                current_leader = current_leader.decode()
            if current_leader == self.instance_id:
                # Refresh leadership TTL
                await cache.client.expire(leader_key, self.instance_ttl * 2)
                return True

        return False

    async def is_leader(self, role: str = "primary") -> bool:
        """Check if this instance is the leader for a role."""
        leader_key = self._make_key(f"leader:{role}")
        current_leader = await cache.client.get(leader_key)

        if current_leader:
            if isinstance(current_leader, bytes):
                current_leader = current_leader.decode()
            return current_leader == self.instance_id

        return False

    async def get_leader(self, role: str = "primary") -> str | None:
        """Get the current leader for a role."""
        leader_key = self._make_key(f"leader:{role}")
        leader = await cache.client.get(leader_key)

        if leader:
            if isinstance(leader, bytes):
                leader = leader.decode()
            return leader

        return None

    async def _release_leadership(self) -> None:
        """Release any held leadership roles."""
        # Find and release leadership for all roles
        pattern = self._make_key("leader:*")
        async for key in cache.client.scan_iter(match=pattern):
            if isinstance(key, bytes):
                key = key.decode()

            leader = await cache.client.get(key)
            if leader:
                if isinstance(leader, bytes):
                    leader = leader.decode()
                if leader == self.instance_id:
                    await cache.client.delete(key)
                    role = key.split(":")[-1]
                    logger.info("leadership_released", role=role)


class DistributedLock:
    """
    Distributed lock for coordinating across instances.

    Uses Redis for lock state with automatic expiration.
    """

    def __init__(self, name: str, timeout: float = 10.0, namespace: str = "jiraflow"):
        self.name = name
        self.timeout = timeout
        self.namespace = namespace
        self._lock_id = uuid4().hex

    def _make_key(self) -> str:
        """Create lock key."""
        return f"{self.namespace}:lock:{self.name}"

    async def acquire(self, blocking: bool = True, timeout: float | None = None) -> bool:
        """
        Acquire the lock.

        Args:
            blocking: Wait for lock if not available
            timeout: Max time to wait (None = use lock timeout)

        Returns:
            True if lock acquired
        """
        key = self._make_key()
        wait_timeout = timeout or self.timeout

        if blocking:
            start = datetime.now(UTC)
            while (datetime.now(UTC) - start).total_seconds() < wait_timeout:
                acquired = await cache.client.set(
                    key,
                    self._lock_id,
                    nx=True,
                    ex=int(self.timeout),
                )
                if acquired:
                    return True
                await asyncio.sleep(0.1)
            return False
        else:
            acquired = await cache.client.set(
                key,
                self._lock_id,
                nx=True,
                ex=int(self.timeout),
            )
            return bool(acquired)

    async def release(self) -> bool:
        """
        Release the lock.

        Only releases if we hold the lock.

        Returns:
            True if lock was released
        """
        key = self._make_key()

        # Lua script for atomic check-and-delete
        script = """
        if redis.call("get", KEYS[1]) == ARGV[1] then
            return redis.call("del", KEYS[1])
        else
            return 0
        end
        """

        result = await cache.client.eval(script, 1, key, self._lock_id)
        return result == 1

    async def __aenter__(self):
        """Async context manager entry."""
        if not await self.acquire():
            raise RuntimeError(f"Could not acquire lock: {self.name}")
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.release()


class TaskCoordinator:
    """
    Coordinates distributed task execution across instances.

    Ensures tasks run on exactly one instance even with multiple workers.
    """

    def __init__(self, namespace: str = "jiraflow"):
        self.namespace = namespace

    def _make_key(self, task_id: str) -> str:
        """Create task key."""
        return f"{self.namespace}:task:{task_id}"

    async def claim_task(
        self,
        task_id: str,
        instance_id: str,
        ttl: int = 300,
    ) -> bool:
        """
        Claim a task for execution.

        Args:
            task_id: Unique task identifier
            instance_id: Instance claiming the task
            ttl: Task claim TTL in seconds

        Returns:
            True if task claimed successfully
        """
        key = self._make_key(task_id)

        claimed = await cache.client.set(
            key,
            instance_id,
            nx=True,
            ex=ttl,
        )

        if claimed:
            logger.debug(
                "task_claimed",
                task_id=task_id,
                instance_id=instance_id,
            )

        return bool(claimed)

    async def release_task(self, task_id: str, instance_id: str) -> bool:
        """
        Release a claimed task.

        Args:
            task_id: Task identifier
            instance_id: Instance releasing the task

        Returns:
            True if released successfully
        """
        key = self._make_key(task_id)

        # Only release if we hold the claim
        current = await cache.client.get(key)
        if current:
            if isinstance(current, bytes):
                current = current.decode()
            if current == instance_id:
                await cache.client.delete(key)
                return True

        return False

    async def is_task_claimed(self, task_id: str) -> bool:
        """Check if a task is claimed."""
        key = self._make_key(task_id)
        return await cache.client.exists(key)

    async def get_task_owner(self, task_id: str) -> str | None:
        """Get the instance that owns a task."""
        key = self._make_key(task_id)
        owner = await cache.client.get(key)

        if owner:
            if isinstance(owner, bytes):
                owner = owner.decode()
            return owner

        return None


# Global instance registry
instance_registry = InstanceRegistry()
task_coordinator = TaskCoordinator()


def run_on_leader_only(role: str = "primary"):
    """
    Decorator to run function only on leader instance.

    Usage:
        @run_on_leader_only("scheduler")
        async def scheduled_cleanup():
            ...
    """

    def decorator(func: Callable):
        async def wrapper(*args, **kwargs):
            if await instance_registry.is_leader(role):
                return await func(*args, **kwargs)
            else:
                logger.debug(
                    "skipped_non_leader",
                    function=func.__name__,
                    role=role,
                )
                return None

        return wrapper

    return decorator
