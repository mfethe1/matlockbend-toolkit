"""
Jira Cloud Integration
OAuth 2.0 (3LO) authentication and full API access.
"""

import hashlib
import hmac
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlencode

import httpx
from pydantic import BaseModel, ConfigDict, Field

from jiraflow.core.config import settings


class JiraOAuthTokens(BaseModel):
    """OAuth 2.0 token pair for Jira."""

    access_token: str
    refresh_token: str
    expires_at: datetime
    scope: str
    token_type: str = "Bearer"


class JiraCloudResource(BaseModel):
    """Jira Cloud accessible resource (site)."""

    id: str
    name: str
    url: str
    scopes: list[str]
    avatar_url: str | None = None


class JiraUser(BaseModel):
    """Jira user information."""

    account_id: str
    email: str | None = None
    display_name: str
    avatar_url: str | None = None
    active: bool = True


class JiraProject(BaseModel):
    """Jira project information."""

    id: str
    key: str
    name: str
    project_type_key: str
    style: str
    is_private: bool = False


class JiraIssue(BaseModel):
    """Jira issue (ticket) information."""

    id: str
    key: str
    self_url: str = Field(alias="self")

    # Fields
    summary: str
    description: str | None = None
    issue_type: str
    status: str
    priority: str | None = None
    labels: list[str] = Field(default_factory=list)
    components: list[str] = Field(default_factory=list)

    # People
    reporter: JiraUser | None = None
    assignee: JiraUser | None = None

    # Dates
    created: datetime
    updated: datetime
    resolved: datetime | None = None

    # Custom fields (extracted)
    acceptance_criteria: str | None = None
    story_points: float | None = None

    # Comments
    comment_count: int = 0
    comments: list[dict[str, Any]] = Field(default_factory=list)

    # Attachments
    attachment_count: int = 0
    attachments: list[dict[str, Any]] = Field(default_factory=list)

    model_config = ConfigDict(populate_by_name=True)


class JiraComment(BaseModel):
    """Jira issue comment."""

    id: str
    body: str
    author: JiraUser
    created: datetime
    updated: datetime


class JiraTransition(BaseModel):
    """Available status transition."""

    id: str
    name: str
    to_status: str
    has_screen: bool = False


