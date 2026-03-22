"""
Webhook Endpoints
Handle incoming webhooks from Jira, GitHub, GitLab, and Stripe.
"""

# TODO: REFACTORING OPPORTUNITY (1356 lines - too large!)
# This file should be split by webhook source:
# 1. webhooks/jira_webhook.py (Jira-specific handlers)
# 2. webhooks/github_webhook.py (GitHub-specific handlers)
# 3. webhooks/gitlab_webhook.py (GitLab-specific handlers)
# 4. webhooks/stripe_webhook.py (Billing webhook handlers)
# 5. api/routes/webhooks.py (minimal router registration)
#
# Benefits:
# - Easier to test each integration independently
# - Clearer ownership of webhook logic
# - Reduces merge conflicts when working on different integrations
# - Better error isolation (Jira issue doesn't break GitHub webhooks)
#
# See: codebase-improvements/2026-02-08-20-JiraFlow.md for details

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from jiraflow.billing.service import BillingService
from jiraflow.core.database import get_session
from jiraflow.core.models import JiraIntegrationModel, TicketModel
from jiraflow.integrations.github import GitHubWebhookHandler
from jiraflow.integrations.jira import JiraWebhookHandler
from jiraflow.integrations.notifications import NotificationMessage, NotificationPriority
from jiraflow.integrations.slack_notifications import send_slack_notification

router = APIRouter()
logger = structlog.get_logger()


def parse_iso_datetime(dt_str: str | None) -> datetime | None:
    if not dt_str:
        return None
    return datetime.fromisoformat(dt_str.replace("Z", "+00:00"))


async def _validate_jira_webhook_request(
    request: Request,
    body: bytes,
    webhook_identifier: str | None,
) -> dict[str, Any]:
    handler = JiraWebhookHandler()

    signature = request.headers.get("X-Hub-Signature-256", "")
    try:
        if not handler.verify_signature(body, signature):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid webhook signature",
            )
    except ValueError as e:
        logger.error("jira_webhook_secret_not_configured", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Webhook endpoint not properly configured",
        )

    if webhook_identifier:
        from jiraflow.core.cache import cache

        dedup_key = f"webhook:jira:identifier:{webhook_identifier}"
        is_duplicate = await cache.get(dedup_key)

        if is_duplicate:
            return {"is_duplicate": True}

        await cache.set(dedup_key, True, ttl=86400)

    return {"is_duplicate": False, "handler": handler}


async def _get_jira_org_and_integration(
    session: AsyncSession,
    organization_id: str | None,
    issue_key: str,
) -> tuple[UUID | None, JiraIntegrationModel | None]:
    if not organization_id:
        logger.warning("jira_webhook_no_org_id", issue_key=issue_key)
        return None, None

    org_id = UUID(organization_id)

    result = await session.execute(
        select(JiraIntegrationModel).where(JiraIntegrationModel.organization_id == org_id)
    )
    integration = result.scalar_one_or_none()

    if not integration:
        logger.warning(
            "jira_webhook_no_integration",
            organization_id=str(org_id),
            issue_key=issue_key,
        )

    return org_id, integration


async def _handle_jira_issue_created(
    session: AsyncSession,
    org_id: UUID,
    issue_data: dict[str, Any],
    fields: dict[str, Any],
) -> dict[str, Any]:
    existing_result = await session.execute(
        select(TicketModel).where(
            TicketModel.organization_id == org_id,
            TicketModel.jira_key == issue_data.get("key"),
        )
    )
    existing_ticket = existing_result.scalar_one_or_none()

    if existing_ticket:
        logger.info(
            "jira_issue_already_exists",
            ticket_id=str(existing_ticket.id),
            jira_key=existing_ticket.jira_key,
        )
        return {"status": "success", "ticket_id": str(existing_ticket.id), "duplicate": True}

    ticket = TicketModel(
        organization_id=org_id,
        jira_key=issue_data.get("key"),
        jira_id=issue_data.get("id"),
        project_key=fields.get("project", {}).get("key", ""),
        summary=fields.get("summary", ""),
        description=fields.get("description", ""),
        issue_type=fields.get("issuetype", {}).get("name", "Task"),
        status=fields.get("status", {}).get("name", "Open"),
        priority=fields.get("priority", {}).get("name") if fields.get("priority") else "Medium",
        jira_created_at=parse_iso_datetime(fields.get("created")),
        jira_updated_at=parse_iso_datetime(fields.get("updated")),
    )

    session.add(ticket)
    await session.commit()
    await session.refresh(ticket)

    logger.info(
        "jira_issue_created",
        ticket_id=str(ticket.id),
        jira_key=ticket.jira_key,
        organization_id=str(org_id),
    )

    from jiraflow.worker.queue import get_pool

    try:
        pool = await get_pool()
        await pool.enqueue_job("process_ticket_created", ticket_id=str(ticket.id))
        logger.info("triage_task_queued", ticket_id=str(ticket.id), jira_key=ticket.jira_key)
    except Exception as e:
        logger.error("triage_queue_failed", ticket_id=str(ticket.id), error=str(e))

    return {"status": "success", "ticket_id": str(ticket.id)}


