"""Autonomous agent execution task."""

from typing import Any
from uuid import UUID

import structlog
from sqlalchemy import select

from jiraflow.worker.observability import _emit_task_metric
from jiraflow.worker.utils import UUIDValidationError, validate_uuid


async def run_autonomous_agent(
    ctx: dict[str, Any],
    ticket_id: str,
    organization_id: str,
) -> dict[str, Any]:
    """Run autonomous agent to solve the ticket."""

    import time

    from jiraflow.agents.autonomous import AutonomousAgent
    from jiraflow.agents.task import AgentTask, TaskPriority, TaskType
    from jiraflow.core.config import settings
    from jiraflow.core.database import db
    from jiraflow.core.models import GitHubIntegrationModel, JiraIntegrationModel, TicketModel
    from jiraflow.integrations.github import GitHubClient

    logger = structlog.get_logger()
    start_time = time.time()
    logger.info("Running autonomous agent", ticket_id=ticket_id)

    # Validate UUID formats early
    try:
        ticket_uuid = validate_uuid(ticket_id, "ticket_id")
        org_uuid = validate_uuid(organization_id, "organization_id")
    except UUIDValidationError as e:
        logger.error("Invalid UUID format", error=str(e))
        return {"status": "error", "reason": "invalid_uuid", "message": str(e)}

    _emit_task_metric("run_autonomous_agent", "started", organization_id=organization_id)

    try:
        async with db.session() as session:
            # Fetch ticket
            result = await session.execute(select(TicketModel).where(TicketModel.id == ticket_uuid))
            ticket = result.scalar_one_or_none()

            if not ticket:
                logger.error("Ticket not found", ticket_id=ticket_id)
                return {"status": "error", "reason": "ticket_not_found"}

            # Fetch GitHub integration
            gh_result = await session.execute(
                select(GitHubIntegrationModel).where(
                    GitHubIntegrationModel.organization_id == org_uuid,
                )
            )
            gh_integration = gh_result.scalar_one_or_none()

            if not gh_integration:
                logger.error("GitHub integration not configured", organization_id=organization_id)
                return {"status": "error", "reason": "github_integration_not_found"}

            # Get repository URL from integration
            repo_url = gh_integration.metadata.get("default_repo")
            if not repo_url:
                logger.error("No default repository configured")
                return {"status": "error", "reason": "no_default_repository"}

            # Extract target files from triage result
            target_files: list[str] = []
            if ticket.triage_result and "analysis" in ticket.triage_result:
                analysis = ticket.triage_result["analysis"]
                if "code_locations" in analysis:
                    for loc in analysis["code_locations"]:
                        if "file_path" in loc:
                            target_files.append(loc["file_path"])

            # Determine task type from triage category
            task_type_map = {
                "bug_fix": TaskType.FIX_BUG,
                "feature": TaskType.IMPLEMENT_FEATURE,
                "refactor": TaskType.REFACTOR,
                "test": TaskType.WRITE_TESTS,
                "documentation": TaskType.DOCUMENTATION,
            }
            task_type = task_type_map.get(ticket.triage_category, TaskType.FIX_BUG)

            agent_task = AgentTask(
                organization_id=UUID(organization_id),
                ticket_id=ticket.jira_key,
                task_type=task_type,
                priority=TaskPriority.HIGH,
                title=ticket.summary,
                description=ticket.description or "",
                repository_url=repo_url,
                target_files=target_files,
            )

            gh_client = GitHubClient(installation_id=gh_integration.installation_id)

            # Create AI client via central model router (no direct SDK instantiation).
            from jiraflow.ai.models import AITaskProfile, AnthropicCompatClient

            ai_client = AnthropicCompatClient(profile=AITaskProfile.CODEGEN)

            agent = AutonomousAgent(
                task=agent_task,
                github_client=gh_client,
                anthropic_client=ai_client,
                model=settings.ai.anthropic_model,
            )

            logger.info("Starting agent execution", ticket_id=ticket_id)
            task_result = await agent.run()

            duration_ms = (time.time() - start_time) * 1000

            if task_result.success:
                logger.info(
                    "Agent execution successful",
                    ticket_id=ticket_id,
                    pr_url=task_result.pr_url,
                    files_modified=len(task_result.files_modified),
                    duration_ms=duration_ms,
                )

                _emit_task_metric(
                    "run_autonomous_agent",
                    "success",
                    duration_ms=duration_ms,
                    organization_id=organization_id,
                    pr_created=str(task_result.pr_created),
                )

                # Update Jira ticket with PR link
                if task_result.pr_url:
                    try:
                        from jiraflow.integrations.jira import JiraClient, JiraOAuthTokens

                        jira_result = await session.execute(
                            select(JiraIntegrationModel).where(
                                JiraIntegrationModel.organization_id == UUID(organization_id),
                            )
                        )
                        jira_integration = jira_result.scalar_one_or_none()

                        if jira_integration and jira_integration.is_active:
                            tokens = JiraOAuthTokens(
                                access_token=jira_integration.access_token,
                                refresh_token=jira_integration.refresh_token,
                                expires_at=jira_integration.token_expires_at,
                                scope=jira_integration.scopes,
                            )
                            jira_client = JiraClient(
                                tokens=tokens,
                                cloud_id=jira_integration.cloud_id,
                            )

                            comment_body = (
                                "AI Agent has created a pull request to address this issue:\n\n"
                                f"**Pull Request:** {task_result.pr_url}\n\n"
                                f"**Summary:** {task_result.summary}\n\n"
                                f"**Files Modified:** {len(task_result.files_modified)}\n"
                            )

                            await jira_client.add_comment(ticket.jira_key, comment_body)
                            await jira_client.close()

                            logger.info(
                                "Updated Jira ticket with PR link",
                                ticket_id=ticket_id,
                                jira_key=ticket.jira_key,
                                pr_url=task_result.pr_url,
                            )

                            _emit_task_metric(
                                "jira_ticket_update",
                                "success",
                                organization_id=organization_id,
                            )
                        else:
                            logger.warning(
                                "Jira integration not configured or inactive, skipping ticket update",
                                organization_id=organization_id,
                            )
                    except Exception as jira_error:
                        logger.error(
                            "Failed to update Jira ticket",
                            ticket_id=ticket_id,
                            error=str(jira_error),
                            exc_info=True,
                        )

                return {
                    "status": "success",
                    "ticket_id": ticket_id,
                    "pr_url": task_result.pr_url,
                    "files_modified": len(task_result.files_modified),
                    "summary": task_result.summary,
                }

            logger.warning(
                "Agent execution failed",
                ticket_id=ticket_id,
                summary=task_result.summary,
                warnings=task_result.warnings,
                duration_ms=duration_ms,
            )

            _emit_task_metric(
                "run_autonomous_agent",
                "failed",
                duration_ms=duration_ms,
                organization_id=organization_id,
            )

            return {
                "status": "failed",
                "ticket_id": ticket_id,
                "error": task_result.summary,
                "warnings": task_result.warnings,
            }

    except Exception as e:
        duration_ms = (time.time() - start_time) * 1000
        logger.error(
            "Agent execution error",
            ticket_id=ticket_id,
            error=str(e),
            duration_ms=duration_ms,
            exc_info=True,
        )

        _emit_task_metric(
            "run_autonomous_agent",
            "error",
            duration_ms=duration_ms,
            organization_id=organization_id,
            error_type=type(e).__name__,
        )

        return {
            "status": "error",
            "ticket_id": ticket_id,
            "error": str(e),
        }
