"""
FastAPI Authentication Dependencies
Provides injectable auth for API endpoints.
"""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID

import structlog
from fastapi import Depends, Header, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from jiraflow.auth.jwt import TokenPayload, verify_token
from jiraflow.auth.models import Organization, Permission, User
from jiraflow.core.database import get_session

logger = structlog.get_logger()

# Security scheme for OpenAPI docs
security = HTTPBearer(auto_error=False)


class AuthContext:
    """
    Authentication context for the current request.

    Contains user, organization, and permissions.
    """

    def __init__(
        self,
        user: User,
        organization: Organization | None = None,
        token: TokenPayload | None = None,
        scopes: set[Permission] | None = None,
    ):
        self.user = user
        self.organization = organization
        self.token = token
        self.scopes = scopes or set()

    @property
    def user_id(self) -> UUID:
        """Get the current user's ID."""
        return self.user.id

    @property
    def org_id(self) -> UUID | None:
        """Get the current organization ID from token."""
        if self.token and self.token.org_id:
            return UUID(self.token.org_id)
        if self.organization:
            return self.organization.id
        return None

    def has_permission(self, permission: Permission) -> bool:
        """Check if context has a specific permission."""
        return permission in self.scopes

    def require_permission(self, permission: Permission) -> None:
        """Raise exception if permission is missing."""
        if not self.has_permission(permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission required: {permission.value}",
            )


async def get_token_payload(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
    session: AsyncSession | None = Depends(get_session),
) -> TokenPayload:
    """
    Extract and verify JWT or API key from request.

    Supports:
    - Bearer token in Authorization header
    - API key in X-API-Key header
    """
    if x_api_key:
        if not session:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Database session required for API key validation",
            )

        from jiraflow.auth.api_keys import validate_api_key

        result = await validate_api_key(session, x_api_key)
        if not result:
            logger.warning("api_key_validation_failed", key_prefix=x_api_key[:8])
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired API key",
                headers={"WWW-Authenticate": "X-API-Key"},
            )

        user, api_key = result

        logger.info(
            "api_key_authentication_successful",
            user_id=str(user.id),
            api_key_id=str(api_key.id),
            key_name=api_key.name,
        )

        return TokenPayload(
            sub=str(user.id),
            org_id=str(api_key.organization_id),
            scopes=api_key.scopes,
            exp=datetime.now(UTC) + timedelta(hours=1),
        )

    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = verify_token(credentials.credentials, token_type="access")
        return payload
    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {e}",
            headers={"WWW-Authenticate": "Bearer"},
        ) from e


async def get_current_user(
    token: Annotated[TokenPayload, Depends(get_token_payload)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> User:
    """
    Get the current authenticated user from the database.
    """
    from sqlalchemy import select

    from jiraflow.core.models import UserModel

    user_id = UUID(token.sub)

    stmt = select(UserModel).where(UserModel.id == user_id)
    result = await session.execute(stmt)
    user_model = result.scalars().first()

    if not user_model:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    if not user_model.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled",
        )

    # Convert UserModel to User Pydantic model
    return User(
        id=user_model.id,
        email=user_model.email,
        email_verified=user_model.email_verified,
        full_name=user_model.full_name or "",
        avatar_url=user_model.avatar_url,
        timezone=user_model.timezone,
        is_active=user_model.is_active,
        is_superuser=user_model.is_superuser,
        created_at=user_model.created_at,
        updated_at=user_model.updated_at,
    )


async def get_current_active_user(
    user: Annotated[User, Depends(get_current_user)],
) -> User:
    """Get current user and verify they're active."""
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled",
        )
    return user


async def get_current_superuser(
    user: Annotated[User, Depends(get_current_active_user)],
) -> User:
    """Get current user and verify they're a superuser."""
    if not user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Superuser access required",
        )
    return user