async def _handle_jira_other_event(
    handler: JiraWebhookHandler,
    event: dict[str, Any],
    organization_id: str | None,
    issue_key: str,
) -> dict[str, Any]:
    """Handle Jira events that aren't issue_created/issue_updated."""
    if not handler.should_process(event):
        logger.info("jira_webhook_skipped", reason="not_processable")
        return {"status": "skipped"}

    if not organization_id:
        logger.warning("jira_webhook_missing_org_id", issue_key=issue_key)
        return {"status": "skipped_no_org_id"}

    from jiraflow.worker.queue import get_pool

    try:
        pool = await get_pool()
        await pool.enqueue_job(
            "process_ticket",
            ticket_id=issue_key,
            organization_id=UUID(organization_id),
            action="analyze",
            auto_dispatch=True,
        )

        logger.info(
            "jira_webhook_queued",
            event_type=event.get("event_type"),
            issue_key=issue_key,
        )
        return {"status": "queued"}
    except Exception as e:
        logger.error("webhook_queue_failed", error=str(e))
        return {"status": "error"}


async def _handle_jira_issue_updated(
    session: AsyncSession,
    org_id: UUID,
    issue_data: dict[str, Any],
    fields: dict[str, Any],
) -> dict[str, Any]:
    ticket_result = await session.execute(
        select(TicketModel).where(
            TicketModel.organization_id == org_id,
            TicketModel.jira_key == issue_data.get("key"),
        )
    )
    ticket = ticket_result.scalar_one_or_none()

    if not ticket:
        logger.info(
            "jira_issue_not_found_for_update",
            jira_key=issue_data.get("key"),
            organization_id=str(org_id),
        )
        return {"status": "ignored", "reason": "ticket_not_found"}

    ticket.summary = fields.get("summary", ticket.summary)
    ticket.description = fields.get("description", ticket.description)
    ticket.status = fields.get("status", {}).get("name", ticket.status)
    ticket.priority = (
        fields.get("priority", {}).get("name") if fields.get("priority") else ticket.priority
    )
    ticket.issue_type = fields.get("issuetype", {}).get("name", ticket.issue_type)
    ticket.jira_updated_at = parse_iso_datetime(fields.get("updated"))

    await session.commit()
    await session.refresh(ticket)

    logger.info(
        "jira_issue_updated",
        ticket_id=str(ticket.id),
        jira_key=ticket.jira_key,
        organization_id=str(org_id),
    )

    return {"status": "success", "ticket_id": str(ticket.id)}


# Jira Webhooks


@router.post("/jira")
async def handle_jira_webhook(
    request: Request,
    session: AsyncSession = Depends(get_session),
    organization_id: str | None = None,
    x_atlassian_webhook_identifier: str | None = Header(default=None),
) -> dict[str, Any]:
    """
    Handle Jira webhook events.
    pass ?organization_id=... in the webhook URL.

    Security:
    - Requires X-Hub-Signature-256 header for HMAC-SHA256 verification
    - Fails closed if webhook secret not configured
    - Replay protection via X-Atlassian-Webhook-Identifier deduplication (24h TTL)
    - Request size limit: 1MB (prevents DoS)
    - Content-Type validation: application/json required
    """
    content_type = request.headers.get("content-type", "")
    if not content_type.startswith("application/json"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Content-Type must be application/json",
        )

    body = await request.body()

    if len(body) > 1_048_576:
        logger.warning(
            "jira_webhook_payload_too_large",
            size=len(body),
            webhook_identifier=x_atlassian_webhook_identifier,
        )
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Webhook payload exceeds 1MB limit",
        )

    payload = await request.json()

    logger.info(
        "jira_webhook_received",
        webhook_event=payload.get("webhookEvent"),
        issue_key=payload.get("issue", {}).get("key"),
        organization_id=organization_id,
        webhook_identifier=x_atlassian_webhook_identifier,
        payload_size=len(body),
    )

    validation = await _validate_jira_webhook_request(request, body, x_atlassian_webhook_identifier)
    if validation.get("is_duplicate"):
        logger.info(
            "jira_webhook_duplicate",
            webhook_identifier=x_atlassian_webhook_identifier,
            webhook_event=payload.get("webhookEvent"),
        )
        return {"status": "duplicate", "webhook_identifier": x_atlassian_webhook_identifier}

    handler = validation.get("handler") or JiraWebhookHandler()
    event = handler.parse_event(payload)
    event_type = event.get("event_type")

    issue_data = payload.get("issue", {})
    fields = issue_data.get("fields", {})
    issue_key = issue_data.get("key", "")

    if event_type in ("jira:issue_created", "jira:issue_updated"):
        org_id, integration = await _get_jira_org_and_integration(
            session, organization_id, issue_key
        )

        if not org_id:
            return {"status": "ignored", "reason": "no_organization_id"}
        if not integration:
            return {"status": "ignored", "reason": "no_integration"}

        if event_type == "jira:issue_created":
            return await _handle_jira_issue_created(session, org_id, issue_data, fields)
        return await _handle_jira_issue_updated(session, org_id, issue_data, fields)

    return await _handle_jira_other_event(handler, event, organization_id, issue_key)


# GitHub Webhooks


