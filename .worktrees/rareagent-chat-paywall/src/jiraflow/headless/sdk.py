# SPDX-License-Identifier: MIT
"""
JiraFlow SDK Client

Python SDK for interacting with JiraFlow Headless API.
Provides both sync and async interfaces.
"""

from __future__ import annotations

import time
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID

# Would use httpx for HTTP requests in production


@dataclass
class ClientConfig:
    """Configuration for JiraFlow SDK client."""

    # Authentication
    api_key: str | None = None
    access_token: str | None = None

    # Endpoint
    base_url: str = "https://api.jiraflow.io"
    api_version: str = "v1"

    # Timeouts
    connect_timeout: float = 10.0
    read_timeout: float = 30.0
    write_timeout: float = 30.0

    # Retry
    max_retries: int = 3
    retry_delay: float = 1.0

    # Options
    verify_ssl: bool = True
    user_agent: str = "jiraflow-python-sdk/1.0.0"

    @property
    def api_url(self) -> str:
        """Get full API URL."""
        return f"{self.base_url}/{self.api_version}"


@dataclass
class APIResponse:
    """Response from JiraFlow API."""

    status_code: int
    data: dict[str, Any] | None
    headers: dict[str, str]
    request_id: str | None

    @property
    def is_success(self) -> bool:
        """Check if request was successful."""
        return 200 <= self.status_code < 300


@dataclass
class Task:
    """Represents an agent task."""

    id: UUID
    organization_id: UUID
    status: str
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    current_step: str
    progress_percent: int
    ticket_id: str
    repository: str
    result: dict[str, Any] | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Task:
        """Create from API response."""
        return cls(
            id=UUID(data["id"]),
            organization_id=UUID(data["organization_id"]),
            status=data["status"],
            created_at=datetime.fromisoformat(data["created_at"]),
            started_at=datetime.fromisoformat(data["started_at"])
            if data.get("started_at")
            else None,
            completed_at=datetime.fromisoformat(data["completed_at"])
            if data.get("completed_at")
            else None,
            current_step=data.get("current_step", "unknown"),
            progress_percent=data.get("progress_percent", 0),
            ticket_id=data.get("ticket", {}).get("id", ""),
            repository=f"{data.get('repository', {}).get('owner', '')}/{data.get('repository', {}).get('repo', '')}",
            result=data.get("result"),
        )


