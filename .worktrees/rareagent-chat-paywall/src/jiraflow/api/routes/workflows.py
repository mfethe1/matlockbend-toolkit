# SPDX-License-Identifier: MIT
"""
No-Code Workflow API Routes

Endpoints for visual workflow building and management.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from jiraflow.nocode.simulator import (
    SimulationMode,
    SimulationPresets,
    WorkflowSimulator,
)
from jiraflow.nocode.templates import (
    TemplateCategory,
    template_library,
)
from jiraflow.nocode.workflow import (
    Workflow,
    get_available_nodes,
)

router = APIRouter(prefix="/workflows", tags=["workflows"])


# =============================================================================
# Request/Response Models
# =============================================================================


class WorkflowCreate(BaseModel):
    """Create workflow request."""

    name: str
    description: str = ""
    nodes: list[dict[str, Any]] = Field(default_factory=list)
    edges: list[dict[str, Any]] = Field(default_factory=list)
    variables: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)


class WorkflowUpdate(BaseModel):
    """Update workflow request."""

    name: str | None = None
    description: str | None = None
    nodes: list[dict[str, Any]] | None = None
    edges: list[dict[str, Any]] | None = None
    variables: dict[str, Any] | None = None
    enabled: bool | None = None


class SimulateRequest(BaseModel):
    """Simulate workflow request."""

    trigger_data: dict[str, Any]
    variables: dict[str, Any] = Field(default_factory=dict)
    mode: str = "full"  # full, step_by_step, dry_run


class TemplateInstantiateRequest(BaseModel):
    """Instantiate template request."""

    template_id: str
    variables: dict[str, Any]
    workflow_name: str | None = None


# =============================================================================
# In-memory storage (replace with database in production)
# =============================================================================

_workflows: dict[str, Workflow] = {}
_simulator = WorkflowSimulator()


# =============================================================================
# Node Types & Templates (MUST come before /{workflow_id} routes)
# =============================================================================


@router.get("/nodes/available")
async def get_node_types() -> list[dict[str, Any]]:
    """Get available node types."""
    return get_available_nodes()


@router.get("/templates")
async def list_templates(
    category: str | None = None,
    search: str | None = None,
    featured: bool = False,
) -> list[dict[str, Any]]:
    """List workflow templates."""
    cat = TemplateCategory(category) if category else None
    templates = template_library.list(
        category=cat,
        search=search,
        featured_only=featured,
    )

    return [t.to_dict() for t in templates]


@router.get("/templates/categories")
async def get_template_categories() -> list[dict[str, Any]]:
    """Get template categories."""
    return template_library.get_categories()


@router.get("/templates/{template_id}")
async def get_template(template_id: str) -> dict[str, Any]:
    """Get template by ID."""
    template = template_library.get(template_id)
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found",
        )

    return template.to_dict()


@router.post("/templates/{template_id}/instantiate")
async def instantiate_template(
    template_id: str,
    data: TemplateInstantiateRequest,
) -> dict[str, Any]:
    """Create workflow from template."""
    if data.workflow_name:
        data.variables["workflow_name"] = data.workflow_name

    workflow_dict = template_library.use_template(template_id, data.variables)
    if not workflow_dict:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found",
        )

    workflow = Workflow.from_dict(workflow_dict)
    _workflows[workflow.id] = workflow

    return workflow.to_dict()


@router.get("/simulation/presets")
async def get_simulation_presets() -> dict[str, Any]:
    """Get simulation presets for testing."""
    return {
        "ticket_created": SimulationPresets.ticket_created(),
        "ticket_updated": SimulationPresets.ticket_updated(),
        "pr_opened": SimulationPresets.pr_opened(),
        "scheduled": SimulationPresets.scheduled(),
    }


# =============================================================================
# Workflow CRUD Endpoints
# =============================================================================


@router.get("/")
async def list_workflows(
    organization_id: str = Query(...),
    enabled: bool | None = None,
    tag: str | None = None,
    skip: int = 0,
    limit: int = 50,
) -> dict[str, Any]:
    """List workflows for an organization."""
    workflows = list(_workflows.values())

    if enabled is not None:
        workflows = [w for w in workflows if w.enabled == enabled]

    if tag:
        workflows = [w for w in workflows if tag in w.tags]

    total = len(workflows)
    workflows = workflows[skip : skip + limit]

    return {
        "items": [w.to_dict() for w in workflows],
        "total": total,
        "skip": skip,
        "limit": limit,
    }


@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_workflow(
    data: WorkflowCreate,
    organization_id: str = Query(...),
) -> dict[str, Any]:
    """Create a new workflow."""
    workflow = Workflow.from_dict(
        {
            "id": f"wf_{len(_workflows) + 1}",
            "name": data.name,
            "description": data.description,
            "nodes": data.nodes,
            "edges": data.edges,
            "variables": data.variables,
            "tags": data.tags,
        }
    )

    # Validate workflow
    errors = workflow.validate()
    if errors:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"errors": errors},
        )

    _workflows[workflow.id] = workflow

    return workflow.to_dict()


@router.get("/{workflow_id}")
async def get_workflow(workflow_id: str) -> dict[str, Any]:
    """Get workflow by ID."""
    workflow = _workflows.get(workflow_id)
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found",
        )

    return workflow.to_dict()


@router.put("/{workflow_id}")
async def update_workflow(
    workflow_id: str,
    data: WorkflowUpdate,
) -> dict[str, Any]:
    """Update a workflow."""
    workflow = _workflows.get(workflow_id)
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found",
        )

    if data.name is not None:
        workflow.name = data.name
    if data.description is not None:
        workflow.description = data.description
    if data.nodes is not None:
        workflow.nodes = [workflow.nodes[0].__class__.from_dict(n) for n in data.nodes]
    if data.edges is not None:
        workflow.edges = [workflow.edges[0].__class__.from_dict(e) for e in data.edges]
    if data.variables is not None:
        workflow.variables = data.variables
    if data.enabled is not None:
        workflow.enabled = data.enabled

    return workflow.to_dict()


@router.delete("/{workflow_id}", status_code=status.HTTP_204_NO_CONTENT, response_model=None)
async def delete_workflow(workflow_id: str):
    """Delete a workflow."""
    if workflow_id not in _workflows:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found",
        )

    del _workflows[workflow_id]


# =============================================================================
# Workflow Simulation
# =============================================================================


@router.post("/{workflow_id}/simulate")
async def simulate_workflow(
    workflow_id: str,
    data: SimulateRequest,
) -> dict[str, Any]:
    """Simulate workflow execution."""
    workflow = _workflows.get(workflow_id)
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found",
        )

    mode_map = {
        "full": SimulationMode.FULL,
        "step_by_step": SimulationMode.STEP_BY_STEP,
        "dry_run": SimulationMode.DRY_RUN,
    }

    result = await _simulator.simulate(
        workflow=workflow.to_dict(),
        trigger_data=data.trigger_data,
        mode=mode_map.get(data.mode, SimulationMode.FULL),
        variables=data.variables,
    )

    return result.to_dict()


@router.get("/{workflow_id}/validate")
async def validate_workflow(workflow_id: str) -> dict[str, Any]:
    """Validate workflow structure."""
    workflow = _workflows.get(workflow_id)
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found",
        )

    errors = workflow.validate()

    return {
        "valid": len(errors) == 0,
        "errors": errors,
    }
