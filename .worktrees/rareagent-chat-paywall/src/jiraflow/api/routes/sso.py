# SPDX-License-Identifier: MIT
"""
SSO & SCIM API Routes

Enterprise Single Sign-On and SCIM provisioning endpoints.
These endpoints require a TEAM or ENTERPRISE plan subscription.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from pydantic import BaseModel, Field

from jiraflow.billing.premium import PremiumFeature, RequirePremiumFeature
from jiraflow.security.sso import (
    JITProvisioningRule,
    OIDCConfig,
    SAMLConfig,
    SCIMOperation,
    SCIMPatchOperation,
    SSOConnection,
    SSOProtocol,
    SSOStatus,
    scim_provider,
    sso_manager,
)

router = APIRouter(prefix="/sso", tags=["sso"])
scim_router = APIRouter(prefix="/scim/v2", tags=["scim"])


# =============================================================================
# Request/Response Models
# =============================================================================


class SAMLConfigCreate(BaseModel):
    """SAML configuration create request."""

    idp_entity_id: str
    idp_sso_url: str
    idp_slo_url: str | None = None
    idp_certificate: str
    attribute_mapping: dict[str, str] = Field(default_factory=dict)


class OIDCConfigCreate(BaseModel):
    """OIDC configuration create request."""

    issuer: str
    authorization_endpoint: str
    token_endpoint: str
    userinfo_endpoint: str
    jwks_uri: str
    client_id: str
    client_secret: str
    scopes: list[str] = Field(default_factory=lambda: ["openid", "profile", "email"])


class SSOConnectionCreate(BaseModel):
    """SSO connection create request."""

    name: str
    protocol: str  # saml_2_0 or oidc
    email_domain: str
    allowed_domains: list[str] = Field(default_factory=list)
    jit_provisioning_enabled: bool = True
    default_role: str = "member"
    auto_assign_groups: list[str] = Field(default_factory=list)
    saml_config: SAMLConfigCreate | None = None
    oidc_config: OIDCConfigCreate | None = None


class JITRuleCreate(BaseModel):
    """JIT provisioning rule create request."""

    name: str
    priority: int = 0
    conditions: list[dict[str, Any]] = Field(default_factory=list)
    assign_roles: list[str] = Field(default_factory=list)
    assign_groups: list[str] = Field(default_factory=list)
    set_attributes: dict[str, Any] = Field(default_factory=dict)


class SCIMPatchRequest(BaseModel):
    """SCIM PATCH request."""

    schemas: list[str] = Field(
        default_factory=lambda: ["urn:ietf:params:scim:api:messages:2.0:PatchOp"]
    )
    Operations: list[dict[str, Any]]


# =============================================================================
# SSO Connection Management
# =============================================================================


@router.get("/connections")
async def list_connections(
    organization_id: str = Query(...),
    status: str | None = None,
    _premium: None = Depends(RequirePremiumFeature(PremiumFeature.SSO_ENABLED)),
) -> list[dict[str, Any]]:
    """List SSO connections for an organization. Requires TEAM plan or higher."""
    sso_status = SSOStatus(status) if status else None
    connections = sso_manager.list_connections(
        organization_id=organization_id,
        status=sso_status,
    )
    return [c.to_dict() for c in connections]


@router.post("/connections", status_code=status.HTTP_201_CREATED)
async def create_connection(
    data: SSOConnectionCreate,
    organization_id: str = Query(...),
    _premium: None = Depends(RequirePremiumFeature(PremiumFeature.SSO_ENABLED)),
) -> dict[str, Any]:
    """Create a new SSO connection. Requires TEAM plan or higher."""
    import uuid

    # Build configuration
    saml_config = None
    oidc_config = None

    if data.protocol == "saml_2_0" and data.saml_config:
        saml_config = SAMLConfig(
            idp_entity_id=data.saml_config.idp_entity_id,
            idp_sso_url=data.saml_config.idp_sso_url,
            idp_slo_url=data.saml_config.idp_slo_url,
            idp_certificate=data.saml_config.idp_certificate,
            attribute_mapping=data.saml_config.attribute_mapping,
        )
    elif data.protocol == "oidc" and data.oidc_config:
        oidc_config = OIDCConfig(
            issuer=data.oidc_config.issuer,
            authorization_endpoint=data.oidc_config.authorization_endpoint,
            token_endpoint=data.oidc_config.token_endpoint,
            userinfo_endpoint=data.oidc_config.userinfo_endpoint,
            jwks_uri=data.oidc_config.jwks_uri,
            client_id=data.oidc_config.client_id,
            client_secret=data.oidc_config.client_secret,
            scopes=data.oidc_config.scopes,
        )

    connection = SSOConnection(
        id=str(uuid.uuid4()),
        organization_id=organization_id,
        name=data.name,
        protocol=SSOProtocol(data.protocol),
        email_domain=data.email_domain,
        allowed_domains=data.allowed_domains,
        jit_provisioning_enabled=data.jit_provisioning_enabled,
        default_role=data.default_role,
        auto_assign_groups=data.auto_assign_groups,
        saml_config=saml_config,
        oidc_config=oidc_config,
    )

    sso_manager.register_connection(connection)

    return connection.to_dict()


@router.get("/connections/{connection_id}")
async def get_connection(
    connection_id: str,
    _premium: None = Depends(RequirePremiumFeature(PremiumFeature.SSO_ENABLED)),
) -> dict[str, Any]:
    """Get SSO connection by ID. Requires TEAM plan or higher."""
    connection = sso_manager.get_connection(connection_id)
    if not connection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Connection not found",
        )
    return connection.to_dict()


@router.delete(
    "/connections/{connection_id}", status_code=status.HTTP_204_NO_CONTENT, response_model=None
)
async def delete_connection(
    connection_id: str,
    _premium: None = Depends(RequirePremiumFeature(PremiumFeature.SSO_ENABLED)),
):
    """Delete SSO connection. Requires TEAM plan or higher."""
    connection = sso_manager.get_connection(connection_id)
    if not connection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Connection not found",
        )
    # Remove from manager
    sso_manager._connections.pop(connection_id, None)


# =============================================================================
# SSO Authentication Flows
# =============================================================================


@router.get("/auth/{connection_id}/login")
async def initiate_sso_login(
    connection_id: str,
    redirect_url: str = Query(""),
    _premium: None = Depends(RequirePremiumFeature(PremiumFeature.SSO_ENABLED)),
) -> dict[str, Any]:
    """Initiate SSO login flow. Requires TEAM plan or higher."""
    connection = sso_manager.get_connection(connection_id)
    if not connection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Connection not found",
        )

    if connection.protocol == SSOProtocol.SAML_2_0:
        result = sso_manager.create_saml_auth_request(connection_id, redirect_url)
        if result[0] is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result[1],
            )
        return {"redirect_url": result[0], "state": result[1].state}

    elif connection.protocol == SSOProtocol.OIDC:
        result = sso_manager.create_oidc_auth_request(connection_id, redirect_url)
        if result[0] is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result[1],
            )
        return {"redirect_url": result[0], "state": result[1].state}

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"Unsupported protocol: {connection.protocol}",
    )


@router.post("/auth/saml/callback")
async def saml_callback(
    request: Request,
) -> dict[str, Any]:
    """Handle SAML assertion callback."""
    form = await request.form()
    saml_response = form.get("SAMLResponse", "")
    relay_state = form.get("RelayState", "")

    if not saml_response:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing SAMLResponse",
        )

    result = sso_manager.process_saml_response(str(saml_response), str(relay_state))

    if not result.success:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=result.error_description or result.error,
        )

    return {
        "success": True,
        "user_id": result.user_id,
        "email": result.email,
        "attributes": result.attributes,
        "provisioned": result.provisioned,
    }


@router.get("/auth/oidc/callback")
async def oidc_callback(
    code: str = Query(...),
    state: str = Query(...),
) -> dict[str, Any]:
    """Handle OIDC authorization code callback."""
    result = await sso_manager.process_oidc_callback(code, state)

    if not result.success:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=result.error_description or result.error,
        )

    return {
        "success": True,
        "user_id": result.user_id,
        "email": result.email,
        "attributes": result.attributes,
        "provisioned": result.provisioned,
    }


# =============================================================================
# JIT Provisioning Rules
# =============================================================================


@router.get("/connections/{connection_id}/jit-rules")
async def list_jit_rules(connection_id: str) -> list[dict[str, Any]]:
    """List JIT provisioning rules for a connection."""
    rules = sso_manager._jit_rules.get(connection_id, [])
    return [
        {
            "id": r.id,
            "name": r.name,
            "priority": r.priority,
            "enabled": r.enabled,
            "conditions": r.conditions,
            "assign_roles": r.assign_roles,
            "assign_groups": r.assign_groups,
        }
        for r in rules
    ]


@router.post("/connections/{connection_id}/jit-rules", status_code=status.HTTP_201_CREATED)
async def create_jit_rule(
    connection_id: str,
    data: JITRuleCreate,
) -> dict[str, Any]:
    """Create a JIT provisioning rule."""
    import uuid

    rule = JITProvisioningRule(
        id=str(uuid.uuid4()),
        connection_id=connection_id,
        name=data.name,
        priority=data.priority,
        conditions=data.conditions,
        assign_roles=data.assign_roles,
        assign_groups=data.assign_groups,
        set_attributes=data.set_attributes,
    )

    sso_manager.add_jit_rule(rule)

    return {
        "id": rule.id,
        "name": rule.name,
        "priority": rule.priority,
    }


# =============================================================================
# SCIM 2.0 Endpoints
# =============================================================================


def verify_scim_auth(authorization: str = Header(...)) -> str:
    """Verify SCIM bearer token."""
    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header",
        )
    token = authorization[7:]
    # In production, validate token against stored tokens
    return token


@scim_router.get("/Users")
async def scim_list_users(
    filter: str | None = Query(None),
    startIndex: int = Query(1),
    count: int = Query(100),
    _auth: str = Depends(verify_scim_auth),
) -> dict[str, Any]:
    """SCIM list users endpoint."""
    return scim_provider.list_users(
        filter_expr=filter,
        start_index=startIndex,
        count=count,
    )


@scim_router.post("/Users", status_code=status.HTTP_201_CREATED)
async def scim_create_user(
    request: Request,
    _auth: str = Depends(verify_scim_auth),
) -> dict[str, Any]:
    """SCIM create user endpoint."""
    data = await request.json()
    user = scim_provider.create_user(data)
    return user.to_scim()


@scim_router.get("/Users/{user_id}")
async def scim_get_user(
    user_id: str,
    _auth: str = Depends(verify_scim_auth),
) -> dict[str, Any]:
    """SCIM get user endpoint."""
    user = scim_provider.get_user(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return user.to_scim()


@scim_router.put("/Users/{user_id}")
async def scim_replace_user(
    user_id: str,
    request: Request,
    _auth: str = Depends(verify_scim_auth),
) -> dict[str, Any]:
    """SCIM replace user endpoint."""
    data = await request.json()
    user = scim_provider.update_user(user_id, data)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return user.to_scim()


@scim_router.patch("/Users/{user_id}")
async def scim_patch_user(
    user_id: str,
    data: SCIMPatchRequest,
    _auth: str = Depends(verify_scim_auth),
) -> dict[str, Any]:
    """SCIM patch user endpoint."""
    operations = [
        SCIMPatchOperation(
            op=SCIMOperation(op["op"]),
            path=op.get("path", ""),
            value=op.get("value"),
        )
        for op in data.Operations
    ]

    user = scim_provider.patch_user(user_id, operations)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return user.to_scim()


@scim_router.delete("/Users/{user_id}", status_code=status.HTTP_204_NO_CONTENT, response_model=None)
async def scim_delete_user(
    user_id: str,
    _auth: str = Depends(verify_scim_auth),
):
    """SCIM delete user endpoint."""
    if not scim_provider.delete_user(user_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )


@scim_router.get("/Groups")
async def scim_list_groups(
    filter: str | None = Query(None),
    startIndex: int = Query(1),
    count: int = Query(100),
    _auth: str = Depends(verify_scim_auth),
) -> dict[str, Any]:
    """SCIM list groups endpoint."""
    return scim_provider.list_groups(
        filter_expr=filter,
        start_index=startIndex,
        count=count,
    )


@scim_router.post("/Groups", status_code=status.HTTP_201_CREATED)
async def scim_create_group(
    request: Request,
    _auth: str = Depends(verify_scim_auth),
) -> dict[str, Any]:
    """SCIM create group endpoint."""
    data = await request.json()
    group = scim_provider.create_group(data)
    return group.to_scim()


@scim_router.get("/Groups/{group_id}")
async def scim_get_group(
    group_id: str,
    _auth: str = Depends(verify_scim_auth),
) -> dict[str, Any]:
    """SCIM get group endpoint."""
    group = scim_provider.get_group(group_id)
    if not group:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Group not found",
        )
    return group.to_scim()


@scim_router.patch("/Groups/{group_id}")
async def scim_patch_group(
    group_id: str,
    data: SCIMPatchRequest,
    _auth: str = Depends(verify_scim_auth),
) -> dict[str, Any]:
    """SCIM patch group endpoint."""
    operations = [
        SCIMPatchOperation(
            op=SCIMOperation(op["op"]),
            path=op.get("path", ""),
            value=op.get("value"),
        )
        for op in data.Operations
    ]

    group = scim_provider.patch_group(group_id, operations)
    if not group:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Group not found",
        )
    return group.to_scim()


@scim_router.delete(
    "/Groups/{group_id}", status_code=status.HTTP_204_NO_CONTENT, response_model=None
)
async def scim_delete_group(
    group_id: str,
    _auth: str = Depends(verify_scim_auth),
):
    """SCIM delete group endpoint."""
    if not scim_provider.delete_group(group_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Group not found",
        )


# SCIM Service Provider Config
@scim_router.get("/ServiceProviderConfig")
async def scim_service_provider_config() -> dict[str, Any]:
    """SCIM service provider configuration."""
    return {
        "schemas": ["urn:ietf:params:scim:schemas:core:2.0:ServiceProviderConfig"],
        "documentationUri": "https://docs.jiraflow.io/scim",
        "patch": {"supported": True},
        "bulk": {"supported": False, "maxOperations": 0, "maxPayloadSize": 0},
        "filter": {"supported": True, "maxResults": 200},
        "changePassword": {"supported": False},
        "sort": {"supported": False},
        "etag": {"supported": False},
        "authenticationSchemes": [
            {
                "type": "oauthbearertoken",
                "name": "OAuth Bearer Token",
                "description": "Authentication using OAuth Bearer Token",
            }
        ],
    }


@scim_router.get("/ResourceTypes")
async def scim_resource_types() -> dict[str, Any]:
    """SCIM resource types."""
    return {
        "schemas": ["urn:ietf:params:scim:api:messages:2.0:ListResponse"],
        "totalResults": 2,
        "Resources": [
            {
                "schemas": ["urn:ietf:params:scim:schemas:core:2.0:ResourceType"],
                "id": "User",
                "name": "User",
                "endpoint": "/Users",
                "schema": "urn:ietf:params:scim:schemas:core:2.0:User",
            },
            {
                "schemas": ["urn:ietf:params:scim:schemas:core:2.0:ResourceType"],
                "id": "Group",
                "name": "Group",
                "endpoint": "/Groups",
                "schema": "urn:ietf:params:scim:schemas:core:2.0:Group",
            },
        ],
    }


@scim_router.get("/Schemas")
async def scim_schemas() -> dict[str, Any]:
    """SCIM schemas."""
    return {
        "schemas": ["urn:ietf:params:scim:api:messages:2.0:ListResponse"],
        "totalResults": 2,
        "Resources": [
            {
                "id": "urn:ietf:params:scim:schemas:core:2.0:User",
                "name": "User",
                "description": "User Account",
            },
            {
                "id": "urn:ietf:params:scim:schemas:core:2.0:Group",
                "name": "Group",
                "description": "Group",
            },
        ],
    }