async def _validate_github_webhook_request(
    request: Request,
    body: bytes,
    x_hub_signature_256: str,
    x_github_delivery: str | None,
) -> dict[str, Any]:
    """Validate GitHub webhook signature and check for duplicates."""
    handler = GitHubWebhookHandler()

    try:
        if not handler.verify_signature(body, x_hub_signature_256):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid webhook signature",
            )
    except ValueError as e:
        logger.error("github_webhook_secret_not_configured", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Webhook endpoint not properly configured",
        )

    if x_github_delivery:
        from jiraflow.core.cache import cache

        dedup_key = f"webhook:github:delivery:{x_github_delivery}"
        is_duplicate = await cache.get(dedup_key)

        if is_duplicate:
            return {"is_duplicate": True, "delivery_id": x_github_delivery}

        await cache.set(dedup_key, True, ttl=86400)

    return {"is_duplicate": False, "handler": handler}


async def _get_github_org_from_installation(
    session: AsyncSession,
    installation_id: int,
) -> UUID | None:
    from jiraflow.core.models import GitHubIntegrationModel

    result = await session.execute(
        select(GitHubIntegrationModel).where(
            GitHubIntegrationModel.installation_id == installation_id,
            GitHubIntegrationModel.is_active,
        )
    )
    integration = result.scalar_one_or_none()
    if integration:
        return UUID(str(integration.organization_id))
    return None


async def _handle_github_installation(
    payload: dict[str, Any],
    x_github_delivery: str | None,
) -> None:
    """Handle GitHub App installation events."""
    action = payload.get("action")
    installation = payload.get("installation", {})

    try:
        from jiraflow.worker.queue import get_pool

        pool = await get_pool()
        await pool.enqueue_job(
            "process_github_installation",
            action=action,
            installation_id=installation.get("id"),
            account_login=installation.get("account", {}).get("login"),
            delivery_id=x_github_delivery,
        )

        logger.info(
            "github_installation_queued",
            action=action,
            installation_id=installation.get("id"),
            delivery_id=x_github_delivery,
        )
    except Exception as e:
        logger.error(
            "github_installation_queue_failed",
            action=action,
            error=str(e),
            exc_info=True,
        )


async def _handle_github_pull_request(
    session: AsyncSession,
    org_id: UUID | None,
    payload: dict[str, Any],
    x_github_delivery: str | None,
) -> None:
    """Handle GitHub pull request events (specifically merged PRs)."""
    action = payload.get("action")
    pr = payload.get("pull_request", {})

    if action == "closed" and pr.get("merged"):
        try:
            from jiraflow.worker.queue import get_pool

            pool = await get_pool()
            await pool.enqueue_job(
                "process_github_pr_merged",
                pr_number=pr.get("number"),
                repository_full_name=payload.get("repository", {}).get("full_name"),
                delivery_id=x_github_delivery,
            )

            logger.info(
                "github_pr_merged_queued",
                pr_number=pr.get("number"),
                delivery_id=x_github_delivery,
            )
        except Exception as e:
            logger.error(
                "github_pr_merged_queue_failed",
                pr_number=pr.get("number"),
                error=str(e),
                exc_info=True,
            )

        if org_id:
            repo = payload.get("repository", {})
            message = NotificationMessage(
                title=f"PR Merged: {repo.get('full_name', 'repository')}",
                body=f"{pr.get('title', 'Pull request merged')}",
                priority=NotificationPriority.NORMAL,
                fields={
                    "PR": f"#{pr.get('number')}",
                    "Author": pr.get("user", {}).get("login", "unknown"),
                },
                actions=[
                    {"text": "View PR", "url": pr.get("html_url", "#")},
                ]
                if pr.get("html_url")
                else [],
                event_type="github.pr_merged",
                organization_id=str(org_id),
            )
            await send_slack_notification(session, org_id, message)


async def _handle_github_check_run(
    payload: dict[str, Any],
    x_github_delivery: str | None,
) -> None:
    """Handle GitHub check run events."""
    check = payload.get("check_run", {})
    pull_requests = check.get("pull_requests", [])

    if not pull_requests:
        return

    pr_number = pull_requests[0].get("number")

    try:
        from jiraflow.worker.queue import get_pool

        pool = await get_pool()
        await pool.enqueue_job(
            "process_github_check_run",
            check_run_status=check.get("status"),
            check_run_conclusion=check.get("conclusion"),
            pr_number=pr_number,
            repository_full_name=payload.get("repository", {}).get("full_name"),
            delivery_id=x_github_delivery,
            check_name=check.get("name"),
        )

        logger.info(
            "github_check_run_queued",
            check_status=check.get("status"),
            conclusion=check.get("conclusion"),
            pr_number=pr_number,
            delivery_id=x_github_delivery,
        )
    except Exception as e:
        logger.error(
            "github_check_run_queue_failed",
            pr_number=pr_number,
            error=str(e),
            exc_info=True,
        )


