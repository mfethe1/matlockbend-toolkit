"""GitLab webhook worker tasks."""

from datetime import UTC, datetime
from typing import Any

import structlog
from sqlalchemy import select

from jiraflow.core.cache import cache
from jiraflow.core.database import db
from jiraflow.core.models import AgentTaskModel


async def process_gitlab_mr_merged(
    ctx: dict[str, Any],
    mr_iid: int,
    project_id: int,
    project_path: str,
    source_branch: str,
    target_branch: str,
    event_uuid: str | None = None,
) -> dict[str, Any]:
    logger = structlog.get_logger()

    idempotency_key = f"gitlab:mr_merged:{project_id}:{mr_iid}"
    if event_uuid:
        idempotency_key = f"gitlab:mr_merged:{event_uuid}"

    is_duplicate = await cache.get(idempotency_key)
    if is_duplicate:
        return {"status": "duplicate", "mr_iid": mr_iid}

    logger.info(
        "processing_gitlab_mr_merged",
        mr_iid=mr_iid,
        project_path=project_path,
        source_branch=source_branch,
        target_branch=target_branch,
    )

    try:
        async with db.session() as session:
            result = await session.execute(
                select(AgentTaskModel).where(
                    AgentTaskModel.branch == source_branch,
                    AgentTaskModel.repository_url.contains(project_path),
                )
            )
            agent_task = result.scalar_one_or_none()

            if agent_task:
                agent_task.status = "completed"
                agent_task.completed_at = datetime.now(UTC)

                merge_log = {
                    "event": "gitlab_mr_merged",
                    "mr_iid": mr_iid,
                    "target_branch": target_branch,
                    "timestamp": datetime.now(UTC).isoformat(),
                }
                task_logs = agent_task.logs or []
                task_logs.append(merge_log)
                agent_task.logs = task_logs

                await session.commit()

                logger.info(
                    "gitlab_mr_merged_task_completed",
                    task_id=str(agent_task.id),
                    jira_key=agent_task.jira_key,
                    mr_iid=mr_iid,
                )

                await cache.set(idempotency_key, True, ttl=86400)
                return {
                    "status": "success",
                    "task_id": str(agent_task.id),
                    "jira_key": agent_task.jira_key,
                }

            await cache.set(idempotency_key, True, ttl=86400)
            return {"status": "no_task_found", "mr_iid": mr_iid}

    except Exception as e:
        logger.error("gitlab_mr_merged_processing_failed", mr_iid=mr_iid, error=str(e))
        return {"status": "error", "error": str(e)}


async def process_gitlab_pipeline(
    ctx: dict[str, Any],
    pipeline_id: int,
    pipeline_status: str,
    mr_iid: int | None,
    project_id: int,
    event_uuid: str | None = None,
) -> dict[str, Any]:
    logger = structlog.get_logger()

    idempotency_key = f"gitlab:pipeline:{pipeline_id}"
    if event_uuid:
        idempotency_key = f"gitlab:pipeline:{event_uuid}"

    is_duplicate = await cache.get(idempotency_key)
    if is_duplicate:
        return {"status": "duplicate", "pipeline_id": pipeline_id}

    logger.info(
        "processing_gitlab_pipeline",
        pipeline_id=pipeline_id,
        status=pipeline_status,
        mr_iid=mr_iid,
    )

    if not mr_iid:
        await cache.set(idempotency_key, True, ttl=86400)
        return {"status": "skipped", "reason": "no_mr_associated"}

    try:
        async with db.session() as session:
            result = await session.execute(
                select(AgentTaskModel).where(AgentTaskModel.pr_number == mr_iid)
            )
            agent_task = result.scalar_one_or_none()

            if agent_task:
                pipeline_log = {
                    "event": "gitlab_pipeline",
                    "pipeline_id": pipeline_id,
                    "status": pipeline_status,
                    "timestamp": datetime.now(UTC).isoformat(),
                }
                task_logs = agent_task.logs or []
                task_logs.append(pipeline_log)
                agent_task.logs = task_logs

                await session.commit()

                if pipeline_status == "failed":
                    logger.warning(
                        "gitlab_pipeline_failed",
                        task_id=str(agent_task.id),
                        jira_key=agent_task.jira_key,
                        pipeline_id=pipeline_id,
                    )

                await cache.set(idempotency_key, True, ttl=86400)
                return {
                    "status": "success",
                    "task_id": str(agent_task.id),
                    "pipeline_status": pipeline_status,
                }

            await cache.set(idempotency_key, True, ttl=86400)
            return {"status": "no_task_found", "mr_iid": mr_iid}

    except Exception as e:
        logger.error("gitlab_pipeline_processing_failed", pipeline_id=pipeline_id, error=str(e))
        return {"status": "error", "error": str(e)}
