"""
GitHub Integration
GitHub App authentication and full API access.
"""

import time
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import jwt
from pydantic import BaseModel

from jiraflow.core.config import settings


class GitHubAppAuth:
    """
    GitHub App authentication manager.

    Handles JWT generation and installation token management.
    """

    def __init__(
        self,
        app_id: int | None = None,
        private_key: str | None = None,
    ):
        self.app_id = app_id or settings.github.app_id
        self.private_key = private_key
        if settings.github.app_private_key:
            self.private_key = settings.github.app_private_key.get_secret_value()

        self._installation_tokens: dict[int, tuple[str, datetime]] = {}

    def generate_jwt(self) -> str:
        """Generate JWT for GitHub App authentication."""
        if not self.app_id or not self.private_key:
            raise ValueError("GitHub App credentials not configured")

        now = int(time.time())
        payload = {
            "iat": now - 60,  # Issued 60 seconds ago
            "exp": now + 600,  # Expires in 10 minutes
            "iss": self.app_id,
        }

        return jwt.encode(payload, self.private_key, algorithm="RS256")

    async def get_installation_token(
        self,
        installation_id: int,
        repositories: list[str] | None = None,
    ) -> str:
        """
        Get installation access token.

        Tokens are cached and refreshed when expired.
        """
        # Check cache
        if installation_id in self._installation_tokens:
            token, expires_at = self._installation_tokens[installation_id]
            if datetime.now(UTC) < expires_at - timedelta(minutes=5):
                return token

        # Generate new token
        app_jwt = self.generate_jwt()

        async with httpx.AsyncClient() as client:
            url = f"https://api.github.com/app/installations/{installation_id}/access_tokens"
            headers = {
                "Authorization": f"Bearer {app_jwt}",
                "Accept": "application/vnd.github+json",
            }

            body = {}
            if repositories:
                body["repositories"] = repositories

            response = await client.post(url, headers=headers, json=body if body else None)
            response.raise_for_status()
            data = response.json()

        token = data["token"]
        expires_at = datetime.fromisoformat(data["expires_at"].replace("Z", "+00:00"))

        # Cache token
        self._installation_tokens[installation_id] = (token, expires_at)

        return token


class GitHubRepository(BaseModel):
    """GitHub repository information."""

    id: int
    name: str
    full_name: str
    owner: str
    private: bool = False
    default_branch: str = "main"
    clone_url: str
    ssh_url: str


class GitHubPullRequest(BaseModel):
    """GitHub pull request information."""

    number: int
    title: str
    body: str | None = None
    state: str
    html_url: str
    head_ref: str
    base_ref: str
    draft: bool = False
    mergeable: bool | None = None
    created_at: datetime
    updated_at: datetime
    merged_at: datetime | None = None


class GitHubBranch(BaseModel):
    """GitHub branch information."""

    name: str
    commit_sha: str
    protected: bool = False


class GitHubCommit(BaseModel):
    """GitHub commit information."""

    sha: str
    message: str
    author: str
    authored_date: datetime
    url: str


class GitHubIssue(BaseModel):
    """GitHub issue information."""

    number: int
    title: str
    body: str | None = None
    state: str  # "open" or "closed"
    html_url: str
    labels: list[str] = []
    assignees: list[str] = []
    milestone: str | None = None
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None = None


