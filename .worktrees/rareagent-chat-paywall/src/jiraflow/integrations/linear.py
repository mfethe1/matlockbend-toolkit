"""
Linear Integration
GraphQL API client for Linear issue tracking.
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


class LinearError(Exception):
    """Base exception for Linear errors."""

    def __init__(self, message: str, errors: list[dict] | None = None):
        super().__init__(message)
        self.errors = errors or []


class LinearAuthError(LinearError):
    """Authentication error."""

    pass


class LinearNotFoundError(LinearError):
    """Resource not found error."""

    pass


class LinearRateLimitError(LinearError):
    """Rate limit exceeded error."""

    pass


class Issue(BaseModel):
    """Linear issue."""

    model_config = ConfigDict(populate_by_name=True)

    id: str
    identifier: str  # e.g., "ENG-123"
    title: str
    description: str | None = None
    priority: int  # 0-4 (0 = no priority, 1 = urgent, 4 = low)
    state: dict[str, Any] | None = None
    assignee: dict[str, Any] | None = None
    team: dict[str, Any] | None = None
    project: dict[str, Any] | None = None
    labels: list[dict[str, Any]] = []
    estimate: int | None = None
    due_date: datetime | None = Field(default=None, alias="dueDate")
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")
    url: str


class Comment(BaseModel):
    """Linear comment."""

    model_config = ConfigDict(populate_by_name=True)

    id: str
    body: str
    user: dict[str, Any] | None = None
    created_at: datetime = Field(alias="createdAt")


class LinearClient:
    """
    Linear GraphQL API client.

    Supports:
    - OAuth 2.0 and API key authentication
    - Issue CRUD operations
    - Comment management
    - Webhook verification
    - Label and state management
    """

    API_URL = "https://api.linear.app/graphql"
    OAUTH_URL = "https://linear.app/oauth"

    def __init__(self, api_key: str | None = None, access_token: str | None = None):
        """
        Initialize Linear client.

        Args:
            api_key: Linear API key
            access_token: OAuth 2.0 access token
        """
        self.api_key = api_key
        self.access_token = access_token
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client with auth headers."""
        if self._client is None:
            token = self.access_token or self.api_key
            if not token:
                raise LinearAuthError("No authentication provided")

            self._client = httpx.AsyncClient(
                base_url=self.API_URL,
                headers={
                    "Authorization": token,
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

    async def _graphql(
        self,
        query: str,
        variables: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute a GraphQL query."""
        client = await self._get_client()

        response = await client.post(
            "",
            json={"query": query, "variables": variables or {}},
        )

        data = response.json()

        if "errors" in data:
            errors = data["errors"]
            error_msg = errors[0].get("message", "Unknown error") if errors else "Unknown error"

            if "authentication" in error_msg.lower():
                raise LinearAuthError(error_msg, errors=errors)
            elif "not found" in error_msg.lower():
                raise LinearNotFoundError(error_msg, errors=errors)
            elif "rate limit" in error_msg.lower():
                raise LinearRateLimitError(error_msg, errors=errors)
            else:
                raise LinearError(error_msg, errors=errors)

        return data.get("data", {})

    # Issue Operations

    async def get_issue(self, issue_id: str) -> Issue:
        """
        Get an issue by ID or identifier.

        Args:
            issue_id: Issue ID (UUID) or identifier (e.g., "ENG-123")
        """
        query = """
        query GetIssue($id: String!) {
            issue(id: $id) {
                id
                identifier
                title
                description
                priority
                estimate
                dueDate
                createdAt
                updatedAt
                url
                state {
                    id
                    name
                    type
                }
                assignee {
                    id
                    name
                    email
                }
                team {
                    id
                    name
                    key
                }
                project {
                    id
                    name
                }
                labels {
                    nodes {
                        id
                        name
                        color
                    }
                }
            }
        }
        """

        data = await self._graphql(query, {"id": issue_id})
        issue_data = data.get("issue")

        if not issue_data:
            raise LinearNotFoundError(f"Issue {issue_id} not found")

        # Flatten labels
        issue_data["labels"] = issue_data.get("labels", {}).get("nodes", [])

        return Issue(**issue_data)

    async def create_issue(
        self,
        team_id: str,
        title: str,
        description: str | None = None,
        priority: int | None = None,
        state_id: str | None = None,
        assignee_id: str | None = None,
        project_id: str | None = None,
        label_ids: list[str] | None = None,
        estimate: int | None = None,
        due_date: str | None = None,
    ) -> Issue:
        """
        Create a new issue.

        Args:
            team_id: Team ID
            title: Issue title
            description: Issue description (markdown)
            priority: Priority (0-4)
            state_id: State ID
            assignee_id: Assignee user ID
            project_id: Project ID
            label_ids: List of label IDs
            estimate: Estimate points
            due_date: Due date (ISO format)
        """
        mutation = """
        mutation CreateIssue($input: IssueCreateInput!) {
            issueCreate(input: $input) {
                success
                issue {
                    id
                    identifier
                    title
                    description
                    priority
                    estimate
                    dueDate
                    createdAt
                    updatedAt
                    url
                    state {
                        id
                        name
                        type
                    }
                    assignee {
                        id
                        name
                        email
                    }
                    team {
                        id
                        name
                        key
                    }
                    project {
                        id
                        name
                    }
                    labels {
                        nodes {
                            id
                            name
                            color
                        }
                    }
                }
            }
        }
        """

        input_data: dict[str, Any] = {
            "teamId": team_id,
            "title": title,
        }

        if description:
            input_data["description"] = description
        if priority is not None:
            input_data["priority"] = priority
        if state_id:
            input_data["stateId"] = state_id
        if assignee_id:
            input_data["assigneeId"] = assignee_id
        if project_id:
            input_data["projectId"] = project_id
        if label_ids:
            input_data["labelIds"] = label_ids
        if estimate is not None:
            input_data["estimate"] = estimate
        if due_date:
            input_data["dueDate"] = due_date

        data = await self._graphql(mutation, {"input": input_data})
        result = data.get("issueCreate", {})

        if not result.get("success"):
            raise LinearError("Failed to create issue")

        issue_data = result.get("issue", {})
        issue_data["labels"] = issue_data.get("labels", {}).get("nodes", [])

        return Issue(**issue_data)

    async def update_issue(
        self,
        issue_id: str,
        title: str | None = None,
        description: str | None = None,
        priority: int | None = None,
        state_id: str | None = None,
        assignee_id: str | None = None,
        label_ids: list[str] | None = None,
        estimate: int | None = None,
        due_date: str | None = None,
    ) -> Issue:
        """
        Update an issue.

        Args:
            issue_id: Issue ID
            title: New title
            description: New description
            priority: New priority
            state_id: New state ID
            assignee_id: New assignee ID
            label_ids: New label IDs
            estimate: New estimate
            due_date: New due date
        """
        mutation = """
        mutation UpdateIssue($id: String!, $input: IssueUpdateInput!) {
            issueUpdate(id: $id, input: $input) {
                success
                issue {
                    id
                    identifier
                    title
                    description
                    priority
                    estimate
                    dueDate
                    createdAt
                    updatedAt
                    url
                    state {
                        id
                        name
                        type
                    }
                    assignee {
                        id
                        name
                        email
                    }
                    team {
                        id
                        name
                        key
                    }
                    project {
                        id
                        name
                    }
                    labels {
                        nodes {
                            id
                            name
                            color
                        }
                    }
                }
            }
        }
        """

        input_data: dict[str, Any] = {}

        if title is not None:
            input_data["title"] = title
        if description is not None:
            input_data["description"] = description
        if priority is not None:
            input_data["priority"] = priority
        if state_id is not None:
            input_data["stateId"] = state_id
        if assignee_id is not None:
            input_data["assigneeId"] = assignee_id
        if label_ids is not None:
            input_data["labelIds"] = label_ids
        if estimate is not None:
            input_data["estimate"] = estimate
        if due_date is not None:
            input_data["dueDate"] = due_date

        data = await self._graphql(mutation, {"id": issue_id, "input": input_data})
        result = data.get("issueUpdate", {})

        if not result.get("success"):
            raise LinearError("Failed to update issue")

        issue_data = result.get("issue", {})
        issue_data["labels"] = issue_data.get("labels", {}).get("nodes", [])

        return Issue(**issue_data)

    async def list_issues(
        self,
        team_id: str | None = None,
        project_id: str | None = None,
        state_type: str | None = None,  # backlog, unstarted, started, completed, canceled
        assignee_id: str | None = None,
        first: int = 50,
        after: str | None = None,
    ) -> tuple[list[Issue], str | None]:
        """
        List issues with filtering.

        Args:
            team_id: Filter by team
            project_id: Filter by project
            state_type: Filter by state type
            assignee_id: Filter by assignee
            first: Number of issues to return
            after: Pagination cursor

        Returns:
            Tuple of (issues, next_cursor)
        """
        query = """
        query ListIssues($filter: IssueFilter, $first: Int, $after: String) {
            issues(filter: $filter, first: $first, after: $after) {
                pageInfo {
                    hasNextPage
                    endCursor
                }
                nodes {
                    id
                    identifier
                    title
                    description
                    priority
                    estimate
                    dueDate
                    createdAt
                    updatedAt
                    url
                    state {
                        id
                        name
                        type
                    }
                    assignee {
                        id
                        name
                        email
                    }
                    team {
                        id
                        name
                        key
                    }
                    project {
                        id
                        name
                    }
                    labels {
                        nodes {
                            id
                            name
                            color
                        }
                    }
                }
            }
        }
        """

        filter_input: dict[str, Any] = {}

        if team_id:
            filter_input["team"] = {"id": {"eq": team_id}}
        if project_id:
            filter_input["project"] = {"id": {"eq": project_id}}
        if state_type:
            filter_input["state"] = {"type": {"eq": state_type}}
        if assignee_id:
            filter_input["assignee"] = {"id": {"eq": assignee_id}}

        variables = {
            "filter": filter_input if filter_input else None,
            "first": first,
            "after": after,
        }

        data = await self._graphql(query, variables)
        issues_data = data.get("issues", {})

        page_info = issues_data.get("pageInfo", {})
        next_cursor = page_info.get("endCursor") if page_info.get("hasNextPage") else None

        issues = []
        for node in issues_data.get("nodes", []):
            node["labels"] = node.get("labels", {}).get("nodes", [])
            issues.append(Issue(**node))

        return issues, next_cursor

    async def add_comment(
        self,
        issue_id: str,
        body: str,
    ) -> Comment:
        """
        Add a comment to an issue.

        Args:
            issue_id: Issue ID
            body: Comment body (markdown)
        """
        mutation = """
        mutation CreateComment($input: CommentCreateInput!) {
            commentCreate(input: $input) {
                success
                comment {
                    id
                    body
                    createdAt
                    user {
                        id
                        name
                        email
                    }
                }
            }
        }
        """

        data = await self._graphql(
            mutation,
            {
                "input": {
                    "issueId": issue_id,
                    "body": body,
                }
            },
        )

        result = data.get("commentCreate", {})
        if not result.get("success"):
            raise LinearError("Failed to create comment")

        return Comment(**result.get("comment", {}))

    async def transition_issue(
        self,
        issue_id: str,
        state_id: str,
    ) -> Issue:
        """
        Transition an issue to a new state.

        Args:
            issue_id: Issue ID
            state_id: Target state ID
        """
        return await self.update_issue(issue_id, state_id=state_id)

    # Team and State Operations

    async def get_teams(self) -> list[dict[str, Any]]:
        """Get all teams the user has access to."""
        query = """
        query GetTeams {
            teams {
                nodes {
                    id
                    name
                    key
                    description
                    states {
                        nodes {
                            id
                            name
                            type
                            position
                        }
                    }
                }
            }
        }
        """

        data = await self._graphql(query)
        teams = data.get("teams", {}).get("nodes", [])

        # Flatten states
        for team in teams:
            team["states"] = team.get("states", {}).get("nodes", [])

        return teams

    async def get_workflow_states(self, team_id: str) -> list[dict[str, Any]]:
        """Get workflow states for a team."""
        query = """
        query GetWorkflowStates($teamId: String!) {
            team(id: $teamId) {
                states {
                    nodes {
                        id
                        name
                        type
                        position
                        color
                    }
                }
            }
        }
        """

        data = await self._graphql(query, {"teamId": team_id})
        return data.get("team", {}).get("states", {}).get("nodes", [])

    # Webhook Verification

    @staticmethod
    def verify_webhook_signature(
        payload: bytes,
        signature: str,
        secret: str,
    ) -> bool:
        """
        Verify Linear webhook signature.

        Args:
            payload: Raw request body
            signature: Linear-Signature header value
            secret: Webhook signing secret

        Returns:
            True if signature is valid
        """
        expected = hmac.new(
            secret.encode(),
            payload,
            hashlib.sha256,
        ).hexdigest()

        return hmac.compare_digest(expected, signature)

    # OAuth Flow

    @classmethod
    def get_authorization_url(
        cls,
        client_id: str,
        redirect_uri: str,
        state: str,
        scope: str = "read,write",
    ) -> str:
        """
        Get OAuth authorization URL.

        Args:
            client_id: Linear OAuth app client ID
            redirect_uri: Redirect URI
            state: State parameter for CSRF protection
            scope: OAuth scopes (read, write, issues:create, etc.)
        """
        from urllib.parse import urlencode

        params = {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "state": state,
            "scope": scope,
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
            client_id: OAuth app client ID
            client_secret: OAuth app client secret
            redirect_uri: Redirect URI

        Returns:
            Token response with access_token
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
                raise LinearAuthError(f"Token exchange failed: {response.text}")

            return response.json()


# Convenience function
async def get_linear_client(organization_id: UUID) -> LinearClient:
    """
    Get a Linear client for an organization.

    In production, this would fetch credentials from the database.
    """
    # Would fetch from database
    api_key = getattr(settings, "linear_api_key", None)

    return LinearClient(api_key=api_key)