async def _handle_github_issue_opened(
    session: AsyncSession,
    org_id: UUID,
    payload: dict[str, Any],
) -> dict[str, Any]:
    issue = payload.get("issue", {})
    repo = payload.get("repository", {})

    repo_name = repo.get("name", "unknown")
    issue_number = issue.get("number")
    jira_key = f"{repo_name}#{issue_number}"

    existing = await session.execute(
        select(TicketModel).where(
            TicketModel.organization_id == org_id,
            TicketModel.source_type == "github",
            TicketModel.jira_key == jira_key,
        )
    )
    if existing.scalar_one_or_none():
        return {"status": "duplicate", "jira_key": jira_key}

    body = issue.get("body") or ""
    MAX_DESCRIPTION_SIZE = 10240
    if len(body) > MAX_DESCRIPTION_SIZE:
        body = body[:MAX_DESCRIPTION_SIZE] + "\n\n[truncated]"

    ticket = TicketModel(
        organization_id=org_id,
        source_type="github",
        jira_key=jira_key,
        project_key=repo.get("full_name", ""),
        summary=issue.get("title", "")[:500],
        description=body,
        issue_type="Issue",
        status=issue.get("state", "open"),
        github_issue_number=issue_number,
        github_repo=repo.get("full_name", ""),
    )
    session.add(ticket)
    await session.commit()
    await session.refresh(ticket)

    from jiraflow.worker.queue import get_pool

    try:
        pool = await get_pool()
        await pool.enqueue_job("process_ticket_created", ticket_id=str(ticket.id))
        logger.info("github_issue_triage_queued", ticket_id=str(ticket.id))
    except Exception as e:
        logger.error("github_issue_queue_failed", error=str(e))

    message = NotificationMessage(
        title=f"GitHub Issue Opened: {repo.get('full_name', 'repository')}",
        body=issue.get("title", "New issue created"),
        priority=NotificationPriority.NORMAL,
        fields={
            "Issue": f"#{issue_number}",
            "Author": issue.get("user", {}).get("login", "unknown"),
        },
        actions=[
            {"text": "View Issue", "url": issue.get("html_url", "#")},
        ]
        if issue.get("html_url")
        else [],
        event_type="github.issue_opened",
        organization_id=str(org_id),
    )
    await send_slack_notification(session, org_id, message)

    return {"status": "success", "ticket_id": str(ticket.id)}


async def _handle_github_issue_edited(
    session: AsyncSession,
    org_id: UUID,
    payload: dict[str, Any],
) -> dict[str, Any]:
    """Handle GitHub issue edited event - update ticket and re-triage."""
    issue = payload.get("issue", {})
    repo = payload.get("repository", {})

    repo_name = repo.get("name", "unknown")
    issue_number = issue.get("number")
    jira_key = f"{repo_name}#{issue_number}"

    result = await session.execute(
        select(TicketModel).where(
            TicketModel.organization_id == org_id,
            TicketModel.source_type == "github",
            TicketModel.jira_key == jira_key,
        )
    )
    ticket = result.scalar_one_or_none()

    if not ticket:
        return await _handle_github_issue_opened(session, org_id, payload)

    body = issue.get("body") or ""
    MAX_DESCRIPTION_SIZE = 10240
    if len(body) > MAX_DESCRIPTION_SIZE:
        body = body[:MAX_DESCRIPTION_SIZE] + "\n\n[truncated]"

    ticket.summary = issue.get("title", ticket.summary)[:500]
    ticket.description = body
    ticket.status = issue.get("state", ticket.status)

    await session.commit()
    await session.refresh(ticket)

    logger.info(
        "github_issue_updated",
        ticket_id=str(ticket.id),
        jira_key=jira_key,
    )

    from jiraflow.worker.queue import get_pool

    try:
        pool = await get_pool()
        await pool.enqueue_job("process_ticket_created", ticket_id=str(ticket.id))
        logger.info("github_issue_retriage_queued", ticket_id=str(ticket.id))
    except Exception as e:
        logger.error("github_issue_retriage_failed", error=str(e))

    message = NotificationMessage(
        title=f"GitHub Issue Updated: {repo.get('full_name', 'repository')}",
        body=issue.get("title", "Issue updated"),
        priority=NotificationPriority.LOW,
        fields={
            "Issue": f"#{issue_number}",
            "Author": issue.get("user", {}).get("login", "unknown"),
        },
        actions=[
            {"text": "View Issue", "url": issue.get("html_url", "#")},
        ]
        if issue.get("html_url")
        else [],
        event_type="github.issue_updated",
        organization_id=str(org_id),
    )
    await send_slack_notification(session, org_id, message)

    return {"status": "success", "ticket_id": str(ticket.id), "retriaged": "true"}


