"""
Integration Management Endpoints
Jira, GitHub, GitLab, and Slack integrations.
"""

import base64
from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from jiraflow.auth.dependencies import AuthContext, get_auth_context, require_permission
from jiraflow.auth.models import Permission
from jiraflow.core.database import get_session
from jiraflow.core.models import GitHubIntegrationModel, JiraIntegrationModel, OrganizationModel

logger = structlog.get_logger()

router = APIRouter()


class IntegrationType(str, Enum):
    """Supported integration types."""

    JIRA = "jira"
    GITHUB = "github"
    GITLAB = "gitlab"
    SLACK = "slack"
    TEAMS = "teams"


class IntegrationStatus(str, Enum):
    """Integration connection status."""

    PENDING = "pending"
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"
    EXPIRED = "expired"


class IntegrationResponse(BaseModel):
    """Integration response."""

    id: str
    type: IntegrationType
    name: str
    status: IntegrationStatus
    display_name: str
    connected_at: str | None = None
    error_message: str | None = None
    config: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)


class IntegrationListResponse(BaseModel):
    """Response for listing integrations."""

    integrations: list[IntegrationResponse] = Field(default_factory=list)


class JiraConnectRequest(BaseModel):
    """Jira connection request."""

    site_url: str  # e.g., https://company.atlassian.net


class GitHubConnectRequest(BaseModel):
    """GitHub App installation request."""

    installation_id: int


class GitLabConnectRequest(BaseModel):
    """GitLab connection request."""

    gitlab_url: str  # e.g., https://gitlab.com or self-hosted
    access_token: str


class CreatePullRequestRequest(BaseModel):
    """GitHub pull request creation request."""

    repo: str = Field(..., description="Repository full name (org/repo)")
    head_branch: str = Field(..., description="Source branch")
    base_branch: str = Field(default="main", description="Target branch")
    title: str = Field(..., description="PR title")
    body: str = Field(default="", description="PR body")


class SlackWebhookConfigRequest(BaseModel):
    """Slack webhook configuration request."""

    webhook_url: str
    default_channel: str | None = None
    enabled: bool = True


# =============================================================================
# Jira Integration Endpoints (must be defined before /{integration_id})
# =============================================================================


@router.get("/jira/auth-url")
async def get_jira_auth_url(
    org_id: UUID = Query(..., description="Organization ID"),
    redirect_uri: str = Query(..., description="OAuth redirect URI"),
    ctx: AuthContext = Depends(require_permission(Permission.INTEGRATION_CREATE)),
) -> dict[str, str]:
    """
    Get Jira OAuth authorization URL.
    """
    from jiraflow.integrations.jira import JiraClient

    client = JiraClient()
    state = f"jira:{org_id}:{base64.b64encode(redirect_uri.encode()).decode()}"

    url = client.get_authorization_url(redirect_uri, state)

    return {"url": url, "state": state}


