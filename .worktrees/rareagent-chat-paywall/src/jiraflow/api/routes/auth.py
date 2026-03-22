"""
Authentication Endpoints
Login, registration, SSO, and token management.
"""

from datetime import UTC
from typing import Any
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from jiraflow.auth.dependencies import AuthContext, CurrentUser, get_auth_context
from jiraflow.auth.jwt import TokenPair, create_token_pair, verify_token
from jiraflow.auth.models import SSOProvider
from jiraflow.auth.password import (
    hash_password,
    validate_password_strength,
    verify_password,
)
from jiraflow.core.cache import cache
from jiraflow.core.database import get_session
from jiraflow.core.models import (
    OrganizationMembershipModel,
    OrganizationModel,
    RevokedTokenModel,
    UserModel,
)

router = APIRouter()
logger = structlog.get_logger()


async def check_auth_rate_limit(
    identifier: str,
    endpoint: str,
    limit: int = 5,
    window_seconds: int = 60,
) -> None:
    key = f"ratelimit:auth:{endpoint}:{identifier}"

    try:
        count = await cache.client.incr(key)
        if count == 1:
            await cache.client.expire(key, window_seconds)

        if count > limit:
            logger.warning(
                "auth_rate_limit_exceeded",
                endpoint=endpoint,
                identifier=identifier[:50],
                count=count,
            )
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many attempts. Please try again later.",
                headers={
                    "Retry-After": str(window_seconds),
                    "X-RateLimit-Limit": str(limit),
                    "X-RateLimit-Remaining": "0",
                },
            )
    except HTTPException:
        raise
    except (ConnectionError, TimeoutError, AttributeError):
        pass


# Request/Response Models


class RegisterRequest(BaseModel):
    """User registration request."""

    email: EmailStr
    password: str = Field(min_length=12)
    full_name: str = Field(min_length=1, max_length=255)
    organization_name: str = Field(min_length=1, max_length=255)


class LoginRequest(BaseModel):
    """Login request."""

    email: EmailStr
    password: str
    mfa_code: str | None = None


class LoginResponse(BaseModel):
    """Login response with tokens."""

    tokens: TokenPair
    user: dict[str, Any]
    organization: dict[str, Any] | None = None


class RefreshRequest(BaseModel):
    """Token refresh request."""

    refresh_token: str


class SSOInitRequest(BaseModel):
    """SSO initialization request."""

    provider: SSOProvider
    organization_slug: str | None = None


class SSOCallbackRequest(BaseModel):
    """SSO callback request from NextAuth.

    NextAuth handles the OAuth flow and passes tokens/user info to us.
    We use this to create/update the user in our system.
    """

    provider: str  # 'google' or 'azure-ad'
    access_token: str | None = None
    id_token: str | None = None
    email: str | None = None
    name: str | None = None
    image: str | None = None


class MFASetupResponse(BaseModel):
    """MFA setup response."""

    secret: str
    qr_code_url: str
    backup_codes: list[str]


class PasswordChangeRequest(BaseModel):
    """Password change request."""

    current_password: str
    new_password: str = Field(min_length=8)


# Endpoints


