"""
Outreach Module API

Handles outbound sales / lifecycle outreach campaigns using SendGrid/Resend.
"""

import os
from datetime import UTC, datetime
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, status
from pydantic import BaseModel, EmailStr

from jiraflow.auth.dependencies import AuthContext, require_permission
from jiraflow.auth.models import Permission
from jiraflow.core.config import settings
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/outreach", tags=["Outreach"])


class OutreachRequest(BaseModel):
    """Payload to trigger an outreach email."""
    to_email: EmailStr
    template_id: str
    variables: dict[str, Any] = {}
    campaign_name: Optional[str] = "default_campaign"

class OutreachResponse(BaseModel):
    """Response from an outreach trigger."""
    status: str
    message_id: Optional[str] = None
    timestamp: datetime


async def send_email_task(request: OutreachRequest):
    """
    Background task to actually send the email.
    TODO: Wire this with SendGrid/Resend Python SDK once credentials are provided in settings.
    """
    logger.info(f"Triggered outreach '{request.template_id}' to {request.to_email} (Campaign: {request.campaign_name})")
    # if settings.email_provider == "sendgrid":
    #    ...
    # elif settings.email_provider == "resend":
    #    ...
    pass


@router.post(
    "/send",
    response_model=OutreachResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Trigger an outreach email"
)
async def trigger_outreach(
    request: OutreachRequest,
    background_tasks: BackgroundTasks,
    auth: AuthContext = Depends(require_permission(Permission.WRITE_REPORTS)) # Using a placeholder permission
):
    """
    Queue an outreach email. Uses background task to avoid blocking the API response.
    """
    # 1. Validate template exists (placeholder)
    valid_templates = ["welcome", "campaign_1", "feedback"]
    if request.template_id not in valid_templates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid template_id. Must be one of {valid_templates}"
        )

    # 2. Queue the task
    background_tasks.add_task(send_email_task, request)

    return OutreachResponse(
        status="queued",
        timestamp=datetime.now(UTC)
    )
