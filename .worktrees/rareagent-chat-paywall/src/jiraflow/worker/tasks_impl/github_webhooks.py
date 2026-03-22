"""GitHub webhook worker tasks."""

from typing import Any

import structlog
from sqlalchemy import select

import jiraflow.core.database as database
from jiraflow.core.cache import cache
from jiraflow.core.models import AgentTaskModel, OrganizationModel, TicketModel


async def process_github_pr_merged(
    ctx: dict[str, Any],
    pr_number: int,
    repository_full_name: str,
    delivery_id: str,
) -> dict[str, Any]:
    """Process GitHub PR merged event - update linked agent task and ticket status."""

    from datetime import datetime

    logger = structlog.get_logger()

    idempotency_key = f"github:pr_merged:{delivery_id}"
    if await cache.get(idempotency_key):
        logger.info(
            "github_pr_merged_already_processed",
            delivery_id=delivery_id,
            pr_number=pr_number,
        )
        return {"status": "duplicate", "delivery_id": delivery_id}

    logger.info(
        "processing_github_pr_merged",
        pr_number=pr_number,
        repository=repository_full_name,
        delivery_id=delivery_id,
    )

    try:
        async with database.db.session() as session:
            result = await session.execute(
                select(AgentTaskModel).where(AgentTaskModel.pr_number == pr_number)
            )
            agent_task = result.scalar_one_or_none()

            if not agent_task:
                logger.warning(
                    "no_agent_task_found_for_pr",
                    pr_number=pr_number,
                    repository=repository_full_name,
                )
                await cache.set(idempotency_key, True, ttl=86400)
                return {"status": "no_agent_task_found", "pr_number": pr_number}

            agent_task.status = "completed"
            agent_task.completed_at = datetime.utcnow()

            if agent_task.ticket_id:
                ticket_result = await session.execute(
                    select(TicketModel).where(TicketModel.id == agent_task.ticket_id)
                )
                ticket = ticket_result.scalar_one_or_none()
                if ticket:
                    ticket.status = "completed"

            await session.commit()

            logger.info(
                "agent_task_updated_pr_merged",
                task_id=str(agent_task.id),
                jira_key=agent_task.jira_key,
                pr_number=pr_number,
            )

            await cache.set(idempotency_key, True, ttl=86400)

            # Optional Jira sync
            org = await session.get(OrganizationModel, agent_task.organization_id)
            org_settings = (org.settings or {}) if org else {}
            if org_settings.get("jira_sync_enabled", True):
                try:
                    from jiraflow.core.models import JiraIntegrationModel
                    from jiraflow.integrations.jira import JiraClient, JiraOAuthTokens

                    jira_result = await session.execute(
                        select(JiraIntegrationModel).where(
                            JiraIntegrationModel.organization_id == agent_task.organization_id
                        )
                    )
                    jira_integration = jira_result.scalar_one_or_none()

                    if jira_integration and jira_integration.is_active:
                        tokens = JiraOAuthTokens(
                            access_token=jira_integration.access_token,
                            refresh_token=jira_integration.refresh_token,
                            expires_at=jira_integration.token_expires_at,
                            scope=jira_integration.scopes or "",
                        )
                        jira_client = JiraClient(tokens=tokens, cloud_id=jira_integration.cloud_id)

                        transitions = await jira_client.get_transitions(agent_task.jira_key)
                        done_transition = next(
                            (
                                t
                                for t in transitions
                                if t.name.lower() in ["done", "closed", "resolved"]
                            ),
                            None,
                        )

                        if done_transition:
                            await jira_client.transition_issue(
                                issue_key=agent_task.jira_key,
                                transition_id=done_transition.id,
                                comment=f"PR #{pr_number} has been merged. Closing ticket.",
                            )
                            logger.info(
                                "jira_ticket_transitioned",
                                jira_key=agent_task.jira_key,
                                transition=done_transition.name,
                            )
                except Exception as e:
                    logger.warning(
                        "jira_transition_failed",
                        jira_key=agent_task.jira_key,
                        error=str(e),
                    )

            return {
                "status": "success",
                "task_id": str(agent_task.id),
                "jira_key": agent_task.jira_key,
                "pr_number": pr_number,
            }

    except Exception as e:
        logger.error(
            "github_pr_merged_processing_failed",
            pr_number=pr_number,
            error=str(e),
            exc_info=True,
        )
        return {
            "status": "error",
            "pr_number": pr_number,
            "error": str(e),
        }


