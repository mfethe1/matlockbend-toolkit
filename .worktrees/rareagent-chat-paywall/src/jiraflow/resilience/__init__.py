"""
Resilience patterns for fault-tolerant systems.
"""

from jiraflow.resilience.bulkhead import (
    Bulkhead,
    BulkheadFullError,
    BulkheadGroup,
    BulkheadStats,
    ThreadPoolBulkhead,
    bulkhead,
)
from jiraflow.resilience.chaos import (
    ERROR_FAULT,
    LATENCY_FAULT,
    TIMEOUT_FAULT,
    ChaosExperiment,
    ChaosMonkey,
    FaultConfig,
    FaultInjectionStats,
    FaultType,
    chaos_fault,
    chaos_monkey,
)
from jiraflow.resilience.circuit_breaker import (
    CircuitBreaker,
    CircuitBreakerConfig,
    CircuitBreakerError,
    CircuitBreakerRegistry,
    CircuitBreakerStats,
    CircuitState,
    circuit_breaker,
    circuit_breakers,
)
from jiraflow.resilience.fallback import (
    CacheEntry,
    DegradationLevel,
    DegradationManager,
    FallbackResult,
    FallbackStrategy,
    FallbackType,
    degradation_manager,
    with_fallback,
)
from jiraflow.resilience.idempotency import (
    IdempotencyConflictError,
    IdempotencyInProgressError,
    IdempotencyManager,
    IdempotencyRecord,
    IdempotencyStatus,
    generate_idempotency_key,
    idempotency_manager,
    idempotent,
)
from jiraflow.resilience.retry import (
    AGGRESSIVE_RETRY,
    CONSERVATIVE_RETRY,
    DEFAULT_RETRY,
    BackoffStrategy,
    ConstantBackoff,
    DecorrelatedJitterBackoff,
    ExponentialBackoff,
    LinearBackoff,
    RetryBudget,
    RetryPolicy,
    RetryStats,
    retry,
)

__all__ = [
    # Circuit Breaker
    "CircuitState",
    "CircuitBreakerConfig",
    "CircuitBreakerStats",
    "CircuitBreaker",
    "CircuitBreakerError",
    "CircuitBreakerRegistry",
    "circuit_breaker",
    "circuit_breakers",
    # Retry
    "BackoffStrategy",
    "ConstantBackoff",
    "LinearBackoff",
    "ExponentialBackoff",
    "DecorrelatedJitterBackoff",
    "RetryPolicy",
    "RetryStats",
    "RetryBudget",
    "retry",
    "DEFAULT_RETRY",
    "AGGRESSIVE_RETRY",
    "CONSERVATIVE_RETRY",
    # Bulkhead
    "Bulkhead",
    "BulkheadStats",
    "BulkheadFullError",
    "BulkheadGroup",
    "ThreadPoolBulkhead",
    "bulkhead",
    # Fallback
    "CacheEntry",
    "DegradationLevel",
    "DegradationManager",
    "FallbackResult",
    "FallbackStrategy",
    "FallbackType",
    "degradation_manager",
    "with_fallback",
    # Idempotency
    "IdempotencyStatus",
    "IdempotencyRecord",
    "IdempotencyManager",
    "IdempotencyConflictError",
    "IdempotencyInProgressError",
    "idempotent",
    "generate_idempotency_key",
    "idempotency_manager",
    # Chaos
    "ChaosExperiment",
    "ChaosMonkey",
    "chaos_fault",
    "chaos_monkey",
    "ERROR_FAULT",
    "FaultConfig",
    "FaultInjectionStats",
    "FaultType",
    "LATENCY_FAULT",
    "TIMEOUT_FAULT",
]
