"""
Service discovery and registry for distributed systems.
"""

import asyncio
import random
from collections.abc import Callable
from datetime import UTC, datetime
from enum import Enum
from typing import Any


def utcnow() -> datetime:
    """Timezone-aware UTC 'now' for safe datetime arithmetic."""
    return datetime.now(UTC)

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class ServiceStatus(str, Enum):
    """Status of a service instance."""

    STARTING = "starting"
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    DRAINING = "draining"  # Preparing to shut down
    STOPPED = "stopped"


class LoadBalanceStrategy(str, Enum):
    """Load balancing strategies."""

    ROUND_ROBIN = "round_robin"
    RANDOM = "random"
    LEAST_CONNECTIONS = "least_connections"
    WEIGHTED = "weighted"
    CONSISTENT_HASH = "consistent_hash"


class ServiceInstance(BaseModel):
    """A service instance in the registry."""

    id: str
    service_name: str
    host: str
    port: int
    status: ServiceStatus = ServiceStatus.STARTING
    weight: int = 100  # For weighted load balancing
    metadata: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)
    registered_at: datetime = Field(default_factory=utcnow)
    last_heartbeat: datetime = Field(default_factory=utcnow)
    health_check_url: str | None = None
    active_connections: int = 0
    version: str = "1.0.0"
    zone: str = "default"

    @property
    def address(self) -> str:
        """Get full address."""
        return f"{self.host}:{self.port}"


class ServiceDefinition(BaseModel):
    """Definition of a service type."""

    name: str
    description: str = ""
    health_check_interval: int = 30  # seconds
    heartbeat_timeout: int = 90  # seconds
    min_instances: int = 1
    max_instances: int | None = None
    load_balance_strategy: LoadBalanceStrategy = LoadBalanceStrategy.ROUND_ROBIN
    required_tags: list[str] = Field(default_factory=list)


