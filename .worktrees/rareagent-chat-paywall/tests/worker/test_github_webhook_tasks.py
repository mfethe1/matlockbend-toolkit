from uuid import uuid4

import pytest


@pytest.mark.asyncio
async def test_process_github_pr_merged_resolves_org_and_updates_task(db_init):
    """Regression: `process_github_pr_merged` must not reference undefined `org`."""

    from jiraflow.core.database import db
    from jiraflow.core.models import AgentTaskModel, OrganizationModel, TicketModel
    from jiraflow.worker.tasks import process_github_pr_merged

    org_id = uuid4()
    ticket_id = uuid4()

    async with db.session() as session:
        org = OrganizationModel(
            id=org_id,
            name="Test Org",
            slug="test-org",
            plan="free",
            ai_enabled=True,
            # Avoid Jira network calls in unit test
            settings={"jira_sync_enabled": False},
        )
        ticket = TicketModel(
            id=ticket_id,
            organization_id=org_id,
            jira_key="TEST-1",
            project_key="TEST",
            summary="Test",
            issue_type="Bug",
        )
        task = AgentTaskModel(
            id=uuid4(),
            organization_id=org_id,
            ticket_id=ticket_id,
            jira_key=ticket.jira_key,
            task_type="fix_bug",
            priority="high",
            status="pending",
            title="Test",
            description="",
            repository_url="https://github.com/acme/repo",
            pr_number=123,
        )
        session.add_all([org, ticket, task])
        await session.commit()

    result = await process_github_pr_merged(
        ctx={},
        pr_number=123,
        repository_full_name="acme/repo",
        delivery_id="delivery-1",
    )

    assert result["status"] == "success"

    async with db.session() as session:
        refreshed = await session.get(AgentTaskModel, task.id)
        assert refreshed is not None
        assert refreshed.status == "completed"


@pytest.mark.asyncio
async def test_process_github_check_run_passes_check_name_to_notifier(db_init, monkeypatch):
    """Regression: `process_github_check_run` must define/derive `check_name`."""

    from jiraflow.core.database import db
    from jiraflow.core.models import AgentTaskModel, OrganizationModel
    from jiraflow.worker import tasks as worker_tasks

    org_id = uuid4()

    async with db.session() as session:
        org = OrganizationModel(
            id=org_id,
            name="Test Org",
            slug="test-org",
            plan="free",
            ai_enabled=True,
            settings={},
        )
        task = AgentTaskModel(
            id=uuid4(),
            organization_id=org_id,
            ticket_id=None,
            jira_key="TEST-1",
            task_type="fix_bug",
            priority="high",
            status="pending",
            title="Test",
            description="",
            repository_url="https://github.com/acme/repo",
            pr_number=456,
            pr_url="https://github.com/acme/repo/pull/456",
        )
        session.add_all([org, task])
        await session.commit()

    called = {}

    async def _fake_notify_check_failure(**kwargs):
        called.update(kwargs)

    # Patch in the notifications module (deferred import in github_webhooks.py)
    monkeypatch.setattr(
        "jiraflow.worker.tasks_impl.notifications.notify_check_failure",
        _fake_notify_check_failure
    )

    result = await worker_tasks.process_github_check_run(
        ctx={},
        check_run_status="completed",
        check_run_conclusion="failure",
        pr_number=456,
        repository_full_name="acme/repo",
        delivery_id="delivery-2",
        check_name="ci/tests",
    )

    assert result["status"] == "success"
    assert called["check_name"] == "ci/tests"
    assert called["organization_id"] == org_id
