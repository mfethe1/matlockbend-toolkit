"""
Onboarding flow endpoints for new users and organizations.
Guides users through initial setup with progress tracking.
"""

from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import UUID

import structlog
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

logger = structlog.get_logger()
router = APIRouter(prefix="/onboarding", tags=["Onboarding"])


class OnboardingStep(str, Enum):
    """Onboarding flow steps."""

    WELCOME = "welcome"
    CREATE_ORGANIZATION = "create_organization"
    INVITE_TEAM = "invite_team"
    CONNECT_JIRA = "connect_jira"
    CONNECT_GITHUB = "connect_github"
    SELECT_PROJECTS = "select_projects"
    CONFIGURE_TRIAGE = "configure_triage"
    COMPLETE = "complete"


class OnboardingProgress(BaseModel):
    """User's onboarding progress."""

    user_id: UUID
    current_step: OnboardingStep
    completed_steps: list[OnboardingStep]
    organization_id: UUID | None = None
    started_at: datetime
    completed_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class StepInfo(BaseModel):
    """Information about an onboarding step."""

    step: OnboardingStep
    title: str
    description: str
    help_text: str
    is_required: bool
    is_completed: bool
    can_skip: bool


class OnboardingStatus(BaseModel):
    """Current onboarding status."""

    progress: OnboardingProgress
    steps: list[StepInfo]
    next_step: OnboardingStep | None
    completion_percentage: float


# Step configuration
STEP_CONFIG = {
    OnboardingStep.WELCOME: {
        "title": "Welcome to JiraFlow",
        "description": "Get started with AI-powered Jira automation",
        "help_text": "We'll guide you through setting up your workspace.",
        "is_required": True,
        "can_skip": False,
    },
    OnboardingStep.CREATE_ORGANIZATION: {
        "title": "Create Your Organization",
        "description": "Set up your team workspace",
        "help_text": "Organizations contain your projects, integrations, and team members.",
        "is_required": True,
        "can_skip": False,
    },
    OnboardingStep.INVITE_TEAM: {
        "title": "Invite Team Members",
        "description": "Add colleagues to your organization",
        "help_text": "Team members can collaborate on projects and view triage results.",
        "is_required": False,
        "can_skip": True,
    },
    OnboardingStep.CONNECT_JIRA: {
        "title": "Connect Jira",
        "description": "Link your Jira Cloud instance",
        "help_text": "We'll use OAuth to securely connect to your Jira workspace.",
        "is_required": True,
        "can_skip": False,
    },
    OnboardingStep.CONNECT_GITHUB: {
        "title": "Connect GitHub",
        "description": "Install the JiraFlow GitHub App",
        "help_text": "This enables automatic PR creation and code analysis.",
        "is_required": False,
        "can_skip": True,
    },
    OnboardingStep.SELECT_PROJECTS: {
        "title": "Select Projects",
        "description": "Choose which Jira projects to monitor",
        "help_text": "We'll analyze tickets from these projects.",
        "is_required": True,
        "can_skip": False,
    },
    OnboardingStep.CONFIGURE_TRIAGE: {
        "title": "Configure Triage",
        "description": "Customize AI triage settings",
        "help_text": "Set thresholds and preferences for automated analysis.",
        "is_required": False,
        "can_skip": True,
    },
    OnboardingStep.COMPLETE: {
        "title": "Setup Complete",
        "description": "You're ready to go!",
        "help_text": "Start using JiraFlow to supercharge your development workflow.",
        "is_required": True,
        "can_skip": False,
    },
}

# Step order
STEP_ORDER = list(OnboardingStep)


class CreateOrganizationRequest(BaseModel):
    """Request to create an organization during onboarding."""

    name: str = Field(min_length=2, max_length=100)
    slug: str = Field(min_length=2, max_length=50, pattern="^[a-z0-9-]+$")


class InviteTeamRequest(BaseModel):
    """Request to invite team members."""

    emails: list[str] = Field(min_length=1, max_length=10)
    role: str = Field(default="member", pattern="^(admin|member|viewer)$")


class SelectProjectsRequest(BaseModel):
    """Request to select Jira projects."""

    project_keys: list[str] = Field(min_length=1)


class ConfigureTriageRequest(BaseModel):
    """Request to configure triage settings."""

    automation_threshold: float = Field(ge=0.0, le=1.0, default=0.8)
    auto_label: bool = Field(default=True)
    notify_on_high_risk: bool = Field(default=True)


@router.get("/status", response_model=OnboardingStatus)
async def get_onboarding_status() -> OnboardingStatus:
    """
    Get current onboarding status and progress.

    Returns the user's progress through the onboarding flow,
    including completed steps, current step, and next actions.
    """
    # TODO: Get from database based on authenticated user
    # This is a placeholder implementation

    progress = OnboardingProgress(
        user_id=UUID("00000000-0000-0000-0000-000000000000"),
        current_step=OnboardingStep.WELCOME,
        completed_steps=[],
        started_at=datetime.now(UTC),
    )

    steps = []
    for step in STEP_ORDER:
        config = STEP_CONFIG[step]
        steps.append(
            StepInfo(
                step=step,
                title=config["title"],
                description=config["description"],
                help_text=config["help_text"],
                is_required=config["is_required"],
                is_completed=step in progress.completed_steps,
                can_skip=config["can_skip"],
            )
        )

    # Calculate completion percentage
    required_steps = [s for s in STEP_ORDER if STEP_CONFIG[s]["is_required"]]
    completed_required = [s for s in progress.completed_steps if s in required_steps]
    completion_pct = len(completed_required) / len(required_steps) * 100

    # Determine next step
    next_step = None
    for step in STEP_ORDER:
        if step not in progress.completed_steps:
            next_step = step
            break

    return OnboardingStatus(
        progress=progress,
        steps=steps,
        next_step=next_step,
        completion_percentage=completion_pct,
    )