@router.post("/github")
async def handle_github_webhook(
    request: Request,
    session: AsyncSession = Depends(get_session),
    x_github_event: str = Header(alias="X-GitHub-Event"),
    x_hub_signature_256: str = Header(alias="X-Hub-Signature-256"),
    x_github_delivery: str | None = Header(default=None, alias="X-GitHub-Delivery"),
) -> dict[str, str]:
    """
    Handle GitHub webhook events.

    Events:
    - installation
    - pull_request
    - pull_request_review
    - check_run
    - issues
    - push

    Security:
    - Requires X-Hub-Signature-256 header for HMAC-SHA256 verification
    - Fails closed if webhook secret not configured
    - Replay protection via X-GitHub-Delivery deduplication (24h TTL)
    - Request size limit: 1MB (prevents DoS)
    - Content-Type validation: application/json required
    """
    content_type = request.headers.get("content-type", "")
    if not content_type.startswith("application/json"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Content-Type must be application/json",
        )

    body = await request.body()

    if len(body) > 1_048_576:
        logger.warning(
            "github_webhook_payload_too_large",
            size=len(body),
            delivery_id=x_github_delivery,
        )
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Webhook payload exceeds 1MB limit",
        )

    payload = await request.json()

    logger.info(
        "github_webhook_received",
        github_event=x_github_event,
        action=payload.get("action"),
        delivery_id=x_github_delivery,
        payload_size=len(body),
    )

    validation = await _validate_github_webhook_request(
        request, body, x_hub_signature_256, x_github_delivery
    )
    if validation.get("is_duplicate"):
        logger.info(
            "github_webhook_duplicate",
            delivery_id=x_github_delivery,
            github_event=x_github_event,
        )
        return {"status": "duplicate", "delivery_id": validation.get("delivery_id", "")}

    installation_id = payload.get("installation", {}).get("id")
    org_id = None
    if installation_id:
        org_id = await _get_github_org_from_installation(session, installation_id)

    if x_github_event == "installation":
        await _handle_github_installation(payload, x_github_delivery)
    elif x_github_event == "pull_request":
        await _handle_github_pull_request(session, org_id, payload, x_github_delivery)
    elif x_github_event == "check_run":
        await _handle_github_check_run(payload, x_github_delivery)
    elif x_github_event == "issues":
        action = payload.get("action")

        if not org_id:
            return {"status": "ignored", "reason": "no_integration"}

        if action == "opened":
            return await _handle_github_issue_opened(session, org_id, payload)
        elif action == "edited":
            return await _handle_github_issue_edited(session, org_id, payload)

    return {"status": "processed"}


# GitLab Webhooks


async def _validate_gitlab_webhook_request(
    x_gitlab_token: str | None,
    x_gitlab_event_uuid: str | None,
) -> dict[str, Any]:
    """Validate GitLab webhook token and check for duplicates."""
    from jiraflow.core.config import settings

    expected_token = getattr(settings, "gitlab_webhook_token", None)
    if expected_token:
        token_value = (
            expected_token.get_secret_value()
            if hasattr(expected_token, "get_secret_value")
            else expected_token
        )
        if x_gitlab_token != token_value:
            logger.warning("gitlab_webhook_invalid_token")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid webhook token",
            )

    if x_gitlab_event_uuid:
        from jiraflow.core.cache import cache

        dedup_key = f"webhook:gitlab:uuid:{x_gitlab_event_uuid}"
        is_duplicate = await cache.get(dedup_key)

        if is_duplicate:
            return {"is_duplicate": True, "event_uuid": x_gitlab_event_uuid}

        await cache.set(dedup_key, True, ttl=86400)

    return {"is_duplicate": False}


async def _handle_gitlab_merge_request(
    payload: dict[str, Any],
    x_gitlab_event_uuid: str | None,
) -> None:
    """Handle GitLab merge request events (specifically merged MRs)."""
    mr = payload.get("object_attributes", {})
    action = mr.get("action")

    logger.info(
        "gitlab_merge_request",
        action=action,
        mr_iid=mr.get("iid"),
        state=mr.get("state"),
        source_branch=mr.get("source_branch"),
        target_branch=mr.get("target_branch"),
    )

    if action == "merge" or mr.get("state") == "merged":
        try:
            from jiraflow.worker.queue import get_pool

            pool = await get_pool()
            await pool.enqueue_job(
                "process_gitlab_mr_merged",
                mr_iid=mr.get("iid"),
                project_id=payload.get("project", {}).get("id"),
                project_path=payload.get("project", {}).get("path_with_namespace"),
                source_branch=mr.get("source_branch"),
                target_branch=mr.get("target_branch"),
                event_uuid=x_gitlab_event_uuid,
            )

            logger.info("gitlab_mr_merged_queued", mr_iid=mr.get("iid"))
        except Exception as e:
            logger.error("gitlab_mr_merged_queue_failed", error=str(e))


async def _handle_gitlab_pipeline(
    payload: dict[str, Any],
    x_gitlab_event_uuid: str | None,
) -> None:
    """Handle GitLab pipeline events (success/failed with MR)."""
    pipeline = payload.get("object_attributes", {})

    logger.info(
        "gitlab_pipeline",
        status=pipeline.get("status"),
        pipeline_id=pipeline.get("id"),
        ref=pipeline.get("ref"),
    )

    if pipeline.get("status") not in ["success", "failed"]:
        return

    mr_info = payload.get("merge_request")
    if not mr_info:
        return

    try:
        from jiraflow.worker.queue import get_pool

        pool = await get_pool()
        await pool.enqueue_job(
            "process_gitlab_pipeline",
            pipeline_id=pipeline.get("id"),
            pipeline_status=pipeline.get("status"),
            mr_iid=mr_info.get("iid"),
            project_id=payload.get("project", {}).get("id"),
            event_uuid=x_gitlab_event_uuid,
        )

        logger.info(
            "gitlab_pipeline_queued",
            pipeline_id=pipeline.get("id"),
            status=pipeline.get("status"),
        )
    except Exception as e:
        logger.error("gitlab_pipeline_queue_failed", error=str(e))