async def process_github_installation(
    ctx: dict[str, Any],
    action: str,
    installation_id: int,
    account_login: str,
    delivery_id: str,
) -> dict[str, Any]:
    """Process GitHub App installation/uninstallation event."""

    from datetime import datetime

    logger = structlog.get_logger()

    idempotency_key = f"github:installation:{delivery_id}"
    if await cache.get(idempotency_key):
        logger.info(
            "github_installation_already_processed",
            delivery_id=delivery_id,
            action=action,
        )
        return {"status": "duplicate", "delivery_id": delivery_id}

    logger.info(
        "processing_github_installation",
        action=action,
        installation_id=installation_id,
        account_login=account_login,
        delivery_id=delivery_id,
    )

    try:
        if action == "created":
            cache_key = f"github:pending_installation:{installation_id}"
            await cache.set(
                cache_key,
                {
                    "installation_id": installation_id,
                    "account_login": account_login,
                    "created_at": datetime.utcnow().isoformat(),
                },
                ttl=3600,
            )

            logger.info(
                "github_installation_cached",
                installation_id=installation_id,
                account_login=account_login,
            )

        elif action == "deleted":
            from sqlalchemy import update

            from jiraflow.core.models import GitHubIntegrationModel

            async with database.db.session() as session:
                await session.execute(
                    update(GitHubIntegrationModel)
                    .where(GitHubIntegrationModel.installation_id == installation_id)
                    .values(
                        is_active=False,
                        uninstalled_at=datetime.utcnow(),
                    )
                )
                await session.commit()

            logger.info(
                "github_installation_deactivated",
                installation_id=installation_id,
            )

        await cache.set(idempotency_key, True, ttl=86400)

        return {
            "status": "success",
            "action": action,
            "installation_id": installation_id,
        }

    except Exception as e:
        logger.error(
            "github_installation_processing_failed",
            action=action,
            installation_id=installation_id,
            error=str(e),
            exc_info=True,
        )
        return {
            "status": "error",
            "action": action,
            "installation_id": installation_id,
            "error": str(e),
        }


async def process_github_check_run(
    ctx: dict[str, Any],
    check_run_status: str,
    check_run_conclusion: str | None,
    pr_number: int,
    repository_full_name: str,
    delivery_id: str,
    check_name: str | None = None,
) -> dict[str, Any]:
    """Process GitHub check run completion event - track CI/CD results in agent task logs."""

    from datetime import datetime

    logger = structlog.get_logger()

    idempotency_key = f"github:check_run:{delivery_id}"
    if await cache.get(idempotency_key):
        logger.info(
            "github_check_run_already_processed",
            delivery_id=delivery_id,
            pr_number=pr_number,
        )
        return {"status": "duplicate", "delivery_id": delivery_id}

    logger.info(
        "processing_github_check_run",
        check_run_status=check_run_status,
        check_run_conclusion=check_run_conclusion,
        pr_number=pr_number,
        repository=repository_full_name,
        delivery_id=delivery_id,
    )

    try:
        if check_run_status != "completed":
            logger.debug(
                "check_run_not_completed_yet",
                status=check_run_status,
                pr_number=pr_number,
            )
            await cache.set(idempotency_key, True, ttl=86400)
            return {"status": "skipped", "reason": "not_completed"}

        async with database.db.session() as session:
            result = await session.execute(
                select(AgentTaskModel).where(AgentTaskModel.pr_number == pr_number)
            )
            agent_task = result.scalar_one_or_none()

            if not agent_task:
                logger.debug(
                    "no_agent_task_found_for_check_run",
                    pr_number=pr_number,
                )
                await cache.set(idempotency_key, True, ttl=86400)
                return {"status": "no_agent_task_found", "pr_number": pr_number}

            check_run_log = {
                "event": "ci_check_run",
                "status": check_run_status,
                "conclusion": check_run_conclusion,
                "timestamp": datetime.utcnow().isoformat(),
            }

            task_logs = agent_task.logs or []
            task_logs.append(check_run_log)
            agent_task.logs = task_logs

            await session.commit()

            logger.info(
                "check_run_result_stored",
                task_id=str(agent_task.id),
                jira_key=agent_task.jira_key,
                conclusion=check_run_conclusion,
            )

            await cache.set(idempotency_key, True, ttl=86400)

            if check_run_conclusion == "failure":
                logger.warning(
                    "pr_ci_check_failed",
                    task_id=str(agent_task.id),
                    jira_key=agent_task.jira_key,
                    pr_number=pr_number,
                )

                from jiraflow.worker.tasks_impl.notifications import notify_check_failure

                await notify_check_failure(
                    session=session,
                    organization_id=agent_task.organization_id,
                    task_id=str(agent_task.id),
                    jira_key=agent_task.jira_key,
                    pr_number=pr_number,
                    pr_url=agent_task.pr_url,
                    check_name=check_name or "unknown",
                )

            return {
                "status": "success",
                "task_id": str(agent_task.id),
                "conclusion": check_run_conclusion,
            }

    except Exception as e:
        logger.error(
            "github_check_run_processing_failed",
            pr_number=pr_number,
            error=str(e),
            exc_info=True,
        )
        return {
            "status": "error",
            "pr_number": pr_number,
            "error": str(e),
        }