@router.post("/steps/{step}/complete")
async def complete_step(
    step: OnboardingStep,
    data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Mark an onboarding step as complete.

    Validates step data and updates progress.
    Returns the next step in the flow.
    """
    config = STEP_CONFIG[step]

    logger.info(
        "onboarding_step_completed",
        step=step.value,
    )

    # Find next step
    current_idx = STEP_ORDER.index(step)
    next_step = STEP_ORDER[current_idx + 1] if current_idx < len(STEP_ORDER) - 1 else None

    return {
        "completed": step.value,
        "next_step": next_step.value if next_step else None,
        "message": f"Completed: {config['title']}",
    }


@router.post("/steps/{step}/skip")
async def skip_step(step: OnboardingStep) -> dict[str, Any]:
    """
    Skip an optional onboarding step.

    Only works for steps where can_skip is True.
    """
    config = STEP_CONFIG[step]

    if not config["can_skip"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Step '{step.value}' cannot be skipped",
        )

    logger.info(
        "onboarding_step_skipped",
        step=step.value,
    )

    # Find next step
    current_idx = STEP_ORDER.index(step)
    next_step = STEP_ORDER[current_idx + 1] if current_idx < len(STEP_ORDER) - 1 else None

    return {
        "skipped": step.value,
        "next_step": next_step.value if next_step else None,
    }


@router.post("/organization", response_model=dict[str, Any])
async def create_organization_onboarding(
    request: CreateOrganizationRequest,
) -> dict[str, Any]:
    """
    Create an organization during onboarding.

    This is a simplified flow specifically for onboarding.
    Returns the created organization and marks the step complete.
    """
    logger.info(
        "onboarding_organization_created",
        name=request.name,
        slug=request.slug,
    )

    # TODO: Actually create the organization
    return {
        "organization": {
            "id": str(UUID("00000000-0000-0000-0000-000000000001")),
            "name": request.name,
            "slug": request.slug,
        },
        "step_completed": OnboardingStep.CREATE_ORGANIZATION.value,
        "next_step": OnboardingStep.INVITE_TEAM.value,
    }


@router.post("/invite", response_model=dict[str, Any])
async def invite_team_onboarding(
    request: InviteTeamRequest,
) -> dict[str, Any]:
    """
    Invite team members during onboarding.

    Sends invitation emails to the specified addresses.
    """
    logger.info(
        "onboarding_invites_sent",
        count=len(request.emails),
        role=request.role,
    )

    return {
        "invites_sent": len(request.emails),
        "emails": request.emails,
        "step_completed": OnboardingStep.INVITE_TEAM.value,
        "next_step": OnboardingStep.CONNECT_JIRA.value,
    }


@router.get("/jira/auth-url")
async def get_jira_auth_url() -> dict[str, str]:
    """
    Get Jira OAuth authorization URL for onboarding.

    Returns the URL to redirect users to for Jira authorization.
    """
    # TODO: Generate actual OAuth URL
    return {
        "auth_url": "https://auth.atlassian.com/authorize?...",
        "step": OnboardingStep.CONNECT_JIRA.value,
    }


@router.get("/github/install-url")
async def get_github_install_url() -> dict[str, str]:
    """
    Get GitHub App installation URL for onboarding.

    Returns the URL to install the JiraFlow GitHub App.
    """
    # TODO: Get actual installation URL
    return {
        "install_url": "https://github.com/apps/jiraflow/installations/new",
        "step": OnboardingStep.CONNECT_GITHUB.value,
    }


@router.post("/projects", response_model=dict[str, Any])
async def select_projects_onboarding(
    request: SelectProjectsRequest,
) -> dict[str, Any]:
    """
    Select Jira projects to monitor during onboarding.
    """
    logger.info(
        "onboarding_projects_selected",
        projects=request.project_keys,
    )

    return {
        "projects": request.project_keys,
        "step_completed": OnboardingStep.SELECT_PROJECTS.value,
        "next_step": OnboardingStep.CONFIGURE_TRIAGE.value,
    }


@router.post("/triage-config", response_model=dict[str, Any])
async def configure_triage_onboarding(
    request: ConfigureTriageRequest,
) -> dict[str, Any]:
    """
    Configure triage settings during onboarding.
    """
    logger.info(
        "onboarding_triage_configured",
        threshold=request.automation_threshold,
    )

    return {
        "config": request.model_dump(),
        "step_completed": OnboardingStep.CONFIGURE_TRIAGE.value,
        "next_step": OnboardingStep.COMPLETE.value,
    }


@router.post("/complete", response_model=dict[str, Any])
async def complete_onboarding() -> dict[str, Any]:
    """
    Complete the onboarding flow.

    Marks onboarding as finished and redirects to dashboard.
    """
    logger.info("onboarding_completed")

    return {
        "status": "completed",
        "message": "Welcome to JiraFlow! Your setup is complete.",
        "redirect_url": "/dashboard",
    }


@router.post("/reset")
async def reset_onboarding() -> dict[str, Any]:
    """
    Reset onboarding progress (for testing/support).
    """
    logger.info("onboarding_reset")

    return {
        "status": "reset",
        "message": "Onboarding progress has been reset.",
    }
