"""Promotions Router."""

from typing import Any
from uuid import UUID

import structlog
from fastapi import APIRouter, Body, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from jiraflow.auth.dependencies import AuthContext, require_permission
from jiraflow.auth.models import Permission
from jiraflow.billing.models import PLANS, PlanType
from jiraflow.billing.promotions import get_promotion_service
from jiraflow.core.database import get_session

logger = structlog.get_logger()
router = APIRouter()


class RedeemRequest(BaseModel):
    code: str


@router.post("/redeem")
async def redeem_promotion(
    request: RedeemRequest = Body(...),
    ctx: AuthContext = Depends(require_permission(Permission.BILLING_MANAGE)),
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    """Redeem a promotion code."""
    org = ctx.organization
    code = request.code.upper().strip()
    
    # Identify current plan type
    current_plan_type = PlanType(org.plan) if org.plan else PlanType.FREE

    service = get_promotion_service(session)
    
    # Attempt redemption
    result = await service.redeem_code(
        code=code,
        organization_id=org.id,
        plan_type=current_plan_type,
        user_id=ctx.user.id
    )

    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)

    if not result.promotion:
        raise HTTPException(status_code=500, detail="Promotion redemption failed unexpectedly")

    promotion = result.promotion
    updates: dict[str, Any] = {}

    # Apply side effects based on promotion type
    # For now, we update the organization settings or plan if needed
    # In a real system, we might update Stripe subscription here
    
    if promotion.discount_type == "trial_extension":
         # Logic to extend trial
         updates["trial_extended"] = True
         # This would need to update the organization's trial_ends_at field
         # org.trial_ends_at = ... (requires db update)
    
    # Log the successful redemption details for the response
    response_data = {
        "success": True,
        "code": code,
        "message": f"Promotion '{promotion.name}' redeemed successfully.",
        "discount_type": promotion.discount_type,
        "discount_value": promotion.discount_value,
        "final_price": result.final_price,
        "updates": updates
    }

    return response_data