class ServiceRegistry:
    """
    Service discovery and registration system.

    Features:
    - Service registration/deregistration
    - Health checking
    - Load balancing
    - Service lookup
    - Instance metadata
    """

    def __init__(
        self,
        heartbeat_interval: int = 30,
        cleanup_interval: int = 60,
        time_provider: Callable[[], datetime] = utcnow,
    ):
        self.heartbeat_interval = heartbeat_interval
        self.cleanup_interval = cleanup_interval
        self._now = time_provider

        self._services: dict[str, ServiceDefinition] = {}
        self._instances: dict[str, ServiceInstance] = {}
        self._by_service: dict[str, list[str]] = {}  # service_name -> [instance_ids]
        self._round_robin_index: dict[str, int] = {}
        self._watchers: dict[str, list[Callable]] = {}
        self._cleanup_task: asyncio.Task | None = None
        self._stop_event = asyncio.Event()

    def define_service(
        self,
        name: str,
        description: str = "",
        **kwargs,
    ) -> ServiceDefinition:
        """Define a service type."""
        service = ServiceDefinition(
            name=name,
            description=description,
            **kwargs,
        )
        self._services[name] = service

        if name not in self._by_service:
            self._by_service[name] = []

        logger.info(
            "service_defined",
            name=name,
            load_balance=service.load_balance_strategy.value,
        )

        return service

    def register(
        self,
        service_name: str,
        host: str,
        port: int,
        instance_id: str | None = None,
        **kwargs,
    ) -> ServiceInstance:
        """Register a service instance."""
        if instance_id is None:
            instance_id = f"{service_name}_{host}_{port}_{self._now().timestamp()}"

        instance = ServiceInstance(
            id=instance_id,
            service_name=service_name,
            host=host,
            port=port,
            **kwargs,
        )

        self._instances[instance_id] = instance

        if service_name not in self._by_service:
            self._by_service[service_name] = []
        self._by_service[service_name].append(instance_id)

        logger.info(
            "service_registered",
            instance_id=instance_id,
            service_name=service_name,
            address=instance.address,
        )

        # Notify watchers
        self._notify_watchers(service_name, "registered", instance)

        return instance

    def deregister(self, instance_id: str) -> None:
        """Deregister a service instance."""
        instance = self._instances.pop(instance_id, None)
        if not instance:
            return

        if instance.service_name in self._by_service:
            self._by_service[instance.service_name] = [
                id for id in self._by_service[instance.service_name] if id != instance_id
            ]

        logger.info(
            "service_deregistered",
            instance_id=instance_id,
            service_name=instance.service_name,
        )

        # Notify watchers
        self._notify_watchers(instance.service_name, "deregistered", instance)

    def heartbeat(self, instance_id: str) -> bool:
        """Update heartbeat for an instance."""
        instance = self._instances.get(instance_id)
        if not instance:
            return False

        instance.last_heartbeat = self._now()

        if instance.status == ServiceStatus.STARTING:
            instance.status = ServiceStatus.HEALTHY

        return True

    def update_status(
        self,
        instance_id: str,
        status: ServiceStatus,
    ) -> ServiceInstance | None:
        """Update instance status."""
        instance = self._instances.get(instance_id)
        if not instance:
            return None

        old_status = instance.status
        instance.status = status

        if old_status != status:
            logger.info(
                "service_status_changed",
                instance_id=instance_id,
                old_status=old_status.value,
                new_status=status.value,
            )

            self._notify_watchers(
                instance.service_name,
                "status_changed",
                instance,
            )

        return instance

    def get_instance(self, instance_id: str) -> ServiceInstance | None:
        """Get a specific instance."""
        return self._instances.get(instance_id)

    def get_instances(
        self,
        service_name: str,
        status: ServiceStatus | None = None,
        zone: str | None = None,
        tags: list[str] | None = None,
    ) -> list[ServiceInstance]:
        """Get all instances of a service with optional filtering."""
        instance_ids = self._by_service.get(service_name, [])
        instances = [self._instances[id] for id in instance_ids if id in self._instances]

        if status:
            instances = [i for i in instances if i.status == status]

        if zone:
            instances = [i for i in instances if i.zone == zone]

        if tags:
            instances = [i for i in instances if all(tag in i.tags for tag in tags)]

        return instances

    def get_healthy_instances(self, service_name: str) -> list[ServiceInstance]:
        """Get healthy instances of a service."""
        return self.get_instances(service_name, status=ServiceStatus.HEALTHY)

    def discover(
        self,
        service_name: str,
        prefer_zone: str | None = None,
    ) -> ServiceInstance | None:
        """
        Discover a service instance using load balancing.

        Args:
            service_name: Name of the service
            prefer_zone: Prefer instances in this zone

        Returns:
            Selected service instance or None
        """
        instances = self.get_healthy_instances(service_name)
        if not instances:
            return None

        # Zone preference
        if prefer_zone:
            zone_instances = [i for i in instances if i.zone == prefer_zone]
            if zone_instances:
                instances = zone_instances

        # Get load balance strategy
        service = self._services.get(service_name)
        strategy = service.load_balance_strategy if service else LoadBalanceStrategy.ROUND_ROBIN

        # Select instance based on strategy
        if strategy == LoadBalanceStrategy.ROUND_ROBIN:
            idx = self._round_robin_index.get(service_name, 0)
            instance = instances[idx % len(instances)]
            self._round_robin_index[service_name] = idx + 1

        elif strategy == LoadBalanceStrategy.RANDOM:
            instance = random.choice(instances)

        elif strategy == LoadBalanceStrategy.LEAST_CONNECTIONS:
            instance = min(instances, key=lambda i: i.active_connections)

        elif strategy == LoadBalanceStrategy.WEIGHTED:
            # Weighted random selection
            total_weight = sum(i.weight for i in instances)
            r = random.randint(1, total_weight)
            cumulative = 0
            for i in instances:
                cumulative += i.weight
                if r <= cumulative:
                    instance = i
                    break
            else:
                instance = instances[0]

        else:
            instance = instances[0]

        return instance

    def watch(
        self,
        service_name: str,
        callback: Callable,
    ) -> None:
        """Register a watcher for service changes."""
        if service_name not in self._watchers:
            self._watchers[service_name] = []
        self._watchers[service_name].append(callback)

    def _notify_watchers(
        self,
        service_name: str,
        event: str,
        instance: ServiceInstance,
    ) -> None:
        """Notify watchers of service changes."""
        for callback in self._watchers.get(service_name, []):
            try:
                if asyncio.iscoroutinefunction(callback):
                    asyncio.create_task(callback(event, instance))
                else:
                    callback(event, instance)
            except Exception as e:
                logger.error(
                    "watcher_callback_error",
                    service_name=service_name,
                    error=str(e),
                )

    def cleanup_once(self) -> None:
        """Run a single cleanup pass.

        Exposed for unit tests and for deterministic operation.
        """
        now = self._now()

        for instance_id, instance in list(self._instances.items()):
            service = self._services.get(instance.service_name)
            timeout = service.heartbeat_timeout if service else 90

            age = (now - instance.last_heartbeat).total_seconds()

            if age > timeout:
                if instance.status != ServiceStatus.UNHEALTHY:
                    self.update_status(instance_id, ServiceStatus.UNHEALTHY)

                # Remove after double timeout
                if age > timeout * 2:
                    self.deregister(instance_id)

    async def _cleanup_loop(self) -> None:
        """Cleanup stale instances."""
        while not self._stop_event.is_set():
            self.cleanup_once()

            try:
                await asyncio.wait_for(
                    self._stop_event.wait(),
                    timeout=self.cleanup_interval,
                )
                break
            except TimeoutError:
                pass

    async def start(self) -> None:
        """Start the registry cleanup task."""
        if self._cleanup_task is not None:
            return

        self._stop_event.clear()
        self._cleanup_task = asyncio.create_task(self._cleanup_loop())
        logger.info("service_registry_started")

    async def stop(self) -> None:
        """Stop the registry."""
        self._stop_event.set()

        if self._cleanup_task:
            await self._cleanup_task
            self._cleanup_task = None

        logger.info("service_registry_stopped")

    def get_stats(self) -> dict[str, Any]:
        """Get registry statistics."""
        by_service = {}
        by_status = {}

        for service_name, instance_ids in self._by_service.items():
            by_service[service_name] = len(instance_ids)

        for instance in self._instances.values():
            status = instance.status.value
            by_status[status] = by_status.get(status, 0) + 1

        return {
            "total_services": len(self._services),
            "total_instances": len(self._instances),
            "instances_by_service": by_service,
            "instances_by_status": by_status,
        }