@router.post("/gitlab")
async def handle_gitlab_webhook(
    request: Request,
    session: AsyncSession = Depends(get_session),
    x_gitlab_token: str | None = Header(default=None, alias="X-Gitlab-Token"),
    x_gitlab_event: str | None = Header(default=None, alias="X-Gitlab-Event"),
    x_gitlab_event_uuid: str | None = Header(default=None, alias="X-Gitlab-Event-UUID"),
) -> dict[str, str]:
    body = await request.body()

    if len(body) > 1_048_576:
        logger.warning("gitlab_webhook_payload_too_large", size=len(body))
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Webhook payload exceeds 1MB limit",
        )

    payload = await request.json()

    logger.info(
        "gitlab_webhook_received",
        gitlab_event=x_gitlab_event,
        object_kind=payload.get("object_kind"),
        event_uuid=x_gitlab_event_uuid,
    )

    validation = await _validate_gitlab_webhook_request(x_gitlab_token, x_gitlab_event_uuid)
    if validation.get("is_duplicate"):
        logger.info("gitlab_webhook_duplicate", event_uuid=x_gitlab_event_uuid)
        return {"status": "duplicate", "event_uuid": validation.get("event_uuid", "")}

    object_kind = payload.get("object_kind")

    if object_kind == "merge_request":
        await _handle_gitlab_merge_request(payload, x_gitlab_event_uuid)
    elif object_kind == "pipeline":
        await _handle_gitlab_pipeline(payload, x_gitlab_event_uuid)
    elif object_kind == "push":
        logger.info(
            "gitlab_push",
            ref=payload.get("ref"),
            commits_count=len(payload.get("commits", [])),
            project_path=payload.get("project", {}).get("path_with_namespace"),
        )

    return {"status": "processed"}


# Stripe Webhooks


@router.post("/stripe")
async def handle_stripe_webhook(
    request: Request,
    stripe_signature: str = Header(alias="Stripe-Signature"),
) -> dict[str, str]:
    """
    Handle Stripe webhook events.

    Events:
    - customer.subscription.created
    - customer.subscription.updated
    - customer.subscription.deleted
    - invoice.paid
    - invoice.payment_failed
    - checkout.session.completed
    """
    body = await request.body()

    # Basic DoS protection: Stripe webhooks should be small; reject overly large bodies.
    if len(body) > 1_048_576:
        logger.warning("stripe_webhook_payload_too_large", size=len(body))
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Webhook payload exceeds 1MB limit",
        )

    logger.info("stripe_webhook_received")

    service = BillingService()

    try:
        event = await service.handle_webhook(body, stripe_signature)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    logger.info(
        "stripe_webhook_processed",
        event_type=event.get("event_type"),
        event_id=event.get("event_id"),
    )

    event_type = event.get("event_type")

    from jiraflow.billing.webhooks import (
        handle_checkout_session_completed,
        handle_invoice_paid,
        handle_invoice_payment_failed,
        handle_subscription_created,
        handle_subscription_deleted,
        handle_subscription_updated,
    )
    from jiraflow.core.database import db

    from sqlalchemy.exc import IntegrityError

    from jiraflow.billing.webhook_events import ProcessedWebhookEventModel

    async with db.session() as session:
        # Opportunistic cleanup: keep the idempotency table from growing without bound.
        # We do this probabilistically to avoid adding overhead to every webhook.
        try:
            import random

            from jiraflow.billing.webhook_events import cleanup_processed_webhook_events

            if random.random() < 0.02:  # ~1 in 50 webhook deliveries
                deleted = await cleanup_processed_webhook_events(session, max_age_days=45)
                if deleted:
                    logger.info("stripe_webhook_idempotency_cleanup", deleted=deleted)
        except Exception:
            # Never fail the webhook on cleanup; worst case the table grows until manual cleanup.
            logger.warning("stripe_webhook_idempotency_cleanup_failed")

        # Idempotency: Stripe retries webhook deliveries. Persist event ids so
        # we don't double-process subscription/billing state transitions.
        event_id = event.get("event_id")
        if event_id:
            existing = await session.execute(
                select(ProcessedWebhookEventModel).where(
                    ProcessedWebhookEventModel.event_id == event_id
                )
            )
            if existing.scalar_one_or_none() is not None:
                logger.info("stripe_webhook_duplicate", event_id=event_id)
                return {"status": "duplicate"}

            tracker = ProcessedWebhookEventModel(
                event_id=event_id,
                event_type=event_type or "",
            )

            # SQLAlchemy's `session.add()` is synchronous, but tests sometimes
            # mock the session as an AsyncMock (making `.add()` awaitable).
            # Handle both to avoid "coroutine was never awaited" warnings.
            import inspect

            maybe_awaitable = session.add(tracker)
            if inspect.isawaitable(maybe_awaitable):
                await maybe_awaitable

            try:
                # Flush early so a concurrent duplicate hits the unique constraint.
                await session.flush()
            except IntegrityError:
                # Roll back so the session is usable/closeable after a failed flush.
                # Without this, the session can be left in an error state.
                try:
                    await session.rollback()
                except Exception:
                    # Best-effort rollback; we're already treating this as a duplicate.
                    pass
                logger.info("stripe_webhook_duplicate_race", event_id=event_id)
                return {"status": "duplicate"}

        if event_type == "customer.subscription.created":
            await handle_subscription_created(
                session=session,
                subscription_id=event.get("subscription_id", ""),
                organization_id=event.get("organization_id", ""),
                status=event.get("status", ""),
                customer_id=event.get("customer_id", ""),
                current_period_end=event.get("current_period_end"),
            )

        elif event_type == "customer.subscription.updated":
            await handle_subscription_updated(
                session=session,
                subscription_id=event.get("subscription_id", ""),
                status=event.get("status", ""),
                cancel_at_period_end=event.get("cancel_at_period_end", False),
                current_period_end=event.get("current_period_end"),
            )

        elif event_type == "customer.subscription.deleted":
            await handle_subscription_deleted(
                session=session,
                subscription_id=event.get("subscription_id", ""),
                organization_id=event.get("organization_id"),
            )

        elif event_type == "invoice.paid":
            await handle_invoice_paid(
                session=session,
                invoice_id=event.get("invoice_id", ""),
                subscription_id=event.get("subscription_id"),
                amount_paid=event.get("amount_paid", 0),
            )

        elif event_type == "invoice.payment_failed":
            await handle_invoice_payment_failed(
                session=session,
                invoice_id=event.get("invoice_id", ""),
                subscription_id=event.get("subscription_id"),
                attempt_count=event.get("attempt_count", 0),
            )

        elif event_type == "checkout.session.completed":
            await handle_checkout_session_completed(
                session=session,
                session_id=event.get("session_id", ""),
                customer_id=event.get("customer_id", ""),
                subscription_id=event.get("subscription_id"),
                metadata=event.get("metadata"),
            )

        if event_id:
            tracker.processed_at = datetime.now(UTC)
        await session.commit()

    return {"status": "processed"}


