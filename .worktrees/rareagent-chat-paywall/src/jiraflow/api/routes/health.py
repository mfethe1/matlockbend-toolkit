"""
Health Check Endpoints

Provides Kubernetes-compatible health probes:
- /health - Liveness probe (is the app running?)
- /ready - Readiness probe (can the app serve traffic?)
- /status - Detailed health status for monitoring
"""

from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel

from jiraflow.auth.dependencies import AuthContext, require_permission
from jiraflow.auth.models import Permission
from jiraflow.core.config import settings
from jiraflow.core.health import HealthStatus, health_checker

router = APIRouter()


class HealthResponse(BaseModel):
    """Liveness check response."""

    status: str
    version: str
    build_sha: str | None = None
    environment: str
    timestamp: datetime


class ReadinessResponse(BaseModel):
    """Readiness check response."""

    status: str
    checks: dict[str, str]


class DetailedHealthResponse(BaseModel):
    """Detailed health status response."""

    status: str
    version: str
    build_sha: str | None = None
    instance_id: str
    timestamp: str
    checks: dict[str, dict[str, Any]]


class WorkerHealthResponse(BaseModel):
    """Unauthenticated worker heartbeat status.

    This is intended for external monitoring/alerts. It is *not* used for k8s
    liveness/readiness, because restarting the API pod won't necessarily fix a
    stuck worker.
    """

    status: str
    message: str
    details: dict[str, Any] | None = None


@router.get(
    "/health",
    response_model=HealthResponse,
    responses={
        200: {"description": "Application is healthy"},
        503: {"description": "Application is unhealthy"},
    },
)
async def health_check(response: Response) -> HealthResponse:
    """Kubernetes liveness probe.

    Returns 200 if the application is running and responsive.
    Returns 503 if the application is deadlocked or unresponsive.
    """

    # Never allow health probes to be cached by proxies/CDNs.
    response.headers["Cache-Control"] = "no-store, max-age=0"

    is_alive = await health_checker.liveness_check()

    if not is_alive:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return HealthResponse(
        status="healthy" if is_alive else "unhealthy",
        version=settings.app_version,
        build_sha=settings.build_sha,
        environment=settings.environment,
        timestamp=datetime.now(UTC),
    )


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    responses={
        200: {"description": "Application is ready to serve traffic"},
        503: {"description": "Application is not ready"},
    },
)
async def readiness_check(response: Response) -> ReadinessResponse:
    """Kubernetes readiness probe.

    Checks all dependencies are available and returns:
    - 200 if ready to serve traffic (healthy or degraded)
    - 503 if not ready (unhealthy dependencies)
    """

    # Never allow readiness probes to be cached by proxies/CDNs.
    response.headers["Cache-Control"] = "no-store, max-age=0"

    health = await health_checker.check_all()

    # Convert check results to simple status strings
    checks = {check.name: check.status.value for check in health.checks}

    is_ready = health.status in (HealthStatus.HEALTHY, HealthStatus.DEGRADED)

    if not is_ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return ReadinessResponse(
        status="ready" if is_ready else "not_ready",
        checks=checks,
    )


@router.get(
    "/health/worker",
    response_model=WorkerHealthResponse,
    responses={
        200: {"description": "Worker heartbeat present"},
        503: {"description": "Worker heartbeat missing or unhealthy"},
    },
)
async def worker_health(response: Response) -> WorkerHealthResponse:
    """Worker heartbeat probe (unauthenticated).

    Returns 200 when a recent worker heartbeat is present in Redis.
    Returns 503 when the heartbeat is missing/unhealthy.

    Note: this endpoint is meant for monitoring/alerting, not k8s.
    """

    # Never allow worker health probes to be cached by proxies/CDNs.
    response.headers["Cache-Control"] = "no-store, max-age=0"

    from jiraflow.core.health import check_worker

    result = await check_worker()

    if result.status != HealthStatus.HEALTHY:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return WorkerHealthResponse(
        status=result.status.value,
        message=result.message,
        details=result.details,
    )


@router.get(
    "/status",
    response_model=DetailedHealthResponse,
    responses={
        200: {"description": "Detailed health status"},
        401: {"description": "Not authenticated"},
        403: {"description": "Not authorized"},
    },
)
async def detailed_status(
    response: Response,
    ctx: AuthContext = Depends(require_permission(Permission.SETTINGS_READ)),
) -> DetailedHealthResponse:
    # Never allow detailed status to be cached by proxies/CDNs.
    response.headers["Cache-Control"] = "no-store, max-age=0"
    # ctx is intentionally unused beyond auth gating
    """
    Detailed health status for monitoring dashboards.

    Returns comprehensive health information including:
    - Status of each dependency
    - Latency measurements
    - Additional diagnostic details
    """
    health = await health_checker.check_all(use_cache=False)

    checks = {
        check.name: {
            "status": check.status.value,
            "message": check.message,
            "latency_ms": check.latency_ms,
            "details": check.details,
        }
        for check in health.checks
    }

    return DetailedHealthResponse(
        status=health.status.value,
        version=settings.app_version,
        build_sha=settings.build_sha,
        instance_id=health.instance_id,
        timestamp=health.timestamp,
        checks=checks,
    )


