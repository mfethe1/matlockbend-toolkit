"""Organization Management Endpoints - Multi-tenant organization CRUD and settings."""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from jiraflow.auth.dependencies import Auth, AuthContext, require_permission
from jiraflow.auth.models import (
    Permission,
    PlanTier,
    SSOProvider,
    UserRole,
)
from jiraflow.core.database import get_session
from jiraflow.core.models import (
    AuditLogModel,
    OrganizationMembershipModel,
    OrganizationModel,
    UserModel,
)

router = APIRouter()
logger = structlog.get_logger()


class CreateOrganizationRequest(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    slug: str = Field(min_length=1, max_length=100, pattern=r"^[a-z0-9-]+$")


class UpdateOrganizationRequest(BaseModel):
    name: str | None = Field(default=None, max_length=255)
    settings: dict[str, Any] | None = None


class OrganizationResponse(BaseModel):
    id: str
    name: str
    slug: str
    plan: PlanTier
    sso_provider: SSOProvider
    ai_enabled: bool
    ai_disabled_projects: list[str]
    created_at: str


class AISettingsRequest(BaseModel):
    ai_enabled: bool | None = None
    ai_disabled_projects: list[str] | None = None
    ai_require_approval: bool | None = None
    ai_allowed_actions: list[str] | None = None


class MemberInviteRequest(BaseModel):
    email: str
    role: UserRole = UserRole.MEMBER


class MemberResponse(BaseModel):
    user_id: str
    email: str
    full_name: str
    role: UserRole
    is_active: bool
    invited_at: str
    accepted_at: str | None


def _org_to_response(org: OrganizationModel) -> OrganizationResponse:
    settings = org.settings or {}
    plan_value = org.plan if org.plan else "free"

    try:
        plan = PlanTier(plan_value)
    except ValueError:
        plan = PlanTier.FREE

    return OrganizationResponse(
        id=str(org.id),
        name=org.name,
        slug=org.slug,
        plan=plan,
        sso_provider=SSOProvider.NONE,
        ai_enabled=org.ai_enabled,
        ai_disabled_projects=settings.get("ai_disabled_projects", []),
        created_at=org.created_at.isoformat()
        if org.created_at
        else datetime.now(UTC).isoformat(),
    )


@router.get("")
async def list_organizations(
    ctx: Auth,
    session: AsyncSession = Depends(get_session),
) -> list[OrganizationResponse]:
    if not ctx.user:
        return []

    result = await session.execute(
        select(OrganizationModel)
        .join(
            OrganizationMembershipModel,
            OrganizationModel.id == OrganizationMembershipModel.organization_id,
        )
        .where(OrganizationMembershipModel.user_id == ctx.user.id)
        .where(OrganizationMembershipModel.is_active)
    )
    orgs = result.scalars().all()

    return [_org_to_response(org) for org in orgs]


@router.post("", response_model=OrganizationResponse)
async def create_organization(
    request: CreateOrganizationRequest,
    ctx: Auth,
    session: AsyncSession = Depends(get_session),
) -> OrganizationResponse:
    if not ctx.user:
        raise HTTPException(status_code=401, detail="Authentication required")

    existing = await session.execute(
        select(OrganizationModel).where(OrganizationModel.slug == request.slug)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Organization slug already exists")

    org = OrganizationModel(
        name=request.name,
        slug=request.slug,
        plan="free",
        plan_seats=10,
        ai_enabled=True,
        ai_require_approval=True,
        settings={},
    )
    session.add(org)
    await session.flush()

    membership = OrganizationMembershipModel(
        user_id=ctx.user.id,
        organization_id=org.id,
        role="owner",
        is_active=True,
    )
    session.add(membership)
    await session.commit()
    await session.refresh(org)

    logger.info(
        "organization_created", org_id=str(org.id), name=org.name, created_by=str(ctx.user.id)
    )

    return _org_to_response(org)


@router.get("/{org_id}", response_model=OrganizationResponse)
async def get_organization(
    org_id: UUID,
    ctx: AuthContext = Depends(require_permission(Permission.ORG_READ)),
    session: AsyncSession = Depends(get_session),
) -> OrganizationResponse:
    result = await session.execute(select(OrganizationModel).where(OrganizationModel.id == org_id))
    org = result.scalar_one_or_none()

    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    return _org_to_response(org)


@router.patch("/{org_id}", response_model=OrganizationResponse)
async def update_organization(
    org_id: UUID,
    request: UpdateOrganizationRequest,
    ctx: AuthContext = Depends(require_permission(Permission.ORG_UPDATE)),
    session: AsyncSession = Depends(get_session),
) -> OrganizationResponse:
    result = await session.execute(select(OrganizationModel).where(OrganizationModel.id == org_id))
    org = result.scalar_one_or_none()

    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    if request.name is not None:
        org.name = request.name

    if request.settings is not None:
        current_settings = org.settings or {}
        current_settings.update(request.settings)
        org.settings = current_settings

    await session.commit()
    await session.refresh(org)

    logger.info("organization_updated", org_id=str(org_id))

    return _org_to_response(org)


@router.delete("/{org_id}")
async def delete_organization(
    org_id: UUID,
    ctx: AuthContext = Depends(require_permission(Permission.ORG_DELETE)),
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    result = await session.execute(select(OrganizationModel).where(OrganizationModel.id == org_id))
    org = result.scalar_one_or_none()

    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    settings = org.settings or {}
    settings["deletion_scheduled_at"] = datetime.now(UTC).isoformat()
    org.settings = settings
    await session.commit()

    logger.info("organization_deletion_scheduled", org_id=str(org_id))

    return {"message": "Organization scheduled for deletion"}


@router.get("/{org_id}/ai-settings")
async def get_ai_settings(
    org_id: UUID,
    ctx: AuthContext = Depends(require_permission(Permission.SETTINGS_READ)),
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    result = await session.execute(select(OrganizationModel).where(OrganizationModel.id == org_id))
    org = result.scalar_one_or_none()

    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    settings = org.settings or {}

    return {
        "ai_enabled": org.ai_enabled,
        "ai_disabled_projects": settings.get("ai_disabled_projects", []),
        "ai_require_approval": org.ai_require_approval,
        "ai_allowed_actions": settings.get(
            "ai_allowed_actions", ["triage", "analyze", "suggest", "code", "pr"]
        ),
    }


@router.patch("/{org_id}/ai-settings")
async def update_ai_settings(
    org_id: UUID,
    request: AISettingsRequest,
    ctx: AuthContext = Depends(require_permission(Permission.AI_CONFIG)),
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    result = await session.execute(select(OrganizationModel).where(OrganizationModel.id == org_id))
    org = result.scalar_one_or_none()

    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    if request.ai_enabled is not None:
        org.ai_enabled = request.ai_enabled

    if request.ai_require_approval is not None:
        org.ai_require_approval = request.ai_require_approval

    settings = org.settings or {}

    if request.ai_disabled_projects is not None:
        settings["ai_disabled_projects"] = request.ai_disabled_projects

    if request.ai_allowed_actions is not None:
        settings["ai_allowed_actions"] = request.ai_allowed_actions

    org.settings = settings
    await session.commit()

    logger.info("ai_settings_updated", org_id=str(org_id))

    return {
        "ai_enabled": org.ai_enabled,
        "ai_disabled_projects": settings.get("ai_disabled_projects", []),
        "ai_require_approval": org.ai_require_approval,
        "ai_allowed_actions": settings.get(
            "ai_allowed_actions", ["triage", "analyze", "suggest", "code", "pr"]
        ),
    }


@router.get("/{org_id}/members")
async def list_members(
    org_id: UUID,
    ctx: AuthContext = Depends(require_permission(Permission.ORG_READ)),
    session: AsyncSession = Depends(get_session),
) -> list[MemberResponse]:
    result = await session.execute(
        select(OrganizationMembershipModel, UserModel)
        .join(UserModel, OrganizationMembershipModel.user_id == UserModel.id)
        .where(OrganizationMembershipModel.organization_id == org_id)
    )
    memberships = result.all()

    members = []
    for membership, user in memberships:
        try:
            role = UserRole(membership.role)
        except ValueError:
            role = UserRole.MEMBER

        members.append(
            MemberResponse(
                user_id=str(user.id),
                email=user.email,
                full_name=user.full_name or "",
                role=role,
                is_active=membership.is_active,
                invited_at=membership.created_at.isoformat()
                if membership.created_at
                else datetime.now(UTC).isoformat(),
                accepted_at=membership.updated_at.isoformat()
                if membership.is_active and membership.updated_at
                else None,
            )
        )

    return members


@router.post("/{org_id}/members/invite")
async def invite_member(
    org_id: UUID,
    request: MemberInviteRequest,
    ctx: AuthContext = Depends(require_permission(Permission.ORG_UPDATE)),
    session: AsyncSession = Depends(get_session),
) -> MemberResponse:
    org_result = await session.execute(
        select(OrganizationModel).where(OrganizationModel.id == org_id)
    )
    org = org_result.scalar_one_or_none()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    user_result = await session.execute(select(UserModel).where(UserModel.email == request.email))
    user = user_result.scalar_one_or_none()

    if user:
        existing_membership = await session.execute(
            select(OrganizationMembershipModel)
            .where(OrganizationMembershipModel.organization_id == org_id)
            .where(OrganizationMembershipModel.user_id == user.id)
        )
        if existing_membership.scalar_one_or_none():
            raise HTTPException(status_code=409, detail="User is already a member")

        membership = OrganizationMembershipModel(
            user_id=user.id,
            organization_id=org_id,
            role=request.role.value,
            is_active=True,
        )
        session.add(membership)
        await session.commit()

        logger.info("member_added", org_id=str(org_id), user_id=str(user.id))

        return MemberResponse(
            user_id=str(user.id),
            email=user.email,
            full_name=user.full_name or "",
            role=request.role,
            is_active=True,
            invited_at=datetime.now(UTC).isoformat(),
            accepted_at=datetime.now(UTC).isoformat(),
        )

    settings = org.settings or {}
    pending_invites = settings.get("pending_invites", [])

    for invite in pending_invites:
        if invite.get("email") == request.email:
            raise HTTPException(status_code=409, detail="Invitation already pending")

    pending_invites.append(
        {
            "email": request.email,
            "role": request.role.value,
            "invited_at": datetime.now(UTC).isoformat(),
            "invited_by": str(ctx.user.id) if ctx.user else None,
        }
    )
    settings["pending_invites"] = pending_invites
    org.settings = settings
    await session.commit()

    logger.info("member_invited", org_id=str(org_id), email=request.email)

    return MemberResponse(
        user_id="pending",
        email=request.email,
        full_name="Pending",
        role=request.role,
        is_active=False,
        invited_at=datetime.now(UTC).isoformat(),
        accepted_at=None,
    )


@router.patch("/{org_id}/members/{user_id}")
async def update_member_role(
    org_id: UUID,
    user_id: UUID,
    role: UserRole,
    ctx: AuthContext = Depends(require_permission(Permission.ORG_UPDATE)),
    session: AsyncSession = Depends(get_session),
) -> MemberResponse:
    result = await session.execute(
        select(OrganizationMembershipModel, UserModel)
        .join(UserModel, OrganizationMembershipModel.user_id == UserModel.id)
        .where(OrganizationMembershipModel.organization_id == org_id)
        .where(OrganizationMembershipModel.user_id == user_id)
    )
    row = result.one_or_none()

    if not row:
        raise HTTPException(status_code=404, detail="Member not found")

    membership, user = row

    if membership.role == "owner" and role != UserRole.OWNER:
        owner_count = await session.execute(
            select(OrganizationMembershipModel)
            .where(OrganizationMembershipModel.organization_id == org_id)
            .where(OrganizationMembershipModel.role == "owner")
        )
        owners = owner_count.scalars().all()
        if len(owners) <= 1:
            raise HTTPException(status_code=400, detail="Cannot demote the only owner")

    membership.role = role.value
    await session.commit()

    logger.info(
        "member_role_updated", org_id=str(org_id), user_id=str(user_id), new_role=role.value
    )

    return MemberResponse(
        user_id=str(user.id),
        email=user.email,
        full_name=user.full_name or "",
        role=role,
        is_active=membership.is_active,
        invited_at=membership.created_at.isoformat()
        if membership.created_at
        else datetime.now(UTC).isoformat(),
        accepted_at=membership.updated_at.isoformat() if membership.updated_at else None,
    )


@router.delete("/{org_id}/members/{user_id}")
async def remove_member(
    org_id: UUID,
    user_id: UUID,
    ctx: AuthContext = Depends(require_permission(Permission.ORG_UPDATE)),
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    result = await session.execute(
        select(OrganizationMembershipModel)
        .where(OrganizationMembershipModel.organization_id == org_id)
        .where(OrganizationMembershipModel.user_id == user_id)
    )
    membership = result.scalar_one_or_none()

    if not membership:
        raise HTTPException(status_code=404, detail="Member not found")

    if membership.role == "owner":
        owner_count = await session.execute(
            select(OrganizationMembershipModel)
            .where(OrganizationMembershipModel.organization_id == org_id)
            .where(OrganizationMembershipModel.role == "owner")
        )
        owners = owner_count.scalars().all()
        if len(owners) <= 1:
            raise HTTPException(status_code=400, detail="Cannot remove the only owner")

    await session.delete(membership)
    await session.commit()

    logger.info("member_removed", org_id=str(org_id), user_id=str(user_id))

    return {"message": "Member removed"}


class AuditLogEntryResponse(BaseModel):
    id: str
    event_type: str
    resource_type: str | None
    resource_id: str | None
    action: str
    status: str
    user_id: str | None
    user_email: str | None
    ip_address: str | None
    old_values: dict[str, Any] | None
    new_values: dict[str, Any] | None
    created_at: str


@router.get("/{org_id}/audit-log")
async def get_audit_log(
    org_id: UUID,
    limit: int = 50,
    offset: int = 0,
    event_type: str | None = None,
    ctx: AuthContext = Depends(require_permission(Permission.AUDIT_READ)),
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    org_result = await session.execute(
        select(OrganizationModel).where(OrganizationModel.id == org_id)
    )
    if not org_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Organization not found")

    query = (
        select(AuditLogModel, UserModel)
        .outerjoin(UserModel, AuditLogModel.user_id == UserModel.id)
        .where(AuditLogModel.organization_id == org_id)
    )

    if event_type:
        query = query.where(AuditLogModel.event_type == event_type)

    query = query.order_by(AuditLogModel.created_at.desc())

    count_query = select(func.count(AuditLogModel.id)).where(
        AuditLogModel.organization_id == org_id
    )
    if event_type:
        count_query = count_query.where(AuditLogModel.event_type == event_type)
    total_result = await session.execute(count_query)
    total = total_result.scalar() or 0

    query = query.offset(offset).limit(limit)
    result = await session.execute(query)
    rows = result.all()

    entries = []
    for audit_log, user in rows:
        entries.append(
            AuditLogEntryResponse(
                id=str(audit_log.id),
                event_type=audit_log.event_type,
                resource_type=audit_log.resource_type,
                resource_id=audit_log.resource_id,
                action=audit_log.action,
                status=audit_log.status,
                user_id=str(audit_log.user_id) if audit_log.user_id else None,
                user_email=user.email if user else None,
                ip_address=audit_log.ip_address,
                old_values=audit_log.old_values,
                new_values=audit_log.new_values,
                created_at=audit_log.created_at.isoformat(),
            )
        )

    return {
        "entries": [e.model_dump() for e in entries],
        "total": total,
        "limit": limit,
        "offset": offset,
    }