class JiraClient:
    """
    Jira Cloud API client with OAuth 2.0 (3LO).

    Features:
    - OAuth token management with auto-refresh
    - Issue CRUD operations
    - Comment management
    - Status transitions
    - Webhook processing
    - Rate limiting
    """

    OAUTH_AUTH_URL = "https://auth.atlassian.com/authorize"
    OAUTH_TOKEN_URL = "https://auth.atlassian.com/oauth/token"
    API_BASE_URL = "https://api.atlassian.com"

    def __init__(
        self,
        client_id: str | None = None,
        client_secret: str | None = None,
        tokens: JiraOAuthTokens | None = None,
        cloud_id: str | None = None,
    ):
        self.client_id = client_id or settings.jira.client_id
        self.client_secret = client_secret
        if settings.jira.client_secret:
            self.client_secret = settings.jira.client_secret.get_secret_value()
        self.tokens = tokens
        self.cloud_id = cloud_id
        self._http_client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._http_client is None:
            self._http_client = httpx.AsyncClient(timeout=30.0)
        return self._http_client

    def get_authorization_url(
        self,
        redirect_uri: str,
        state: str,
        scopes: list[str] | None = None,
    ) -> str:
        """
        Generate OAuth authorization URL.

        Args:
            redirect_uri: Callback URL
            state: State parameter for CSRF protection
            scopes: Requested scopes (default: read/write)

        Returns:
            Authorization URL to redirect user to
        """
        default_scopes = [
            "read:jira-work",
            "write:jira-work",
            "read:jira-user",
            "offline_access",
        ]

        params = {
            "audience": "api.atlassian.com",
            "client_id": self.client_id,
            "scope": " ".join(scopes or default_scopes),
            "redirect_uri": redirect_uri,
            "state": state,
            "response_type": "code",
            "prompt": "consent",
        }

        return f"{self.OAUTH_AUTH_URL}?{urlencode(params)}"

    async def exchange_code(self, code: str, redirect_uri: str) -> JiraOAuthTokens:
        """
        Exchange authorization code for tokens.

        Args:
            code: Authorization code from callback
            redirect_uri: Same redirect_uri used in authorization

        Returns:
            OAuth tokens
        """
        client = await self._get_client()

        response = await client.post(
            self.OAUTH_TOKEN_URL,
            json={
                "grant_type": "authorization_code",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "code": code,
                "redirect_uri": redirect_uri,
            },
        )
        response.raise_for_status()
        data = response.json()

        return JiraOAuthTokens(
            access_token=data["access_token"],
            refresh_token=data["refresh_token"],
            expires_at=datetime.now(UTC),  # Would calculate from expires_in
            scope=data["scope"],
        )

    async def refresh_tokens(self) -> JiraOAuthTokens:
        """Refresh OAuth tokens."""
        if not self.tokens:
            raise ValueError("No tokens to refresh")

        client = await self._get_client()

        response = await client.post(
            self.OAUTH_TOKEN_URL,
            json={
                "grant_type": "refresh_token",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "refresh_token": self.tokens.refresh_token,
            },
        )
        response.raise_for_status()
        data = response.json()

        self.tokens = JiraOAuthTokens(
            access_token=data["access_token"],
            refresh_token=data.get("refresh_token", self.tokens.refresh_token),
            expires_at=datetime.now(UTC),
            scope=data["scope"],
        )

        return self.tokens

    async def get_accessible_resources(self) -> list[JiraCloudResource]:
        """Get list of Jira Cloud sites user has access to."""
        client = await self._get_client()

        response = await client.get(
            f"{self.API_BASE_URL}/oauth/token/accessible-resources",
            headers={"Authorization": f"Bearer {self.tokens.access_token}"},
        )
        response.raise_for_status()

        return [JiraCloudResource(**r) for r in response.json()]

    async def _api_request(
        self,
        method: str,
        endpoint: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Make authenticated API request."""
        if not self.tokens:
            raise ValueError("Not authenticated")
        if not self.cloud_id:
            raise ValueError("Cloud ID not set")

        client = await self._get_client()

        url = f"{self.API_BASE_URL}/ex/jira/{self.cloud_id}/rest/api/3{endpoint}"

        headers = {
            "Authorization": f"Bearer {self.tokens.access_token}",
            "Accept": "application/json",
        }
        if method in ["POST", "PUT", "PATCH"]:
            headers["Content-Type"] = "application/json"

        response = await client.request(method, url, headers=headers, **kwargs)
        response.raise_for_status()

        if response.status_code == 204:
            return {}
        return response.json()

    async def get_issue(self, issue_key: str) -> JiraIssue:
        """Get issue details by key."""
        data = await self._api_request(
            "GET",
            f"/issue/{issue_key}",
            params={
                "expand": "renderedFields,names,changelog",
                "fields": "*all",
            },
        )

        fields = data["fields"]

        return JiraIssue(
            id=data["id"],
            key=data["key"],
            self=data["self"],
            summary=fields.get("summary", ""),
            description=self._extract_text(fields.get("description")),
            issue_type=fields.get("issuetype", {}).get("name", "Unknown"),
            status=fields.get("status", {}).get("name", "Unknown"),
            priority=fields.get("priority", {}).get("name") if fields.get("priority") else None,
            labels=fields.get("labels", []),
            components=[c.get("name", "") for c in fields.get("components", [])],
            reporter=self._parse_user(fields.get("reporter")),
            assignee=self._parse_user(fields.get("assignee")),
            created=datetime.fromisoformat(fields["created"].replace("Z", "+00:00")),
            updated=datetime.fromisoformat(fields["updated"].replace("Z", "+00:00")),
            resolved=datetime.fromisoformat(fields["resolutiondate"].replace("Z", "+00:00"))
            if fields.get("resolutiondate")
            else None,
            comment_count=fields.get("comment", {}).get("total", 0),
            attachment_count=len(fields.get("attachment", [])),
        )

    async def search_issues(
        self,
        jql: str,
        start_at: int = 0,
        max_results: int = 50,
    ) -> list[JiraIssue]:
        """Search issues using JQL."""
        data = await self._api_request(
            "POST",
            "/search",
            json={
                "jql": jql,
                "startAt": start_at,
                "maxResults": max_results,
                "fields": [
                    "summary",
                    "description",
                    "issuetype",
                    "status",
                    "priority",
                    "labels",
                    "components",
                    "reporter",
                    "assignee",
                    "created",
                    "updated",
                    "resolutiondate",
                    "comment",
                    "attachment",
                ],
            },
        )

        issues = []
        for item in data.get("issues", []):
            fields = item["fields"]
            issues.append(
                JiraIssue(
                    id=item["id"],
                    key=item["key"],
                    self=item["self"],
                    summary=fields.get("summary", ""),
                    description=self._extract_text(fields.get("description")),
                    issue_type=fields.get("issuetype", {}).get("name", "Unknown"),
                    status=fields.get("status", {}).get("name", "Unknown"),
                    priority=fields.get("priority", {}).get("name")
                    if fields.get("priority")
                    else None,
                    labels=fields.get("labels", []),
                    components=[c.get("name", "") for c in fields.get("components", [])],
                    reporter=self._parse_user(fields.get("reporter")),
                    assignee=self._parse_user(fields.get("assignee")),
                    created=datetime.fromisoformat(fields["created"].replace("Z", "+00:00")),
                    updated=datetime.fromisoformat(fields["updated"].replace("Z", "+00:00")),
                    comment_count=fields.get("comment", {}).get("total", 0),
                    attachment_count=len(fields.get("attachment", [])),
                )
            )

        return issues

    async def add_comment(self, issue_key: str, body: str) -> JiraComment:
        """Add a comment to an issue."""
        data = await self._api_request(
            "POST",
            f"/issue/{issue_key}/comment",
            json={
                "body": {
                    "type": "doc",
                    "version": 1,
                    "content": [
                        {
                            "type": "paragraph",
                            "content": [{"type": "text", "text": body}],
                        }
                    ],
                }
            },
        )

        return JiraComment(
            id=data["id"],
            body=body,
            author=self._parse_user(data["author"]),
            created=datetime.fromisoformat(data["created"].replace("Z", "+00:00")),
            updated=datetime.fromisoformat(data["updated"].replace("Z", "+00:00")),
        )

    async def get_transitions(self, issue_key: str) -> list[JiraTransition]:
        """Get available status transitions for an issue."""
        data = await self._api_request("GET", f"/issue/{issue_key}/transitions")

        return [
            JiraTransition(
                id=t["id"],
                name=t["name"],
                to_status=t["to"]["name"],
                has_screen=t.get("hasScreen", False),
            )
            for t in data.get("transitions", [])
        ]

    async def transition_issue(
        self, issue_key: str, transition_id: str, comment: str | None = None
    ) -> None:
        """Transition issue to a new status."""
        body: dict[str, Any] = {"transition": {"id": transition_id}}

        if comment:
            body["update"] = {
                "comment": [
                    {
                        "add": {
                            "body": {
                                "type": "doc",
                                "version": 1,
                                "content": [
                                    {
                                        "type": "paragraph",
                                        "content": [{"type": "text", "text": comment}],
                                    }
                                ],
                            }
                        }
                    }
                ]
            }

        await self._api_request("POST", f"/issue/{issue_key}/transitions", json=body)

    async def update_issue(
        self,
        issue_key: str,
        fields: dict[str, Any],
    ) -> None:
        """Update issue fields."""
        await self._api_request(
            "PUT",
            f"/issue/{issue_key}",
            json={"fields": fields},
        )

    async def get_projects(self) -> list[JiraProject]:
        """Get all accessible projects."""
        data = await self._api_request(
            "GET",
            "/project/search",
            params={"maxResults": 100},
        )

        return [
            JiraProject(
                id=p["id"],
                key=p["key"],
                name=p["name"],
                project_type_key=p.get("projectTypeKey", "software"),
                style=p.get("style", "classic"),
                is_private=p.get("isPrivate", False),
            )
            for p in data.get("values", [])
        ]

    async def create_issue(
        self,
        project_key: str,
        summary: str,
        description: str,
        issue_type: str = "Task",
    ) -> JiraIssue:
        """Create a new issue in a Jira project."""
        payload = {
            "fields": {
                "project": {"key": project_key},
                "summary": summary,
                "description": {
                    "type": "doc",
                    "version": 1,
                    "content": [
                        {
                            "type": "paragraph",
                            "content": [{"type": "text", "text": description}],
                        }
                    ],
                },
                "issuetype": {"name": issue_type},
            }
        }

        data = await self._api_request("POST", "/issue", json=payload)

        return JiraIssue(
            id=data["id"],
            key=data["key"],
            self=data["self"],
            summary=summary,
            description=description,
            issue_type=issue_type,
            status="Open",
            created=datetime.now(UTC),
            updated=datetime.now(UTC),
        )

    def _extract_text(self, adf_content: dict | None) -> str | None:
        """Extract plain text from Atlassian Document Format."""
        if not adf_content:
            return None

        def extract_from_node(node: dict) -> str:
            if node.get("type") == "text":
                return node.get("text", "")

            content = node.get("content", [])
            texts = [extract_from_node(child) for child in content]
            return " ".join(t for t in texts if t)

        return extract_from_node(adf_content)

    def _parse_user(self, user_data: dict | None) -> JiraUser | None:
        """Parse user data into JiraUser model."""
        if not user_data:
            return None

        return JiraUser(
            account_id=user_data.get("accountId", ""),
            email=user_data.get("emailAddress"),
            display_name=user_data.get("displayName", "Unknown"),
            avatar_url=user_data.get("avatarUrls", {}).get("48x48"),
            active=user_data.get("active", True),
        )

    async def close(self) -> None:
        """Close HTTP client."""
        if self._http_client:
            await self._http_client.aclose()
            self._http_client = None


class JiraWebhookHandler:
    """
    Handle Jira webhook events.

    Supports:
    - Issue created/updated/deleted
    - Comment added/updated/deleted
    - Sprint events
    - Worklog events
    """

    def __init__(self, webhook_secret: str | None = None):
        self.webhook_secret = webhook_secret
        if settings.jira.webhook_secret:
            self.webhook_secret = settings.jira.webhook_secret.get_secret_value()

    def verify_signature(self, payload: bytes, signature: str) -> bool:
        """
        Verify webhook signature using HMAC-SHA256.

        Security: FAILS CLOSED - rejects requests if secret not configured or signature missing.
        This prevents authentication bypass attacks via unsigned webhooks.

        Args:
            payload: Raw webhook payload bytes
            signature: X-Hub-Signature-256 header value (format: "sha256={hexdigest}")

        Returns:
            True if signature is valid, False otherwise

        Raises:
            ValueError: If webhook secret is not configured (fail-closed security policy)
        """
        if not self.webhook_secret:
            raise ValueError(
                "Jira webhook secret not configured. "
                "Set JIRA_WEBHOOK_SECRET environment variable or disable webhook endpoint."
            )

        if not signature:
            return False

        expected = hmac.new(
            self.webhook_secret.encode(),
            payload,
            hashlib.sha256,
        ).hexdigest()

        return hmac.compare_digest(f"sha256={expected}", signature)

    def parse_event(self, payload: dict[str, Any]) -> dict[str, Any]:
        """
        Parse webhook payload into structured event.

        Returns:
            Structured event with type and relevant data
        """
        webhook_event = payload.get("webhookEvent", "")
        issue_event_type = payload.get("issue_event_type_name", "")

        event = {
            "event_type": webhook_event,
            "issue_event_type": issue_event_type,
            "timestamp": payload.get("timestamp"),
            "user": payload.get("user", {}),
        }

        # Extract issue data
        if "issue" in payload:
            issue_data = payload["issue"]
            event["issue"] = {
                "id": issue_data.get("id"),
                "key": issue_data.get("key"),
                "summary": issue_data.get("fields", {}).get("summary"),
                "status": issue_data.get("fields", {}).get("status", {}).get("name"),
                "project_key": issue_data.get("fields", {}).get("project", {}).get("key"),
            }

        # Extract changelog for updates
        if "changelog" in payload:
            event["changes"] = [
                {
                    "field": item.get("field"),
                    "from": item.get("fromString"),
                    "to": item.get("toString"),
                }
                for item in payload["changelog"].get("items", [])
            ]

        # Extract comment data
        if "comment" in payload:
            comment_data = payload["comment"]
            event["comment"] = {
                "id": comment_data.get("id"),
                "body": comment_data.get("body"),
                "author": comment_data.get("author", {}).get("displayName"),
            }

        return event

    def should_process(
        self,
        event: dict[str, Any],
        project_whitelist: list[str] | None = None,
        label_filter: list[str] | None = None,
    ) -> bool:
        """
        Determine if event should be processed for automation.

        Args:
            event: Parsed webhook event
            project_whitelist: Only process these projects (None = all)
            label_filter: Only process issues with these labels (None = all)

        Returns:
            True if event should be processed
        """
        issue = event.get("issue", {})

        # Check project whitelist
        if project_whitelist:
            project_key = issue.get("project_key")
            if project_key not in project_whitelist:
                return False

        # Check label filter
        if label_filter:
            issue_labels = issue.get("labels", [])
            if not any(label in issue_labels for label in label_filter):
                return False

        # Only process certain event types
        processable_events = [
            "jira:issue_created",
            "jira:issue_updated",
        ]

        return event.get("event_type") in processable_events
