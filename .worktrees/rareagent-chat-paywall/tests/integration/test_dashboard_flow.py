
import pytest
from httpx import AsyncClient
from uuid import uuid4
from datetime import datetime, UTC
from sqlalchemy import select

from jiraflow.core.models import UserModel, OrganizationModel, OrganizationMembershipModel, TicketModel
from jiraflow.auth.models import UserRole
from jiraflow.auth.jwt import create_access_token

@pytest.fixture
async def dashboard_setup(db_session):
    """Setup user, org, and data for dashboard tests."""
    # 1. Create User
    user_id = uuid4()
    user = UserModel(
        id=user_id,
        email=f"dashboard_{user_id}@test.com",
        full_name="Dashboard Tester",
        password_hash="hash",
        is_active=True,
        email_verified=True
    )
    db_session.add(user)

    # 2. Create Organization
    org_id = uuid4()
    org = OrganizationModel(
        id=org_id,
        name="Dashboard Org",
        slug=f"dash-org-{org_id}",
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC)
    )
    db_session.add(org)

    # 3. Create Membership (Admin)
    membership = OrganizationMembershipModel(
        id=uuid4(),
        user_id=user_id,
        organization_id=org_id,
        role=UserRole.ADMIN
    )
    db_session.add(membership)

    # 4. Create Some Tickets
    ticket1 = TicketModel(
        id=uuid4(),
        organization_id=org_id,
        jira_key="TEST-1",
        project_key="TEST",
        summary="Test Ticket 1",
        issue_type="Bug",
        status="open",
        priority="High",
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC)
    )
    ticket2 = TicketModel(
        id=uuid4(),
        organization_id=org_id,
        jira_key="TEST-2",
        project_key="TEST",
        summary="Test Ticket 2",
        issue_type="Story",
        status="done",
        priority="Medium",
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC)
    )
    db_session.add(ticket1)
    db_session.add(ticket2)

    await db_session.commit()

    # Create Token
    token = create_access_token(user_id=str(user_id))
    headers = {"Authorization": f"Bearer {token}"}

    return {
        "user": user,
        "org": org,
        "headers": headers,
        "org_id": str(org_id)
    }

@pytest.mark.asyncio
async def test_dashboard_flow(async_client: AsyncClient, dashboard_setup):
    """Test dashboard endpoints with real data."""
    headers = dashboard_setup["headers"]
    org_id = dashboard_setup["org_id"]

    # 1. Overview
    response = await async_client.get(
        f"/api/v1/dashboard/overview?organization_id={org_id}", 
        headers=headers
    )
    assert response.status_code == 200, f"Overview failed: {response.text}"
    resp_json = response.json()
    assert resp_json["success"] is True
    data = resp_json["data"]
    
    # Verify SQL Logic
    assert "tickets" in data
    assert data["tickets"]["total"] == 2
    assert data["tickets"]["open"] == 1
    assert data["tickets"]["done"] == 1
    
    # 2. Metrics
    response = await async_client.get(
        f"/api/v1/dashboard/metrics?organization_id={org_id}&metrics=tickets_open",
        headers=headers
    )
    assert response.status_code == 200, f"Metrics failed: {response.text}"
    metrics_data = response.json()["data"]
    # metrics endpoint returns dict[str, MetricValue]
    assert "tickets_open" in metrics_data
    assert metrics_data["tickets_open"]["value"] == 1

    # 3. Charts - Tickets by Status
    response = await async_client.get(
        f"/api/v1/dashboard/charts/tickets-by-status?organization_id={org_id}",
        headers=headers
    )
    assert response.status_code == 200, f"Tickets by Status failed: {response.text}"
    chart_data = response.json()["data"]
    assert isinstance(chart_data, list)
    assert len(chart_data) > 0
    
    # 4. Charts - Tickets Trend
    # Note: Skipped because SQLite doesn't support date_trunc (PostgreSQL specific)
    # response = await async_client.get(
    #     f"/api/v1/dashboard/charts/tickets-trend?organization_id={org_id}",
    #     headers=headers
    # )
    # assert response.status_code == 200, f"Tickets Trend failed: {response.text}"
    # trend_data = response.json()["data"]
    # assert "metric" in trend_data

    # 5. Widget Data
    response = await async_client.get(
        f"/api/v1/dashboard/widgets/tickets_summary?organization_id={org_id}",
        headers=headers
    )
    assert response.status_code == 200, f"Widget failed: {response.text}"
    widget = response.json()["data"]
    assert widget["widget_id"] == "tickets_summary"