# Slack Webhooks


async def _validate_slack_webhook_request(
    body: bytes,
    x_slack_signature: str | None,
    x_slack_request_timestamp: str | None,
) -> None:
    """Validate Slack webhook signature and timestamp. Raises HTTPException if invalid."""
    import hashlib
    import hmac
    import time

    from jiraflow.core.config import settings

    signing_secret = getattr(settings, "slack_signing_secret", None)
    if not (signing_secret and x_slack_signature and x_slack_request_timestamp):
        return

    secret_value = (
        signing_secret.get_secret_value()
        if hasattr(signing_secret, "get_secret_value")
        else signing_secret
    )

    timestamp = int(x_slack_request_timestamp)
    if abs(time.time() - timestamp) > 300:
        logger.warning("slack_webhook_timestamp_expired")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Request timestamp expired",
        )

    sig_basestring = f"v0:{x_slack_request_timestamp}:{body.decode('utf-8')}"
    computed_signature = (
        "v0="
        + hmac.new(
            secret_value.encode("utf-8"),
            sig_basestring.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
    )

    if not hmac.compare_digest(computed_signature, x_slack_signature):
        logger.warning("slack_webhook_invalid_signature")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook signature",
        )


async def _parse_slack_payload(request: Request, body: bytes) -> dict[str, Any]:
    """Parse Slack payload from either JSON or form-encoded body."""
    content_type = request.headers.get("content-type", "")

    if "application/x-www-form-urlencoded" in content_type:
        import json
        from urllib.parse import parse_qs

        form_data = parse_qs(body.decode("utf-8"))
        payload_str = form_data.get("payload", ["{}"])[0]
        return json.loads(payload_str)

    return await request.json()


async def _handle_slack_event_callback(payload: dict[str, Any]) -> None:
    """Handle Slack event_callback events (app_mention, message)."""
    event = payload.get("event", {})
    inner_event_type = event.get("type")

    if inner_event_type == "app_mention":
        logger.info(
            "slack_app_mention",
            channel=event.get("channel"),
            user=event.get("user"),
            text=event.get("text", "")[:100],
        )

        try:
            from jiraflow.worker.queue import get_pool

            pool = await get_pool()
            await pool.enqueue_job(
                "process_slack_mention",
                channel=event.get("channel"),
                user=event.get("user"),
                text=event.get("text"),
                thread_ts=event.get("thread_ts") or event.get("ts"),
                team_id=payload.get("team_id"),
            )

            logger.info("slack_mention_queued", channel=event.get("channel"))
        except Exception as e:
            logger.error("slack_mention_queue_failed", error=str(e))

    elif inner_event_type == "message":
        if not event.get("subtype") and not event.get("bot_id"):
            logger.info(
                "slack_message",
                channel=event.get("channel"),
                user=event.get("user"),
            )


async def _handle_slack_approval_action(
    action_id: str, approved: bool, payload: dict[str, Any]
) -> None:
    """Queue a Slack approval/rejection action."""
    prefix = "approve_" if approved else "reject_"
    task_id = action_id.replace(prefix, "")

    try:
        from jiraflow.worker.queue import get_pool

        pool = await get_pool()
        await pool.enqueue_job(
            "process_slack_approval",
            task_id=task_id,
            approved=approved,
            user_id=payload.get("user", {}).get("id"),
            channel=payload.get("channel", {}).get("id"),
        )

        logger.info("slack_approval_queued", task_id=task_id, approved=approved)
    except Exception as e:
        logger.error("slack_approval_queue_failed", error=str(e))


async def _handle_slack_interactive(payload: dict[str, Any]) -> None:
    """Handle Slack interactive_message and block_actions events."""
    actions = payload.get("actions", [])

    for action in actions:
        action_id = action.get("action_id", "")

        logger.info(
            "slack_interaction",
            action_id=action_id,
            user=payload.get("user", {}).get("id"),
        )

        if action_id.startswith("approve_"):
            await _handle_slack_approval_action(action_id, True, payload)
        elif action_id.startswith("reject_"):
            await _handle_slack_approval_action(action_id, False, payload)