@router.get("/jira/callback")
async def handle_jira_callback(
    code: str = Query(..., description="OAuth authorization code"),
    state: str = Query(..., description="State parameter with org_id and redirect_uri"),
    session: AsyncSession = Depends(get_session),
) -> HTMLResponse:
    """
    Handle Jira OAuth callback.
    """
    from jiraflow.integrations.jira import JiraClient

    # Parse state to extract org_id and redirect_uri
    # State format: "jira:{org_id}:{redirect_uri_base64}"
    parts = state.split(":")
    if len(parts) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid state parameter",
        )

    org_id = UUID(parts[1])
    redirect_uri = base64.b64decode(parts[2]).decode() if len(parts) > 2 else ""

    client = JiraClient()

    # Exchange code for tokens
    tokens = await client.exchange_code(code, redirect_uri)
    client.tokens = tokens

    # Get accessible resources
    resources = await client.get_accessible_resources()

    if not resources:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No Jira sites accessible",
        )

    # Check for existing integration (upsert pattern)
    result = await session.execute(
        select(JiraIntegrationModel).where(JiraIntegrationModel.organization_id == org_id)
    )
    existing = result.scalar_one_or_none()

    if existing:
        # Update existing integration
        existing.cloud_id = resources[0].id
        existing.site_url = resources[0].url
        existing.access_token = tokens.access_token
        existing.refresh_token = tokens.refresh_token
        existing.token_expires_at = tokens.expires_at
        existing.scopes = tokens.scope
        existing.is_active = True
        integration = existing
    else:
        # Create new integration
        integration = JiraIntegrationModel(
            organization_id=org_id,
            cloud_id=resources[0].id,
            site_url=resources[0].url,
            access_token=tokens.access_token,
            refresh_token=tokens.refresh_token,
            token_expires_at=tokens.expires_at,
            scopes=tokens.scope,
            is_active=True,
        )
        session.add(integration)

    await session.commit()
    await session.refresh(integration)

    # TRACKING: Funnel Event - Jira Connected
    from jiraflow.analytics.events import FunnelEvent, track_funnel_event
    await track_funnel_event(
        session,
        integration.organization_id,
        FunnelEvent.JIRA_CONNECTED,
        metadata={"jira_url": integration.site_url, "cloud_id": integration.cloud_id}
    )

    return HTMLResponse(
        content=f"""
        <html>
        <body>
        <script>
            window.opener.postMessage({{type: 'jira-connected', success: true, integrationId: '{integration.id}'}}, '*');
            window.close();
        </script>
        <p>Jira connected! This window will close automatically.</p>
        </body>
        </html>
        """,
        status_code=200,
    )


@router.get("/jira/{integration_id}/projects")
async def list_jira_projects(
    integration_id: UUID,
    session: AsyncSession = Depends(get_session),
    ctx: AuthContext = Depends(require_permission(Permission.INTEGRATION_READ)),
) -> list[dict[str, Any]]:
    """
    List Jira projects for integration.
    """
    from jiraflow.integrations.jira import JiraClient, JiraOAuthTokens

    result = await session.execute(
        select(JiraIntegrationModel).where(JiraIntegrationModel.id == integration_id)
    )
    integration = result.scalar_one_or_none()

    if not integration:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Integration not found",
        )

    client = JiraClient()
    client.tokens = JiraOAuthTokens(
        access_token=integration.access_token,
        refresh_token=integration.refresh_token,
        expires_at=integration.token_expires_at,
        scope=integration.scopes,
    )
    client.cloud_id = integration.cloud_id

    projects = await client.get_projects()

    return [
        {
            "id": project.id,
            "key": project.key,
            "name": project.name,
            "project_type_key": project.project_type_key,
            "style": project.style,
            "is_private": project.is_private,
        }
        for project in projects
    ]


class CreateJiraIssueRequest(BaseModel):
    """Jira issue creation request."""

    project_key: str = Field(..., description="Jira project key (e.g., TEST)")
    summary: str = Field(..., description="Issue summary/title")
    description: str = Field(default="", description="Issue description")
    issue_type: str = Field(default="Task", description="Issue type (Task, Bug, Story)")


@router.post("/jira/{integration_id}/issues")
async def create_jira_issue(
    integration_id: UUID,
    request: CreateJiraIssueRequest,
    session: AsyncSession = Depends(get_session),
    ctx: AuthContext = Depends(require_permission(Permission.INTEGRATION_UPDATE)),
) -> dict[str, Any]:
    """
    Create a Jira issue.
    """
    from jiraflow.integrations.jira import JiraClient, JiraOAuthTokens

    result = await session.execute(
        select(JiraIntegrationModel).where(JiraIntegrationModel.id == integration_id)
    )
    integration = result.scalar_one_or_none()

    if not integration:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Integration not found",
        )

    client = JiraClient()
    client.tokens = JiraOAuthTokens(
        access_token=integration.access_token,
        refresh_token=integration.refresh_token,
        expires_at=integration.token_expires_at,
        scope=integration.scopes,
    )
    client.cloud_id = integration.cloud_id

    issue = await client.create_issue(
        project_key=request.project_key,
        summary=request.summary,
        description=request.description,
        issue_type=request.issue_type,
    )

    return {
        "id": issue.id,
        "key": issue.key,
        "self_url": issue.self_url,
        "summary": issue.summary,
        "issue_type": issue.issue_type,
    }


