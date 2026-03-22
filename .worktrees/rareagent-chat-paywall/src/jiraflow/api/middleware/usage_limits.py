"""
Usage Limit Enforcement Middleware

Checks usage limits before processing requests and returns 429 when exceeded.
"""

from collections.abc import Callable
from typing import Any
from uuid import UUID

import structlog
from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse
from jose import JWTError
from sqlalchemy import select
from starlette.middleware.base import BaseHTTPMiddleware

from jiraflow.auth.api_keys import validate_api_key
from jiraflow.auth.jwt import verify_token
from jiraflow.billing.models import PlanType, UsageType
from jiraflow.billing.usage import UsageLimitResult, UsageTracker
from jiraflow.core.database import db as db_manager
from jiraflow.core.models import OrganizationModel

logger = structlog.get_logger()


# Mapping of endpoints to usage types
ENDPOINT_USAGE_MAP: dict[str, UsageType] = {
    "/api/v1/triage": UsageType.TICKETS,
    "/api/v1/triage/batch": UsageType.TICKETS,
    "/api/v1/tickets": UsageType.TICKETS,
    "/api/v1/agent/dispatch": UsageType.AGENT_RUNS,
    "/api/v1/agent/run": UsageType.AGENT_RUNS,
    "/api/v1/codegen": UsageType.PR_GENERATIONS,
    "/api/v1/pr": UsageType.PR_GENERATIONS,
}

# Endpoints exempt from usage limits
EXEMPT_ENDPOINTS: set[str] = {
    "/api/v1/health",
    "/api/v1/ready",
    "/api/v1/status",
    "/api/v1/billing",
    "/api/v1/auth",
    "/api/v1/webhooks",
    "/api/v1/memu",
    "/docs",
    "/openapi.json",
}


def _get_usage_type_for_path(path: str) -> UsageType:
    for endpoint, utype in ENDPOINT_USAGE_MAP.items():
        if path.startswith(endpoint):
            return utype
    return UsageType.API_CALLS


async def _resolve_org_context(
    request: Request,
    session,
) -> tuple[UUID | None, PlanType | None]:
    org_id = getattr(request.state, "organization_id", None)
    plan_type = getattr(request.state, "plan_type", None)

    if org_id and plan_type:
        return org_id if isinstance(org_id, UUID) else UUID(str(org_id)), PlanType(plan_type)

    token_org_id: UUID | None = None

    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.lower().startswith("bearer "):
        token_value = auth_header.split(" ", 1)[1]
        try:
            payload = verify_token(token_value, token_type="access")
            if payload.org_id:
                token_org_id = UUID(payload.org_id)
        except (JWTError, ValueError):
            token_org_id = None

    api_key = request.headers.get("X-API-Key")
    if api_key and token_org_id is None:
        try:
            result = await validate_api_key(session, api_key)
            if result:
                _, api_key_model = result
                token_org_id = UUID(str(api_key_model.organization_id))
        except Exception:
            token_org_id = None

    if not token_org_id:
        return None, None

    org_result = await session.execute(
        select(OrganizationModel).where(OrganizationModel.id == token_org_id)
    )
    org = org_result.scalar_one_or_none()

    plan_value = getattr(org, "plan", None) if org else None
    try:
        resolved_plan = PlanType(plan_value) if plan_value else PlanType.FREE
    except ValueError:
        resolved_plan = PlanType.FREE

    request.state.organization_id = token_org_id
    request.state.plan_type = resolved_plan.value

    return token_org_id, resolved_plan


class UsageLimitError(HTTPException):
    """Exception raised when usage limit is exceeded."""

    def __init__(
        self,
        usage_type: str,
        current_usage: int,
        limit: int,
        retry_after: int = 3600,
    ):
        detail = {
            "error": "usage_limit_exceeded",
            "message": f"Usage limit exceeded for {usage_type}",
            "usage_type": usage_type,
            "current_usage": current_usage,
            "limit": limit,
            "upgrade_url": "/billing/plans",
        }

        super().__init__(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=detail,
            headers={"Retry-After": str(retry_after)},
        )