@router.post("/register", response_model=LoginResponse)
async def register(
    request: RegisterRequest, session: AsyncSession = Depends(get_session)
) -> LoginResponse:
    """
    Register a new user and organization.

    Creates both user and organization in a single transaction.
    """
    await check_auth_rate_limit(request.email, "register", limit=3, window_seconds=300)

    # Validate password strength
    is_valid, issues = validate_password_strength(request.password)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"message": "Password too weak", "issues": issues},
        )

    # Check if email already exists
    stmt = select(UserModel).where(UserModel.email == request.email)
    result = await session.execute(stmt)
    if result.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    # Generate slug from organization name
    import re

    base_slug = re.sub(r"[^a-z0-9]+", "-", request.organization_name.lower()).strip("-")
    slug = base_slug

    # Check for slug collision and append random suffix if needed
    stmt = select(OrganizationModel).where(OrganizationModel.slug == slug)
    result = await session.execute(stmt)
    if result.scalars().first():
        import secrets

        slug = f"{base_slug}-{secrets.token_hex(3)}"

    # Create organization
    org = OrganizationModel(name=request.organization_name, slug=slug)
    session.add(org)
    await session.flush()  # Flush to get ID

    # Create user
    user = UserModel(
        email=request.email,
        full_name=request.full_name,
        password_hash=hash_password(request.password),
        is_active=True,
    )
    session.add(user)
    await session.flush()  # Flush to get ID

    # Create membership (owner)
    membership = OrganizationMembershipModel(
        user_id=user.id,
        organization_id=org.id,
        role="owner",
    )
    session.add(membership)

    # TRACKING: Funnel Event - Signup & Org Created
    from jiraflow.analytics.events import FunnelEvent, track_funnel_event
    await track_funnel_event(
        session,
        org.id,
        FunnelEvent.SIGNUP,
        user_id=user.id,
        metadata={"email_domain": request.email.split("@")[1]}
    )
    await track_funnel_event(
        session,
        org.id,
        FunnelEvent.ORG_CREATED,
        user_id=user.id,
        metadata={"org_name": request.organization_name}
    )

    # Get owner permissions
    from jiraflow.auth.models import ROLE_PERMISSIONS, UserRole

    owner_permissions = ROLE_PERMISSIONS.get(UserRole.OWNER, set())
    scopes = [p.value for p in owner_permissions]

    # Generate tokens with org context and scopes
    tokens = create_token_pair(user.id, org.id, scopes)

    return LoginResponse(
        tokens=tokens,
        user={
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
            "email_verified": user.email_verified,
        },
        organization={
            "id": str(org.id),
            "name": org.name,
            "slug": org.slug,
        },
    )


@router.post("/login", response_model=LoginResponse)
async def login(
    request: LoginRequest, session: AsyncSession = Depends(get_session)
) -> LoginResponse:
    """
    Authenticate with email and password.

    Supports MFA if enabled on the account.
    """
    await check_auth_rate_limit(request.email, "login", limit=5, window_seconds=60)

    # Fetch user by email
    stmt = select(UserModel).where(UserModel.email == request.email)
    result = await session.execute(stmt)
    user = result.scalars().first()

    if not user:
        # Use random delay or similar to prevent timing attacks, but for now simple 401
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    # Verify password
    if not verify_password(request.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is disabled",
        )

    if user.mfa_enabled:
        if not request.mfa_code:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"mfa_required": True, "message": "MFA code required"},
            )

        from jiraflow.auth.mfa import verify_mfa_code

        mfa_valid = await verify_mfa_code(session, user.id, request.mfa_code)
        if not mfa_valid:
            user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
            await session.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid MFA code",
            )

    from datetime import datetime

    user.failed_login_attempts = 0
    user.last_login_at = datetime.now(UTC)
    await session.commit()

    # Get user's organization and role for scopes
    from jiraflow.auth.models import ROLE_PERMISSIONS, UserRole

    membership_stmt = (
        select(OrganizationMembershipModel)
        .where(OrganizationMembershipModel.user_id == user.id)
        .where(OrganizationMembershipModel.is_active)
        .limit(1)
    )
    membership_result = await session.execute(membership_stmt)
    membership = membership_result.scalars().first()

    org_id = None
    org_data = None
    scopes: list[str] = []

    if membership:
        org_id = membership.organization_id
        # Get org details
        org_stmt = select(OrganizationModel).where(OrganizationModel.id == org_id)
        org_result = await session.execute(org_stmt)
        org = org_result.scalars().first()
        if org:
            org_data = {
                "id": str(org.id),
                "name": org.name,
                "slug": org.slug,
            }

        # Get permissions based on role
        try:
            role = UserRole(membership.role)
            permissions = ROLE_PERMISSIONS.get(role, set())
            scopes = [p.value for p in permissions]
        except ValueError:
            # Unknown role, use member permissions
            permissions = ROLE_PERMISSIONS.get(UserRole.MEMBER, set())
            scopes = [p.value for p in permissions]

    # Generate tokens with org context and scopes
    tokens = create_token_pair(user.id, org_id, scopes)

    return LoginResponse(
        tokens=tokens,
        user={
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
        },
        organization=org_data,
    )


