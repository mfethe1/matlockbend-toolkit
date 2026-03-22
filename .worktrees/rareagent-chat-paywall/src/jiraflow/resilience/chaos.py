"""
Chaos engineering tools for testing resilience.

MODULE DISABLED FOR STABILITY PHASE
-----------------------------------
This module is currently disabled to reduce system noise and cognitive load
during the core implementation phase. Do not enable in production.
"""

import asyncio
import random
import time
from collections.abc import Callable
from datetime import UTC, datetime
from enum import Enum
from functools import wraps
from typing import Any, TypeVar

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()

T = TypeVar("T")


class FaultType(str, Enum):
    """Types of faults that can be injected."""

    LATENCY = "latency"  # Add delay
    ERROR = "error"  # Raise exception
    TIMEOUT = "timeout"  # Simulate timeout
    PARTIAL_FAILURE = "partial_failure"  # Fail some percentage
    CORRUPT_RESPONSE = "corrupt_response"  # Return bad data
    RESOURCE_EXHAUSTION = "resource_exhaustion"  # Simulate resource limits


class FaultConfig(BaseModel):
    """Configuration for a fault injection."""

    fault_type: FaultType
    enabled: bool = True
    probability: float = 1.0  # 0.0 to 1.0

    # Latency config
    latency_min_ms: int = 100
    latency_max_ms: int = 5000

    # Error config
    error_type: str = "Exception"
    error_message: str = "Injected fault"

    # Timeout config
    timeout_after_ms: int = 30000

    # Partial failure config
    failure_rate: float = 0.5

    # Schedule
    start_time: datetime | None = None
    end_time: datetime | None = None

    # Targeting
    target_paths: list[str] = Field(default_factory=list)
    target_users: list[str] = Field(default_factory=list)
    exclude_paths: list[str] = Field(default_factory=list)


class FaultInjectionStats(BaseModel):
    """Statistics for fault injection."""

    total_requests: int = 0
    faults_injected: int = 0
    faults_skipped: int = 0
    by_type: dict[str, int] = Field(default_factory=dict)
    last_injection: datetime | None = None


class ChaosExperiment(BaseModel):
    """A chaos engineering experiment."""

    id: str
    name: str
    description: str = ""
    faults: list[FaultConfig] = Field(default_factory=list)
    enabled: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: datetime | None = None
    ended_at: datetime | None = None
    target_service: str | None = None
    hypothesis: str = ""
    results: dict[str, Any] = Field(default_factory=dict)