class GitHubClient:
    """
    GitHub API client with App authentication.

    Features:
    - Repository management
    - Branch operations
    - Pull request creation and management
    - File operations
    - Webhook processing
    """

    API_BASE_URL = "https://api.github.com"

    def __init__(
        self,
        auth: GitHubAppAuth | None = None,
        installation_id: int | None = None,
        token: str | None = None,
    ):
        self.auth = auth or GitHubAppAuth()
        self.installation_id = installation_id
        self._token = token
        self._http_client: httpx.AsyncClient | None = None

    async def _get_token(self) -> str:
        """Get current installation token."""
        if self._token:
            return self._token
        if not self.installation_id:
            raise ValueError("Installation ID not set")
        return await self.auth.get_installation_token(self.installation_id)

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._http_client is None:
            self._http_client = httpx.AsyncClient(timeout=30.0)
        return self._http_client

    async def _api_request(
        self,
        method: str,
        endpoint: str,
        **kwargs: Any,
    ) -> dict[str, Any] | list[Any]:
        """Make authenticated API request."""
        token = await self._get_token()
        client = await self._get_client()

        url = f"{self.API_BASE_URL}{endpoint}"
        headers = {
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

        response = await client.request(method, url, headers=headers, **kwargs)
        response.raise_for_status()

        if response.status_code == 204:
            return {}
        return response.json()

    async def get_repository(self, owner: str, repo: str) -> GitHubRepository:
        """Get repository information."""
        data = await self._api_request("GET", f"/repos/{owner}/{repo}")

        return GitHubRepository(
            id=data["id"],
            name=data["name"],
            full_name=data["full_name"],
            owner=data["owner"]["login"],
            private=data["private"],
            default_branch=data["default_branch"],
            clone_url=data["clone_url"],
            ssh_url=data["ssh_url"],
        )

    async def get_branch(self, owner: str, repo: str, branch: str) -> GitHubBranch:
        """Get branch information."""
        data = await self._api_request("GET", f"/repos/{owner}/{repo}/branches/{branch}")

        return GitHubBranch(
            name=data["name"],
            commit_sha=data["commit"]["sha"],
            protected=data.get("protected", False),
        )

    async def create_branch(
        self,
        owner: str,
        repo: str,
        branch_name: str,
        from_sha: str,
    ) -> GitHubBranch:
        """Create a new branch."""
        await self._api_request(
            "POST",
            f"/repos/{owner}/{repo}/git/refs",
            json={
                "ref": f"refs/heads/{branch_name}",
                "sha": from_sha,
            },
        )

        return await self.get_branch(owner, repo, branch_name)

    async def create_pull_request(
        self,
        owner: str,
        repo: str,
        title: str,
        body: str,
        head: str,
        base: str,
        draft: bool = False,
    ) -> GitHubPullRequest:
        """Create a pull request."""
        data = await self._api_request(
            "POST",
            f"/repos/{owner}/{repo}/pulls",
            json={
                "title": title,
                "body": body,
                "head": head,
                "base": base,
                "draft": draft,
            },
        )

        return GitHubPullRequest(
            number=data["number"],
            title=data["title"],
            body=data.get("body"),
            state=data["state"],
            html_url=data["html_url"],
            head_ref=data["head"]["ref"],
            base_ref=data["base"]["ref"],
            draft=data.get("draft", False),
            mergeable=data.get("mergeable"),
            created_at=datetime.fromisoformat(data["created_at"].replace("Z", "+00:00")),
            updated_at=datetime.fromisoformat(data["updated_at"].replace("Z", "+00:00")),
        )

    async def update_pull_request(
        self,
        owner: str,
        repo: str,
        pr_number: int,
        title: str | None = None,
        body: str | None = None,
        state: str | None = None,
    ) -> GitHubPullRequest:
        """Update a pull request."""
        update_data = {}
        if title:
            update_data["title"] = title
        if body:
            update_data["body"] = body
        if state:
            update_data["state"] = state

        data = await self._api_request(
            "PATCH",
            f"/repos/{owner}/{repo}/pulls/{pr_number}",
            json=update_data,
        )

        return GitHubPullRequest(
            number=data["number"],
            title=data["title"],
            body=data.get("body"),
            state=data["state"],
            html_url=data["html_url"],
            head_ref=data["head"]["ref"],
            base_ref=data["base"]["ref"],
            draft=data.get("draft", False),
            mergeable=data.get("mergeable"),
            created_at=datetime.fromisoformat(data["created_at"].replace("Z", "+00:00")),
            updated_at=datetime.fromisoformat(data["updated_at"].replace("Z", "+00:00")),
        )

    async def add_pr_comment(
        self,
        owner: str,
        repo: str,
        pr_number: int,
        body: str,
    ) -> dict[str, Any]:
        """Add a comment to a pull request."""
        return await self._api_request(
            "POST",
            f"/repos/{owner}/{repo}/issues/{pr_number}/comments",
            json={"body": body},
        )

    async def get_file_content(
        self,
        owner: str,
        repo: str,
        path: str,
        ref: str | None = None,
    ) -> tuple[str, str]:
        """
        Get file content from repository.

        Returns:
            Tuple of (content, sha)
        """
        params = {}
        if ref:
            params["ref"] = ref

        data = await self._api_request(
            "GET",
            f"/repos/{owner}/{repo}/contents/{path}",
            params=params,
        )

        import base64

        content = base64.b64decode(data["content"]).decode("utf-8")
        return (content, data["sha"])

    async def create_or_update_file(
        self,
        owner: str,
        repo: str,
        path: str,
        content: str,
        message: str,
        branch: str,
        sha: str | None = None,
    ) -> GitHubCommit:
        """Create or update a file in the repository."""
        import base64

        body = {
            "message": message,
            "content": base64.b64encode(content.encode()).decode(),
            "branch": branch,
        }
        if sha:
            body["sha"] = sha

        data = await self._api_request(
            "PUT",
            f"/repos/{owner}/{repo}/contents/{path}",
            json=body,
        )

        commit = data["commit"]
        return GitHubCommit(
            sha=commit["sha"],
            message=commit["message"],
            author=commit["author"]["name"],
            authored_date=datetime.fromisoformat(commit["author"]["date"].replace("Z", "+00:00")),
            url=commit["html_url"],
        )

    async def get_installation_repositories(self) -> list[GitHubRepository]:
        """Get repositories accessible to this installation."""
        data = await self._api_request("GET", "/installation/repositories")

        return [
            GitHubRepository(
                id=r["id"],
                name=r["name"],
                full_name=r["full_name"],
                owner=r["owner"]["login"],
                private=r["private"],
                default_branch=r["default_branch"],
                clone_url=r["clone_url"],
                ssh_url=r["ssh_url"],
            )
            for r in data.get("repositories", [])
        ]

    # =========================================================================
    # GitHub Issues Methods
    # =========================================================================

    async def list_issues(
        self,
        owner: str,
        repo: str,
        state: str = "open",
        labels: list[str] | None = None,
        per_page: int = 30,
        page: int = 1,
    ) -> list[GitHubIssue]:
        """List issues for a repository."""
        params: dict[str, Any] = {
            "state": state,
            "per_page": per_page,
            "page": page,
        }
        if labels:
            params["labels"] = ",".join(labels)

        data = await self._api_request(
            "GET",
            f"/repos/{owner}/{repo}/issues",
            params=params,
        )

        # Filter out pull requests (GitHub API returns PRs as issues)
        issues = [item for item in data if "pull_request" not in item]

        return [
            GitHubIssue(
                number=issue["number"],
                title=issue["title"],
                body=issue.get("body"),
                state=issue["state"],
                html_url=issue["html_url"],
                labels=[label["name"] for label in issue.get("labels", [])],
                assignees=[a["login"] for a in issue.get("assignees", [])],
                milestone=issue.get("milestone", {}).get("title")
                if issue.get("milestone")
                else None,
                created_at=datetime.fromisoformat(issue["created_at"].replace("Z", "+00:00")),
                updated_at=datetime.fromisoformat(issue["updated_at"].replace("Z", "+00:00")),
                closed_at=datetime.fromisoformat(issue["closed_at"].replace("Z", "+00:00"))
                if issue.get("closed_at")
                else None,
            )
            for issue in issues
        ]

    async def get_issue(self, owner: str, repo: str, issue_number: int) -> GitHubIssue:
        """Get a single issue."""
        data = await self._api_request(
            "GET",
            f"/repos/{owner}/{repo}/issues/{issue_number}",
        )

        return GitHubIssue(
            number=data["number"],
            title=data["title"],
            body=data.get("body"),
            state=data["state"],
            html_url=data["html_url"],
            labels=[label["name"] for label in data.get("labels", [])],
            assignees=[a["login"] for a in data.get("assignees", [])],
            milestone=data.get("milestone", {}).get("title") if data.get("milestone") else None,
            created_at=datetime.fromisoformat(data["created_at"].replace("Z", "+00:00")),
            updated_at=datetime.fromisoformat(data["updated_at"].replace("Z", "+00:00")),
            closed_at=datetime.fromisoformat(data["closed_at"].replace("Z", "+00:00"))
            if data.get("closed_at")
            else None,
        )

    async def create_issue(
        self,
        owner: str,
        repo: str,
        title: str,
        body: str | None = None,
        labels: list[str] | None = None,
        assignees: list[str] | None = None,
    ) -> GitHubIssue:
        """Create a new issue."""
        payload: dict[str, Any] = {"title": title}
        if body:
            payload["body"] = body
        if labels:
            payload["labels"] = labels
        if assignees:
            payload["assignees"] = assignees

        data = await self._api_request(
            "POST",
            f"/repos/{owner}/{repo}/issues",
            json=payload,
        )

        return GitHubIssue(
            number=data["number"],
            title=data["title"],
            body=data.get("body"),
            state=data["state"],
            html_url=data["html_url"],
            labels=[label["name"] for label in data.get("labels", [])],
            assignees=[a["login"] for a in data.get("assignees", [])],
            milestone=data.get("milestone", {}).get("title") if data.get("milestone") else None,
            created_at=datetime.fromisoformat(data["created_at"].replace("Z", "+00:00")),
            updated_at=datetime.fromisoformat(data["updated_at"].replace("Z", "+00:00")),
            closed_at=None,
        )

    async def add_issue_comment(
        self,
        owner: str,
        repo: str,
        issue_number: int,
        body: str,
    ) -> dict[str, Any]:
        """Add a comment to an issue."""
        return await self._api_request(
            "POST",
            f"/repos/{owner}/{repo}/issues/{issue_number}/comments",
            json={"body": body},
        )

    async def close(self) -> None:
        """Close HTTP client."""
        if self._http_client:
            await self._http_client.aclose()
            self._http_client = None


class GitHubWebhookHandler:
    """Handle GitHub webhook events."""

    def __init__(self, webhook_secret: str | None = None):
        self.webhook_secret = webhook_secret
        if settings.github.webhook_secret:
            self.webhook_secret = settings.github.webhook_secret.get_secret_value()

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
                "GitHub webhook secret not configured. "
                "Set GITHUB_WEBHOOK_SECRET environment variable or disable webhook endpoint."
            )

        if not signature:
            return False

        # Be tolerant of whitespace/casing differences in proxies/load balancers.
        # GitHub sends: "sha256=<hex>".
        signature = signature.strip()
        if not signature.lower().startswith("sha256="):
            return False

        provided_digest = signature.split("=", 1)[1].strip().lower()

        import hashlib
        import hmac

        expected_digest = hmac.new(
            self.webhook_secret.encode(),
            payload,
            hashlib.sha256,
        ).hexdigest()

        return hmac.compare_digest(expected_digest, provided_digest)

    def parse_event(self, event_type: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Parse webhook payload into structured event."""
        event = {
            "event_type": event_type,
            "action": payload.get("action"),
            "sender": payload.get("sender", {}).get("login"),
            "repository": payload.get("repository", {}).get("full_name"),
        }

        if event_type == "pull_request":
            pr = payload.get("pull_request", {})
            event["pull_request"] = {
                "number": pr.get("number"),
                "title": pr.get("title"),
                "state": pr.get("state"),
                "merged": pr.get("merged", False),
                "head_ref": pr.get("head", {}).get("ref"),
                "base_ref": pr.get("base", {}).get("ref"),
            }

        elif event_type == "pull_request_review":
            event["review"] = {
                "state": payload.get("review", {}).get("state"),
                "pr_number": payload.get("pull_request", {}).get("number"),
            }

        elif event_type == "check_run":
            event["check_run"] = {
                "name": payload.get("check_run", {}).get("name"),
                "status": payload.get("check_run", {}).get("status"),
                "conclusion": payload.get("check_run", {}).get("conclusion"),
            }

        return event