@router.post("/jira/{integration_id}/sync")
async def sync_jira_integration(
    integration_id: UUID,
    ctx: AuthContext = Depends(require_permission(Permission.INTEGRATION_UPDATE)),
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    """
    Trigger sync of Jira data.
    """
    from uuid import uuid4

    from jiraflow.core.models import JiraIntegrationModel

    result = await session.execute(
        select(JiraIntegrationModel).where(JiraIntegrationModel.id == integration_id)
    )
    integration = result.scalar_one_or_none()

    if not integration:
        raise HTTPException(status_code=404, detail="Jira integration not found")

    if ctx.organization and integration.organization_id != ctx.organization.id:
        raise HTTPException(status_code=403, detail="Access denied to this integration")

    if not integration.is_active:
        raise HTTPException(status_code=400, detail="Integration is not active")

    job_id = str(uuid4())

    from jiraflow.core.cache import cache

    await cache.set(
        f"sync_job:{job_id}",
        {
            "integration_id": str(integration_id),
            "organization_id": str(integration.organization_id),
            "status": "queued",
            "created_at": datetime.now(UTC).isoformat(),
        },
        ttl=3600,
    )

    return {"message": "Sync started", "job_id": job_id}


# GitHub Integration


@router.get("/github/install-url")
async def get_github_install_url(
    org_id: UUID = Query(..., description="Organization ID"),
    ctx: AuthContext = Depends(require_permission(Permission.INTEGRATION_CREATE)),
) -> dict[str, str]:
    """
    Get GitHub App installation URL.
    """
    from jiraflow.core.config import settings

    app_name = getattr(settings.github, "app_name", "jiraflow-agent")
    state = f"github:{org_id}"

    url = f"https://github.com/apps/{app_name}/installations/new?state={state}"

    return {"url": url, "state": state}


@router.get("/github/callback", response_model=None)
async def handle_github_callback(
    installation_id: int = Query(..., description="GitHub App installation ID"),
    setup_action: str = Query(default="install", description="Setup action"),
    state: str = Query(..., description="State parameter with org_id"),
    accept: str | None = Header(None),
    session: AsyncSession = Depends(get_session),
):
    from jiraflow.integrations.github import GitHubAppAuth, GitHubClient

    if not state.startswith("github:"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid state parameter: must start with 'github:'",
        )

    try:
        org_id = UUID(state.split(":")[1])
    except (IndexError, ValueError) as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid state parameter format: {str(e)}",
        ) from e

    # Save integration FIRST (before API verification)
    result = await session.execute(
        select(GitHubIntegrationModel).where(GitHubIntegrationModel.organization_id == org_id)
    )
    existing = result.scalar_one_or_none()

    if existing:
        existing.installation_id = installation_id
        existing.is_active = True
        integration = existing
    else:
        integration = GitHubIntegrationModel(
            organization_id=org_id,
            installation_id=installation_id,
            is_active=True,
        )
        session.add(integration)

    try:
        await session.commit()
        await session.refresh(integration)
    except (ConnectionError, TimeoutError) as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database temporarily unavailable",
        ) from e
    except (ValueError, AttributeError) as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save integration to database: {str(e)}",
        ) from e

    # Now try to verify with GitHub API (non-blocking)
    try:
        auth = GitHubAppAuth()
        client = GitHubClient(auth=auth, installation_id=installation_id)
        repos = await client.get_installation_repositories()

        if repos:
            integration.account_login = repos[0].owner
            integration.repositories = [r.full_name for r in repos]
            await session.commit()
    except Exception as e:
        logger.warning(
            "github_api_verification_failed",
            error=str(e),
            installation_id=installation_id,
            integration_id=str(integration.id),
        )
        # Don't fail - integration is already saved

    # TRACKING: Funnel Event - GitHub Connected
    from jiraflow.analytics.events import FunnelEvent, track_funnel_event
    await track_funnel_event(
        session,
        integration.organization_id,
        FunnelEvent.GITHUB_CONNECTED,
        metadata={"installation_id": str(installation_id), "account": integration.account_login}
    )

    if accept and "application/json" in accept:
        return {
            "success": True,
            "integration_id": str(integration.id),
            "installation_id": installation_id,
            "message": "GitHub App installed successfully",
        }

    return HTMLResponse(
        content=f"""
        <html>
        <body>
        <script>
            window.opener.postMessage({{type: 'github-connected', success: true, integrationId: '{integration.id}'}}, '*');
            window.close();
        </script>
        <p>GitHub connected! This window will close automatically.</p>
        </body>
        </html>
        """,
        status_code=200,
    )


