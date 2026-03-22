# SPDX-License-Identifier: MIT
"""
Form Builder

Create custom input forms for workflow triggers and user interactions.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class FieldType(str, Enum):
    """Types of form fields."""

    TEXT = "text"
    TEXTAREA = "textarea"
    NUMBER = "number"
    EMAIL = "email"
    URL = "url"
    PASSWORD = "password"
    DATE = "date"
    DATETIME = "datetime"
    TIME = "time"
    SELECT = "select"
    MULTISELECT = "multiselect"
    CHECKBOX = "checkbox"
    RADIO = "radio"
    TOGGLE = "toggle"
    FILE = "file"
    IMAGE = "image"
    RICH_TEXT = "rich_text"
    MARKDOWN = "markdown"
    JSON = "json"
    HIDDEN = "hidden"

    # Jira-specific
    TICKET_PICKER = "ticket_picker"
    USER_PICKER = "user_picker"
    PROJECT_PICKER = "project_picker"
    LABEL_PICKER = "label_picker"
    COMPONENT_PICKER = "component_picker"
    VERSION_PICKER = "version_picker"


class ValidationOperator(str, Enum):
    """Validation operators."""

    REQUIRED = "required"
    MIN_LENGTH = "min_length"
    MAX_LENGTH = "max_length"
    MIN_VALUE = "min_value"
    MAX_VALUE = "max_value"
    PATTERN = "pattern"
    EMAIL = "email"
    URL = "url"
    CUSTOM = "custom"


@dataclass
class ValidationRule:
    """A validation rule for form fields."""

    operator: ValidationOperator
    value: Any = None
    message: str = ""

    def validate(self, field_value: Any) -> tuple[bool, str]:
        """Validate a value against this rule."""
        if self.operator == ValidationOperator.REQUIRED:
            if field_value is None or field_value == "" or field_value == []:
                return False, self.message or "This field is required"

        elif self.operator == ValidationOperator.MIN_LENGTH:
            if isinstance(field_value, str) and len(field_value) < self.value:
                return False, self.message or f"Minimum length is {self.value}"

        elif self.operator == ValidationOperator.MAX_LENGTH:
            if isinstance(field_value, str) and len(field_value) > self.value:
                return False, self.message or f"Maximum length is {self.value}"

        elif self.operator == ValidationOperator.MIN_VALUE:
            if isinstance(field_value, (int, float)) and field_value < self.value:
                return False, self.message or f"Minimum value is {self.value}"

        elif self.operator == ValidationOperator.MAX_VALUE:
            if isinstance(field_value, (int, float)) and field_value > self.value:
                return False, self.message or f"Maximum value is {self.value}"

        elif self.operator == ValidationOperator.PATTERN:
            if isinstance(field_value, str) and not re.match(self.value, field_value):
                return False, self.message or "Invalid format"

        elif self.operator == ValidationOperator.EMAIL:
            email_pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
            if isinstance(field_value, str) and not re.match(email_pattern, field_value):
                return False, self.message or "Invalid email address"

        elif self.operator == ValidationOperator.URL:
            url_pattern = r"^https?://[^\s/$.?#].[^\s]*$"
            if isinstance(field_value, str) and not re.match(url_pattern, field_value):
                return False, self.message or "Invalid URL"

        return True, ""

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "operator": self.operator.value,
            "value": self.value,
            "message": self.message,
        }


@dataclass
class SelectOption:
    """An option for select fields."""

    value: str
    label: str
    description: str = ""
    icon: str | None = None
    disabled: bool = False


@dataclass
class ConditionalDisplay:
    """Conditional display rules for fields."""

    dependent_field: str
    operator: str  # equals, not_equals, contains, etc.
    value: Any


@dataclass
class FormField:
    """A field in a form."""

    id: str
    name: str
    type: FieldType
    label: str

    # Settings
    placeholder: str = ""
    help_text: str = ""
    default_value: Any = None
    readonly: bool = False
    disabled: bool = False

    # Layout
    width: str = "full"  # full, half, third, quarter
    order: int = 0

    # Options (for select, radio, etc.)
    options: list[SelectOption] = field(default_factory=list)

    # Validation
    validations: list[ValidationRule] = field(default_factory=list)

    # Conditional display
    conditions: list[ConditionalDisplay] = field(default_factory=list)

    # Metadata
    metadata: dict[str, Any] = field(default_factory=dict)

    def validate(self, value: Any) -> list[str]:
        """Validate a value against all rules."""
        errors = []
        for rule in self.validations:
            valid, message = rule.validate(value)
            if not valid:
                errors.append(message)
        return errors

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type.value,
            "label": self.label,
            "placeholder": self.placeholder,
            "helpText": self.help_text,
            "defaultValue": self.default_value,
            "readonly": self.readonly,
            "disabled": self.disabled,
            "width": self.width,
            "order": self.order,
            "options": [
                {
                    "value": o.value,
                    "label": o.label,
                    "description": o.description,
                    "icon": o.icon,
                    "disabled": o.disabled,
                }
                for o in self.options
            ],
            "validations": [v.to_dict() for v in self.validations],
            "metadata": self.metadata,
        }


@dataclass
class FormSection:
    """A section within a form."""

    id: str
    title: str
    description: str = ""
    fields: list[FormField] = field(default_factory=list)
    collapsible: bool = False
    collapsed: bool = False
    order: int = 0


@dataclass
class Form:
    """A complete form definition."""

    id: str
    name: str
    description: str
    sections: list[FormSection]

    # Settings
    submit_label: str = "Submit"
    cancel_label: str = "Cancel"
    show_reset: bool = False

    # Behavior
    confirm_before_submit: bool = False
    auto_save: bool = False
    redirect_on_submit: str | None = None

    # Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    @property
    def all_fields(self) -> list[FormField]:
        """Get all fields across sections."""
        fields = []
        for section in self.sections:
            fields.extend(section.fields)
        return fields

    def get_field(self, field_id: str) -> FormField | None:
        """Get field by ID."""
        for field in self.all_fields:
            if field.id == field_id:
                return field
        return None

    def validate(self, data: dict[str, Any]) -> dict[str, list[str]]:
        """Validate form data."""
        errors: dict[str, list[str]] = {}
        for field in self.all_fields:
            value = data.get(field.name)
            field_errors = field.validate(value)
            if field_errors:
                errors[field.name] = field_errors
        return errors

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "sections": [
                {
                    "id": s.id,
                    "title": s.title,
                    "description": s.description,
                    "fields": [f.to_dict() for f in s.fields],
                    "collapsible": s.collapsible,
                    "collapsed": s.collapsed,
                    "order": s.order,
                }
                for s in self.sections
            ],
            "submitLabel": self.submit_label,
            "cancelLabel": self.cancel_label,
            "showReset": self.show_reset,
            "confirmBeforeSubmit": self.confirm_before_submit,
            "autoSave": self.auto_save,
            "redirectOnSubmit": self.redirect_on_submit,
        }


@dataclass
class FormSubmission:
    """A submitted form response."""

    id: str
    form_id: str
    data: dict[str, Any]
    submitted_at: datetime
    submitted_by: str
    valid: bool
    errors: dict[str, list[str]]

    # Processing status
    processed: bool = False
    processed_at: datetime | None = None
    result: dict[str, Any] | None = None


class FormBuilder:
    """
    Fluent builder for creating forms.

    Features:
    - Add fields with validation
    - Organize into sections
    - Conditional field display
    - Preview and test
    """

    def __init__(self) -> None:
        self._id = str(uuid.uuid4())
        self._name = "New Form"
        self._description = ""
        self._sections: list[FormSection] = []
        self._current_section: FormSection | None = None
        self._field_order = 0

    def name(self, name: str) -> FormBuilder:
        """Set form name."""
        self._name = name
        return self

    def description(self, description: str) -> FormBuilder:
        """Set form description."""
        self._description = description
        return self

    def section(
        self,
        title: str,
        description: str = "",
        collapsible: bool = False,
    ) -> FormBuilder:
        """Start a new section."""
        section = FormSection(
            id=str(uuid.uuid4()),
            title=title,
            description=description,
            collapsible=collapsible,
            order=len(self._sections),
        )
        self._sections.append(section)
        self._current_section = section
        return self

    def add_field(
        self,
        name: str,
        field_type: FieldType,
        label: str,
        **kwargs: Any,
    ) -> FormBuilder:
        """Add a field to the current section."""
        if not self._current_section:
            self.section("General")

        field = FormField(
            id=str(uuid.uuid4()),
            name=name,
            type=field_type,
            label=label,
            order=self._field_order,
            **kwargs,
        )
        self._field_order += 1
        self._current_section.fields.append(field)  # type: ignore
        return self

    def text(
        self,
        name: str,
        label: str,
        **kwargs: Any,
    ) -> FormBuilder:
        """Add a text field."""
        return self.add_field(name, FieldType.TEXT, label, **kwargs)

    def textarea(
        self,
        name: str,
        label: str,
        **kwargs: Any,
    ) -> FormBuilder:
        """Add a textarea field."""
        return self.add_field(name, FieldType.TEXTAREA, label, **kwargs)

    def number(
        self,
        name: str,
        label: str,
        **kwargs: Any,
    ) -> FormBuilder:
        """Add a number field."""
        return self.add_field(name, FieldType.NUMBER, label, **kwargs)

    def email(
        self,
        name: str,
        label: str,
        **kwargs: Any,
    ) -> FormBuilder:
        """Add an email field."""
        return self.add_field(name, FieldType.EMAIL, label, **kwargs)

    def select(
        self,
        name: str,
        label: str,
        options: list[tuple[str, str]],
        **kwargs: Any,
    ) -> FormBuilder:
        """Add a select field."""
        select_options = [SelectOption(value=v, label=lbl) for v, lbl in options]
        return self.add_field(
            name,
            FieldType.SELECT,
            label,
            options=select_options,
            **kwargs,
        )

    def multiselect(
        self,
        name: str,
        label: str,
        options: list[tuple[str, str]],
        **kwargs: Any,
    ) -> FormBuilder:
        """Add a multiselect field."""
        select_options = [SelectOption(value=v, label=lbl) for v, lbl in options]
        return self.add_field(
            name,
            FieldType.MULTISELECT,
            label,
            options=select_options,
            **kwargs,
        )

    def checkbox(
        self,
        name: str,
        label: str,
        **kwargs: Any,
    ) -> FormBuilder:
        """Add a checkbox field."""
        return self.add_field(name, FieldType.CHECKBOX, label, **kwargs)

    def date(
        self,
        name: str,
        label: str,
        **kwargs: Any,
    ) -> FormBuilder:
        """Add a date field."""
        return self.add_field(name, FieldType.DATE, label, **kwargs)

    def file(
        self,
        name: str,
        label: str,
        **kwargs: Any,
    ) -> FormBuilder:
        """Add a file upload field."""
        return self.add_field(name, FieldType.FILE, label, **kwargs)

    def ticket_picker(
        self,
        name: str,
        label: str,
        **kwargs: Any,
    ) -> FormBuilder:
        """Add a Jira ticket picker field."""
        return self.add_field(name, FieldType.TICKET_PICKER, label, **kwargs)

    def user_picker(
        self,
        name: str,
        label: str,
        **kwargs: Any,
    ) -> FormBuilder:
        """Add a user picker field."""
        return self.add_field(name, FieldType.USER_PICKER, label, **kwargs)

    def required(self, message: str = "") -> FormBuilder:
        """Mark the last field as required."""
        if self._current_section and self._current_section.fields:
            self._current_section.fields[-1].validations.append(
                ValidationRule(
                    operator=ValidationOperator.REQUIRED,
                    message=message,
                )
            )
        return self

    def min_length(self, length: int, message: str = "") -> FormBuilder:
        """Add min length validation to last field."""
        if self._current_section and self._current_section.fields:
            self._current_section.fields[-1].validations.append(
                ValidationRule(
                    operator=ValidationOperator.MIN_LENGTH,
                    value=length,
                    message=message,
                )
            )
        return self

    def max_length(self, length: int, message: str = "") -> FormBuilder:
        """Add max length validation to last field."""
        if self._current_section and self._current_section.fields:
            self._current_section.fields[-1].validations.append(
                ValidationRule(
                    operator=ValidationOperator.MAX_LENGTH,
                    value=length,
                    message=message,
                )
            )
        return self

    def pattern(self, regex: str, message: str = "") -> FormBuilder:
        """Add pattern validation to last field."""
        if self._current_section and self._current_section.fields:
            self._current_section.fields[-1].validations.append(
                ValidationRule(
                    operator=ValidationOperator.PATTERN,
                    value=regex,
                    message=message,
                )
            )
        return self

    def help(self, text: str) -> FormBuilder:
        """Add help text to last field."""
        if self._current_section and self._current_section.fields:
            self._current_section.fields[-1].help_text = text
        return self

    def placeholder(self, text: str) -> FormBuilder:
        """Add placeholder to last field."""
        if self._current_section and self._current_section.fields:
            self._current_section.fields[-1].placeholder = text
        return self

    def default(self, value: Any) -> FormBuilder:
        """Set default value for last field."""
        if self._current_section and self._current_section.fields:
            self._current_section.fields[-1].default_value = value
        return self

    def width(self, width: str) -> FormBuilder:
        """Set width of last field."""
        if self._current_section and self._current_section.fields:
            self._current_section.fields[-1].width = width
        return self

    def build(self) -> Form:
        """Build the form."""
        return Form(
            id=self._id,
            name=self._name,
            description=self._description,
            sections=self._sections,
        )


# Pre-built form templates
def create_ticket_form() -> Form:
    """Create a standard ticket creation form."""
    return (
        FormBuilder()
        .name("Create Ticket")
        .description("Create a new Jira ticket")
        .section("Basic Information")
        .text("summary", "Summary")
        .required()
        .min_length(5)
        .placeholder("Enter ticket summary")
        .textarea("description", "Description")
        .help("Describe the issue or feature request")
        .select(
            "issue_type",
            "Issue Type",
            [
                ("bug", "Bug"),
                ("story", "Story"),
                ("task", "Task"),
                ("epic", "Epic"),
            ],
        )
        .required()
        .select(
            "priority",
            "Priority",
            [
                ("highest", "Highest"),
                ("high", "High"),
                ("medium", "Medium"),
                ("low", "Low"),
                ("lowest", "Lowest"),
            ],
        )
        .default("medium")
        .section("Assignment")
        .user_picker("assignee", "Assignee")
        .multiselect(
            "labels",
            "Labels",
            [
                ("frontend", "Frontend"),
                ("backend", "Backend"),
                ("api", "API"),
                ("database", "Database"),
                ("security", "Security"),
            ],
        )
        .section("Additional Details", collapsible=True)
        .textarea("acceptance_criteria", "Acceptance Criteria")
        .number("story_points", "Story Points")
        .date("due_date", "Due Date")
        .build()
    )


def create_pr_request_form() -> Form:
    """Create a pull request form."""
    return (
        FormBuilder()
        .name("Request PR Creation")
        .description("Request automated PR creation from a ticket")
        .section("Ticket Selection")
        .ticket_picker("ticket", "Source Ticket")
        .required()
        .help("Select the ticket to create a PR from")
        .section("PR Configuration")
        .text("branch_name", "Branch Name")
        .placeholder("feature/my-feature")
        .help("Leave empty for auto-generated branch name")
        .select(
            "base_branch",
            "Base Branch",
            [
                ("main", "main"),
                ("develop", "develop"),
                ("staging", "staging"),
            ],
        )
        .default("main")
        .checkbox("draft", "Create as Draft PR")
        .default(True)
        .checkbox("auto_merge", "Enable Auto-Merge")
        .section("Additional Options", collapsible=True)
        .textarea("additional_context", "Additional Context")
        .help("Any additional context for the AI to consider")
        .multiselect("reviewers", "Suggested Reviewers", [])
        .build()
    )