@dataclass
class TaskCreateParams:
    """Parameters for creating a task."""

    # Ticket info
    ticket_id: str
    ticket_title: str
    ticket_description: str
    ticket_type: str = "task"
    ticket_priority: str = "medium"
    acceptance_criteria: list[str] = field(default_factory=list)
    affected_files: list[str] = field(default_factory=list)

    # Repository info
    repo_provider: str = "github"
    repo_owner: str = ""
    repo_name: str = ""
    repo_branch: str = "main"

    # Options
    create_pr: bool = True
    run_tests: bool = True
    auto_start: bool = True
    webhook_url: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to API request body."""
        return {
            "ticket": {
                "id": self.ticket_id,
                "title": self.ticket_title,
                "description": self.ticket_description,
                "issue_type": self.ticket_type,
                "priority": self.ticket_priority,
                "acceptance_criteria": self.acceptance_criteria,
                "affected_files": self.affected_files,
            },
            "repository": {
                "provider": self.repo_provider,
                "owner": self.repo_owner,
                "repo": self.repo_name,
                "default_branch": self.repo_branch,
            },
            "config": {
                "create_pr": self.create_pr,
                "run_tests": self.run_tests,
            },
            "auto_start": self.auto_start,
            "webhook_url": self.webhook_url,
        }


class JiraFlowError(Exception):
    """Base exception for JiraFlow SDK."""

    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        request_id: str | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.request_id = request_id


class AuthenticationError(JiraFlowError):
    """Authentication failed."""

    pass


class RateLimitError(JiraFlowError):
    """Rate limit exceeded."""

    def __init__(
        self,
        message: str,
        retry_after: int | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(message, **kwargs)
        self.retry_after = retry_after


class TaskNotFoundError(JiraFlowError):
    """Task not found."""

    pass


class JiraFlowClient:
    """
    Synchronous JiraFlow SDK client.

    Example:
        client = JiraFlowClient(api_key="your-api-key")

        # Create and start a task
        task = client.tasks.create(
            ticket_id="PROJ-123",
            ticket_title="Fix login bug",
            ticket_description="Users cannot log in...",
            repo_owner="myorg",
            repo_name="myrepo",
        )

        # Wait for completion
        result = client.tasks.wait_for_completion(task.id)
        print(f"PR created: {result.result['pr_url']}")
    """

    def __init__(self, config: ClientConfig | None = None, **kwargs: Any) -> None:
        if config:
            self.config = config
        else:
            self.config = ClientConfig(**kwargs)

        self.tasks = TasksResource(self)
        self.organizations = OrganizationsResource(self)
        self.integrations = IntegrationsResource(self)

    def _get_headers(self) -> dict[str, str]:
        """Get request headers."""
        headers = {
            "User-Agent": self.config.user_agent,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        if self.config.api_key:
            headers["X-API-Key"] = self.config.api_key
        elif self.config.access_token:
            headers["Authorization"] = f"Bearer {self.config.access_token}"

        return headers

    def _request(
        self,
        method: str,
        path: str,
        data: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> APIResponse:
        """Make API request."""
        self._get_headers()

        # Would use httpx.Client for actual requests
        # Placeholder implementation
        response = APIResponse(
            status_code=200,
            data={"id": "placeholder"},
            headers={},
            request_id="req_123",
        )

        # Handle errors
        if response.status_code == 401:
            raise AuthenticationError(
                "Invalid API key or token",
                status_code=401,
                request_id=response.request_id,
            )

        if response.status_code == 429:
            retry_after = int(response.headers.get("Retry-After", 60))
            raise RateLimitError(
                "Rate limit exceeded",
                retry_after=retry_after,
                status_code=429,
                request_id=response.request_id,
            )

        if response.status_code == 404:
            raise TaskNotFoundError(
                "Resource not found",
                status_code=404,
                request_id=response.request_id,
            )

        if not response.is_success:
            raise JiraFlowError(
                f"API request failed: {response.data}",
                status_code=response.status_code,
                request_id=response.request_id,
            )

        return response


class TasksResource:
    """Tasks API resource."""

    def __init__(self, client: JiraFlowClient) -> None:
        self._client = client

    def create(
        self,
        ticket_id: str,
        ticket_title: str,
        ticket_description: str,
        repo_owner: str,
        repo_name: str,
        **kwargs: Any,
    ) -> Task:
        """
        Create a new agent task.

        Args:
            ticket_id: External ticket ID (e.g., PROJ-123)
            ticket_title: Title of the ticket
            ticket_description: Full description
            repo_owner: Repository owner/organization
            repo_name: Repository name
            **kwargs: Additional TaskCreateParams fields

        Returns:
            Created Task object
        """
        params = TaskCreateParams(
            ticket_id=ticket_id,
            ticket_title=ticket_title,
            ticket_description=ticket_description,
            repo_owner=repo_owner,
            repo_name=repo_name,
            **kwargs,
        )

        response = self._client._request("POST", "/tasks", data=params.to_dict())
        return Task.from_dict(response.data or {})

    def get(self, task_id: UUID | str) -> Task:
        """Get task by ID."""
        if isinstance(task_id, str):
            task_id = UUID(task_id)

        response = self._client._request("GET", f"/tasks/{task_id}")
        return Task.from_dict(response.data or {})

    def list(
        self,
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Task]:
        """List tasks with optional filters."""
        params = {"limit": limit, "offset": offset}
        if status:
            params["status"] = status

        response = self._client._request("GET", "/tasks", params=params)
        return [Task.from_dict(t) for t in (response.data or {}).get("tasks", [])]

    def cancel(self, task_id: UUID | str) -> Task:
        """Cancel a task."""
        if isinstance(task_id, str):
            task_id = UUID(task_id)

        response = self._client._request("POST", f"/tasks/{task_id}/cancel")
        return Task.from_dict(response.data or {})

    def wait_for_completion(
        self,
        task_id: UUID | str,
        timeout: float = 300.0,
        poll_interval: float = 5.0,
    ) -> Task:
        """
        Wait for task to complete.

        Args:
            task_id: Task ID
            timeout: Maximum time to wait in seconds
            poll_interval: Time between status checks

        Returns:
            Completed Task

        Raises:
            TimeoutError: If task doesn't complete within timeout
        """
        if isinstance(task_id, str):
            task_id = UUID(task_id)

        start_time = time.time()
        terminal_statuses = {"completed", "failed", "cancelled", "timeout"}

        while True:
            task = self.get(task_id)

            if task.status in terminal_statuses:
                return task

            elapsed = time.time() - start_time
            if elapsed >= timeout:
                raise TimeoutError(f"Task {task_id} did not complete within {timeout}s")

            time.sleep(poll_interval)

    def stream_progress(
        self,
        task_id: UUID | str,
        poll_interval: float = 2.0,
    ) -> Iterator[Task]:
        """
        Stream task progress updates.

        Yields Task objects as progress is made.
        """
        if isinstance(task_id, str):
            task_id = UUID(task_id)

        terminal_statuses = {"completed", "failed", "cancelled", "timeout"}
        last_progress = -1

        while True:
            task = self.get(task_id)

            # Yield if progress changed
            if task.progress_percent != last_progress:
                last_progress = task.progress_percent
                yield task

            if task.status in terminal_statuses:
                break

            time.sleep(poll_interval)


class OrganizationsResource:
    """Organizations API resource."""

    def __init__(self, client: JiraFlowClient) -> None:
        self._client = client

    def get_current(self) -> dict[str, Any]:
        """Get current organization."""
        response = self._client._request("GET", "/organizations/current")
        return response.data or {}

    def get_usage(self) -> dict[str, Any]:
        """Get organization usage stats."""
        response = self._client._request("GET", "/organizations/current/usage")
        return response.data or {}


class IntegrationsResource:
    """Integrations API resource."""

    def __init__(self, client: JiraFlowClient) -> None:
        self._client = client

    def list(self) -> list[dict[str, Any]]:
        """List configured integrations."""
        response = self._client._request("GET", "/integrations")
        return (response.data or {}).get("integrations", [])

    def test(self, integration_id: str) -> dict[str, Any]:
        """Test an integration connection."""
        response = self._client._request("POST", f"/integrations/{integration_id}/test")
        return response.data or {}


class AsyncJiraFlowClient:
    """
    Asynchronous JiraFlow SDK client.

    Example:
        async with AsyncJiraFlowClient(api_key="your-api-key") as client:
            task = await client.tasks.create(
                ticket_id="PROJ-123",
                ticket_title="Fix login bug",
                ticket_description="Users cannot log in...",
                repo_owner="myorg",
                repo_name="myrepo",
            )

            async for progress in client.tasks.stream_progress(task.id):
                print(f"Progress: {progress.progress_percent}%")
    """

    def __init__(self, config: ClientConfig | None = None, **kwargs: Any) -> None:
        if config:
            self.config = config
        else:
            self.config = ClientConfig(**kwargs)

        self.tasks = AsyncTasksResource(self)
        self.organizations = AsyncOrganizationsResource(self)
        self.integrations = AsyncIntegrationsResource(self)

    async def __aenter__(self) -> AsyncJiraFlowClient:
        """Async context manager entry."""
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Async context manager exit."""
        await self.close()

    async def close(self) -> None:
        """Close the client."""
        # Would close httpx.AsyncClient
        pass

    def _get_headers(self) -> dict[str, str]:
        """Get request headers."""
        headers = {
            "User-Agent": self.config.user_agent,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        if self.config.api_key:
            headers["X-API-Key"] = self.config.api_key
        elif self.config.access_token:
            headers["Authorization"] = f"Bearer {self.config.access_token}"

        return headers

    async def _request(
        self,
        method: str,
        path: str,
        data: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> APIResponse:
        """Make async API request."""
        # Would use httpx.AsyncClient
        # Placeholder implementation
        return APIResponse(
            status_code=200,
            data={"id": "placeholder"},
            headers={},
            request_id="req_123",
        )


class AsyncTasksResource:
    """Async Tasks API resource."""

    def __init__(self, client: AsyncJiraFlowClient) -> None:
        self._client = client

    async def create(
        self,
        ticket_id: str,
        ticket_title: str,
        ticket_description: str,
        repo_owner: str,
        repo_name: str,
        **kwargs: Any,
    ) -> Task:
        """Create a new agent task."""
        params = TaskCreateParams(
            ticket_id=ticket_id,
            ticket_title=ticket_title,
            ticket_description=ticket_description,
            repo_owner=repo_owner,
            repo_name=repo_name,
            **kwargs,
        )

        response = await self._client._request("POST", "/tasks", data=params.to_dict())
        return Task.from_dict(response.data or {})

    async def get(self, task_id: UUID | str) -> Task:
        """Get task by ID."""
        if isinstance(task_id, str):
            task_id = UUID(task_id)

        response = await self._client._request("GET", f"/tasks/{task_id}")
        return Task.from_dict(response.data or {})

    async def list(
        self,
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Task]:
        """List tasks with optional filters."""
        params = {"limit": limit, "offset": offset}
        if status:
            params["status"] = status

        response = await self._client._request("GET", "/tasks", params=params)
        return [Task.from_dict(t) for t in (response.data or {}).get("tasks", [])]

    async def cancel(self, task_id: UUID | str) -> Task:
        """Cancel a task."""
        if isinstance(task_id, str):
            task_id = UUID(task_id)

        response = await self._client._request("POST", f"/tasks/{task_id}/cancel")
        return Task.from_dict(response.data or {})


class AsyncOrganizationsResource:
    """Async Organizations API resource."""

    def __init__(self, client: AsyncJiraFlowClient) -> None:
        self._client = client

    async def get_current(self) -> dict[str, Any]:
        """Get current organization."""
        response = await self._client._request("GET", "/organizations/current")
        return response.data or {}


class AsyncIntegrationsResource:
    """Async Integrations API resource."""

    def __init__(self, client: AsyncJiraFlowClient) -> None:
        self._client = client

    async def list(self) -> list[dict[str, Any]]:
        """List configured integrations."""
        response = await self._client._request("GET", "/integrations")
        return (response.data or {}).get("integrations", [])