@router.get("/version")
async def version(response: Response) -> dict[str, str | None]:
    """Get application version and build info."""
    # Never allow version probes to be cached by proxies/CDNs.
    response.headers["Cache-Control"] = "no-store, max-age=0"
    return {
        "version": settings.app_version,
        "build_sha": settings.build_sha,
        "name": settings.app_name,
        "environment": settings.environment,
    }


@router.get("/startup")
async def startup_check(response: Response) -> dict[str, Any]:
    """
    Kubernetes startup probe.

    Returns 200 when all dependencies are fully available.
    Use this for slow-starting containers.
    """
    # Never allow startup probes to be cached by proxies/CDNs.
    response.headers["Cache-Control"] = "no-store, max-age=0"
    is_ready = await health_checker.startup_check()

    if not is_ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return {
        "status": "started" if is_ready else "starting",
        "ready": is_ready,
    }


@router.get("/circuits")
async def circuit_breaker_status(
    ctx: AuthContext = Depends(require_permission(Permission.SETTINGS_READ)),
) -> dict[str, Any]:
    # ctx is intentionally unused beyond auth gating
    """
    Get circuit breaker status for all registered services.

    Returns state (open/closed/half_open) and stats for each circuit.
    """
    from jiraflow.resilience.circuit_breaker import circuit_breakers

    all_stats = circuit_breakers.get_all_stats()

    circuits = {}
    for name, stats in all_stats.items():
        circuits[name] = {
            "state": stats.state.value,
            "failure_count": stats.failure_count,
            "success_count": stats.success_count,
            "consecutive_failures": stats.consecutive_failures,
            "consecutive_successes": stats.consecutive_successes,
            "total_calls": stats.total_calls,
            "total_failures": stats.total_failures,
            "total_successes": stats.total_successes,
            "last_failure_time": stats.last_failure_time.isoformat()
            if stats.last_failure_time
            else None,
            "last_success_time": stats.last_success_time.isoformat()
            if stats.last_success_time
            else None,
            "state_changed_at": stats.state_changed_at.isoformat()
            if stats.state_changed_at
            else None,
        }

    open_circuits = [name for name, stats in all_stats.items() if stats.state.value == "open"]

    return {
        "total_circuits": len(circuits),
        "open_circuits": open_circuits,
        "circuits": circuits,
    }


@router.post("/circuits/{circuit_name}/reset")
async def reset_circuit_breaker(
    circuit_name: str,
    ctx: AuthContext = Depends(require_permission(Permission.SETTINGS_UPDATE)),
) -> dict[str, str]:
    # ctx is intentionally unused beyond auth gating
    """
    Manually reset a circuit breaker to closed state.

    Use with caution - only reset if you're sure the underlying service has recovered.
    """
    from jiraflow.resilience.circuit_breaker import circuit_breakers

    breaker = circuit_breakers.get(circuit_name)
    if not breaker:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail=f"Circuit breaker '{circuit_name}' not found")

    await breaker.reset()

    return {"message": f"Circuit breaker '{circuit_name}' reset to closed state"}


@router.get("/degradation")
async def get_degradation_status(
    ctx: AuthContext = Depends(require_permission(Permission.SETTINGS_READ)),
) -> dict[str, Any]:
    # ctx is intentionally unused beyond auth gating
    """
    Get current service degradation status.

    Shows which services are degraded and fallback usage statistics.
    """
    from jiraflow.api.middleware.errors import graceful_degradation

    return graceful_degradation.get_status()


@router.get("/metrics")
async def get_error_metrics(
    ctx: AuthContext = Depends(require_permission(Permission.SETTINGS_READ)),
) -> dict[str, Any]:
    # ctx is intentionally unused beyond auth gating
    """
    Get error metrics and failure rates for monitoring dashboards.

    Includes circuit breaker states, recent error counts, and service health scores.
    """
    from jiraflow.resilience.circuit_breaker import circuit_breakers

    all_stats = circuit_breakers.get_all_stats()

    service_health = {}
    for name, stats in all_stats.items():
        total = stats.total_calls
        if total > 0:
            success_rate = (stats.total_successes / total) * 100
            failure_rate = (stats.total_failures / total) * 100
        else:
            success_rate = 100.0
            failure_rate = 0.0

        health_score = "healthy"
        if stats.state.value == "open":
            health_score = "unhealthy"
        elif stats.state.value == "half_open" or failure_rate > 10:
            health_score = "degraded"

        service_health[name] = {
            "health_score": health_score,
            "success_rate": round(success_rate, 2),
            "failure_rate": round(failure_rate, 2),
            "total_calls": total,
            "circuit_state": stats.state.value,
        }

    overall_health = "healthy"
    if any(s["circuit_state"] == "open" for s in service_health.values()):
        overall_health = "unhealthy"
    elif any(s["circuit_state"] == "half_open" for s in service_health.values()):
        overall_health = "degraded"
    elif any(s["failure_rate"] > 5 for s in service_health.values()):
        overall_health = "degraded"

    return {
        "overall_health": overall_health,
        "timestamp": datetime.now(UTC).isoformat(),
        "services": service_health,
    }
