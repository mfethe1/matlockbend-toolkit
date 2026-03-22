"""
Asana Integration
REST API client for Asana project management.
"""

import hashlib
import hmac
from datetime import datetime
from typing import Any
from uuid import UUID

import httpx
import structlog
from pydantic import BaseModel, ConfigDict, Field

from jiraflow.core.config import settings

logger = structlog.get_logger()


class AsanaError(Exception):
    """Base exception for Asana errors."""

    def __init__(
        self, message: str, status_code: int | None = None, errors: list[dict] | None = None
    ):
        super().__init__(message)
        self.status_code = status_code
        self.errors = errors or []


class AsanaAuthError(AsanaError):
    """Authentication error."""

    pass


class AsanaNotFoundError(AsanaError):
    """Resource not found error."""

    pass


class AsanaRateLimitError(AsanaError):
    """Rate limit exceeded error."""

    pass


class Task(BaseModel):
    """Asana task."""

    model_config = ConfigDict(populate_by_name=True)

    gid: str
    name: str
    notes: str | None = None
    html_notes: str | None = Field(default=None, alias="htmlNotes")
    completed: bool = False
    due_on: str | None = Field(default=None, alias="dueOn")
    due_at: datetime | None = Field(default=None, alias="dueAt")
    assignee: dict[str, Any] | None = None
    projects: list[dict[str, Any]] = []
    tags: list[dict[str, Any]] = []
    custom_fields: list[dict[str, Any]] = Field(default=[], alias="customFields")
    parent: dict[str, Any] | None = None
    permalink_url: str = Field(alias="permalinkUrl")
    created_at: datetime = Field(alias="createdAt")
    modified_at: datetime = Field(alias="modifiedAt")


class Story(BaseModel):
    """Asana story (comment/activity)."""

    model_config = ConfigDict(populate_by_name=True)

    gid: str
    type: str  # comment, system
    text: str | None = None
    html_text: str | None = Field(default=None, alias="htmlText")
    created_by: dict[str, Any] | None = Field(default=None, alias="createdBy")
    created_at: datetime = Field(alias="createdAt")


