# SPDX-License-Identifier: MIT
"""
Workflow Template Library

Pre-built workflow templates for common use cases.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class TemplateCategory(str, Enum):
    """Categories of workflow templates."""

    TICKET_AUTOMATION = "ticket_automation"
    PR_WORKFLOW = "pr_workflow"
    RELEASE_MANAGEMENT = "release_management"
    TEAM_NOTIFICATIONS = "team_notifications"
    QUALITY_ASSURANCE = "quality_assurance"
    SUPPORT = "support"
    INTEGRATIONS = "integrations"
    CUSTOM = "custom"


@dataclass
class TemplateVariable:
    """A variable that can be configured when using a template."""

    name: str
    label: str
    description: str
    type: str  # string, number, boolean, select, etc.
    required: bool = True
    default: Any = None
    options: list[dict[str, str]] = field(default_factory=list)


@dataclass
class WorkflowTemplate:
    """A reusable workflow template."""

    id: str
    name: str
    description: str
    category: TemplateCategory

    # Template definition (serialized workflow)
    workflow_definition: dict[str, Any]

    # Configurable variables
    variables: list[TemplateVariable]

    # Metadata
    icon: str = ""
    color: str = "#3b82f6"
    tags: list[str] = field(default_factory=list)

    # Usage info
    use_count: int = 0
    rating: float = 0.0

    # Source
    created_by: str = "system"
    created_at: datetime = field(default_factory=datetime.utcnow)
    featured: bool = False

    def instantiate(self, variables: dict[str, Any]) -> dict[str, Any]:
        """Create a workflow instance from this template with variables."""
        import json

        # Deep copy the workflow definition
        workflow_str = json.dumps(self.workflow_definition)

        # Replace variable placeholders
        for var in self.variables:
            value = variables.get(var.name, var.default)
            placeholder = f"${{{var.name}}}"
            workflow_str = workflow_str.replace(placeholder, str(value) if value else "")

        # Parse back to dict
        workflow = json.loads(workflow_str)

        # Generate new IDs
        workflow["id"] = str(uuid.uuid4())
        workflow["name"] = variables.get("workflow_name", f"{self.name} Instance")

        return workflow

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "category": self.category.value,
            "icon": self.icon,
            "color": self.color,
            "tags": self.tags,
            "variables": [
                {
                    "name": v.name,
                    "label": v.label,
                    "description": v.description,
                    "type": v.type,
                    "required": v.required,
                    "default": v.default,
                    "options": v.options,
                }
                for v in self.variables
            ],
            "useCount": self.use_count,
            "rating": self.rating,
            "createdBy": self.created_by,
            "createdAt": self.created_at.isoformat(),
            "featured": self.featured,
        }


class TemplateLibrary:
    """
    Library of workflow templates.

    Features:
    - Browse templates by category
    - Search templates
    - Rate and track usage
    - Create custom templates
    """

    def __init__(self) -> None:
        self._templates: dict[str, WorkflowTemplate] = {}
        self._load_builtin_templates()

    def _load_builtin_templates(self) -> None:
        """Load built-in workflow templates."""
        # Auto PR Creation
        self.register(
            WorkflowTemplate(
                id="auto-pr-creation",
                name="Auto PR Creation",
                description="Automatically create pull requests when tickets are marked ready for development",
                category=TemplateCategory.PR_WORKFLOW,
                icon="git-pull-request",
                color="#3b82f6",
                tags=["pr", "automation", "development"],
                featured=True,
                variables=[
                    TemplateVariable(
                        name="project_key",
                        label="Project Key",
                        description="Jira project key to monitor",
                        type="string",
                    ),
                    TemplateVariable(
                        name="trigger_status",
                        label="Trigger Status",
                        description="Status that triggers PR creation",
                        type="string",
                        default="Ready for Development",
                    ),
                    TemplateVariable(
                        name="repository",
                        label="Repository",
                        description="GitHub repository (owner/repo)",
                        type="string",
                    ),
                    TemplateVariable(
                        name="base_branch",
                        label="Base Branch",
                        description="Base branch for PRs",
                        type="string",
                        default="main",
                    ),
                ],
                workflow_definition={
                    "nodes": [
                        {
                            "id": "trigger-1",
                            "type": "trigger_ticket_updated",
                            "name": "Ticket Status Changed",
                            "position": {"x": 100, "y": 100},
                            "config": {
                                "inputs": {
                                    "project_key": "${project_key}",
                                    "status": "${trigger_status}",
                                }
                            },
                        },
                        {
                            "id": "action-1",
                            "type": "action_create_pr",
                            "name": "Create Pull Request",
                            "position": {"x": 400, "y": 100},
                            "config": {
                                "inputs": {
                                    "repository": "${repository}",
                                    "base_branch": "${base_branch}",
                                }
                            },
                        },
                        {
                            "id": "action-2",
                            "type": "action_update_ticket",
                            "name": "Update Ticket",
                            "position": {"x": 700, "y": 100},
                            "config": {
                                "inputs": {
                                    "status": "In Progress",
                                }
                            },
                        },
                    ],
                    "edges": [
                        {
                            "id": "edge-1",
                            "source": "trigger-1",
                            "target": "action-1",
                        },
                        {
                            "id": "edge-2",
                            "source": "action-1",
                            "target": "action-2",
                        },
                    ],
                },
            )
        )

        # Bug Triage
        self.register(
            WorkflowTemplate(
                id="bug-triage",
                name="Automated Bug Triage",
                description="AI-powered bug triage and assignment based on content analysis",
                category=TemplateCategory.TICKET_AUTOMATION,
                icon="bug",
                color="#ef4444",
                tags=["bug", "triage", "ai", "automation"],
                featured=True,
                variables=[
                    TemplateVariable(
                        name="project_key",
                        label="Project Key",
                        description="Jira project key",
                        type="string",
                    ),
                    TemplateVariable(
                        name="default_assignee",
                        label="Default Assignee",
                        description="Default assignee for unassigned bugs",
                        type="string",
                        required=False,
                    ),
                ],
                workflow_definition={
                    "nodes": [
                        {
                            "id": "trigger-1",
                            "type": "trigger_ticket_created",
                            "name": "Bug Created",
                            "position": {"x": 100, "y": 200},
                            "config": {
                                "inputs": {
                                    "project_key": "${project_key}",
                                    "issue_types": ["Bug"],
                                }
                            },
                        },
                        {
                            "id": "action-1",
                            "type": "action_ai_analyze",
                            "name": "AI Analysis",
                            "position": {"x": 400, "y": 200},
                            "config": {
                                "inputs": {
                                    "prompt": "Analyze this bug report and determine: 1) Severity (critical/high/medium/low), 2) Component affected, 3) Suggested assignee based on component",
                                }
                            },
                        },
                        {
                            "id": "condition-1",
                            "type": "condition",
                            "name": "Is Critical?",
                            "position": {"x": 700, "y": 200},
                            "config": {
                                "inputs": {
                                    "condition": "analysis.severity == 'critical'",
                                }
                            },
                        },
                        {
                            "id": "action-2",
                            "type": "action_update_ticket",
                            "name": "Set Priority Critical",
                            "position": {"x": 1000, "y": 100},
                            "config": {
                                "inputs": {
                                    "priority": "Highest",
                                    "labels": ["critical"],
                                }
                            },
                        },
                        {
                            "id": "action-3",
                            "type": "action_send_notification",
                            "name": "Alert Team",
                            "position": {"x": 1300, "y": 100},
                            "config": {
                                "inputs": {
                                    "channel": "#critical-bugs",
                                    "message": "Critical bug created: {{ticket.key}}",
                                }
                            },
                        },
                        {
                            "id": "action-4",
                            "type": "action_update_ticket",
                            "name": "Set Priority Normal",
                            "position": {"x": 1000, "y": 300},
                            "config": {
                                "inputs": {
                                    "priority": "{{analysis.severity}}",
                                }
                            },
                        },
                    ],
                    "edges": [
                        {"id": "e1", "source": "trigger-1", "target": "action-1"},
                        {"id": "e2", "source": "action-1", "target": "condition-1"},
                        {"id": "e3", "source": "condition-1", "target": "action-2", "label": "Yes"},
                        {"id": "e4", "source": "condition-1", "target": "action-4", "label": "No"},
                        {"id": "e5", "source": "action-2", "target": "action-3"},
                    ],
                },
            )
        )

        # Release Notes Generator
        self.register(
            WorkflowTemplate(
                id="release-notes",
                name="Release Notes Generator",
                description="Automatically generate release notes from completed tickets",
                category=TemplateCategory.RELEASE_MANAGEMENT,
                icon="file-text",
                color="#10b981",
                tags=["release", "documentation", "ai"],
                variables=[
                    TemplateVariable(
                        name="project_key",
                        label="Project Key",
                        description="Jira project key",
                        type="string",
                    ),
                    TemplateVariable(
                        name="fix_version",
                        label="Fix Version",
                        description="Version to generate notes for",
                        type="string",
                    ),
                    TemplateVariable(
                        name="output_format",
                        label="Output Format",
                        description="Format for release notes",
                        type="select",
                        default="markdown",
                        options=[
                            {"value": "markdown", "label": "Markdown"},
                            {"value": "html", "label": "HTML"},
                            {"value": "confluence", "label": "Confluence"},
                        ],
                    ),
                ],
                workflow_definition={
                    "nodes": [
                        {
                            "id": "trigger-1",
                            "type": "trigger_manual",
                            "name": "Manual Trigger",
                            "position": {"x": 100, "y": 150},
                        },
                        {
                            "id": "action-1",
                            "type": "action_ai_generate",
                            "name": "Generate Notes",
                            "position": {"x": 400, "y": 150},
                            "config": {
                                "inputs": {
                                    "prompt": "Generate release notes for version ${fix_version} including: features, bug fixes, improvements, breaking changes",
                                    "format": "${output_format}",
                                }
                            },
                        },
                    ],
                    "edges": [
                        {"id": "e1", "source": "trigger-1", "target": "action-1"},
                    ],
                },
            )
        )

        # Sprint Notifications
        self.register(
            WorkflowTemplate(
                id="sprint-notifications",
                name="Sprint Event Notifications",
                description="Send team notifications for sprint events",
                category=TemplateCategory.TEAM_NOTIFICATIONS,
                icon="bell",
                color="#f59e0b",
                tags=["sprint", "notifications", "team"],
                variables=[
                    TemplateVariable(
                        name="slack_channel",
                        label="Slack Channel",
                        description="Channel for notifications",
                        type="string",
                        default="#team-updates",
                    ),
                    TemplateVariable(
                        name="daily_standup_time",
                        label="Daily Standup Time",
                        description="Time for daily summary",
                        type="string",
                        default="09:00",
                    ),
                ],
                workflow_definition={
                    "nodes": [
                        {
                            "id": "trigger-1",
                            "type": "trigger_schedule",
                            "name": "Daily Schedule",
                            "position": {"x": 100, "y": 150},
                            "config": {
                                "inputs": {
                                    "cron": "0 ${daily_standup_time} * * 1-5",
                                }
                            },
                        },
                        {
                            "id": "action-1",
                            "type": "action_ai_generate",
                            "name": "Generate Summary",
                            "position": {"x": 400, "y": 150},
                            "config": {
                                "inputs": {
                                    "prompt": "Generate a daily standup summary including: what was done yesterday, what's planned for today, any blockers",
                                }
                            },
                        },
                        {
                            "id": "action-2",
                            "type": "action_send_notification",
                            "name": "Send to Slack",
                            "position": {"x": 700, "y": 150},
                            "config": {
                                "inputs": {
                                    "channel": "${slack_channel}",
                                }
                            },
                        },
                    ],
                    "edges": [
                        {"id": "e1", "source": "trigger-1", "target": "action-1"},
                        {"id": "e2", "source": "action-1", "target": "action-2"},
                    ],
                },
            )
        )

        # Code Review Reminder
        self.register(
            WorkflowTemplate(
                id="code-review-reminder",
                name="Code Review Reminder",
                description="Remind team members about pending code reviews",
                category=TemplateCategory.QUALITY_ASSURANCE,
                icon="eye",
                color="#8b5cf6",
                tags=["pr", "review", "reminder"],
                variables=[
                    TemplateVariable(
                        name="hours_threshold",
                        label="Hours Threshold",
                        description="Hours before sending reminder",
                        type="number",
                        default=24,
                    ),
                    TemplateVariable(
                        name="notification_channel",
                        label="Notification Channel",
                        description="Where to send reminders",
                        type="select",
                        default="slack",
                        options=[
                            {"value": "slack", "label": "Slack"},
                            {"value": "email", "label": "Email"},
                            {"value": "both", "label": "Both"},
                        ],
                    ),
                ],
                workflow_definition={
                    "nodes": [
                        {
                            "id": "trigger-1",
                            "type": "trigger_schedule",
                            "name": "Check Hourly",
                            "position": {"x": 100, "y": 150},
                            "config": {"inputs": {"cron": "0 * * * *"}},
                        },
                    ],
                    "edges": [],
                },
            )
        )

        # Support Escalation
        self.register(
            WorkflowTemplate(
                id="support-escalation",
                name="Support Ticket Escalation",
                description="Automatically escalate support tickets based on SLA",
                category=TemplateCategory.SUPPORT,
                icon="alert-triangle",
                color="#ec4899",
                tags=["support", "sla", "escalation"],
                variables=[
                    TemplateVariable(
                        name="sla_hours",
                        label="SLA Hours",
                        description="Hours before escalation",
                        type="number",
                        default=4,
                    ),
                    TemplateVariable(
                        name="escalation_group",
                        label="Escalation Group",
                        description="Group to escalate to",
                        type="string",
                    ),
                ],
                workflow_definition={
                    "nodes": [],
                    "edges": [],
                },
            )
        )

    def register(self, template: WorkflowTemplate) -> None:
        """Register a template."""
        self._templates[template.id] = template

    def get(self, template_id: str) -> WorkflowTemplate | None:
        """Get template by ID."""
        return self._templates.get(template_id)

    def list(
        self,
        category: TemplateCategory | None = None,
        search: str | None = None,
        featured_only: bool = False,
    ) -> list[WorkflowTemplate]:
        """List templates with optional filtering."""
        templates = list(self._templates.values())

        if category:
            templates = [t for t in templates if t.category == category]

        if featured_only:
            templates = [t for t in templates if t.featured]

        if search:
            search_lower = search.lower()
            templates = [
                t
                for t in templates
                if search_lower in t.name.lower()
                or search_lower in t.description.lower()
                or any(search_lower in tag.lower() for tag in t.tags)
            ]

        return templates

    def get_categories(self) -> list[dict[str, Any]]:
        """Get all categories with counts."""
        counts: dict[TemplateCategory, int] = {}
        for template in self._templates.values():
            counts[template.category] = counts.get(template.category, 0) + 1

        return [
            {
                "category": cat.value,
                "name": cat.name.replace("_", " ").title(),
                "count": counts.get(cat, 0),
            }
            for cat in TemplateCategory
        ]

    def use_template(
        self,
        template_id: str,
        variables: dict[str, Any],
    ) -> dict[str, Any] | None:
        """Use a template to create a workflow."""
        template = self.get(template_id)
        if not template:
            return None

        # Increment use count
        template.use_count += 1

        # Create workflow instance
        return template.instantiate(variables)

    def create_custom_template(
        self,
        name: str,
        description: str,
        category: TemplateCategory,
        workflow_definition: dict[str, Any],
        variables: list[TemplateVariable] | None = None,
        **kwargs: Any,
    ) -> WorkflowTemplate:
        """Create a custom template from a workflow."""
        template = WorkflowTemplate(
            id=str(uuid.uuid4()),
            name=name,
            description=description,
            category=category,
            workflow_definition=workflow_definition,
            variables=variables or [],
            created_by="user",
            **kwargs,
        )
        self.register(template)
        return template


# Global template library instance
template_library = TemplateLibrary()