class ServiceClient:
    """
    Client for interacting with discovered services.

    Usage:
        client = ServiceClient(registry, "user-service")

        # Get a service instance
        instance = await client.get_instance()
        response = await http_client.get(f"http://{instance.address}/users")

        # Or use with connection tracking
        async with client.connection() as instance:
            response = await http_client.get(f"http://{instance.address}/users")
    """

    def __init__(
        self,
        registry: ServiceRegistry,
        service_name: str,
        prefer_zone: str | None = None,
    ):
        self.registry = registry
        self.service_name = service_name
        self.prefer_zone = prefer_zone

    async def get_instance(self) -> ServiceInstance | None:
        """Get a service instance."""
        return self.registry.discover(self.service_name, self.prefer_zone)

    class ConnectionContext:
        """Context manager for connection tracking."""

        def __init__(self, instance: ServiceInstance | None):
            self.instance = instance

        async def __aenter__(self) -> ServiceInstance | None:
            if self.instance:
                self.instance.active_connections += 1
            return self.instance

        async def __aexit__(self, exc_type, exc_val, exc_tb):
            if self.instance:
                self.instance.active_connections = max(0, self.instance.active_connections - 1)

    def connection(self) -> ConnectionContext:
        """Get a connection context for tracking."""
        instance = self.registry.discover(self.service_name, self.prefer_zone)
        return self.ConnectionContext(instance)


# Global service registry
service_registry = ServiceRegistry()

# Define common services
service_registry.define_service(
    "api-gateway",
    "Main API gateway service",
    min_instances=2,
    load_balance_strategy=LoadBalanceStrategy.LEAST_CONNECTIONS,
)

service_registry.define_service(
    "worker",
    "Background job worker",
    min_instances=1,
    load_balance_strategy=LoadBalanceStrategy.ROUND_ROBIN,
)

service_registry.define_service(
    "ai-processor",
    "AI/ML processing service",
    min_instances=1,
    load_balance_strategy=LoadBalanceStrategy.LEAST_CONNECTIONS,
)
