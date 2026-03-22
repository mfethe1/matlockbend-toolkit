# SPDX-License-Identifier: MIT
"""Tests for workflow template library."""


from jiraflow.nocode.templates import (
    TemplateCategory,
    TemplateLibrary,
    TemplateVariable,
    WorkflowTemplate,
)


class TestTemplateVariable:
    """Tests for TemplateVariable."""

    def test_create_simple_variable(self):
        """Test creating a simple variable."""
        var = TemplateVariable(
            name="project_key",
            label="Project Key",
            description="Jira project key",
            type="string",
        )

        assert var.name == "project_key"
        assert var.label == "Project Key"
        assert var.required is True
        assert var.default is None

    def test_create_variable_with_options(self):
        """Test creating a variable with select options."""
        var = TemplateVariable(
            name="format",
            label="Output Format",
            description="Format for output",
            type="select",
            default="markdown",
            options=[
                {"value": "markdown", "label": "Markdown"},
                {"value": "html", "label": "HTML"},
            ],
        )

        assert var.type == "select"
        assert var.default == "markdown"
        assert len(var.options) == 2


class TestWorkflowTemplate:
    """Tests for WorkflowTemplate."""

    def test_create_template(self):
        """Test creating a workflow template."""
        template = WorkflowTemplate(
            id="test-template",
            name="Test Template",
            description="A test template",
            category=TemplateCategory.TICKET_AUTOMATION,
            workflow_definition={
                "nodes": [{"id": "n1", "type": "trigger"}],
                "edges": [],
            },
            variables=[
                TemplateVariable(
                    name="project",
                    label="Project",
                    description="Project key",
                    type="string",
                )
            ],
        )

        assert template.id == "test-template"
        assert template.category == TemplateCategory.TICKET_AUTOMATION
        assert len(template.variables) == 1

    def test_instantiate_template(self):
        """Test instantiating a template with variables."""
        template = WorkflowTemplate(
            id="test-template",
            name="Test Template",
            description="Template description",
            category=TemplateCategory.PR_WORKFLOW,
            workflow_definition={
                "nodes": [
                    {
                        "id": "n1",
                        "type": "trigger",
                        "config": {"project": "${project_key}"},
                    }
                ],
                "edges": [],
            },
            variables=[
                TemplateVariable(
                    name="project_key",
                    label="Project Key",
                    description="Jira project",
                    type="string",
                )
            ],
        )

        instance = template.instantiate({"project_key": "MYPROJ"})

        assert instance["id"] != template.id  # New ID generated
        assert instance["nodes"][0]["config"]["project"] == "MYPROJ"

    def test_instantiate_with_default_values(self):
        """Test instantiation uses default values."""
        template = WorkflowTemplate(
            id="test",
            name="Test",
            description="",
            category=TemplateCategory.CUSTOM,
            workflow_definition={
                "config": {"branch": "${base_branch}"},
            },
            variables=[
                TemplateVariable(
                    name="base_branch",
                    label="Base Branch",
                    description="",
                    type="string",
                    default="main",
                )
            ],
        )

        instance = template.instantiate({})

        assert instance["config"]["branch"] == "main"

    def test_to_dict(self):
        """Test template serialization."""
        template = WorkflowTemplate(
            id="test",
            name="Test Template",
            description="Description",
            category=TemplateCategory.RELEASE_MANAGEMENT,
            workflow_definition={"nodes": [], "edges": []},
            variables=[],
            tags=["test", "release"],
            featured=True,
        )

        data = template.to_dict()

        assert data["id"] == "test"
        assert data["name"] == "Test Template"
        assert data["category"] == "release_management"
        assert data["tags"] == ["test", "release"]
        assert data["featured"] is True


