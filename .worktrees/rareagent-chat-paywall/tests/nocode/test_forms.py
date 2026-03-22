# SPDX-License-Identifier: MIT
"""Tests for form builder."""


from jiraflow.nocode.forms import (
    FieldType,
    Form,
    FormBuilder,
    FormField,
    FormSection,
    SelectOption,
    ValidationOperator,
    ValidationRule,
    create_pr_request_form,
    create_ticket_form,
)


class TestValidationRule:
    """Tests for ValidationRule."""

    def test_required_validation_passes(self):
        """Test required validation with valid value."""
        rule = ValidationRule(operator=ValidationOperator.REQUIRED)

        valid, _ = rule.validate("some value")

        assert valid is True

    def test_required_validation_fails_on_none(self):
        """Test required validation with None."""
        rule = ValidationRule(operator=ValidationOperator.REQUIRED)

        valid, message = rule.validate(None)

        assert valid is False
        assert "required" in message.lower()

    def test_required_validation_fails_on_empty_string(self):
        """Test required validation with empty string."""
        rule = ValidationRule(operator=ValidationOperator.REQUIRED)

        valid, _ = rule.validate("")

        assert valid is False

    def test_required_validation_fails_on_empty_list(self):
        """Test required validation with empty list."""
        rule = ValidationRule(operator=ValidationOperator.REQUIRED)

        valid, _ = rule.validate([])

        assert valid is False

    def test_min_length_validation(self):
        """Test min length validation."""
        rule = ValidationRule(operator=ValidationOperator.MIN_LENGTH, value=5)

        assert rule.validate("hello")[0] is True
        assert rule.validate("hi")[0] is False

    def test_max_length_validation(self):
        """Test max length validation."""
        rule = ValidationRule(operator=ValidationOperator.MAX_LENGTH, value=10)

        assert rule.validate("short")[0] is True
        assert rule.validate("this is too long")[0] is False

    def test_min_value_validation(self):
        """Test min value validation."""
        rule = ValidationRule(operator=ValidationOperator.MIN_VALUE, value=0)

        assert rule.validate(5)[0] is True
        assert rule.validate(-1)[0] is False

    def test_max_value_validation(self):
        """Test max value validation."""
        rule = ValidationRule(operator=ValidationOperator.MAX_VALUE, value=100)

        assert rule.validate(50)[0] is True
        assert rule.validate(150)[0] is False

    def test_pattern_validation(self):
        """Test pattern validation."""
        rule = ValidationRule(operator=ValidationOperator.PATTERN, value=r"^[A-Z]+-\d+$")

        assert rule.validate("TEST-123")[0] is True
        assert rule.validate("invalid")[0] is False

    def test_email_validation(self):
        """Test email validation."""
        rule = ValidationRule(operator=ValidationOperator.EMAIL)

        assert rule.validate("user@example.com")[0] is True
        assert rule.validate("invalid-email")[0] is False

    def test_url_validation(self):
        """Test URL validation."""
        rule = ValidationRule(operator=ValidationOperator.URL)

        assert rule.validate("https://example.com")[0] is True
        assert rule.validate("not-a-url")[0] is False

    def test_custom_error_message(self):
        """Test custom error message."""
        rule = ValidationRule(operator=ValidationOperator.REQUIRED, message="Please enter a value")

        _, message = rule.validate(None)

        assert message == "Please enter a value"


class TestFormField:
    """Tests for FormField."""

    def test_create_simple_field(self):
        """Test creating a simple field."""
        field = FormField(
            id="f1",
            name="summary",
            type=FieldType.TEXT,
            label="Summary",
        )

        assert field.id == "f1"
        assert field.name == "summary"
        assert field.type == FieldType.TEXT

    def test_field_validation(self):
        """Test field validation."""
        field = FormField(
            id="f1",
            name="email",
            type=FieldType.EMAIL,
            label="Email",
            validations=[
                ValidationRule(operator=ValidationOperator.REQUIRED),
                ValidationRule(operator=ValidationOperator.EMAIL),
            ],
        )

        assert field.validate("user@example.com") == []
        assert len(field.validate(None)) > 0
        assert len(field.validate("invalid")) > 0

    def test_field_to_dict(self):
        """Test field serialization."""
        field = FormField(
            id="f1",
            name="priority",
            type=FieldType.SELECT,
            label="Priority",
            placeholder="Select priority",
            default_value="medium",
            options=[
                SelectOption(value="high", label="High"),
                SelectOption(value="medium", label="Medium"),
                SelectOption(value="low", label="Low"),
            ],
        )

        data = field.to_dict()

        assert data["id"] == "f1"
        assert data["type"] == "select"
        assert data["defaultValue"] == "medium"
        assert len(data["options"]) == 3


