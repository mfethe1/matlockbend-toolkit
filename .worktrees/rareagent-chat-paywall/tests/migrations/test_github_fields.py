from uuid import uuid4

import pytest
from sqlalchemy import inspect

from jiraflow.core.models import TicketModel


@pytest.mark.asyncio
async def test_ticket_model_has_source_type_field():
    mapper = inspect(TicketModel)
    column_names = [c.key for c in mapper.columns]
    assert "source_type" in column_names, "source_type column should exist in TicketModel"


@pytest.mark.asyncio
async def test_ticket_model_has_github_issue_number_field():
    mapper = inspect(TicketModel)
    column_names = [c.key for c in mapper.columns]
    assert "github_issue_number" in column_names, (
        "github_issue_number column should exist in TicketModel"
    )


@pytest.mark.asyncio
async def test_ticket_model_has_github_repo_field():
    mapper = inspect(TicketModel)
    column_names = [c.key for c in mapper.columns]
    assert "github_repo" in column_names, "github_repo column should exist in TicketModel"


@pytest.mark.asyncio
async def test_source_type_field_properties():
    mapper = inspect(TicketModel)
    source_type_col = mapper.columns.source_type

    assert source_type_col.type.length == 20, "source_type should be String(20)"
    assert not source_type_col.nullable, "source_type should be NOT NULL"
    assert source_type_col.default.arg == "jira", "source_type should default to 'jira'"


@pytest.mark.asyncio
async def test_github_issue_number_field_properties():
    mapper = inspect(TicketModel)
    github_issue_number_col = mapper.columns.github_issue_number

    assert github_issue_number_col.nullable, "github_issue_number should be nullable"


@pytest.mark.asyncio
async def test_github_repo_field_properties():
    mapper = inspect(TicketModel)
    github_repo_col = mapper.columns.github_repo

    assert github_repo_col.type.length == 255, "github_repo should be String(255)"
    assert github_repo_col.nullable, "github_repo should be nullable"


@pytest.mark.asyncio
async def test_unique_constraint_includes_source_type():
    mapper = inspect(TicketModel)
    constraints = mapper.tables[0].constraints

    unique_constraints = [c for c in constraints if hasattr(c, "columns")]
    org_source_key_constraint = None

    for constraint in unique_constraints:
        column_names = [col.name for col in constraint.columns]
        if (
            "organization_id" in column_names
            and "source_type" in column_names
            and "jira_key" in column_names
        ):
            org_source_key_constraint = constraint
            break

    assert org_source_key_constraint is not None, (
        "Unique constraint on (organization_id, source_type, jira_key) should exist"
    )
    assert org_source_key_constraint.name == "uq_org_source_key", (
        "Constraint should be named 'uq_org_source_key'"
    )


@pytest.mark.asyncio
async def test_ticket_creation_with_github_fields(db_user, mock_organization):
    from jiraflow.core.database import db
    from jiraflow.core.models import OrganizationModel

    async with db.session() as session:
        org = OrganizationModel(
            id=mock_organization.id,
            name=mock_organization.name,
            slug=mock_organization.slug,
            plan="free",
            ai_enabled=True,
        )
        session.add(org)
        await session.commit()

        ticket = TicketModel(
            id=uuid4(),
            organization_id=org.id,
            source_type="github",
            jira_key="GH-123",
            github_issue_number=123,
            github_repo="owner/repo",
            project_key="GH",
            summary="GitHub issue",
            issue_type="Issue",
        )
        session.add(ticket)
        await session.commit()

        assert ticket.source_type == "github"
        assert ticket.github_issue_number == 123
        assert ticket.github_repo == "owner/repo"


@pytest.mark.asyncio
async def test_ticket_creation_defaults_to_jira_source(db_user, mock_organization):
    from jiraflow.core.database import db
    from jiraflow.core.models import OrganizationModel

    async with db.session() as session:
        org = OrganizationModel(
            id=mock_organization.id,
            name=mock_organization.name,
            slug=mock_organization.slug,
            plan="free",
            ai_enabled=True,
        )
        session.add(org)
        await session.commit()

        ticket = TicketModel(
            id=uuid4(),
            organization_id=org.id,
            jira_key="TEST-456",
            project_key="TEST",
            summary="Jira ticket",
            issue_type="Bug",
        )
        session.add(ticket)
        await session.commit()

        assert ticket.source_type == "jira"
        assert ticket.github_issue_number is None
        assert ticket.github_repo is None
