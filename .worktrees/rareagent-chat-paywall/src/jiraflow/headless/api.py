# SPDX-License-Identifier: MIT
"""
Headless API Layer

FastAPI-based REST API for the headless agent interface.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import UUID


class APIErrorCode(str, Enum):
    """API error codes."""

    INVALID_REQUEST = "invalid_request"
    AUTHENTICATION_REQUIRED = "authentication_required"
    INVALID_CREDENTIALS = "invalid_credentials"
    PERMISSION_DENIED = "permission_denied"
    RESOURCE_NOT_FOUND = "resource_not_found"
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"
    QUOTA_EXCEEDED = "quota_exceeded"
    VALIDATION_ERROR = "validation_error"
    INTERNAL_ERROR = "internal_error"
    SERVICE_UNAVAILABLE = "service_unavailable"


@dataclass
class APIError:
    """API error response."""

    code: APIErrorCode
    message: str
    details: dict[str, Any] | None = None
    request_id: str | None = None
    documentation_url: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to response dict."""
        result = {
            "error": {
                "code": self.code.value,
                "message": self.message,
            }
        }
        if self.details:
            result["error"]["details"] = self.details
        if self.request_id:
            result["error"]["request_id"] = self.request_id
        if self.documentation_url:
            result["error"]["documentation_url"] = self.documentation_url
        return result


@dataclass
class APIRequest:
    """Parsed API request."""

    method: str
    path: str
    headers: dict[str, str]
    query_params: dict[str, Any]
    body: dict[str, Any] | None

    # Authentication
    api_key: str | None = None
    access_token: str | None = None
    organization_id: UUID | None = None
    user_id: UUID | None = None

    # Metadata
    request_id: str | None = None
    timestamp: datetime | None = None
    ip_address: str | None = None
    user_agent: str | None = None