class TestForm:
    """Tests for Form."""

    def test_create_form(self):
        """Test creating a form."""
        form = Form(
            id="form1",
            name="Test Form",
            description="A test form",
            sections=[
                FormSection(
                    id="s1",
                    title="Basic Info",
                    fields=[
                        FormField(
                            id="f1",
                            name="title",
                            type=FieldType.TEXT,
                            label="Title",
                        )
                    ],
                )
            ],
        )

        assert form.id == "form1"
        assert len(form.sections) == 1
        assert len(form.all_fields) == 1

    def test_get_field(self):
        """Test getting field by ID."""
        form = Form(
            id="form1",
            name="Test",
            description="",
            sections=[
                FormSection(
                    id="s1",
                    title="Section",
                    fields=[
                        FormField(id="f1", name="field1", type=FieldType.TEXT, label="F1"),
                        FormField(id="f2", name="field2", type=FieldType.TEXT, label="F2"),
                    ],
                )
            ],
        )

        field = form.get_field("f2")

        assert field is not None
        assert field.name == "field2"

    def test_get_nonexistent_field(self):
        """Test getting nonexistent field."""
        form = Form(
            id="form1",
            name="Test",
            description="",
            sections=[],
        )

        field = form.get_field("nonexistent")

        assert field is None

    def test_form_validation(self):
        """Test form validation."""
        form = Form(
            id="form1",
            name="Test",
            description="",
            sections=[
                FormSection(
                    id="s1",
                    title="Section",
                    fields=[
                        FormField(
                            id="f1",
                            name="required_field",
                            type=FieldType.TEXT,
                            label="Required",
                            validations=[ValidationRule(operator=ValidationOperator.REQUIRED)],
                        ),
                        FormField(
                            id="f2",
                            name="optional_field",
                            type=FieldType.TEXT,
                            label="Optional",
                        ),
                    ],
                )
            ],
        )

        errors = form.validate({"required_field": "value", "optional_field": ""})
        assert len(errors) == 0

        errors = form.validate({"required_field": "", "optional_field": ""})
        assert "required_field" in errors

    def test_form_to_dict(self):
        """Test form serialization."""
        form = Form(
            id="form1",
            name="Test Form",
            description="Description",
            sections=[],
            submit_label="Save",
            confirm_before_submit=True,
        )

        data = form.to_dict()

        assert data["id"] == "form1"
        assert data["submitLabel"] == "Save"
        assert data["confirmBeforeSubmit"] is True