async def get_auth_context(
    request: Request,
    token: Annotated[TokenPayload, Depends(get_token_payload)],
    user: Annotated[User, Depends(get_current_active_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AuthContext:
    """
    Get full authentication context with org and permissions.
    """
    from sqlalchemy import select

    from jiraflow.auth.models import ROLE_PERMISSIONS, UserRole
    from jiraflow.core.models import OrganizationMembershipModel, OrganizationModel

    organization = None
    scopes: set[Permission] = set()

    if token.org_id:
        try:
            org_id = UUID(token.org_id)
        except (ValueError, AttributeError) as e:
            logger.warning(
                "get_auth_context_invalid_org_id",
                org_id=token.org_id,
                error=str(e),
            )
            # Invalid org_id format, proceed with no organization
            org_id = None

        if org_id:
            try:
                # Fetch organization from database
                org_stmt = select(OrganizationModel).where(OrganizationModel.id == org_id)
                org_result = await session.execute(org_stmt)
                org_model = org_result.scalars().first()

                if org_model:
                    organization = Organization(
                        id=org_model.id,
                        name=org_model.name,
                        slug=org_model.slug,
                    )
                else:
                    logger.warning(
                        "get_auth_context_org_not_found",
                        org_id=str(org_id),
                        user_id=str(user.id),
                    )
            except Exception as e:
                logger.error(
                    "get_auth_context_org_query_failed",
                    org_id=str(org_id),
                    error=str(e),
                    exc_info=True,
                )
                # Continue with no organization on DB error

            # Get user's membership and calculate permissions
            if organization:
                try:
                    membership_stmt = select(OrganizationMembershipModel).where(
                        OrganizationMembershipModel.user_id == user.id,
                        OrganizationMembershipModel.organization_id == org_id,
                    )
                    membership_result = await session.execute(membership_stmt)
                    membership = membership_result.scalars().first()

                    if membership:
                        try:
                            role = UserRole(membership.role)
                            scopes = ROLE_PERMISSIONS.get(role, set()).copy()
                            logger.info(
                                "get_auth_context_permissions_loaded",
                                user_id=str(user.id),
                                org_id=str(org_id),
                                role=role.value,
                                permission_count=len(scopes),
                            )
                        except ValueError:
                            logger.warning(
                                "get_auth_context_unknown_role",
                                user_id=str(user.id),
                                org_id=str(org_id),
                                role=membership.role,
                            )
                    else:
                        logger.warning(
                            "get_auth_context_no_membership",
                            user_id=str(user.id),
                            org_id=str(org_id),
                        )
                except Exception as e:
                    logger.error(
                        "get_auth_context_membership_query_failed",
                        user_id=str(user.id),
                        org_id=str(org_id),
                        error=str(e),
                        exc_info=True,
                    )
                    # Continue with no permissions on DB error

    # Also add any scopes from the token itself
    for scope in token.scopes:
        try:
            scopes.add(Permission(scope))
        except ValueError:
            pass  # Ignore invalid scopes

    return AuthContext(
        user=user,
        organization=organization,
        token=token,
        scopes=scopes,
    )


def require_permission(permission: Permission) -> Callable:
    """
    Dependency factory that requires a specific permission.

    Usage:
        @router.post("/tickets/{id}/dispatch")
        async def dispatch_ticket(
            ctx: AuthContext = Depends(require_permission(Permission.TICKET_DISPATCH))
        ):
            ...
    """

    async def permission_checker(
        ctx: Annotated[AuthContext, Depends(get_auth_context)],
    ) -> AuthContext:
        ctx.require_permission(permission)
        return ctx

    return permission_checker


def require_any_permission(*permissions: Permission) -> Callable:
    """
    Dependency factory that requires any one of the given permissions.
    """

    async def permission_checker(
        ctx: Annotated[AuthContext, Depends(get_auth_context)],
    ) -> AuthContext:
        if not any(ctx.has_permission(p) for p in permissions):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"One of these permissions required: {[p.value for p in permissions]}",
            )
        return ctx

    return permission_checker


def require_all_permissions(*permissions: Permission) -> Callable:
    """
    Dependency factory that requires all of the given permissions.
    """

    async def permission_checker(
        ctx: Annotated[AuthContext, Depends(get_auth_context)],
    ) -> AuthContext:
        missing = [p for p in permissions if not ctx.has_permission(p)]
        if missing:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required permissions: {[p.value for p in missing]}",
            )
        return ctx

    return permission_checker


# Type aliases for common dependencies
CurrentUser = Annotated[User, Depends(get_current_active_user)]
SuperUser = Annotated[User, Depends(get_current_superuser)]
Auth = Annotated[AuthContext, Depends(get_auth_context)]