@dataclass
class APIResponse:
    """API response wrapper."""

    status_code: int
    data: dict[str, Any] | None = None
    error: APIError | None = None
    headers: dict[str, str] | None = None

    # Pagination
    total: int | None = None
    limit: int | None = None
    offset: int | None = None
    has_more: bool | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to response dict."""
        if self.error:
            return self.error.to_dict()

        result: dict[str, Any] = {}

        if self.data:
            result["data"] = self.data

        # Add pagination metadata
        if self.total is not None:
            result["meta"] = {
                "total": self.total,
                "limit": self.limit,
                "offset": self.offset,
                "has_more": self.has_more,
            }

        return result


class HeadlessAPI:
    """
    Headless API controller.

    Handles HTTP request/response mapping and authentication.
    """

    def __init__(
        self,
        agent: Any,  # HeadlessAgent
        quota_manager: Any | None = None,  # QuotaManager
        webhook_manager: Any | None = None,  # WebhookManager
    ) -> None:
        self.agent = agent
        self.quota_manager = quota_manager
        self.webhook_manager = webhook_manager

        # API key storage (would be database in production)
        self._api_keys: dict[str, dict[str, Any]] = {}

    async def handle_request(self, request: APIRequest) -> APIResponse:
        """Handle an incoming API request."""
        try:
            # Validate authentication
            if not await self._authenticate(request):
                return APIResponse(
                    status_code=401,
                    error=APIError(
                        code=APIErrorCode.AUTHENTICATION_REQUIRED,
                        message="API key or access token required",
                        request_id=request.request_id,
                    ),
                )

            # Check rate limits
            if self.quota_manager:
                allowed, info = await self.quota_manager.check_rate_limit(
                    request.organization_id,
                    request.path,
                )
                if not allowed:
                    return APIResponse(
                        status_code=429,
                        error=APIError(
                            code=APIErrorCode.RATE_LIMIT_EXCEEDED,
                            message="Rate limit exceeded",
                            details={"retry_after": info.get("retry_after", 60)},
                            request_id=request.request_id,
                        ),
                        headers={"Retry-After": str(info.get("retry_after", 60))},
                    )

            # Route request
            return await self._route_request(request)

        except Exception as e:
            return APIResponse(
                status_code=500,
                error=APIError(
                    code=APIErrorCode.INTERNAL_ERROR,
                    message="An internal error occurred",
                    details={"error": str(e)} if request.headers.get("X-Debug") else None,
                    request_id=request.request_id,
                ),
            )

    async def _authenticate(self, request: APIRequest) -> bool:
        """Authenticate the request."""
        # Check for API key
        api_key = request.headers.get("X-API-Key") or request.api_key
        if api_key:
            key_data = self._api_keys.get(api_key)
            if key_data and key_data.get("active"):
                request.organization_id = key_data.get("organization_id")
                request.user_id = key_data.get("user_id")
                return True
            return False

        # Check for Bearer token
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]
            # Would validate JWT token
            request.access_token = token
            return True

        return False

    async def _route_request(self, request: APIRequest) -> APIResponse:
        """Route request to appropriate handler."""
        path = request.path
        method = request.method.upper()

        # Tasks endpoints
        if path == "/tasks" and method == "POST":
            return await self._create_task(request)
        elif path == "/tasks" and method == "GET":
            return await self._list_tasks(request)
        elif path.startswith("/tasks/") and method == "GET":
            task_id = path.split("/")[2]
            return await self._get_task(request, task_id)
        elif path.endswith("/cancel") and method == "POST":
            task_id = path.split("/")[2]
            return await self._cancel_task(request, task_id)

        # Organizations endpoints
        elif path == "/organizations/current" and method == "GET":
            return await self._get_organization(request)
        elif path == "/organizations/current/usage" and method == "GET":
            return await self._get_usage(request)

        # Integrations endpoints
        elif path == "/integrations" and method == "GET":
            return await self._list_integrations(request)

        # Webhooks endpoints
        elif path == "/webhooks" and method == "GET":
            return await self._list_webhooks(request)
        elif path == "/webhooks" and method == "POST":
            return await self._create_webhook(request)

        return APIResponse(
            status_code=404,
            error=APIError(
                code=APIErrorCode.RESOURCE_NOT_FOUND,
                message=f"Endpoint not found: {method} {path}",
                request_id=request.request_id,
            ),
        )

    async def _create_task(self, request: APIRequest) -> APIResponse:
        """Create a new task."""
        body = request.body or {}

        # Validate required fields
        required = ["ticket", "repository"]
        missing = [f for f in required if f not in body]
        if missing:
            return APIResponse(
                status_code=400,
                error=APIError(
                    code=APIErrorCode.VALIDATION_ERROR,
                    message=f"Missing required fields: {', '.join(missing)}",
                    request_id=request.request_id,
                ),
            )

        # Check quota
        if self.quota_manager and request.organization_id:
            has_quota = await self.quota_manager.check_quota(
                request.organization_id,
                "tasks",
            )
            if not has_quota:
                return APIResponse(
                    status_code=402,
                    error=APIError(
                        code=APIErrorCode.QUOTA_EXCEEDED,
                        message="Task quota exceeded for current billing period",
                        request_id=request.request_id,
                    ),
                )

        # Create ticket input from body
        from jiraflow.headless.agent import AgentConfig, RepositoryContext, TicketInput

        ticket_data = body["ticket"]
        ticket = TicketInput(
            id=ticket_data.get("id", ""),
            title=ticket_data.get("title", ""),
            description=ticket_data.get("description", ""),
            issue_type=ticket_data.get("issue_type", "task"),
            priority=ticket_data.get("priority", "medium"),
            labels=ticket_data.get("labels", []),
            acceptance_criteria=ticket_data.get("acceptance_criteria", []),
            affected_files=ticket_data.get("affected_files", []),
        )

        repo_data = body["repository"]
        repository = RepositoryContext(
            provider=repo_data.get("provider", "github"),
            owner=repo_data.get("owner", ""),
            repo=repo_data.get("repo", ""),
            default_branch=repo_data.get("default_branch", "main"),
            access_token=repo_data.get("access_token"),
        )

        config_data = body.get("config", {})
        config = AgentConfig(
            create_pr=config_data.get("create_pr", True),
            max_execution_time_seconds=config_data.get("max_execution_time_seconds", 300),
        )

        # Create task
        task = await self.agent.create_task(
            organization_id=request.organization_id or UUID(int=0),
            user_id=request.user_id or UUID(int=0),
            ticket=ticket,
            repository=repository,
            config=config,
            webhook_url=body.get("webhook_url"),
        )

        # Auto-start if requested
        if body.get("auto_start", True):
            task = await self.agent.start_task(task.id)

        # Record quota usage
        if self.quota_manager and request.organization_id:
            await self.quota_manager.record_usage(
                request.organization_id,
                "tasks",
                1,
            )

        return APIResponse(
            status_code=201,
            data={
                "id": str(task.id),
                "status": task.status.value,
                "created_at": task.created_at.isoformat(),
                "ticket": {
                    "id": task.ticket.id,
                    "title": task.ticket.title,
                },
                "repository": {
                    "provider": task.repository.provider,
                    "owner": task.repository.owner,
                    "repo": task.repository.repo,
                },
                "webhook_url": task.webhook_url,
            },
            headers={"Location": f"/tasks/{task.id}"},
        )

    async def _list_tasks(self, request: APIRequest) -> APIResponse:
        """List tasks."""
        params = request.query_params

        tasks = self.agent.list_tasks(
            organization_id=request.organization_id,
            status=params.get("status"),
            limit=int(params.get("limit", 50)),
            offset=int(params.get("offset", 0)),
        )

        return APIResponse(
            status_code=200,
            data={
                "tasks": [
                    {
                        "id": str(t.id),
                        "status": t.status.value,
                        "created_at": t.created_at.isoformat(),
                        "ticket_id": t.ticket.id,
                        "progress_percent": t.progress_percent,
                    }
                    for t in tasks
                ]
            },
            total=len(tasks),
            limit=int(params.get("limit", 50)),
            offset=int(params.get("offset", 0)),
            has_more=len(tasks) == int(params.get("limit", 50)),
        )

    async def _get_task(self, request: APIRequest, task_id: str) -> APIResponse:
        """Get task by ID."""
        try:
            task = self.agent.get_task(UUID(task_id))
        except ValueError:
            return APIResponse(
                status_code=400,
                error=APIError(
                    code=APIErrorCode.VALIDATION_ERROR,
                    message="Invalid task ID format",
                    request_id=request.request_id,
                ),
            )

        if not task:
            return APIResponse(
                status_code=404,
                error=APIError(
                    code=APIErrorCode.RESOURCE_NOT_FOUND,
                    message=f"Task {task_id} not found",
                    request_id=request.request_id,
                ),
            )

        # Check organization access
        if request.organization_id and task.organization_id != request.organization_id:
            return APIResponse(
                status_code=403,
                error=APIError(
                    code=APIErrorCode.PERMISSION_DENIED,
                    message="Access denied to this task",
                    request_id=request.request_id,
                ),
            )

        result_data = None
        if task.result:
            result_data = task.result.to_dict()

        return APIResponse(
            status_code=200,
            data={
                "id": str(task.id),
                "organization_id": str(task.organization_id),
                "status": task.status.value,
                "created_at": task.created_at.isoformat(),
                "started_at": task.started_at.isoformat() if task.started_at else None,
                "completed_at": task.completed_at.isoformat() if task.completed_at else None,
                "current_step": task.current_step,
                "progress_percent": task.progress_percent,
                "ticket": {
                    "id": task.ticket.id,
                    "title": task.ticket.title,
                    "description": task.ticket.description[:500],
                    "issue_type": task.ticket.issue_type,
                    "priority": task.ticket.priority,
                },
                "repository": {
                    "provider": task.repository.provider,
                    "owner": task.repository.owner,
                    "repo": task.repository.repo,
                },
                "result": result_data,
                "logs": task.logs[-10:],  # Last 10 log entries
            },
        )

    async def _cancel_task(self, request: APIRequest, task_id: str) -> APIResponse:
        """Cancel a task."""
        try:
            task = await self.agent.cancel_task(UUID(task_id))
        except ValueError as e:
            return APIResponse(
                status_code=400,
                error=APIError(
                    code=APIErrorCode.VALIDATION_ERROR,
                    message=str(e),
                    request_id=request.request_id,
                ),
            )

        return APIResponse(
            status_code=200,
            data={
                "id": str(task.id),
                "status": task.status.value,
            },
        )

    async def _get_organization(self, request: APIRequest) -> APIResponse:
        """Get current organization."""
        return APIResponse(
            status_code=200,
            data={
                "id": str(request.organization_id),
                "name": "Organization",  # Would lookup
                "plan": "team",
            },
        )

    async def _get_usage(self, request: APIRequest) -> APIResponse:
        """Get organization usage."""
        if self.quota_manager and request.organization_id:
            usage = await self.quota_manager.get_usage(request.organization_id)
            return APIResponse(
                status_code=200,
                data=usage,
            )

        return APIResponse(
            status_code=200,
            data={
                "tasks": {"used": 0, "limit": 100},
                "api_calls": {"used": 0, "limit": 10000},
            },
        )

    async def _list_integrations(self, request: APIRequest) -> APIResponse:
        """List integrations."""
        return APIResponse(
            status_code=200,
            data={
                "integrations": [
                    {"id": "github", "type": "github", "status": "connected"},
                    {"id": "jira", "type": "jira", "status": "connected"},
                ]
            },
        )

    async def _list_webhooks(self, request: APIRequest) -> APIResponse:
        """List webhooks."""
        if self.webhook_manager:
            webhooks = self.webhook_manager.list_subscriptions(request.organization_id)
            return APIResponse(
                status_code=200,
                data={"webhooks": webhooks},
            )

        return APIResponse(
            status_code=200,
            data={"webhooks": []},
        )

    async def _create_webhook(self, request: APIRequest) -> APIResponse:
        """Create webhook subscription."""
        body = request.body or {}

        if not body.get("url"):
            return APIResponse(
                status_code=400,
                error=APIError(
                    code=APIErrorCode.VALIDATION_ERROR,
                    message="Webhook URL required",
                    request_id=request.request_id,
                ),
            )

        if self.webhook_manager:
            subscription = self.webhook_manager.create_subscription(
                organization_id=request.organization_id,
                url=body["url"],
                events=body.get("events", ["*"]),
                secret=body.get("secret"),
            )
            return APIResponse(
                status_code=201,
                data=subscription,
            )

        return APIResponse(
            status_code=501,
            error=APIError(
                code=APIErrorCode.SERVICE_UNAVAILABLE,
                message="Webhook service not available",
                request_id=request.request_id,
            ),
        )

    def register_api_key(
        self,
        api_key: str,
        organization_id: UUID,
        user_id: UUID,
        name: str = "API Key",
        scopes: list[str] | None = None,
    ) -> None:
        """Register an API key."""
        self._api_keys[api_key] = {
            "organization_id": organization_id,
            "user_id": user_id,
            "name": name,
            "scopes": scopes or ["*"],
            "active": True,
            "created_at": datetime.now(UTC).isoformat(),
        }

    def revoke_api_key(self, api_key: str) -> bool:
        """Revoke an API key."""
        if api_key in self._api_keys:
            self._api_keys[api_key]["active"] = False
            return True
        return False