@router.get("/github/{integration_id}/repositories")
async def list_github_repositories(
    integration_id: UUID,
    session: AsyncSession = Depends(get_session),
    ctx: AuthContext = Depends(require_permission(Permission.INTEGRATION_READ)),
) -> list[dict[str, Any]]:
    """
    List GitHub repositories for integration.
    """
    from jiraflow.integrations.github import GitHubAppAuth, GitHubClient

    result = await session.execute(
        select(GitHubIntegrationModel).where(GitHubIntegrationModel.id == integration_id)
    )
    integration = result.scalar_one_or_none()

    if not integration:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Integration not found",
        )

    auth = GitHubAppAuth()
    client = GitHubClient(auth=auth, installation_id=integration.installation_id)
    repos = await client.get_installation_repositories()

    return [
        {
            "id": repo.id,
            "name": repo.name,
            "full_name": repo.full_name,
            "owner": repo.owner,
            "private": repo.private,
            "default_branch": repo.default_branch,
        }
        for repo in repos
    ]


@router.post("/github/{integration_id}/pull-requests")
async def create_github_pull_request(
    integration_id: UUID,
    request: CreatePullRequestRequest,
    session: AsyncSession = Depends(get_session),
    ctx: AuthContext = Depends(require_permission(Permission.INTEGRATION_UPDATE)),
) -> dict[str, Any]:
    """
    Create a pull request in a GitHub repository.
    """
    from jiraflow.integrations.github import GitHubAppAuth, GitHubClient

    result = await session.execute(
        select(GitHubIntegrationModel).where(GitHubIntegrationModel.id == integration_id)
    )
    integration = result.scalar_one_or_none()

    if not integration:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Integration not found",
        )

    try:
        owner, repo = request.repo.split("/")
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid repo format. Expected 'owner/repo'",
        ) from e

    auth = GitHubAppAuth()
    client = GitHubClient(auth=auth, installation_id=integration.installation_id)

    pr = await client.create_pull_request(
        owner=owner,
        repo=repo,
        title=request.title,
        body=request.body,
        head=request.head_branch,
        base=request.base_branch,
    )

    # TRACKING: Funnel Event - PR Created (Manual)
    from jiraflow.analytics.events import FunnelEvent, track_funnel_event
    await track_funnel_event(
        session,
        integration.organization_id,
        FunnelEvent.FIRST_PR_CREATED,
        metadata={
            "repo": request.repo,
            "pr_number": pr.number,
            "source": "manual_api"
        }
    )

    return {
        "number": pr.number,
        "html_url": pr.html_url,
        "state": pr.state,
        "title": pr.title,
    }


# GitLab Integration