@router.post("/refresh", response_model=TokenPair)
async def refresh_token(
    request: RefreshRequest,
    session: AsyncSession = Depends(get_session),
) -> TokenPair:
    """
    Refresh access token using refresh token.

    Implements token rotation for security.
    """
    try:
        payload = verify_token(request.refresh_token, token_type="refresh")
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    revoked = await session.execute(
        select(RevokedTokenModel).where(RevokedTokenModel.jti == payload.jti)
    )
    if revoked.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked",
        )

    revoked_token = RevokedTokenModel(
        jti=payload.jti,
        token_type="refresh",
        user_id=UUID(payload.sub),
        expires_at=payload.exp,
    )
    session.add(revoked_token)
    await session.commit()

    user_id = UUID(payload.sub)
    org_id = UUID(payload.org_id) if payload.org_id else None
    scopes = payload.scopes or []

    return create_token_pair(user_id, org_id, scopes)


class LogoutRequest(BaseModel):
    refresh_token: str | None = None


@router.post("/logout")
async def logout(
    request: LogoutRequest | None = None,
    ctx: AuthContext = Depends(get_auth_context),
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    """
    Logout and revoke current session.
    """

    if ctx.token and ctx.token.jti:
        existing = await session.execute(
            select(RevokedTokenModel).where(RevokedTokenModel.jti == ctx.token.jti)
        )
        if not existing.scalar_one_or_none():
            revoked_access = RevokedTokenModel(
                jti=ctx.token.jti,
                token_type="access",
                user_id=UUID(ctx.token.sub),
                expires_at=ctx.token.exp,
            )
            session.add(revoked_access)

    if request and request.refresh_token:
        try:
            refresh_payload = verify_token(request.refresh_token, token_type="refresh")
            existing_refresh = await session.execute(
                select(RevokedTokenModel).where(RevokedTokenModel.jti == refresh_payload.jti)
            )
            if not existing_refresh.scalar_one_or_none():
                revoked_refresh = RevokedTokenModel(
                    jti=refresh_payload.jti,
                    token_type="refresh",
                    user_id=UUID(refresh_payload.sub),
                    expires_at=refresh_payload.exp,
                )
                session.add(revoked_refresh)
        except Exception:
            pass

    await session.commit()

    return {"message": "Logged out successfully"}


@router.get("/sso/init")
async def sso_init(
    provider: SSOProvider,
    organization_slug: str | None = None,
    redirect_uri: str | None = None,
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    """
    Initialize SSO flow.

    Returns URL to redirect user to for SSO authentication.
    """
    import secrets

    from jiraflow.auth.sso import get_sso_handler, get_state_manager
    from jiraflow.core.config import settings as app_settings

    sso_config: dict[str, Any] = {}

    if organization_slug:
        org_result = await session.execute(
            select(OrganizationModel).where(OrganizationModel.slug == organization_slug)
        )
        org = org_result.scalar_one_or_none()
        if org and org.settings:
            sso_config = org.settings.get("sso", {}).get(provider.value, {})

    if not sso_config:
        if provider == SSOProvider.GOOGLE:
            sso_config = {
                "client_id": getattr(app_settings, "google_client_id", ""),
                "client_secret": getattr(app_settings, "google_client_secret", ""),
            }
        elif provider == SSOProvider.AZURE_AD:
            sso_config = {
                "client_id": getattr(app_settings, "azure_client_id", ""),
                "client_secret": getattr(app_settings, "azure_client_secret", ""),
                "tenant_id": getattr(app_settings, "azure_tenant_id", "common"),
            }
        else:
            raise HTTPException(
                status_code=400,
                detail=f"SSO provider {provider.value} not configured",
            )

    if not sso_config.get("client_id"):
        raise HTTPException(
            status_code=400,
            detail=f"SSO provider {provider.value} not configured",
        )

    callback_uri = redirect_uri or f"{app_settings.api_base_url}/api/v1/auth/sso/callback"
    session_id = secrets.token_urlsafe(32)

    state_manager = get_state_manager()
    state, nonce = state_manager.create_state(
        session_id=session_id,
        redirect_uri=callback_uri,
        provider=provider.value,
        extra_data={"organization_slug": organization_slug} if organization_slug else None,
    )

    handler = get_sso_handler(provider, sso_config, callback_uri)
    login_url = await handler.get_login_url(state=state, redirect_uri=callback_uri, nonce=nonce)

    return {
        "url": login_url,
        "state": state,
        "session_id": session_id,
    }


@router.post("/sso/callback", response_model=LoginResponse)
async def sso_callback(
    request: SSOCallbackRequest,
    session: AsyncSession = Depends(get_session),
) -> LoginResponse:
    """
    Handle SSO callback from NextAuth.

    NextAuth handles the OAuth flow with Google/Microsoft and passes us
    the user info. We create/update the user in our database and return
    our own tokens.
    """
    # Validate required fields
    if not request.email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is required from SSO provider",
        )

    # Map NextAuth provider ID to our SSOProvider enum
    provider_map = {
        "google": SSOProvider.GOOGLE,
        "azure-ad": SSOProvider.AZURE_AD,
    }
    sso_provider = provider_map.get(request.provider)
    if not sso_provider:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported SSO provider: {request.provider}",
        )

    # Find or create user by email
    result = await session.execute(select(UserModel).where(UserModel.email == request.email))
    user_model = result.scalar_one_or_none()

    is_new_user = False
    if user_model:
        # Update existing user with SSO info
        user_model.sso_provider = sso_provider.value
        if request.name and not user_model.full_name:
            user_model.full_name = request.name
        if request.image:
            user_model.avatar_url = request.image
        user_model.email_verified = True  # SSO users are verified
        await session.commit()
        await session.refresh(user_model)
    else:
        # Create new user
        is_new_user = True
        user_model = UserModel(
            email=request.email,
            full_name=request.name or request.email.split("@")[0],
            sso_provider=sso_provider.value,
            email_verified=True,  # SSO users are verified
            avatar_url=request.image,
            # SSO users don't have a password
            password_hash="",
        )
        session.add(user_model)
        await session.commit()
        await session.refresh(user_model)

    # Check if user has any organization membership
    existing_membership = await session.execute(
        select(OrganizationMembershipModel).where(
            OrganizationMembershipModel.user_id == user_model.id
        )
    )
    membership = existing_membership.scalar_one_or_none()

    is_new_org = False

    # If no membership exists (new user OR existing user without org), create one
    if not membership:
        is_new_org = True
        # Create a default organization for the user
        org_name = f"{user_model.full_name}'s Organization"
        org_slug = user_model.email.split("@")[0].lower().replace(".", "-")

        # Check if slug already exists and make it unique
        slug_check = await session.execute(
            select(OrganizationModel).where(OrganizationModel.slug == org_slug)
        )
        if slug_check.scalar_one_or_none():
            import uuid

            org_slug = f"{org_slug}-{str(uuid.uuid4())[:8]}"

        org_model = OrganizationModel(
            name=org_name,
            slug=org_slug,
        )
        session.add(org_model)
        await session.commit()
        await session.refresh(org_model)

        # Create membership with owner role
        membership = OrganizationMembershipModel(
            user_id=user_model.id,
            organization_id=org_model.id,
            role="owner",
        )
        session.add(membership)
        await session.commit()
        await session.refresh(membership)

        logger.info(
            "sso_callback_created_org_and_membership",
            user_id=str(user_model.id),
            org_id=str(org_model.id),
            is_new_user=is_new_user,
        )

    # Get organization for token
    membership_result = await session.execute(
        select(OrganizationMembershipModel).where(
            OrganizationMembershipModel.user_id == user_model.id
        )
    )
    membership = membership_result.scalar_one_or_none()
    org_id = membership.organization_id if membership else None

    # Create tokens
    tokens = create_token_pair(user_model.id, org_id)

    # Get organization details for response
    organization = None
    if org_id:
        org_result = await session.execute(
            select(OrganizationModel).where(OrganizationModel.id == org_id)
        )
        org_model = org_result.scalar_one_or_none()
        if org_model:
            organization = {
                "id": str(org_model.id),
                "name": org_model.name,
                "slug": org_model.slug,
            }

    # TRACKING: Funnel Event - Signup & Org Created (SSO)
    if (is_new_user or is_new_org) and org_id:
        from jiraflow.analytics.events import FunnelEvent, track_funnel_event

        if is_new_user:
            await track_funnel_event(
                session,
                org_id,
                FunnelEvent.SIGNUP,
                user_id=user_model.id,
                metadata={
                    "sso_provider": sso_provider.value,
                    "email_domain": user_model.email.split("@")[1]
                }
            )

        if is_new_org:
            await track_funnel_event(
                session,
                org_id,
                FunnelEvent.ORG_CREATED,
                user_id=user_model.id,
                metadata={"source": "sso_auto_create"}
            )

    return LoginResponse(
        tokens=tokens,
        user={
            "id": str(user_model.id),
            "email": user_model.email,
            "full_name": user_model.full_name,
            "avatar_url": user_model.avatar_url,
        },
        organization=organization,
    )