async def check_usage_limit(
    request: Request,
    organization_id: UUID,
    plan_type: PlanType,
    usage_tracker: UsageTracker,
) -> UsageLimitResult | None:
    """
    Check if request is within usage limits.

    Args:
        request: FastAPI request
        organization_id: Organization UUID
        plan_type: Current plan type
        usage_tracker: Usage tracker instance

    Returns:
        UsageLimitResult if checked, None if exempt

    Raises:
        UsageLimitError if limit exceeded
    """
    path = request.url.path

    # Check if endpoint is exempt
    for exempt in EXEMPT_ENDPOINTS:
        if path.startswith(exempt):
            return None

    # Find matching usage type
    usage_type = None
    for endpoint, utype in ENDPOINT_USAGE_MAP.items():
        if path.startswith(endpoint):
            usage_type = utype
            break

    if usage_type is None:
        # Default to API calls for unmatched endpoints
        usage_type = UsageType.API_CALLS

    # Check limit
    result = await usage_tracker.check_limit(
        organization_id=organization_id,
        usage_type=usage_type,
        plan_type=plan_type,
    )

    if not result.allowed:
        logger.warning(
            "usage_limit_exceeded",
            organization_id=str(organization_id),
            usage_type=usage_type.value,
            current_usage=result.current_usage,
            limit=result.limit,
            path=path,
        )

        raise UsageLimitError(
            usage_type=usage_type.value,
            current_usage=result.current_usage,
            limit=result.limit,
        )

    # Log warning if approaching limit
    if result.percent_used >= 80:
        logger.info(
            "usage_limit_warning",
            organization_id=str(organization_id),
            usage_type=usage_type.value,
            percent_used=result.percent_used,
        )

    return result


class UsageLimitMiddleware(BaseHTTPMiddleware):
    """
    Middleware that enforces usage limits on API requests.

    Returns 429 Too Many Requests when organization exceeds plan limits.
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Any:
        """Process request and check usage limits."""

        # Skip for non-API routes
        if not request.url.path.startswith("/api/"):
            return await call_next(request)

        # Skip for exempt endpoints
        for exempt in EXEMPT_ENDPOINTS:
            if request.url.path.startswith(exempt):
                return await call_next(request)

        async def _process(session) -> Any:
            organization_id, plan_type = await _resolve_org_context(request, session)

            if organization_id is None:
                return await call_next(request)

            usage_tracker = UsageTracker(session)

            try:
                await check_usage_limit(
                    request=request,
                    organization_id=organization_id,
                    plan_type=plan_type or PlanType.FREE,
                    usage_tracker=usage_tracker,
                )
            except UsageLimitError as e:
                return JSONResponse(
                    status_code=e.status_code,
                    content=e.detail,
                    headers=dict(e.headers) if e.headers else None,
                )
            except Exception as e:
                logger.error(
                    "usage_limit_check_failed",
                    error=str(e),
                    path=request.url.path,
                )

            response = await call_next(request)

            if response.status_code < 400:
                try:
                    usage_type = _get_usage_type_for_path(request.url.path)
                    await usage_tracker.record_usage(
                        organization_id=organization_id,
                        usage_type=usage_type,
                        quantity=1,
                    )
                except Exception as e:
                    logger.error(
                        "usage_record_failed",
                        error=str(e),
                        path=request.url.path,
                    )

            return response

        db = getattr(request.state, "db", None)
        if db is None:
            async with db_manager.session() as session:
                return await _process(session)

        return await _process(db)


def usage_limit_dependency(
    usage_type: UsageType,
) -> Callable:
    """
    FastAPI dependency for checking usage limits.

    Usage:
        @router.post("/triage")
        async def triage(
            _limit: None = Depends(usage_limit_dependency(UsageType.TICKETS))
        ):
            ...
    """

    async def dependency(request: Request) -> None:
        async def _check(session) -> None:
            organization_id, plan_type = await _resolve_org_context(request, session)

            if organization_id is None:
                return

            usage_tracker = UsageTracker(session)

            result = await usage_tracker.check_limit(
                organization_id=organization_id,
                usage_type=usage_type,
                plan_type=plan_type or PlanType.FREE,
            )

            if not result.allowed:
                raise UsageLimitError(
                    usage_type=usage_type.value,
                    current_usage=result.current_usage,
                    limit=result.limit,
                )

        db = getattr(request.state, "db", None)
        if db is None:
            async with db_manager.session() as session:
                await _check(session)
                return

        await _check(db)

    return dependency


async def record_usage_after_request(
    organization_id: UUID,
    usage_type: UsageType,
    quantity: int = 1,
    db=None,
) -> None:
    """
    Record usage after successful request processing.

    Call this after the request succeeds to track usage.
    """
    usage_tracker = UsageTracker(db)
    await usage_tracker.record_usage(
        organization_id=organization_id,
        usage_type=usage_type,
        quantity=quantity,
    )