@router.post("/gitlab/connect")
async def connect_gitlab(
    request: GitLabConnectRequest,
    session: AsyncSession = Depends(get_session),
    ctx: AuthContext = Depends(require_permission(Permission.INTEGRATION_CREATE)),
) -> IntegrationResponse:
    import httpx
    import structlog

    logger = structlog.get_logger()

    if not ctx.organization:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Organization context required",
        )

    gitlab_url = request.gitlab_url.rstrip("/")
    api_url = f"{gitlab_url}/api/v4"

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{api_url}/user",
                headers={"PRIVATE-TOKEN": request.access_token},
            )

            if response.status_code == 401:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid GitLab access token",
                )

            if response.status_code != 200:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"GitLab API error: {response.status_code}",
                )

            user_data = response.json()
            username = user_data.get("username", "unknown")

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="GitLab API request timed out",
        )
    except httpx.RequestError as e:
        logger.error("gitlab_connection_failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to connect to GitLab: {str(e)}",
        )

    from jiraflow.core.models import OrganizationModel

    org_result = await session.execute(
        select(OrganizationModel).where(OrganizationModel.id == ctx.organization.id)
    )
    org = org_result.scalar_one_or_none()

    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")

    settings = org.settings or {}
    gitlab_integrations = settings.get("gitlab_integrations", [])

    from datetime import datetime
    from uuid import uuid4

    integration_id = str(uuid4())

    for existing in gitlab_integrations:
        if existing.get("gitlab_url") == gitlab_url:
            existing["access_token"] = request.access_token
            existing["username"] = username
            existing["updated_at"] = datetime.now(UTC).isoformat()
            integration_id = existing["id"]
            break
    else:
        gitlab_integrations.append(
            {
                "id": integration_id,
                "gitlab_url": gitlab_url,
                "access_token": request.access_token,
                "username": username,
                "created_at": datetime.now(UTC).isoformat(),
            }
        )

    settings["gitlab_integrations"] = gitlab_integrations
    org.settings = settings
    await session.commit()

    logger.info("gitlab_connected", org_id=str(ctx.organization.id), gitlab_url=gitlab_url)

    return IntegrationResponse(
        id=integration_id,
        type=IntegrationType.GITLAB,
        name="GitLab",
        status=IntegrationStatus.CONNECTED,
        display_name=f"GitLab ({username}@{gitlab_url})",
        connected_at=datetime.now(UTC).isoformat(),
    )


# Slack Integration


@router.get("/slack/install-url")
async def get_slack_install_url(
    org_id: UUID = Query(..., description="Organization ID"),
    ctx: AuthContext = Depends(require_permission(Permission.INTEGRATION_CREATE)),
) -> dict[str, str]:
    """
    Get Slack app installation URL.
    """
    state = f"slack:{org_id}"
    # Would generate actual Slack OAuth URL

    return {
        "url": f"https://slack.com/oauth/v2/authorize?client_id=...&state={state}",
        "state": state,
    }


@router.post("/slack/callback")
async def handle_slack_callback(
    code: str,
    state: str,
    ctx: AuthContext = Depends(require_permission(Permission.INTEGRATION_CREATE)),
    session: AsyncSession = Depends(get_session),
) -> IntegrationResponse:
    """
    Handle Slack OAuth callback.
    """
    import httpx

    from jiraflow.core.config import settings

    if not ctx.organization:
        raise HTTPException(status_code=400, detail="Organization context required")

    parts = state.split(":")
    if len(parts) < 2 or parts[0] != "slack":
        raise HTTPException(status_code=400, detail="Invalid state parameter")

    state_org_id = UUID(parts[1])
    if state_org_id != ctx.organization.id:
        raise HTTPException(status_code=403, detail="State mismatch")

    slack_client_id = getattr(settings, "slack_client_id", None)
    slack_client_secret = getattr(settings, "slack_client_secret", None)

    if not slack_client_id or not slack_client_secret:
        raise HTTPException(status_code=500, detail="Slack integration not configured")

    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://slack.com/api/oauth.v2.access",
            data={
                "client_id": slack_client_id,
                "client_secret": slack_client_secret,
                "code": code,
            },
        )
        token_data = response.json()

    if not token_data.get("ok"):
        logger.error("slack_oauth_failed", error=token_data.get("error"))
        raise HTTPException(
            status_code=400, detail=f"Slack OAuth failed: {token_data.get('error')}"
        )

    team_info = token_data.get("team", {})
    workspace_name = team_info.get("name", "Slack Workspace")

    result = await session.execute(
        select(OrganizationModel).where(OrganizationModel.id == ctx.organization.id)
    )
    org = result.scalar_one_or_none()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    settings_data = org.settings or {}
    settings_data["slack"] = {
        "team_id": team_info.get("id"),
        "team_name": workspace_name,
        "access_token": token_data.get("access_token"),
        "bot_user_id": token_data.get("bot_user_id"),
        "scope": token_data.get("scope"),
        "connected_at": datetime.now(UTC).isoformat(),
    }
    org.settings = settings_data
    await session.commit()

    integration_id = f"slack-{ctx.organization.id}"
    logger.info("slack_connected", org_id=str(ctx.organization.id), team_id=team_info.get("id"))

    return IntegrationResponse(
        id=integration_id,
        type=IntegrationType.SLACK,
        name="Slack",
        status=IntegrationStatus.CONNECTED,
        display_name=workspace_name,
        connected_at=datetime.now(UTC).isoformat(),
    )