class AsanaClient:
    """
    Asana REST API client.

    Supports:
    - OAuth 2.0 and PAT authentication
    - Task CRUD operations
    - Comment (story) management
    - Webhook verification
    - Project and section management
    """

    BASE_URL = "https://app.asana.com/api/1.0"
    OAUTH_URL = "https://app.asana.com/-/oauth"

    def __init__(
        self,
        access_token: str | None = None,
        pat: str | None = None,
    ):
        """
        Initialize Asana client.

        Args:
            access_token: OAuth 2.0 access token
            pat: Personal Access Token
        """
        self.access_token = access_token
        self.pat = pat
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client with auth headers."""
        if self._client is None:
            token = self.access_token or self.pat
            if not token:
                raise AsanaAuthError("No authentication provided")

            self._client = httpx.AsyncClient(
                base_url=self.BASE_URL,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                },
                timeout=30.0,
            )
        return self._client

    async def close(self) -> None:
        """Close the HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None

    async def _request(
        self,
        method: str,
        path: str,
        **kwargs,
    ) -> dict[str, Any]:
        """Make an authenticated request to Asana API."""
        client = await self._get_client()

        try:
            response = await client.request(method, path, **kwargs)

            if response.status_code == 401:
                raise AsanaAuthError(
                    "Authentication failed",
                    status_code=401,
                )
            elif response.status_code == 404:
                raise AsanaNotFoundError(
                    "Resource not found",
                    status_code=404,
                )
            elif response.status_code == 429:
                raise AsanaRateLimitError(
                    "Rate limit exceeded",
                    status_code=429,
                )
            elif response.status_code >= 400:
                data = response.json() if response.text else {}
                errors = data.get("errors", [])
                message = errors[0].get("message", "Unknown error") if errors else "Unknown error"
                raise AsanaError(
                    message,
                    status_code=response.status_code,
                    errors=errors,
                )

            data = response.json() if response.text else {}
            return data.get("data", data)

        except httpx.RequestError as e:
            logger.error("Asana request failed", error=str(e))
            raise AsanaError(f"Request failed: {str(e)}")

    # Task Operations

    async def get_task(
        self,
        task_gid: str,
        opt_fields: list[str] | None = None,
    ) -> Task:
        """
        Get a task by GID.

        Args:
            task_gid: Task GID
            opt_fields: Optional fields to include
        """
        default_fields = [
            "gid",
            "name",
            "notes",
            "html_notes",
            "completed",
            "due_on",
            "due_at",
            "assignee",
            "projects",
            "tags",
            "custom_fields",
            "parent",
            "permalink_url",
            "created_at",
            "modified_at",
        ]

        params = {"opt_fields": ",".join(opt_fields or default_fields)}

        data = await self._request("GET", f"/tasks/{task_gid}", params=params)

        return Task(
            gid=data["gid"],
            name=data["name"],
            notes=data.get("notes"),
            htmlNotes=data.get("html_notes"),
            completed=data.get("completed", False),
            dueOn=data.get("due_on"),
            dueAt=data.get("due_at"),
            assignee=data.get("assignee"),
            projects=data.get("projects", []),
            tags=data.get("tags", []),
            customFields=data.get("custom_fields", []),
            parent=data.get("parent"),
            permalinkUrl=data.get("permalink_url", ""),
            createdAt=data.get("created_at"),
            modifiedAt=data.get("modified_at"),
        )

    async def create_task(
        self,
        project_gid: str,
        name: str,
        notes: str | None = None,
        html_notes: str | None = None,
        assignee: str | None = None,
        due_on: str | None = None,
        due_at: str | None = None,
        tags: list[str] | None = None,
        section_gid: str | None = None,
        parent_gid: str | None = None,
        custom_fields: dict[str, Any] | None = None,
    ) -> Task:
        """
        Create a new task.

        Args:
            project_gid: Project GID
            name: Task name
            notes: Plain text notes
            html_notes: HTML notes
            assignee: Assignee GID or email
            due_on: Due date (YYYY-MM-DD)
            due_at: Due datetime (ISO 8601)
            tags: List of tag GIDs
            section_gid: Section GID
            parent_gid: Parent task GID (for subtasks)
            custom_fields: Custom field values
        """
        task_data: dict[str, Any] = {
            "name": name,
            "projects": [project_gid],
        }

        if notes:
            task_data["notes"] = notes
        if html_notes:
            task_data["html_notes"] = html_notes
        if assignee:
            task_data["assignee"] = assignee
        if due_on:
            task_data["due_on"] = due_on
        if due_at:
            task_data["due_at"] = due_at
        if tags:
            task_data["tags"] = tags
        if parent_gid:
            task_data["parent"] = parent_gid
        if custom_fields:
            task_data["custom_fields"] = custom_fields

        data = await self._request(
            "POST",
            "/tasks",
            json={"data": task_data},
        )

        task = await self.get_task(data["gid"])

        # Add to section if specified
        if section_gid:
            await self.add_task_to_section(data["gid"], section_gid)

        return task

    async def update_task(
        self,
        task_gid: str,
        name: str | None = None,
        notes: str | None = None,
        html_notes: str | None = None,
        completed: bool | None = None,
        assignee: str | None = None,
        due_on: str | None = None,
        due_at: str | None = None,
        custom_fields: dict[str, Any] | None = None,
    ) -> Task:
        """
        Update a task.

        Args:
            task_gid: Task GID
            name: New name
            notes: New notes
            html_notes: New HTML notes
            completed: Completion status
            assignee: New assignee
            due_on: New due date
            due_at: New due datetime
            custom_fields: Custom field updates
        """
        task_data: dict[str, Any] = {}

        if name is not None:
            task_data["name"] = name
        if notes is not None:
            task_data["notes"] = notes
        if html_notes is not None:
            task_data["html_notes"] = html_notes
        if completed is not None:
            task_data["completed"] = completed
        if assignee is not None:
            task_data["assignee"] = assignee
        if due_on is not None:
            task_data["due_on"] = due_on
        if due_at is not None:
            task_data["due_at"] = due_at
        if custom_fields is not None:
            task_data["custom_fields"] = custom_fields

        await self._request(
            "PUT",
            f"/tasks/{task_gid}",
            json={"data": task_data},
        )

        return await self.get_task(task_gid)

    async def delete_task(self, task_gid: str) -> None:
        """Delete a task."""
        await self._request("DELETE", f"/tasks/{task_gid}")

    async def list_tasks(
        self,
        project_gid: str | None = None,
        section_gid: str | None = None,
        assignee: str | None = None,
        workspace_gid: str | None = None,
        completed_since: str | None = None,
        modified_since: str | None = None,
        limit: int = 100,
        offset: str | None = None,
        opt_fields: list[str] | None = None,
    ) -> tuple[list[Task], str | None]:
        """
        List tasks with filtering.

        Args:
            project_gid: Filter by project
            section_gid: Filter by section
            assignee: Filter by assignee (GID or "me")
            workspace_gid: Filter by workspace (required if using assignee)
            completed_since: Filter by completion date
            modified_since: Filter by modification date
            limit: Maximum tasks to return
            offset: Pagination offset
            opt_fields: Fields to include

        Returns:
            Tuple of (tasks, next_offset)
        """
        default_fields = [
            "gid",
            "name",
            "notes",
            "completed",
            "due_on",
            "due_at",
            "assignee",
            "projects",
            "tags",
            "permalink_url",
            "created_at",
            "modified_at",
        ]

        params: dict[str, Any] = {
            "limit": limit,
            "opt_fields": ",".join(opt_fields or default_fields),
        }

        if offset:
            params["offset"] = offset
        if completed_since:
            params["completed_since"] = completed_since
        if modified_since:
            params["modified_since"] = modified_since

        # Determine endpoint
        if section_gid:
            path = f"/sections/{section_gid}/tasks"
        elif project_gid:
            path = f"/projects/{project_gid}/tasks"
        elif assignee and workspace_gid:
            path = "/tasks"
            params["assignee"] = assignee
            params["workspace"] = workspace_gid
        else:
            raise AsanaError("Must specify project_gid, section_gid, or (assignee + workspace_gid)")

        response = await self._request("GET", path, params=params)

        # Handle pagination
        next_offset = None
        if isinstance(response, dict) and "next_page" in response:
            next_page = response.get("next_page")
            if next_page:
                next_offset = next_page.get("offset")
            tasks_data = response.get("data", [])
        else:
            tasks_data = response if isinstance(response, list) else []

        tasks = []
        for item in tasks_data:
            tasks.append(
                Task(
                    gid=item["gid"],
                    name=item["name"],
                    notes=item.get("notes"),
                    completed=item.get("completed", False),
                    dueOn=item.get("due_on"),
                    dueAt=item.get("due_at"),
                    assignee=item.get("assignee"),
                    projects=item.get("projects", []),
                    tags=item.get("tags", []),
                    customFields=[],
                    parent=None,
                    permalinkUrl=item.get("permalink_url", ""),
                    createdAt=item.get("created_at"),
                    modifiedAt=item.get("modified_at"),
                )
            )

        return tasks, next_offset

    async def add_comment(
        self,
        task_gid: str,
        text: str,
        html_text: str | None = None,
    ) -> Story:
        """
        Add a comment to a task.

        Args:
            task_gid: Task GID
            text: Plain text comment
            html_text: HTML comment
        """
        story_data: dict[str, Any] = {}

        if html_text:
            story_data["html_text"] = html_text
        else:
            story_data["text"] = text

        data = await self._request(
            "POST",
            f"/tasks/{task_gid}/stories",
            json={"data": story_data},
        )

        return Story(
            gid=data["gid"],
            type=data.get("type", "comment"),
            text=data.get("text"),
            htmlText=data.get("html_text"),
            createdBy=data.get("created_by"),
            createdAt=data.get("created_at"),
        )

    async def get_stories(
        self,
        task_gid: str,
        limit: int = 100,
    ) -> list[Story]:
        """Get all stories (comments/activities) for a task."""
        data = await self._request(
            "GET",
            f"/tasks/{task_gid}/stories",
            params={"limit": limit},
        )

        stories = []
        for item in data if isinstance(data, list) else []:
            stories.append(
                Story(
                    gid=item["gid"],
                    type=item.get("type", "system"),
                    text=item.get("text"),
                    htmlText=item.get("html_text"),
                    createdBy=item.get("created_by"),
                    createdAt=item.get("created_at"),
                )
            )

        return stories

    # Section Operations

    async def add_task_to_section(
        self,
        task_gid: str,
        section_gid: str,
    ) -> None:
        """Add a task to a section."""
        await self._request(
            "POST",
            f"/sections/{section_gid}/addTask",
            json={"data": {"task": task_gid}},
        )

    async def get_sections(self, project_gid: str) -> list[dict[str, Any]]:
        """Get all sections in a project."""
        return await self._request(
            "GET",
            f"/projects/{project_gid}/sections",
        )

    # Project Operations

    async def get_projects(
        self,
        workspace_gid: str,
        archived: bool = False,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """Get all projects in a workspace."""
        return await self._request(
            "GET",
            f"/workspaces/{workspace_gid}/projects",
            params={"archived": archived, "limit": limit},
        )

    async def get_project(self, project_gid: str) -> dict[str, Any]:
        """Get a project by GID."""
        return await self._request("GET", f"/projects/{project_gid}")

    # Webhook Operations

    @staticmethod
    def verify_webhook_signature(
        payload: bytes,
        signature: str,
        secret: str,
    ) -> bool:
        """
        Verify Asana webhook signature.

        Args:
            payload: Raw request body
            signature: X-Hook-Signature header value
            secret: Webhook secret

        Returns:
            True if signature is valid
        """
        expected = hmac.new(
            secret.encode(),
            payload,
            hashlib.sha256,
        ).hexdigest()

        return hmac.compare_digest(expected, signature)

    async def create_webhook(
        self,
        resource_gid: str,
        target_url: str,
        filters: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """
        Create a webhook.

        Args:
            resource_gid: Resource to watch (project, task, etc.)
            target_url: URL to receive webhook events
            filters: Event filters
        """
        webhook_data: dict[str, Any] = {
            "resource": resource_gid,
            "target": target_url,
        }

        if filters:
            webhook_data["filters"] = filters

        return await self._request(
            "POST",
            "/webhooks",
            json={"data": webhook_data},
        )

    # OAuth Flow

    @classmethod
    def get_authorization_url(
        cls,
        client_id: str,
        redirect_uri: str,
        state: str,
    ) -> str:
        """
        Get OAuth authorization URL.

        Args:
            client_id: Asana app client ID
            redirect_uri: Redirect URI
            state: State parameter for CSRF protection
        """
        from urllib.parse import urlencode

        params = {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "state": state,
        }

        return f"{cls.OAUTH_URL}/authorize?{urlencode(params)}"

    @classmethod
    async def exchange_code_for_token(
        cls,
        code: str,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
    ) -> dict[str, Any]:
        """
        Exchange authorization code for access token.

        Args:
            code: Authorization code
            client_id: App client ID
            client_secret: App client secret
            redirect_uri: Redirect URI

        Returns:
            Token response with access_token, refresh_token, expires_in
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{cls.OAUTH_URL}/token",
                data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "redirect_uri": redirect_uri,
                },
            )

            if response.status_code != 200:
                raise AsanaAuthError(f"Token exchange failed: {response.text}")

            return response.json()

    @classmethod
    async def refresh_access_token(
        cls,
        refresh_token: str,
        client_id: str,
        client_secret: str,
    ) -> dict[str, Any]:
        """
        Refresh an access token.

        Args:
            refresh_token: Current refresh token
            client_id: App client ID
            client_secret: App client secret

        Returns:
            New token response
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{cls.OAUTH_URL}/token",
                data={
                    "grant_type": "refresh_token",
                    "refresh_token": refresh_token,
                    "client_id": client_id,
                    "client_secret": client_secret,
                },
            )

            if response.status_code != 200:
                raise AsanaAuthError(f"Token refresh failed: {response.text}")

            return response.json()


# Convenience function
async def get_asana_client(organization_id: UUID) -> AsanaClient:
    """
    Get an Asana client for an organization.

    In production, this would fetch credentials from the database.
    """
    # Would fetch from database
    pat = getattr(settings, "asana_pat", None)

    return AsanaClient(pat=pat)
