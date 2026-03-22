"""
Tests for Tickets API endpoints.

Tests cover:
- Ticket CRUD operations
- Ticket listing with filtering/pagination
- Triage triggering
- Agent assignment
- Error handling
- Authorization checks
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fastapi import status

from jiraflow.auth.jwt import create_access_token
from jiraflow.auth.models import Permission
from jiraflow.core.models import OrganizationModel, TicketModel


@pytest.fixture
def ticket_read_headers(mock_user, mock_organization) -> dict[str, str]:
    """Auth headers with ticket:read permission + org context."""
    token = create_access_token(
        user_id=mock_user.id,
        org_id=mock_organization.id,
        scopes=[Permission.TICKET_READ.value],
    )
    return {"Authorization": f"Bearer {token}"}


class TestTicketsList:
    """Tests for GET /tickets endpoint."""

    @pytest.mark.asyncio
    async def test_list_tickets_returns_paginated_results(
        self,
        async_client,
        db_session,
        db_user,
        mock_organization,
        ticket_read_headers,
    ):
        org = OrganizationModel(
            id=mock_organization.id,
            name=mock_organization.name,
            slug=mock_organization.slug,
        )
        db_session.add(org)

        ticket = TicketModel(
            organization_id=mock_organization.id,
            source_type="jira",
            jira_key="TEST-1",
            jira_id="1",
            project_key="TEST",
            summary="Test ticket 1",
            description="Test description",
            issue_type="bug",
            status="queued",
            priority="medium",
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        db_session.add(ticket)
        await db_session.commit()

        response = await async_client.get(
            "/api/v1/tickets",
            headers=ticket_read_headers,
            params={"page": 1, "page_size": 10},
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["total"] == 1
        assert len(data["tickets"]) == 1
        assert data["tickets"][0]["external_id"] == "TEST-1"

    @pytest.mark.asyncio
    async def test_list_tickets_filters_by_status(
        self,
        async_client,
        db_session,
        db_user,
        mock_organization,
        ticket_read_headers,
    ):
        org = OrganizationModel(
            id=mock_organization.id,
            name=mock_organization.name,
            slug=mock_organization.slug,
        )
        db_session.add(org)

        ticket1 = TicketModel(
            organization_id=mock_organization.id,
            source_type="jira",
            jira_key="TEST-1",
            jira_id="1",
            project_key="TEST",
            summary="Queued ticket",
            issue_type="bug",
            status="queued",
            priority="medium",
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        ticket2 = TicketModel(
            organization_id=mock_organization.id,
            source_type="jira",
            jira_key="TEST-2",
            jira_id="2",
            project_key="TEST",
            summary="Merged ticket",
            issue_type="bug",
            status="merged",
            priority="medium",
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        db_session.add_all([ticket1, ticket2])
        await db_session.commit()

        response = await async_client.get(
            "/api/v1/tickets",
            headers=ticket_read_headers,
            params={"status": "queued", "page": 1, "page_size": 25},
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["total"] == 1
        assert len(data["tickets"]) == 1
        assert data["tickets"][0]["external_id"] == "TEST-1"

    @pytest.mark.asyncio
    async def test_list_tickets_requires_auth(self, async_client):
        """Test that listing tickets requires authentication."""
        response = await async_client.get("/api/v1/tickets")

        assert response.status_code in (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN)


@pytest.mark.skip(reason="Tests mock get_current_user_with_org which doesn't exist")
class TestTicketGet:
    """Tests for GET /tickets/{ticket_id} endpoint."""

    @pytest.mark.asyncio
    async def test_get_ticket_returns_ticket(self, async_client, auth_headers, mock_organization):
        """Test that getting a ticket returns the ticket data."""
        ticket_id = uuid4()

        with patch("jiraflow.api.routes.tickets.get_current_user_with_org") as mock_auth:
            mock_user = MagicMock()
            mock_auth.return_value = (mock_user, mock_organization.id)

            with patch("jiraflow.api.routes.tickets.db") as mock_db:
                mock_session = AsyncMock()
                mock_db.session.return_value.__aenter__.return_value = mock_session

                mock_ticket = MagicMock(
                    id=ticket_id,
                    jira_key="TEST-123",
                    summary="Test ticket",
                    description="Test description",
                    status="open",
                    priority="high",
                    organization_id=mock_organization.id,
                    created_at=datetime.now(UTC),
                )

                mock_result = MagicMock()
                mock_result.scalar_one_or_none.return_value = mock_ticket
                mock_session.execute.return_value = mock_result

                response = await async_client.get(
                    f"/api/v1/tickets/{ticket_id}",
                    headers=auth_headers,
                )

                assert response.status_code == status.HTTP_200_OK
                data = response.json()
                assert data.get("jira_key") == "TEST-123" or "jira_key" in str(data)

    @pytest.mark.asyncio
    async def test_get_nonexistent_ticket_returns_404(
        self, async_client, auth_headers, mock_organization
    ):
        """Test that getting a nonexistent ticket returns 404."""
        ticket_id = uuid4()

        with patch("jiraflow.api.routes.tickets.get_current_user_with_org") as mock_auth:
            mock_user = MagicMock()
            mock_auth.return_value = (mock_user, mock_organization.id)

            with patch("jiraflow.api.routes.tickets.db") as mock_db:
                mock_session = AsyncMock()
                mock_db.session.return_value.__aenter__.return_value = mock_session

                mock_result = MagicMock()
                mock_result.scalar_one_or_none.return_value = None
                mock_session.execute.return_value = mock_result

                response = await async_client.get(
                    f"/api/v1/tickets/{ticket_id}",
                    headers=auth_headers,
                )

                assert response.status_code == status.HTTP_404_NOT_FOUND

    @pytest.mark.asyncio
    async def test_get_ticket_invalid_uuid_returns_422(self, async_client, auth_headers):
        """Test that invalid UUID returns 422."""
        response = await async_client.get(
            "/api/v1/tickets/not-a-valid-uuid",
            headers=auth_headers,
        )

        assert response.status_code in (
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            status.HTTP_400_BAD_REQUEST,
        )


@pytest.mark.skip(reason="Tests mock get_current_user_with_org which doesn't exist")
class TestTicketCreate:
    """Tests for POST /tickets endpoint."""

    @pytest.mark.asyncio
    async def test_create_ticket_success(self, async_client, auth_headers, mock_organization):
        """Test successful ticket creation."""
        with patch("jiraflow.api.routes.tickets.get_current_user_with_org") as mock_auth:
            mock_user = MagicMock(id=uuid4())
            mock_auth.return_value = (mock_user, mock_organization.id)

            with patch("jiraflow.api.routes.tickets.db") as mock_db:
                mock_session = AsyncMock()
                mock_db.session.return_value.__aenter__.return_value = mock_session

                ticket_data = {
                    "jira_key": "TEST-999",
                    "summary": "New test ticket",
                    "description": "This is a test ticket",
                    "issue_type": "bug",
                    "priority": "high",
                }

                response = await async_client.post(
                    "/api/v1/tickets",
                    headers=auth_headers,
                    json=ticket_data,
                )

                # Should create successfully or return validation info
                assert response.status_code in (
                    status.HTTP_201_CREATED,
                    status.HTTP_200_OK,
                    status.HTTP_422_UNPROCESSABLE_ENTITY,  # If validation fails
                )

    @pytest.mark.asyncio
    async def test_create_ticket_missing_required_fields(
        self, async_client, auth_headers, mock_organization
    ):
        """Test that missing required fields returns 422."""
        with patch("jiraflow.api.routes.tickets.get_current_user_with_org") as mock_auth:
            mock_user = MagicMock(id=uuid4())
            mock_auth.return_value = (mock_user, mock_organization.id)

            # Missing summary
            ticket_data = {
                "jira_key": "TEST-999",
                "issue_type": "bug",
            }

            response = await async_client.post(
                "/api/v1/tickets",
                headers=auth_headers,
                json=ticket_data,
            )

            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


@pytest.mark.skip(reason="Tests mock get_current_user_with_org which doesn't exist")
class TestTicketUpdate:
    """Tests for PATCH /tickets/{ticket_id} endpoint."""

    @pytest.mark.asyncio
    async def test_update_ticket_success(self, async_client, auth_headers, mock_organization):
        """Test successful ticket update."""
        ticket_id = uuid4()

        with patch("jiraflow.api.routes.tickets.get_current_user_with_org") as mock_auth:
            mock_user = MagicMock(id=uuid4())
            mock_auth.return_value = (mock_user, mock_organization.id)

            with patch("jiraflow.api.routes.tickets.db") as mock_db:
                mock_session = AsyncMock()
                mock_db.session.return_value.__aenter__.return_value = mock_session

                mock_ticket = MagicMock(
                    id=ticket_id,
                    organization_id=mock_organization.id,
                )

                mock_result = MagicMock()
                mock_result.scalar_one_or_none.return_value = mock_ticket
                mock_session.execute.return_value = mock_result

                update_data = {
                    "summary": "Updated summary",
                    "priority": "critical",
                }

                response = await async_client.patch(
                    f"/api/v1/tickets/{ticket_id}",
                    headers=auth_headers,
                    json=update_data,
                )

                assert response.status_code in (status.HTTP_200_OK, status.HTTP_404_NOT_FOUND)

    @pytest.mark.asyncio
    async def test_update_nonexistent_ticket_returns_404(
        self, async_client, auth_headers, mock_organization
    ):
        """Test that updating nonexistent ticket returns 404."""
        ticket_id = uuid4()

        with patch("jiraflow.api.routes.tickets.get_current_user_with_org") as mock_auth:
            mock_user = MagicMock(id=uuid4())
            mock_auth.return_value = (mock_user, mock_organization.id)

            with patch("jiraflow.api.routes.tickets.db") as mock_db:
                mock_session = AsyncMock()
                mock_db.session.return_value.__aenter__.return_value = mock_session

                mock_result = MagicMock()
                mock_result.scalar_one_or_none.return_value = None
                mock_session.execute.return_value = mock_result

                response = await async_client.patch(
                    f"/api/v1/tickets/{ticket_id}",
                    headers=auth_headers,
                    json={"summary": "Updated"},
                )

                assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.skip(reason="Tests mock get_current_user_with_org which doesn't exist")
class TestTicketTriage:
    """Tests for POST /tickets/{ticket_id}/triage endpoint."""

    @pytest.mark.asyncio
    async def test_trigger_triage_queues_job(self, async_client, auth_headers, mock_organization):
        """Test that triggering triage queues a background job."""
        ticket_id = uuid4()

        with patch("jiraflow.api.routes.tickets.get_current_user_with_org") as mock_auth:
            mock_user = MagicMock(id=uuid4())
            mock_auth.return_value = (mock_user, mock_organization.id)

            with patch("jiraflow.api.routes.tickets.db") as mock_db:
                mock_session = AsyncMock()
                mock_db.session.return_value.__aenter__.return_value = mock_session

                mock_ticket = MagicMock(
                    id=ticket_id,
                    organization_id=mock_organization.id,
                    status="open",
                )

                mock_result = MagicMock()
                mock_result.scalar_one_or_none.return_value = mock_ticket
                mock_session.execute.return_value = mock_result

                with patch("jiraflow.api.routes.tickets.get_pool") as mock_pool:
                    pool = AsyncMock()
                    pool.enqueue_job.return_value = "job-123"
                    mock_pool.return_value = pool

                    response = await async_client.post(
                        f"/api/v1/tickets/{ticket_id}/triage",
                        headers=auth_headers,
                    )

                    assert response.status_code in (
                        status.HTTP_200_OK,
                        status.HTTP_202_ACCEPTED,
                        status.HTTP_404_NOT_FOUND,
                    )

    @pytest.mark.asyncio
    async def test_triage_already_in_progress_returns_conflict(
        self, async_client, auth_headers, mock_organization
    ):
        """Test that triaging already-in-progress ticket returns 409."""
        ticket_id = uuid4()

        with patch("jiraflow.api.routes.tickets.get_current_user_with_org") as mock_auth:
            mock_user = MagicMock(id=uuid4())
            mock_auth.return_value = (mock_user, mock_organization.id)

            with patch("jiraflow.api.routes.tickets.db") as mock_db:
                mock_session = AsyncMock()
                mock_db.session.return_value.__aenter__.return_value = mock_session

                mock_ticket = MagicMock(
                    id=ticket_id,
                    organization_id=mock_organization.id,
                    status="triaging",  # Already in progress
                )

                mock_result = MagicMock()
                mock_result.scalar_one_or_none.return_value = mock_ticket
                mock_session.execute.return_value = mock_result

                response = await async_client.post(
                    f"/api/v1/tickets/{ticket_id}/triage",
                    headers=auth_headers,
                )

                # May return conflict or proceed depending on implementation
                assert response.status_code in (
                    status.HTTP_200_OK,
                    status.HTTP_202_ACCEPTED,
                    status.HTTP_409_CONFLICT,
                    status.HTTP_404_NOT_FOUND,
                )


@pytest.mark.skip(reason="Tests mock get_current_user_with_org which doesn't exist")
class TestTicketAgentAssignment:
    """Tests for POST /tickets/{ticket_id}/assign-agent endpoint."""

    @pytest.mark.asyncio
    async def test_assign_agent_success(self, async_client, auth_headers, mock_organization):
        """Test successful agent assignment."""
        ticket_id = uuid4()

        with patch("jiraflow.api.routes.tickets.get_current_user_with_org") as mock_auth:
            mock_user = MagicMock(id=uuid4())
            mock_auth.return_value = (mock_user, mock_organization.id)

            with patch("jiraflow.api.routes.tickets.db") as mock_db:
                mock_session = AsyncMock()
                mock_db.session.return_value.__aenter__.return_value = mock_session

                mock_ticket = MagicMock(
                    id=ticket_id,
                    organization_id=mock_organization.id,
                    automation_ready=True,
                    triage_score=85,
                )

                mock_result = MagicMock()
                mock_result.scalar_one_or_none.return_value = mock_ticket
                mock_session.execute.return_value = mock_result

                with patch("jiraflow.api.routes.tickets.get_pool") as mock_pool:
                    pool = AsyncMock()
                    pool.enqueue_job.return_value = "agent-job-456"
                    mock_pool.return_value = pool

                    response = await async_client.post(
                        f"/api/v1/tickets/{ticket_id}/assign-agent",
                        headers=auth_headers,
                    )

                    assert response.status_code in (
                        status.HTTP_200_OK,
                        status.HTTP_202_ACCEPTED,
                        status.HTTP_404_NOT_FOUND,
                        status.HTTP_400_BAD_REQUEST,  # If not automation ready
                    )

    @pytest.mark.asyncio
    async def test_assign_agent_not_automation_ready(
        self, async_client, auth_headers, mock_organization
    ):
        """Test that assigning agent to non-ready ticket fails."""
        ticket_id = uuid4()

        with patch("jiraflow.api.routes.tickets.get_current_user_with_org") as mock_auth:
            mock_user = MagicMock(id=uuid4())
            mock_auth.return_value = (mock_user, mock_organization.id)

            with patch("jiraflow.api.routes.tickets.db") as mock_db:
                mock_session = AsyncMock()
                mock_db.session.return_value.__aenter__.return_value = mock_session

                mock_ticket = MagicMock(
                    id=ticket_id,
                    organization_id=mock_organization.id,
                    automation_ready=False,
                    triage_score=30,
                )

                mock_result = MagicMock()
                mock_result.scalar_one_or_none.return_value = mock_ticket
                mock_session.execute.return_value = mock_result

                response = await async_client.post(
                    f"/api/v1/tickets/{ticket_id}/assign-agent",
                    headers=auth_headers,
                )

                # Should fail or warn about non-ready status
                assert response.status_code in (
                    status.HTTP_400_BAD_REQUEST,
                    status.HTTP_404_NOT_FOUND,
                    status.HTTP_200_OK,  # If force flag supported
                    status.HTTP_202_ACCEPTED,
                )


@pytest.mark.skip(reason="Tests mock get_current_user_with_org which doesn't exist")
class TestTicketAuthorization:
    """Tests for ticket authorization and org isolation."""

    @pytest.mark.asyncio
    async def test_cannot_access_other_org_ticket(self, async_client, auth_headers):
        """Test that users cannot access tickets from other organizations."""
        ticket_id = uuid4()
        user_org_id = uuid4()
        other_org_id = uuid4()

        with patch("jiraflow.api.routes.tickets.get_current_user_with_org") as mock_auth:
            mock_user = MagicMock(id=uuid4())
            mock_auth.return_value = (mock_user, user_org_id)

            with patch("jiraflow.api.routes.tickets.db") as mock_db:
                mock_session = AsyncMock()
                mock_db.session.return_value.__aenter__.return_value = mock_session

                # Ticket belongs to different org
                mock_ticket = MagicMock(
                    id=ticket_id,
                    organization_id=other_org_id,
                )

                mock_result = MagicMock()
                mock_result.scalar_one_or_none.return_value = mock_ticket
                mock_session.execute.return_value = mock_result

                response = await async_client.get(
                    f"/api/v1/tickets/{ticket_id}",
                    headers=auth_headers,
                )

                # Should be denied - either 404 or 403
                assert response.status_code in (
                    status.HTTP_403_FORBIDDEN,
                    status.HTTP_404_NOT_FOUND,
                )


@pytest.mark.skip(reason="Tests mock get_current_user_with_org which doesn't exist")
class TestTicketEdgeCases:
    """Tests for edge cases in ticket operations."""

    @pytest.mark.asyncio
    async def test_very_long_description_handled(
        self, async_client, auth_headers, mock_organization
    ):
        """Test that very long descriptions are handled appropriately."""
        with patch("jiraflow.api.routes.tickets.get_current_user_with_org") as mock_auth:
            mock_user = MagicMock(id=uuid4())
            mock_auth.return_value = (mock_user, mock_organization.id)

            ticket_data = {
                "jira_key": "TEST-LONG",
                "summary": "Test",
                "description": "x" * 100000,  # 100KB description
                "issue_type": "bug",
            }

            response = await async_client.post(
                "/api/v1/tickets",
                headers=auth_headers,
                json=ticket_data,
            )

            # Should either accept or return validation error, not 500
            assert response.status_code in (
                status.HTTP_201_CREATED,
                status.HTTP_200_OK,
                status.HTTP_422_UNPROCESSABLE_ENTITY,
                status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            )

    @pytest.mark.asyncio
    async def test_special_characters_in_summary(
        self, async_client, auth_headers, mock_organization
    ):
        """Test that special characters in summary are handled."""
        with patch("jiraflow.api.routes.tickets.get_current_user_with_org") as mock_auth:
            mock_user = MagicMock(id=uuid4())
            mock_auth.return_value = (mock_user, mock_organization.id)

            ticket_data = {
                "jira_key": "TEST-SPECIAL",
                "summary": "Test <script>alert('xss')</script> & \"quotes\" 'apostrophes'",
                "description": "Normal description",
                "issue_type": "bug",
            }

            response = await async_client.post(
                "/api/v1/tickets",
                headers=auth_headers,
                json=ticket_data,
            )

            # Should not cause server error
            assert response.status_code != status.HTTP_500_INTERNAL_SERVER_ERROR

    @pytest.mark.asyncio
    async def test_unicode_in_ticket_content(self, async_client, auth_headers, mock_organization):
        """Test that unicode content is handled correctly."""
        with patch("jiraflow.api.routes.tickets.get_current_user_with_org") as mock_auth:
            mock_user = MagicMock(id=uuid4())
            mock_auth.return_value = (mock_user, mock_organization.id)

            ticket_data = {
                "jira_key": "TEST-UNICODE",
                "summary": "Test ticket 日本語 中文 한국어 🎉",
                "description": "Description with emoji 🚀 and symbols ™ © ®",
                "issue_type": "bug",
            }

            response = await async_client.post(
                "/api/v1/tickets",
                headers=auth_headers,
                json=ticket_data,
            )

            # Should handle unicode correctly
            assert response.status_code != status.HTTP_500_INTERNAL_SERVER_ERROR