class TestTemplateLibrary:
    """Tests for TemplateLibrary."""

    def test_builtin_templates_loaded(self):
        """Test that built-in templates are loaded."""
        library = TemplateLibrary()

        templates = library.list()

        assert len(templates) > 0
        # Check for known built-in templates
        ids = [t.id for t in templates]
        assert "auto-pr-creation" in ids
        assert "bug-triage" in ids

    def test_get_template(self):
        """Test getting a template by ID."""
        library = TemplateLibrary()

        template = library.get("auto-pr-creation")

        assert template is not None
        assert template.name == "Auto PR Creation"

    def test_get_nonexistent_template(self):
        """Test getting a nonexistent template."""
        library = TemplateLibrary()

        template = library.get("nonexistent")

        assert template is None

    def test_list_by_category(self):
        """Test filtering templates by category."""
        library = TemplateLibrary()

        pr_templates = library.list(category=TemplateCategory.PR_WORKFLOW)
        ticket_templates = library.list(category=TemplateCategory.TICKET_AUTOMATION)

        assert all(t.category == TemplateCategory.PR_WORKFLOW for t in pr_templates)
        assert all(t.category == TemplateCategory.TICKET_AUTOMATION for t in ticket_templates)

    def test_list_featured_only(self):
        """Test filtering for featured templates."""
        library = TemplateLibrary()

        featured = library.list(featured_only=True)

        assert len(featured) > 0
        assert all(t.featured for t in featured)

    def test_search_templates(self):
        """Test searching templates."""
        library = TemplateLibrary()

        results = library.list(search="bug")

        assert len(results) > 0
        assert any("bug" in t.name.lower() for t in results)

    def test_search_by_tag(self):
        """Test searching by tag."""
        library = TemplateLibrary()

        results = library.list(search="automation")

        # Should find templates with "automation" in name, description, or tags
        assert len(results) > 0

    def test_get_categories(self):
        """Test getting categories with counts."""
        library = TemplateLibrary()

        categories = library.get_categories()

        assert len(categories) > 0
        assert all("category" in c for c in categories)
        assert all("name" in c for c in categories)
        assert all("count" in c for c in categories)

    def test_use_template(self):
        """Test using a template."""
        library = TemplateLibrary()
        original_count = library.get("auto-pr-creation").use_count

        workflow = library.use_template(
            "auto-pr-creation",
            {
                "project_key": "TEST",
                "repository": "org/repo",
                "workflow_name": "My Workflow",
            },
        )

        assert workflow is not None
        assert workflow["name"] == "My Workflow"
        assert library.get("auto-pr-creation").use_count == original_count + 1

    def test_use_nonexistent_template(self):
        """Test using a nonexistent template."""
        library = TemplateLibrary()

        result = library.use_template("nonexistent", {})

        assert result is None

    def test_register_custom_template(self):
        """Test registering a custom template."""
        library = TemplateLibrary()

        template = WorkflowTemplate(
            id="custom-template",
            name="Custom Template",
            description="User-created template",
            category=TemplateCategory.CUSTOM,
            workflow_definition={"nodes": [], "edges": []},
            variables=[],
        )
        library.register(template)

        assert library.get("custom-template") is not None

    def test_create_custom_template(self):
        """Test creating a custom template from workflow."""
        library = TemplateLibrary()

        template = library.create_custom_template(
            name="My Template",
            description="Created from workflow",
            category=TemplateCategory.INTEGRATIONS,
            workflow_definition={
                "nodes": [{"id": "t1", "type": "trigger"}],
                "edges": [],
            },
            variables=[
                TemplateVariable(
                    name="api_key",
                    label="API Key",
                    description="Service API key",
                    type="string",
                )
            ],
            tags=["custom", "integration"],
        )

        assert template.id is not None
        assert template.created_by == "user"
        assert library.get(template.id) is not None


class TestTemplateCategory:
    """Tests for TemplateCategory enum."""

    def test_all_categories_defined(self):
        """Test all expected categories exist."""
        expected = [
            "TICKET_AUTOMATION",
            "PR_WORKFLOW",
            "RELEASE_MANAGEMENT",
            "TEAM_NOTIFICATIONS",
            "QUALITY_ASSURANCE",
            "SUPPORT",
            "INTEGRATIONS",
            "CUSTOM",
        ]

        for cat in expected:
            assert hasattr(TemplateCategory, cat)

    def test_category_values(self):
        """Test category enum values."""
        assert TemplateCategory.TICKET_AUTOMATION.value == "ticket_automation"
        assert TemplateCategory.PR_WORKFLOW.value == "pr_workflow"