@router.get("/me")
async def get_current_user(user: CurrentUser) -> dict[str, Any]:
    """
    Get current user profile.
    """
    return {
        "id": str(user.id),
        "email": user.email,
        "full_name": user.full_name,
        "email_verified": user.email_verified,
        "mfa_enabled": user.mfa_enabled,
        "sso_provider": user.sso_provider,
        "created_at": user.created_at.isoformat(),
    }


@router.post("/mfa/setup", response_model=MFASetupResponse)
async def setup_mfa(user: CurrentUser) -> MFASetupResponse:
    """
    Initialize MFA setup.

    Returns secret, QR code, and backup codes.
    """
    import urllib.parse

    import pyotp

    # Generate secret
    secret = pyotp.random_base32()

    # Generate TOTP URI for QR code
    totp = pyotp.TOTP(secret)
    uri = totp.provisioning_uri(user.email, issuer_name="JiraFlow")

    from jiraflow.auth.mfa import setup_mfa
    from jiraflow.core.database import db

    async with db.session() as session:
        secret, uri, backup_codes = await setup_mfa(session, user.id)
        await session.commit()

    return MFASetupResponse(
        secret=secret,
        qr_code_url=f"https://api.qrserver.com/v1/create-qr-code/?data={urllib.parse.quote(uri)}",
        backup_codes=backup_codes,
    )