@router.post("/slack/webhook", response_model=IntegrationResponse)
async def configure_slack_webhook(
    request: SlackWebhookConfigRequest,
    ctx: AuthContext = Depends(require_permission(Permission.INTEGRATION_UPDATE)),
    session: AsyncSession = Depends(get_session),
) -> IntegrationResponse:
    if not ctx.organization:
        raise HTTPException(status_code=400, detail="Organization context required")

    result = await session.execute(
        select(OrganizationModel).where(OrganizationModel.id == ctx.organization.id)
    )
    org = result.scalar_one_or_none()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    settings_data = org.settings or {}
    notifications = settings_data.get("notifications", {})
    notifications["slack"] = {
        "enabled": request.enabled,
        "webhook_url": request.webhook_url,
        "default_channel": request.default_channel,
        "default": True,
        "updated_at": datetime.now(UTC).isoformat(),
    }
    settings_data["notifications"] = notifications
    org.settings = settings_data
    await session.commit()

    logger.info("slack_webhook_configured", org_id=str(ctx.organization.id))

    return IntegrationResponse(
        id=f"slack-webhook-{ctx.organization.id}",
        type=IntegrationType.SLACK,
        name="Slack",
        status=IntegrationStatus.CONNECTED if request.enabled else IntegrationStatus.DISCONNECTED,
        display_name=request.default_channel or "Slack Webhook",
        connected_at=datetime.now(UTC).isoformat(),
        config={"default_channel": request.default_channel},
    )


# =============================================================================
# Generic Integration Endpoints (must be defined after specific routes)
# =============================================================================


@router.get("")
async def list_integrations(
    org_id: UUID | None = Query(None, description="Organization ID"),
    session: AsyncSession = Depends(get_session),
    ctx: AuthContext = Depends(get_auth_context),
) -> IntegrationListResponse:
    """
    List all integrations for organization.

    Returns an empty list if no integrations are configured.
    """
    # Use org_id from context if not provided
    effective_org_id = org_id or ctx.org_id

    if not effective_org_id:
        # Return empty list if no org context
        return IntegrationListResponse(integrations=[])

    # Check permission
    if not ctx.has_permission(Permission.INTEGRATION_READ):
        # Return empty list instead of error for better UX
        return IntegrationListResponse(integrations=[])

    # Query GitHub integrations
    github_result = await session.execute(
        select(GitHubIntegrationModel).where(
            GitHubIntegrationModel.organization_id == effective_org_id,
            GitHubIntegrationModel.is_active,
        )
    )
    github_integrations = github_result.scalars().all()

    # Query Jira integrations
    jira_result = await session.execute(
        select(JiraIntegrationModel).where(
            JiraIntegrationModel.organization_id == effective_org_id,
            JiraIntegrationModel.is_active,
        )
    )
    jira_integrations = jira_result.scalars().all()

    # Build unified response
    integrations = []

    for gh in github_integrations:
        integrations.append(
            IntegrationResponse(
                id=str(gh.id),
                type=IntegrationType.GITHUB,
                name="GitHub",
                status=IntegrationStatus.CONNECTED,
                display_name=f"GitHub ({gh.account_login or 'connected'})",
                connected_at=gh.created_at.isoformat() if gh.created_at else None,
            )
        )

    for jira in jira_integrations:
        integrations.append(
            IntegrationResponse(
                id=str(jira.id),
                type=IntegrationType.JIRA,
                name="Jira",
                status=IntegrationStatus.CONNECTED,
                display_name=f"Jira ({jira.site_url or 'connected'})",
                connected_at=jira.created_at.isoformat() if jira.created_at else None,
            )
        )

    return IntegrationListResponse(integrations=integrations)


