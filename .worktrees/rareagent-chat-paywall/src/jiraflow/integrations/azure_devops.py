"""
Azure DevOps Integration
OAuth 2.0 integration for Azure DevOps Services.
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


class AzureDevOpsError(Exception):
    """Base exception for Azure DevOps errors."""

    def __init__(self, message: str, status_code: int | None = None, response: dict | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.response = response


class AzureDevOpsAuthError(AzureDevOpsError):
    """Authentication error."""

    pass


class AzureDevOpsNotFoundError(AzureDevOpsError):
    """Resource not found error."""

    pass


class AzureDevOpsRateLimitError(AzureDevOpsError):
    """Rate limit exceeded error."""

    pass


class WorkItem(BaseModel):
    """Azure DevOps work item."""

    model_config = ConfigDict(populate_by_name=True)

    id: int
    rev: int
    url: str
    title: str
    description: str | None = None
    work_item_type: str = Field(alias="workItemType")
    state: str
    assigned_to: str | None = Field(default=None, alias="assignedTo")
    area_path: str | None = Field(default=None, alias="areaPath")
    iteration_path: str | None = Field(default=None, alias="iterationPath")
    priority: int | None = None
    tags: list[str] = []
    created_date: datetime | None = Field(default=None, alias="createdDate")
    changed_date: datetime | None = Field(default=None, alias="changedDate")


class PullRequest(BaseModel):
    """Azure DevOps pull request."""

    model_config = ConfigDict(populate_by_name=True)

    id: int
    title: str
    description: str | None = None
    source_branch: str = Field(alias="sourceBranch")
    target_branch: str = Field(alias="targetBranch")
    status: str
    url: str
    created_by: str | None = Field(default=None, alias="createdBy")
    creation_date: datetime | None = Field(default=None, alias="creationDate")


class AzureDevOpsClient:
    """
    Azure DevOps API client.

    Supports:
    - OAuth 2.0 authentication
    - Work item CRUD operations
    - Pull request creation
    - Webhook verification
    """

    BASE_URL = "https://dev.azure.com"
    OAUTH_URL = "https://app.vssps.visualstudio.com"
    API_VERSION = "7.1"

    def __init__(
        self,
        organization: str,
        project: str,
        access_token: str | None = None,
        pat: str | None = None,
    ):
        """
        Initialize Azure DevOps client.

        Args:
            organization: Azure DevOps organization name
            project: Project name
            access_token: OAuth 2.0 access token
            pat: Personal Access Token (alternative to OAuth)
        """
        self.organization = organization
        self.project = project
        self.access_token = access_token
        self.pat = pat
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client with auth headers."""
        if self._client is None:
            headers = {
                "Content-Type": "application/json",
                "Accept": "application/json",
            }

            if self.access_token:
                headers["Authorization"] = f"Bearer {self.access_token}"
            elif self.pat:
                import base64

                encoded = base64.b64encode(f":{self.pat}".encode()).decode()
                headers["Authorization"] = f"Basic {encoded}"
            else:
                raise AzureDevOpsAuthError("No authentication provided")

            self._client = httpx.AsyncClient(
                base_url=f"{self.BASE_URL}/{self.organization}/{self.project}",
                headers=headers,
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
        """Make an authenticated request to Azure DevOps API."""
        client = await self._get_client()

        # Add API version to params
        params = kwargs.pop("params", {})
        params["api-version"] = self.API_VERSION

        try:
            response = await client.request(method, path, params=params, **kwargs)

            if response.status_code == 401:
                raise AzureDevOpsAuthError(
                    "Authentication failed",
                    status_code=401,
                )
            elif response.status_code == 404:
                raise AzureDevOpsNotFoundError(
                    "Resource not found",
                    status_code=404,
                )
            elif response.status_code == 429:
                raise AzureDevOpsRateLimitError(
                    "Rate limit exceeded",
                    status_code=429,
                )
            elif response.status_code >= 400:
                raise AzureDevOpsError(
                    f"API error: {response.text}",
                    status_code=response.status_code,
                    response=response.json() if response.text else None,
                )

            return response.json() if response.text else {}

        except httpx.RequestError as e:
            logger.error("Azure DevOps request failed", error=str(e))
            raise AzureDevOpsError(f"Request failed: {str(e)}")

    # Work Item Operations

    async def get_work_item(self, work_item_id: int, expand: str = "All") -> WorkItem:
        """
        Get a work item by ID.

        Args:
            work_item_id: Work item ID
            expand: Fields to expand (None, Relations, Fields, Links, All)
        """
        data = await self._request(
            "GET",
            f"/_apis/wit/workitems/{work_item_id}",
            params={"$expand": expand},
        )

        fields = data.get("fields", {})
        return WorkItem(
            id=data["id"],
            rev=data["rev"],
            url=data["url"],
            title=fields.get("System.Title", ""),
            description=fields.get("System.Description"),
            workItemType=fields.get("System.WorkItemType", ""),
            state=fields.get("System.State", ""),
            assignedTo=fields.get("System.AssignedTo", {}).get("displayName"),
            areaPath=fields.get("System.AreaPath"),
            iterationPath=fields.get("System.IterationPath"),
            priority=fields.get("Microsoft.VSTS.Common.Priority"),
            tags=fields.get("System.Tags", "").split("; ") if fields.get("System.Tags") else [],
            createdDate=fields.get("System.CreatedDate"),
            changedDate=fields.get("System.ChangedDate"),
        )

    async def create_work_item(
        self,
        work_item_type: str,
        title: str,
        description: str | None = None,
        assigned_to: str | None = None,
        priority: int | None = None,
        tags: list[str] | None = None,
        area_path: str | None = None,
        iteration_path: str | None = None,
        custom_fields: dict[str, Any] | None = None,
    ) -> WorkItem:
        """
        Create a new work item.

        Args:
            work_item_type: Type (Bug, Task, User Story, etc.)
            title: Work item title
            description: HTML description
            assigned_to: User email or display name
            priority: Priority (1-4)
            tags: List of tags
            area_path: Area path
            iteration_path: Iteration path
            custom_fields: Additional fields
        """
        operations = [
            {"op": "add", "path": "/fields/System.Title", "value": title},
        ]

        if description:
            operations.append(
                {
                    "op": "add",
                    "path": "/fields/System.Description",
                    "value": description,
                }
            )

        if assigned_to:
            operations.append(
                {
                    "op": "add",
                    "path": "/fields/System.AssignedTo",
                    "value": assigned_to,
                }
            )

        if priority:
            operations.append(
                {
                    "op": "add",
                    "path": "/fields/Microsoft.VSTS.Common.Priority",
                    "value": priority,
                }
            )

        if tags:
            operations.append(
                {
                    "op": "add",
                    "path": "/fields/System.Tags",
                    "value": "; ".join(tags),
                }
            )

        if area_path:
            operations.append(
                {
                    "op": "add",
                    "path": "/fields/System.AreaPath",
                    "value": area_path,
                }
            )

        if iteration_path:
            operations.append(
                {
                    "op": "add",
                    "path": "/fields/System.IterationPath",
                    "value": iteration_path,
                }
            )

        if custom_fields:
            for field, value in custom_fields.items():
                operations.append(
                    {
                        "op": "add",
                        "path": f"/fields/{field}",
                        "value": value,
                    }
                )

        data = await self._request(
            "POST",
            f"/_apis/wit/workitems/${work_item_type}",
            json=operations,
            headers={"Content-Type": "application/json-patch+json"},
        )

        return await self.get_work_item(data["id"])

    async def update_work_item(
        self,
        work_item_id: int,
        updates: dict[str, Any],
    ) -> WorkItem:
        """
        Update a work item.

        Args:
            work_item_id: Work item ID
            updates: Dictionary of field names to new values
        """
        operations = [
            {"op": "replace", "path": f"/fields/{field}", "value": value}
            for field, value in updates.items()
        ]

        await self._request(
            "PATCH",
            f"/_apis/wit/workitems/{work_item_id}",
            json=operations,
            headers={"Content-Type": "application/json-patch+json"},
        )

        return await self.get_work_item(work_item_id)

    async def list_work_items(
        self,
        wiql: str | None = None,
        work_item_type: str | None = None,
        state: str | None = None,
        assigned_to: str | None = None,
        top: int = 200,
    ) -> list[WorkItem]:
        """
        List work items using WIQL query.

        Args:
            wiql: Custom WIQL query
            work_item_type: Filter by type
            state: Filter by state
            assigned_to: Filter by assignee
            top: Maximum items to return
        """
        if not wiql:
            conditions = [f"[System.TeamProject] = '{self.project}'"]

            if work_item_type:
                conditions.append(f"[System.WorkItemType] = '{work_item_type}'")
            if state:
                conditions.append(f"[System.State] = '{state}'")
            if assigned_to:
                conditions.append(f"[System.AssignedTo] = '{assigned_to}'")

            wiql = f"SELECT [System.Id] FROM WorkItems WHERE {' AND '.join(conditions)} ORDER BY [System.ChangedDate] DESC"

        data = await self._request(
            "POST",
            "/_apis/wit/wiql",
            json={"query": wiql},
            params={"$top": top},
        )

        work_item_ids = [item["id"] for item in data.get("workItems", [])]

        if not work_item_ids:
            return []

        # Batch get work items
        ids_param = ",".join(str(id) for id in work_item_ids[:200])
        items_data = await self._request(
            "GET",
            "/_apis/wit/workitems",
            params={"ids": ids_param, "$expand": "All"},
        )

        work_items = []
        for item in items_data.get("value", []):
            fields = item.get("fields", {})
            work_items.append(
                WorkItem(
                    id=item["id"],
                    rev=item["rev"],
                    url=item["url"],
                    title=fields.get("System.Title", ""),
                    description=fields.get("System.Description"),
                    workItemType=fields.get("System.WorkItemType", ""),
                    state=fields.get("System.State", ""),
                    assignedTo=fields.get("System.AssignedTo", {}).get("displayName")
                    if isinstance(fields.get("System.AssignedTo"), dict)
                    else None,
                    areaPath=fields.get("System.AreaPath"),
                    iterationPath=fields.get("System.IterationPath"),
                    priority=fields.get("Microsoft.VSTS.Common.Priority"),
                    tags=fields.get("System.Tags", "").split("; ")
                    if fields.get("System.Tags")
                    else [],
                    createdDate=fields.get("System.CreatedDate"),
                    changedDate=fields.get("System.ChangedDate"),
                )
            )

        return work_items

    async def add_comment(
        self,
        work_item_id: int,
        text: str,
    ) -> dict[str, Any]:
        """
        Add a comment to a work item.

        Args:
            work_item_id: Work item ID
            text: Comment text (supports HTML)
        """
        return await self._request(
            "POST",
            f"/_apis/wit/workitems/{work_item_id}/comments",
            json={"text": text},
        )

    async def transition_work_item(
        self,
        work_item_id: int,
        state: str,
        reason: str | None = None,
    ) -> WorkItem:
        """
        Transition a work item to a new state.

        Args:
            work_item_id: Work item ID
            state: New state
            reason: Optional reason for transition
        """
        updates = {"System.State": state}
        if reason:
            updates["System.Reason"] = reason

        return await self.update_work_item(work_item_id, updates)

    # Pull Request Operations

    async def create_pull_request(
        self,
        repository_id: str,
        source_branch: str,
        target_branch: str,
        title: str,
        description: str | None = None,
        work_item_ids: list[int] | None = None,
        reviewers: list[str] | None = None,
        is_draft: bool = False,
    ) -> PullRequest:
        """
        Create a pull request.

        Args:
            repository_id: Repository ID or name
            source_branch: Source branch (e.g., "refs/heads/feature")
            target_branch: Target branch (e.g., "refs/heads/main")
            title: PR title
            description: PR description
            work_item_ids: Work items to link
            reviewers: Reviewer IDs
            is_draft: Create as draft PR
        """
        # Ensure refs/ prefix
        if not source_branch.startswith("refs/"):
            source_branch = f"refs/heads/{source_branch}"
        if not target_branch.startswith("refs/"):
            target_branch = f"refs/heads/{target_branch}"

        body: dict[str, Any] = {
            "sourceRefName": source_branch,
            "targetRefName": target_branch,
            "title": title,
            "isDraft": is_draft,
        }

        if description:
            body["description"] = description

        if reviewers:
            body["reviewers"] = [{"id": r} for r in reviewers]

        data = await self._request(
            "POST",
            f"/_apis/git/repositories/{repository_id}/pullrequests",
            json=body,
        )

        pr = PullRequest(
            id=data["pullRequestId"],
            title=data["title"],
            description=data.get("description"),
            sourceBranch=data["sourceRefName"],
            targetBranch=data["targetRefName"],
            status=data["status"],
            url=data["url"],
            createdBy=data.get("createdBy", {}).get("displayName"),
            creationDate=data.get("creationDate"),
        )

        # Link work items
        if work_item_ids:
            for work_item_id in work_item_ids:
                await self._link_work_item_to_pr(
                    repository_id,
                    data["pullRequestId"],
                    work_item_id,
                )

        return pr

    async def _link_work_item_to_pr(
        self,
        repository_id: str,
        pr_id: int,
        work_item_id: int,
    ) -> None:
        """Link a work item to a pull request."""
        artifact_uri = f"vstfs:///Git/PullRequestId/{self.project}/{repository_id}/{pr_id}"

        operations = [
            {
                "op": "add",
                "path": "/relations/-",
                "value": {
                    "rel": "ArtifactLink",
                    "url": artifact_uri,
                    "attributes": {
                        "name": "Pull Request",
                    },
                },
            }
        ]

        await self._request(
            "PATCH",
            f"/_apis/wit/workitems/{work_item_id}",
            json=operations,
            headers={"Content-Type": "application/json-patch+json"},
        )

    # Webhook Verification

    @staticmethod
    def verify_webhook_signature(
        payload: bytes,
        signature: str,
        secret: str,
    ) -> bool:
        """
        Verify Azure DevOps webhook signature.

        Args:
            payload: Raw request body
            signature: X-Azure-DevOps-Signature header value
            secret: Webhook secret

        Returns:
            True if signature is valid
        """
        expected = hmac.new(
            secret.encode(),
            payload,
            hashlib.sha1,
        ).hexdigest()

        return hmac.compare_digest(f"sha1={expected}", signature)

    # OAuth Flow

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
            code: Authorization code from OAuth redirect
            client_id: Azure DevOps app client ID
            client_secret: Azure DevOps app client secret
            redirect_uri: Redirect URI used in authorization

        Returns:
            Token response with access_token, refresh_token, expires_in
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{cls.OAUTH_URL}/oauth2/token",
                data={
                    "client_assertion_type": "urn:ietf:params:oauth:client-assertion-type:jwt-bearer",
                    "client_assertion": client_secret,
                    "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                    "assertion": code,
                    "redirect_uri": redirect_uri,
                },
            )

            if response.status_code != 200:
                raise AzureDevOpsAuthError(
                    f"Token exchange failed: {response.text}",
                    status_code=response.status_code,
                )

            return response.json()

    @classmethod
    async def refresh_access_token(
        cls,
        refresh_token: str,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
    ) -> dict[str, Any]:
        """
        Refresh an access token.

        Args:
            refresh_token: Current refresh token
            client_id: Azure DevOps app client ID
            client_secret: Azure DevOps app client secret
            redirect_uri: Redirect URI

        Returns:
            New token response
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{cls.OAUTH_URL}/oauth2/token",
                data={
                    "client_assertion_type": "urn:ietf:params:oauth:client-assertion-type:jwt-bearer",
                    "client_assertion": client_secret,
                    "grant_type": "refresh_token",
                    "refresh_token": refresh_token,
                    "redirect_uri": redirect_uri,
                },
            )

            if response.status_code != 200:
                raise AzureDevOpsAuthError(
                    f"Token refresh failed: {response.text}",
                    status_code=response.status_code,
                )

            return response.json()


# Convenience function for creating client from settings
async def get_azure_devops_client(
    organization_id: UUID,
    organization: str,
    project: str,
) -> AzureDevOpsClient:
    """
    Get an Azure DevOps client for an organization.

    In production, this would fetch credentials from the database.
    """
    # This would be fetched from database based on organization_id
    # For now, use environment variables
    pat = getattr(settings, "azure_devops_pat", None)

    return AzureDevOpsClient(
        organization=organization,
        project=project,
        pat=pat,
    )