class TestFormBuilder:
    """Tests for FormBuilder."""

    def test_build_simple_form(self):
        """Test building a simple form."""
        form = (
            FormBuilder()
            .name("Simple Form")
            .description("A simple form")
            .section("Main")
            .text("name", "Name")
            .build()
        )

        assert form.name == "Simple Form"
        assert len(form.sections) == 1
        assert len(form.all_fields) == 1

    def test_builder_creates_default_section(self):
        """Test builder creates default section when needed."""
        form = FormBuilder().name("Test").text("field", "Field").build()

        assert len(form.sections) == 1
        assert form.sections[0].title == "General"

    def test_add_different_field_types(self):
        """Test adding different field types."""
        form = (
            FormBuilder()
            .name("Multi-field Form")
            .section("Fields")
            .text("text_field", "Text")
            .textarea("textarea_field", "Textarea")
            .number("number_field", "Number")
            .email("email_field", "Email")
            .date("date_field", "Date")
            .checkbox("checkbox_field", "Checkbox")
            .file("file_field", "File")
            .build()
        )

        assert len(form.all_fields) == 7
        types = [f.type for f in form.all_fields]
        assert FieldType.TEXT in types
        assert FieldType.TEXTAREA in types
        assert FieldType.NUMBER in types

    def test_add_select_field(self):
        """Test adding a select field."""
        form = (
            FormBuilder()
            .name("Select Form")
            .section("Options")
            .select(
                "priority",
                "Priority",
                [("high", "High"), ("medium", "Medium"), ("low", "Low")],
            )
            .build()
        )

        field = form.all_fields[0]
        assert field.type == FieldType.SELECT
        assert len(field.options) == 3

    def test_add_multiselect_field(self):
        """Test adding a multiselect field."""
        form = (
            FormBuilder()
            .name("Multiselect Form")
            .section("Tags")
            .multiselect(
                "tags",
                "Tags",
                [("bug", "Bug"), ("feature", "Feature"), ("docs", "Docs")],
            )
            .build()
        )

        field = form.all_fields[0]
        assert field.type == FieldType.MULTISELECT
        assert len(field.options) == 3

    def test_add_jira_specific_fields(self):
        """Test adding Jira-specific fields."""
        form = (
            FormBuilder()
            .name("Jira Form")
            .section("Jira")
            .ticket_picker("ticket", "Ticket")
            .user_picker("assignee", "Assignee")
            .build()
        )

        types = [f.type for f in form.all_fields]
        assert FieldType.TICKET_PICKER in types
        assert FieldType.USER_PICKER in types

    def test_field_validation_chaining(self):
        """Test chaining validation methods."""
        form = (
            FormBuilder()
            .name("Validated Form")
            .section("Required Fields")
            .text("summary", "Summary")
            .required("Summary is required")
            .min_length(5, "Too short")
            .max_length(100, "Too long")
            .build()
        )

        field = form.all_fields[0]
        assert len(field.validations) == 3

    def test_field_attributes(self):
        """Test setting field attributes."""
        form = (
            FormBuilder()
            .name("Attributes Form")
            .section("Fields")
            .text("description", "Description")
            .help("Enter a description")
            .placeholder("Type here...")
            .default("Default value")
            .width("half")
            .build()
        )

        field = form.all_fields[0]
        assert field.help_text == "Enter a description"
        assert field.placeholder == "Type here..."
        assert field.default_value == "Default value"
        assert field.width == "half"

    def test_pattern_validation(self):
        """Test adding pattern validation."""
        form = (
            FormBuilder()
            .name("Pattern Form")
            .section("Patterns")
            .text("ticket_key", "Ticket Key")
            .pattern(r"^[A-Z]+-\d+$", "Must be like PROJ-123")
            .build()
        )

        field = form.all_fields[0]
        assert len(field.validations) == 1
        assert field.validations[0].operator == ValidationOperator.PATTERN

    def test_multiple_sections(self):
        """Test creating form with multiple sections."""
        form = (
            FormBuilder()
            .name("Multi-section Form")
            .section("Basic Info")
            .text("name", "Name")
            .section("Details", collapsible=True)
            .textarea("description", "Description")
            .section("Settings")
            .checkbox("active", "Active")
            .build()
        )

        assert len(form.sections) == 3
        assert form.sections[1].collapsible is True


class TestPrebuiltForms:
    """Tests for pre-built form templates."""

    def test_create_ticket_form(self):
        """Test the pre-built ticket creation form."""
        form = create_ticket_form()

        assert form.name == "Create Ticket"
        assert len(form.sections) > 0
        assert len(form.all_fields) > 0

        # Check required fields exist
        field_names = [f.name for f in form.all_fields]
        assert "summary" in field_names
        assert "issue_type" in field_names

    def test_create_pr_request_form(self):
        """Test the pre-built PR request form."""
        form = create_pr_request_form()

        assert form.name == "Request PR Creation"
        assert len(form.sections) > 0

        # Check required fields exist
        field_names = [f.name for f in form.all_fields]
        assert "ticket" in field_names
        assert "base_branch" in field_names


class TestFieldType:
    """Tests for FieldType enum."""

    def test_standard_field_types(self):
        """Test standard field types exist."""
        standard_types = [
            "TEXT",
            "TEXTAREA",
            "NUMBER",
            "EMAIL",
            "URL",
            "DATE",
            "SELECT",
            "CHECKBOX",
        ]
        for ft in standard_types:
            assert hasattr(FieldType, ft)

    def test_jira_specific_field_types(self):
        """Test Jira-specific field types exist."""
        jira_types = [
            "TICKET_PICKER",
            "USER_PICKER",
            "PROJECT_PICKER",
            "LABEL_PICKER",
        ]
        for ft in jira_types:
            assert hasattr(FieldType, ft)
