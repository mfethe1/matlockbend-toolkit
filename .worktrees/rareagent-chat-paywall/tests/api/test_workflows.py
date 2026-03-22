# SPDX-License-Identifier: MIT
"""Tests for No-Code Workflow API routes."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from jiraflow.api.routes.workflows import _workflows, router


@pytest.fixture
def app():
    """Create test application."""
    app = FastAPI()
    app.include_router(router)
    return app


@pytest.fixture
def client(app):
    """Create test client."""
    return TestClient(app)


@pytest.fixture(autouse=True)
def clear_workflows():
    """Clear workflows before each test."""
    _workflows.clear()
    yield
    _workflows.clear()


class TestWorkflowCRUD:
    """Tests for workflow CRUD operations."""

    def test_list_workflows_empty(self, client):
        """Test listing workflows when none exist."""
        response = client.get("/workflows?organization_id=org-1")

        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0

    def test_create_workflow(self, client):
        """Test creating a workflow."""
        response = client.post(
            "/workflows?organization_id=org-1",
            json={
                "name": "Test Workflow",
                "description": "A test workflow",
                "nodes": [
                    {
                        "id": "t1",
                        "type": "trigger_ticket_created",
                        "name": "Trigger",
                        "position": {"x": 0, "y": 0},
                    }
                ],
                "edges": [],
                "tags": ["test"],
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test Workflow"
        assert "id" in data

    def test_create_workflow_validation_error(self, client):
        """Test creating invalid workflow returns error."""
        response = client.post(
            "/workflows?organization_id=org-1",
            json={
                "name": "Invalid Workflow",
                "nodes": [],  # No trigger node
                "edges": [],
            },
        )

        assert response.status_code == 400
        data = response.json()
        assert "errors" in data["detail"]

    def test_get_workflow(self, client):
        """Test getting a workflow by ID."""
        # Create workflow first
        create_response = client.post(
            "/workflows?organization_id=org-1",
            json={
                "name": "Test",
                "nodes": [
                    {
                        "id": "t1",
                        "type": "trigger_ticket_created",
                        "name": "Trigger",
                        "position": {"x": 0, "y": 0},
                    }
                ],
                "edges": [],
            },
        )
        workflow_id = create_response.json()["id"]

        response = client.get(f"/workflows/{workflow_id}")

        assert response.status_code == 200
        assert response.json()["name"] == "Test"

    def test_get_workflow_not_found(self, client):
        """Test getting nonexistent workflow."""
        response = client.get("/workflows/nonexistent")

        assert response.status_code == 404

    def test_update_workflow(self, client):
        """Test updating a workflow."""
        # Create workflow
        create_response = client.post(
            "/workflows?organization_id=org-1",
            json={
                "name": "Original",
                "nodes": [
                    {
                        "id": "t1",
                        "type": "trigger_ticket_created",
                        "name": "Trigger",
                        "position": {"x": 0, "y": 0},
                    }
                ],
                "edges": [],
            },
        )
        workflow_id = create_response.json()["id"]

        response = client.put(
            f"/workflows/{workflow_id}",
            json={
                "name": "Updated",
                "description": "New description",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated"
        assert data["description"] == "New description"

    def test_delete_workflow(self, client):
        """Test deleting a workflow."""
        # Create workflow
        create_response = client.post(
            "/workflows?organization_id=org-1",
            json={
                "name": "To Delete",
                "nodes": [
                    {
                        "id": "t1",
                        "type": "trigger_ticket_created",
                        "name": "Trigger",
                        "position": {"x": 0, "y": 0},
                    }
                ],
                "edges": [],
            },
        )
        workflow_id = create_response.json()["id"]

        response = client.delete(f"/workflows/{workflow_id}")

        assert response.status_code == 204

        # Verify deleted
        get_response = client.get(f"/workflows/{workflow_id}")
        assert get_response.status_code == 404

    def test_delete_workflow_not_found(self, client):
        """Test deleting nonexistent workflow."""
        response = client.delete("/workflows/nonexistent")

        assert response.status_code == 404


class TestWorkflowSimulation:
    """Tests for workflow simulation endpoints."""

    def test_simulate_workflow(self, client):
        """Test simulating a workflow."""
        # Create workflow
        create_response = client.post(
            "/workflows?organization_id=org-1",
            json={
                "name": "Simulation Test",
                "nodes": [
                    {
                        "id": "t1",
                        "type": "trigger_ticket_created",
                        "name": "Trigger",
                        "position": {"x": 0, "y": 0},
                    },
                    {
                        "id": "a1",
                        "type": "action_create_pr",
                        "name": "Create PR",
                        "position": {"x": 100, "y": 0},
                    },
                ],
                "edges": [{"id": "e1", "source": "t1", "target": "a1"}],
            },
        )
        workflow_id = create_response.json()["id"]

        response = client.post(
            f"/workflows/{workflow_id}/simulate",
            json={
                "trigger_data": {"ticket": {"key": "TEST-1"}},
                "mode": "full",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert "steps" in data
        assert data["workflowId"] == workflow_id

    def test_simulate_dry_run(self, client):
        """Test dry run simulation."""
        # Create workflow
        create_response = client.post(
            "/workflows?organization_id=org-1",
            json={
                "name": "Dry Run Test",
                "nodes": [
                    {
                        "id": "t1",
                        "type": "trigger_manual",
                        "name": "Manual",
                        "position": {"x": 0, "y": 0},
                    }
                ],
                "edges": [],
            },
        )
        workflow_id = create_response.json()["id"]

        response = client.post(
            f"/workflows/{workflow_id}/simulate",
            json={
                "trigger_data": {},
                "mode": "dry_run",
            },
        )

        assert response.status_code == 200
        assert response.json()["success"] is True

    def test_simulate_workflow_not_found(self, client):
        """Test simulating nonexistent workflow."""
        response = client.post(
            "/workflows/nonexistent/simulate",
            json={"trigger_data": {}},
        )

        assert response.status_code == 404

    def test_validate_workflow(self, client):
        """Test workflow validation endpoint."""
        # Create valid workflow
        create_response = client.post(
            "/workflows?organization_id=org-1",
            json={
                "name": "Valid Workflow",
                "nodes": [
                    {
                        "id": "t1",
                        "type": "trigger_ticket_created",
                        "name": "Trigger",
                        "position": {"x": 0, "y": 0},
                    }
                ],
                "edges": [],
            },
        )
        workflow_id = create_response.json()["id"]

        response = client.get(f"/workflows/{workflow_id}/validate")

        assert response.status_code == 200
        data = response.json()
        assert data["valid"] is True
        assert data["errors"] == []


class TestNodeTypes:
    """Tests for node types endpoint."""

    def test_get_node_types(self, client):
        """Test getting available node types."""
        response = client.get("/workflows/nodes/available")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0
        assert all("type" in n for n in data)


class TestTemplates:
    """Tests for workflow templates."""

    def test_list_templates(self, client):
        """Test listing templates."""
        response = client.get("/workflows/templates")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

    def test_list_templates_by_category(self, client):
        """Test filtering templates by category."""
        response = client.get("/workflows/templates?category=pr_workflow")

        assert response.status_code == 200
        data = response.json()
        assert all(t["category"] == "pr_workflow" for t in data)

    def test_list_templates_featured(self, client):
        """Test listing featured templates."""
        response = client.get("/workflows/templates?featured=true")

        assert response.status_code == 200
        data = response.json()
        assert all(t["featured"] is True for t in data)

    def test_list_templates_search(self, client):
        """Test searching templates."""
        response = client.get("/workflows/templates?search=bug")

        assert response.status_code == 200
        data = response.json()
        assert len(data) > 0

    def test_get_template_categories(self, client):
        """Test getting template categories."""
        response = client.get("/workflows/templates/categories")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert all("category" in c and "count" in c for c in data)

    def test_get_template(self, client):
        """Test getting a template by ID."""
        response = client.get("/workflows/templates/auto-pr-creation")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == "auto-pr-creation"
        assert "variables" in data

    def test_get_template_not_found(self, client):
        """Test getting nonexistent template."""
        response = client.get("/workflows/templates/nonexistent")

        assert response.status_code == 404

    def test_instantiate_template(self, client):
        """Test instantiating a template."""
        response = client.post(
            "/workflows/templates/auto-pr-creation/instantiate",
            json={
                "template_id": "auto-pr-creation",
                "variables": {
                    "project_key": "TEST",
                    "repository": "org/repo",
                },
                "workflow_name": "My PR Workflow",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "My PR Workflow"
        assert "id" in data

    def test_instantiate_template_not_found(self, client):
        """Test instantiating nonexistent template."""
        response = client.post(
            "/workflows/templates/nonexistent/instantiate",
            json={
                "template_id": "nonexistent",
                "variables": {},
            },
        )

        assert response.status_code == 404


class TestSimulationPresets:
    """Tests for simulation presets."""

    def test_get_simulation_presets(self, client):
        """Test getting simulation presets."""
        response = client.get("/workflows/simulation/presets")

        assert response.status_code == 200
        data = response.json()
        assert "ticket_created" in data
        assert "ticket_updated" in data
        assert "pr_opened" in data
        assert "scheduled" in data

    def test_preset_ticket_created_structure(self, client):
        """Test ticket_created preset structure."""
        response = client.get("/workflows/simulation/presets")
        data = response.json()

        ticket_created = data["ticket_created"]
        assert "ticket" in ticket_created
        assert "key" in ticket_created["ticket"]
        assert "project" in ticket_created


class TestListWorkflowsFiltering:
    """Tests for workflow listing with filters."""

    def test_list_workflows_with_tag(self, client):
        """Test filtering workflows by tag."""
        # Create workflows with different tags
        client.post(
            "/workflows?organization_id=org-1",
            json={
                "name": "Tagged",
                "nodes": [
                    {
                        "id": "t1",
                        "type": "trigger_ticket_created",
                        "name": "T",
                        "position": {"x": 0, "y": 0},
                    }
                ],
                "edges": [],
                "tags": ["automation"],
            },
        )

        response = client.get("/workflows?organization_id=org-1&tag=automation")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1

    def test_list_workflows_pagination(self, client):
        """Test workflow pagination."""
        # Create multiple workflows
        for i in range(5):
            client.post(
                "/workflows?organization_id=org-1",
                json={
                    "name": f"Workflow {i}",
                    "nodes": [
                        {
                            "id": "t1",
                            "type": "trigger_ticket_created",
                            "name": "T",
                            "position": {"x": 0, "y": 0},
                        }
                    ],
                    "edges": [],
                },
            )

        response = client.get("/workflows?organization_id=org-1&skip=2&limit=2")

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 2
        assert data["skip"] == 2
        assert data["limit"] == 2