@router.get("/{integration_id}")
async def get_integration(
    integration_id: UUID,
    session: AsyncSession = Depends(get_session),
    ctx: AuthContext = Depends(require_permission(Permission.INTEGRATION_READ)),
) -> IntegrationResponse:
    github_result = await session.execute(
        select(GitHubIntegrationModel).where(GitHubIntegrationModel.id == integration_id)
    )
    github = github_result.scalar_one_or_none()

    if github:
        return IntegrationResponse(
            id=str(github.id),
            type=IntegrationType.GITHUB,
            name="GitHub",
            status=IntegrationStatus.CONNECTED
            if github.is_active
            else IntegrationStatus.DISCONNECTED,
            display_name=f"GitHub ({github.account_login or 'connected'})",
            connected_at=github.created_at.isoformat() if github.created_at else None,
            metadata={
                "installation_id": github.installation_id,
                "account_type": github.account_type,
                "repositories": github.repositories or [],
            },
        )

    jira_result = await session.execute(
        select(JiraIntegrationModel).where(JiraIntegrationModel.id == integration_id)
    )
    jira = jira_result.scalar_one_or_none()

    if jira:
        return IntegrationResponse(
            id=str(jira.id),
            type=IntegrationType.JIRA,
            name="Jira",
            status=IntegrationStatus.CONNECTED
            if jira.is_active
            else IntegrationStatus.DISCONNECTED,
            display_name=f"Jira ({jira.site_url or 'connected'})",
            connected_at=jira.created_at.isoformat() if jira.created_at else None,
            error_message=jira.sync_error,
            metadata={
                "cloud_id": jira.cloud_id,
                "last_sync_at": jira.last_sync_at.isoformat() if jira.last_sync_at else None,
            },
        )

    if ctx.organization:
        from jiraflow.core.models import OrganizationModel

        org_result = await session.execute(
            select(OrganizationModel).where(OrganizationModel.id == ctx.organization.id)
        )
        org = org_result.scalar_one_or_none()

        if org and org.settings:
            gitlab_integrations = org.settings.get("gitlab_integrations", [])
            for gitlab in gitlab_integrations:
                if gitlab.get("id") == str(integration_id):
                    return IntegrationResponse(
                        id=gitlab["id"],
                        type=IntegrationType.GITLAB,
                        name="GitLab",
                        status=IntegrationStatus.CONNECTED,
                        display_name=f"GitLab ({gitlab.get('username', 'unknown')}@{gitlab.get('gitlab_url', '')})",
                        connected_at=gitlab.get("created_at"),
                        metadata={
                            "gitlab_url": gitlab.get("gitlab_url"),
                            "username": gitlab.get("username"),
                        },
                    )

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Integration {integration_id} not found",
    )


@router.delete("/{integration_id}")
async def delete_integration(
    integration_id: UUID,
    session: AsyncSession = Depends(get_session),
    ctx: AuthContext = Depends(require_permission(Permission.INTEGRATION_DELETE)),
) -> dict[str, str]:
    import structlog

    logger = structlog.get_logger()

    github_result = await session.execute(
        select(GitHubIntegrationModel).where(GitHubIntegrationModel.id == integration_id)
    )
    github = github_result.scalar_one_or_none()

    if github:
        github.is_active = False
        await session.commit()
        logger.info("github_integration_disconnected", integration_id=str(integration_id))
        return {"message": "GitHub integration disconnected"}

    jira_result = await session.execute(
        select(JiraIntegrationModel).where(JiraIntegrationModel.id == integration_id)
    )
    jira = jira_result.scalar_one_or_none()

    if jira:
        jira.is_active = False
        await session.commit()
        logger.info("jira_integration_disconnected", integration_id=str(integration_id))
        return {"message": "Jira integration disconnected"}

    if ctx.organization:
        from jiraflow.core.models import OrganizationModel

        org_result = await session.execute(
            select(OrganizationModel).where(OrganizationModel.id == ctx.organization.id)
        )
        org = org_result.scalar_one_or_none()

        if org and org.settings:
            gitlab_integrations = org.settings.get("gitlab_integrations", [])
            original_count = len(gitlab_integrations)
            gitlab_integrations = [
                g for g in gitlab_integrations if g.get("id") != str(integration_id)
            ]

            if len(gitlab_integrations) < original_count:
                org.settings["gitlab_integrations"] = gitlab_integrations
                await session.commit()
                logger.info("gitlab_integration_disconnected", integration_id=str(integration_id))
                return {"message": "GitLab integration disconnected"}

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Integration {integration_id} not found",
    )