@router.post("/slack")
async def handle_slack_webhook(
    request: Request,
    x_slack_signature: str | None = Header(default=None, alias="X-Slack-Signature"),
    x_slack_request_timestamp: str | None = Header(default=None, alias="X-Slack-Request-Timestamp"),
) -> dict[str, Any]:
    body = await request.body()

    if len(body) > 1_048_576:
        logger.warning("slack_webhook_payload_too_large", size=len(body))
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Webhook payload exceeds 1MB limit",
        )

    await _validate_slack_webhook_request(body, x_slack_signature, x_slack_request_timestamp)

    payload = await _parse_slack_payload(request, body)

    if payload.get("type") == "url_verification":
        return {"challenge": payload.get("challenge")}

    logger.info(
        "slack_webhook_received",
        type=payload.get("type"),
        event_type=payload.get("event", {}).get("type") if payload.get("event") else None,
    )

    event_type = payload.get("type")

    if event_type == "event_callback":
        await _handle_slack_event_callback(payload)
    elif event_type in ("interactive_message", "block_actions"):
        await _handle_slack_interactive(payload)

    return {"status": "processed"}


# Teams Webhooks


async def _handle_teams_message(payload: dict[str, Any]) -> None:
    """Handle Teams message activity (mentions)."""
    text = payload.get("text", "")
    from_user = payload.get("from", {})
    conversation = payload.get("conversation", {})

    logger.info(
        "teams_message",
        conversation_id=conversation.get("id"),
        from_id=from_user.get("id"),
        text_preview=text[:100] if text else "",
    )

    if "@" not in text and not payload.get("entities"):
        return

    try:
        from jiraflow.worker.queue import get_pool

        pool = await get_pool()
        await pool.enqueue_job(
            "process_teams_mention",
            conversation_id=conversation.get("id"),
            from_id=from_user.get("id"),
            from_name=from_user.get("name"),
            text=text,
            service_url=payload.get("serviceUrl"),
            channel_id=payload.get("channelId"),
            tenant_id=payload.get("channelData", {}).get("tenant", {}).get("id"),
        )

        logger.info("teams_mention_queued", conversation_id=conversation.get("id"))
    except Exception as e:
        logger.error("teams_mention_queue_failed", error=str(e))


async def _handle_teams_invoke(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Handle Teams invoke activity (approval/rejection). Returns response if action taken."""
    action = payload.get("value", {})
    action_type = action.get("type", "")

    logger.info(
        "teams_invoke",
        action_type=action_type,
        name=payload.get("name"),
    )

    action_type_lower = action_type.lower()
    if "approve" not in action_type_lower and "reject" not in action_type_lower:
        return None

    approved = "approve" in action_type_lower
    task_id = action.get("task_id", "")

    try:
        from jiraflow.worker.queue import get_pool

        pool = await get_pool()
        await pool.enqueue_job(
            "process_teams_approval",
            task_id=task_id,
            approved=approved,
            user_id=payload.get("from", {}).get("id"),
            conversation_id=payload.get("conversation", {}).get("id"),
        )

        logger.info("teams_approval_queued", task_id=task_id, approved=approved)
    except Exception as e:
        logger.error("teams_approval_queue_failed", error=str(e))

    response_text = "Approval processed" if approved else "Rejection processed"
    return {"status": 200, "body": {"type": "message", "text": response_text}}


def _handle_teams_conversation_update(payload: dict[str, Any]) -> None:
    """Handle Teams conversationUpdate activity (member changes)."""
    members_added = payload.get("membersAdded", [])
    members_removed = payload.get("membersRemoved", [])

    if members_added:
        logger.info(
            "teams_members_added",
            count=len(members_added),
            conversation_id=payload.get("conversation", {}).get("id"),
        )

    if members_removed:
        logger.info(
            "teams_members_removed",
            count=len(members_removed),
            conversation_id=payload.get("conversation", {}).get("id"),
        )


@router.post("/teams")
async def handle_teams_webhook(
    request: Request,
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    body = await request.body()

    if len(body) > 1_048_576:
        logger.warning("teams_webhook_payload_too_large", size=len(body))
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Webhook payload exceeds 1MB limit",
        )

    payload = await request.json()

    logger.info(
        "teams_webhook_received",
        type=payload.get("type"),
        activity_type=payload.get("type"),
    )

    activity_type = payload.get("type")

    if activity_type == "message":
        await _handle_teams_message(payload)
    elif activity_type == "invoke":
        response = await _handle_teams_invoke(payload)
        if response:
            return response
    elif activity_type == "conversationUpdate":
        _handle_teams_conversation_update(payload)

    return {"status": "processed"}


# Health check for webhook endpoints


@router.get("/health")
async def webhook_health(response: Response) -> dict[str, str]:
    """Health check for webhook processing.

    This endpoint is commonly polled by uptime monitors; ensure responses are
    not cached by proxies/CDNs.
    """
    try:
        # FastAPI Response injection without importing at module top (keeps
        # import surface small for webhooks module).
        response.headers["Cache-Control"] = "no-store, max-age=0"
    except Exception:
        pass

    return {
        "status": "healthy",
        "jira": "enabled",
        "github": "enabled",
        "gitlab": "enabled",
        "stripe": "enabled",
        "slack": "enabled",
    }