@router.post("/mfa/verify")
async def verify_mfa(
    code: str,
    user: CurrentUser,
) -> dict[str, bool]:
    """
    Verify MFA code to complete setup.
    """
    from jiraflow.auth.mfa import verify_and_enable_mfa
    from jiraflow.core.database import db

    async with db.session() as session:
        try:
            verified = await verify_and_enable_mfa(session, user.id, code)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e),
            )
        if verified:
            await session.commit()
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid verification code",
            )

    return {"verified": True, "mfa_enabled": True}


@router.post("/password/change")
async def change_password(
    request: PasswordChangeRequest,
    user: CurrentUser,
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    """
    Change password for authenticated user.
    """
    is_valid, issues = validate_password_strength(request.new_password)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"message": "New password too weak", "issues": issues},
        )

    result = await session.execute(select(UserModel).where(UserModel.id == user.id))
    user_model = result.scalar_one_or_none()

    if not user_model or not user_model.password_hash:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password change not available for SSO users",
        )

    if not verify_password(request.current_password, user_model.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    user_model.password_hash = hash_password(request.new_password)
    await session.commit()

    return {"message": "Password changed successfully"}


@router.post("/password/reset/request")
async def request_password_reset(
    email: EmailStr,
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    """
    Request password reset email.
    """
    await check_auth_rate_limit(email, "password_reset", limit=3, window_seconds=300)

    from jiraflow.auth.password_reset import create_password_reset_token

    token = await create_password_reset_token(session, email)

    if token:
        pass

    return {"message": "If an account exists, a reset email will be sent"}


@router.post("/password/reset/confirm")
async def confirm_password_reset(
    token: str,
    new_password: str,
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    """
    Confirm password reset with token.
    """
    is_valid, issues = validate_password_strength(new_password)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"message": "Password too weak", "issues": issues},
        )

    from jiraflow.auth.password_reset import reset_password

    new_hash = hash_password(new_password)
    success = await reset_password(session, token, new_hash)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )

    await session.commit()

    return {"message": "Password reset successfully"}