class ChaosMonkey:
    """
    Chaos engineering tool for testing system resilience.

    Features:
    - Fault injection (latency, errors, timeouts)
    - Scheduled experiments
    - Targeted fault injection
    - Experiment management
    - Statistics tracking

    WARNING: Only enable in non-production environments!
    """

    def __init__(self, enabled: bool = False):
        self._enabled = enabled
        self._faults: dict[str, FaultConfig] = {}
        self._experiments: dict[str, ChaosExperiment] = {}
        self._stats = FaultInjectionStats()
        self._global_probability = 1.0

    @property
    def enabled(self) -> bool:
        """Check if chaos monkey is enabled."""
        return self._enabled

    def enable(self) -> None:
        """Enable chaos monkey (use with caution!)."""
        self._enabled = True
        logger.warning("chaos_monkey_enabled")

    def disable(self) -> None:
        """Disable chaos monkey."""
        self._enabled = False
        logger.info("chaos_monkey_disabled")

    def add_fault(self, name: str, config: FaultConfig) -> None:
        """Add a fault configuration."""
        self._faults[name] = config
        logger.info(
            "fault_added",
            name=name,
            fault_type=config.fault_type.value,
        )

    def remove_fault(self, name: str) -> None:
        """Remove a fault configuration."""
        self._faults.pop(name, None)
        logger.info("fault_removed", name=name)

    def set_global_probability(self, probability: float) -> None:
        """Set global fault injection probability."""
        self._global_probability = max(0.0, min(1.0, probability))

    async def maybe_inject_fault(
        self,
        context: dict[str, Any] | None = None,
    ) -> None:
        """
        Potentially inject a fault based on configuration.

        Call this at points where you want to test resilience.
        """
        if not self._enabled:
            return

        self._stats.total_requests += 1
        context = context or {}

        for name, config in self._faults.items():
            if not config.enabled:
                continue

            if not self._should_inject(config, context):
                self._stats.faults_skipped += 1
                continue

            await self._inject_fault(name, config)

    def _should_inject(
        self,
        config: FaultConfig,
        context: dict[str, Any],
    ) -> bool:
        """Determine if fault should be injected."""
        # Check schedule
        now = datetime.now(UTC)
        if config.start_time and now < config.start_time:
            return False
        if config.end_time and now > config.end_time:
            return False

        # Check targeting
        path = context.get("path", "")
        user = context.get("user_id", "")

        if config.target_paths and path not in config.target_paths:
            return False
        if config.exclude_paths and path in config.exclude_paths:
            return False
        if config.target_users and user not in config.target_users:
            return False

        # Check probability
        effective_probability = config.probability * self._global_probability
        if random.random() > effective_probability:
            return False

        return True

    async def _inject_fault(self, name: str, config: FaultConfig) -> None:
        """Inject a specific fault."""
        self._stats.faults_injected += 1
        self._stats.last_injection = datetime.now(UTC)

        fault_type = config.fault_type.value
        self._stats.by_type[fault_type] = self._stats.by_type.get(fault_type, 0) + 1

        logger.warning(
            "fault_injected",
            name=name,
            fault_type=fault_type,
        )

        if config.fault_type == FaultType.LATENCY:
            delay = random.uniform(
                config.latency_min_ms / 1000,
                config.latency_max_ms / 1000,
            )
            await asyncio.sleep(delay)

        elif config.fault_type == FaultType.ERROR:
            error_class = globals().get(config.error_type, Exception)
            raise error_class(config.error_message)

        elif config.fault_type == FaultType.TIMEOUT:
            await asyncio.sleep(config.timeout_after_ms / 1000)
            raise TimeoutError("Injected timeout")

        elif config.fault_type == FaultType.PARTIAL_FAILURE:
            if random.random() < config.failure_rate:
                raise Exception("Partial failure injected")

        elif config.fault_type == FaultType.RESOURCE_EXHAUSTION:
            raise MemoryError("Simulated resource exhaustion")

    def create_experiment(
        self,
        name: str,
        hypothesis: str,
        faults: list[FaultConfig],
        **kwargs,
    ) -> ChaosExperiment:
        """Create a new chaos experiment."""
        experiment = ChaosExperiment(
            id=f"exp_{int(time.time())}",
            name=name,
            hypothesis=hypothesis,
            faults=faults,
            **kwargs,
        )
        self._experiments[experiment.id] = experiment

        logger.info(
            "experiment_created",
            experiment_id=experiment.id,
            name=name,
        )

        return experiment

    def start_experiment(self, experiment_id: str) -> ChaosExperiment:
        """Start a chaos experiment."""
        experiment = self._experiments.get(experiment_id)
        if not experiment:
            raise ValueError(f"Experiment not found: {experiment_id}")

        experiment.enabled = True
        experiment.started_at = datetime.now(UTC)

        # Add faults to active faults
        for i, fault in enumerate(experiment.faults):
            self.add_fault(f"{experiment_id}_fault_{i}", fault)

        logger.warning(
            "experiment_started",
            experiment_id=experiment_id,
            name=experiment.name,
        )

        return experiment

    def stop_experiment(self, experiment_id: str) -> ChaosExperiment:
        """Stop a chaos experiment."""
        experiment = self._experiments.get(experiment_id)
        if not experiment:
            raise ValueError(f"Experiment not found: {experiment_id}")

        experiment.enabled = False
        experiment.ended_at = datetime.now(UTC)

        # Remove faults
        for i in range(len(experiment.faults)):
            self.remove_fault(f"{experiment_id}_fault_{i}")

        # Record results
        experiment.results = {
            "duration_seconds": (experiment.ended_at - experiment.started_at).total_seconds()
            if experiment.started_at
            else 0,
            "stats": self._stats.model_dump(),
        }

        logger.info(
            "experiment_stopped",
            experiment_id=experiment_id,
            results=experiment.results,
        )

        return experiment

    def get_stats(self) -> FaultInjectionStats:
        """Get fault injection statistics."""
        return self._stats

    def reset_stats(self) -> None:
        """Reset statistics."""
        self._stats = FaultInjectionStats()


def chaos_fault(
    fault_type: FaultType,
    probability: float = 0.1,
    **config_kwargs,
):
    """
    Decorator to add chaos fault injection to a function.

    Usage:
        @chaos_fault(FaultType.LATENCY, probability=0.1, latency_max_ms=1000)
        async def call_external_api():
            ...
    """
    config = FaultConfig(
        fault_type=fault_type,
        probability=probability,
        **config_kwargs,
    )

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        fault_name = f"chaos_{func.__name__}"
        chaos_monkey.add_fault(fault_name, config)

        @wraps(func)
        async def wrapper(*args, **kwargs) -> T:
            await chaos_monkey.maybe_inject_fault(
                {
                    "function": func.__name__,
                }
            )

            if asyncio.iscoroutinefunction(func):
                return await func(*args, **kwargs)
            return func(*args, **kwargs)

        return wrapper

    return decorator


# Predefined fault configurations
LATENCY_FAULT = FaultConfig(
    fault_type=FaultType.LATENCY,
    latency_min_ms=500,
    latency_max_ms=2000,
    probability=0.1,
)

ERROR_FAULT = FaultConfig(
    fault_type=FaultType.ERROR,
    error_message="Random error for testing",
    probability=0.05,
)

TIMEOUT_FAULT = FaultConfig(
    fault_type=FaultType.TIMEOUT,
    timeout_after_ms=30000,
    probability=0.02,
)


# Global chaos monkey instance (disabled by default)
chaos_monkey = ChaosMonkey(enabled=False)
