from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from jiraflow.auth.api_keys import create_api_key, list_api_keys, revoke_api_key
from jiraflow.auth.dependencies import AuthContext, get_auth_context
from jiraflow.core.database import get_session

router = APIRouter()


class CreateAPIKeyRequest(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    scopes: list[str] = Field(default_factory=list)
    expires_days: int | None = Field(default=None, ge=1, le=365)


class APIKeyResponse(BaseModel):
    id: UUID
    name: str
    scopes: list[str]
    created_at: datetime
    last_used_at: datetime | None
    expires_at: datetime | None
    revoked_at: datetime | None


class CreateAPIKeyResponse(BaseModel):
    api_key: APIKeyResponse
    key: str


@router.post("/api-keys", response_model=CreateAPIKeyResponse, status_code=status.HTTP_201_CREATED)
async def create_new_api_key(
    request: CreateAPIKeyRequest,
    ctx: Annotated[AuthContext, Depends(get_auth_context)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> CreateAPIKeyResponse:
    """Create a new API key for the current user."""
    if not ctx.org_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Organization context required",
        )

    api_key_model, plaintext_key = await create_api_key(
        session=session,
        user_id=ctx.user_id,
        organization_id=ctx.org_id,
        name=request.name,
        scopes=request.scopes,
        expires_days=request.expires_days,
    )

    await session.commit()

    return CreateAPIKeyResponse(
        api_key=APIKeyResponse(
            id=api_key_model.id,
            name=api_key_model.name,
            scopes=api_key_model.scopes,
            created_at=api_key_model.created_at,
            last_used_at=api_key_model.last_used_at,
            expires_at=api_key_model.expires_at,
            revoked_at=api_key_model.revoked_at,
        ),
        key=plaintext_key,
    )


@router.get("/api-keys", response_model=list[APIKeyResponse])
async def get_api_keys(
    ctx: Annotated[AuthContext, Depends(get_auth_context)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[APIKeyResponse]:
    """List all API keys for the current user."""
    api_keys = await list_api_keys(
        session=session,
        user_id=ctx.user_id,
        organization_id=ctx.org_id,
        include_revoked=False,
    )

    return [
        APIKeyResponse(
            id=key.id,
            name=key.name,
            scopes=key.scopes,
            created_at=key.created_at,
            last_used_at=key.last_used_at,
            expires_at=key.expires_at,
            revoked_at=key.revoked_at,
        )
        for key in api_keys
    ]


@router.delete("/api-keys/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_api_key(
    key_id: UUID,
    ctx: Annotated[AuthContext, Depends(get_auth_context)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    """Revoke an API key."""
    success = await revoke_api_key(
        session=session,
        key_id=key_id,
        user_id=ctx.user_id,
    )

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found",
        )

    await session.commit()
