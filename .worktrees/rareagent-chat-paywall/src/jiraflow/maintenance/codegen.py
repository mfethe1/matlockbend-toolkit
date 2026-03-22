"""
Code Generation System.

Scaffolding, boilerplate generation, template rendering,
and project structure automation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

# =============================================================================
# Enums
# =============================================================================


class TemplateType(str, Enum):
    """Template types."""

    MODEL = "model"
    SERVICE = "service"
    REPOSITORY = "repository"
    CONTROLLER = "controller"
    API_ENDPOINT = "api_endpoint"
    TEST = "test"
    MIGRATION = "migration"
    CONFIG = "config"
    DOCKERFILE = "dockerfile"
    WORKFLOW = "workflow"


class Language(str, Enum):
    """Programming languages."""

    PYTHON = "python"
    TYPESCRIPT = "typescript"
    JAVASCRIPT = "javascript"
    GO = "go"
    RUST = "rust"
    JAVA = "java"


class Framework(str, Enum):
    """Frameworks."""

    FASTAPI = "fastapi"
    FLASK = "flask"
    DJANGO = "django"
    EXPRESS = "express"
    NEXTJS = "nextjs"
    GIN = "gin"
    ACTIX = "actix"
    SPRING = "spring"


# =============================================================================
# Models
# =============================================================================


class FieldDefinition(BaseModel):
    """Model field definition."""

    name: str
    field_type: str
    default: Any = None
    required: bool = True
    nullable: bool = False
    description: str = ""
    constraints: dict[str, Any] = Field(default_factory=dict)
    is_primary_key: bool = False
    is_foreign_key: bool = False
    foreign_key_ref: str = ""


class ModelDefinition(BaseModel):
    """Model/entity definition."""

    name: str
    description: str = ""
    fields: list[FieldDefinition] = Field(default_factory=list)
    table_name: str = ""
    indexes: list[dict[str, Any]] = Field(default_factory=list)
    relationships: list[dict[str, Any]] = Field(default_factory=list)


class EndpointDefinition(BaseModel):
    """API endpoint definition."""

    path: str
    method: str = "GET"
    name: str = ""
    description: str = ""
    request_model: str = ""
    response_model: str = ""
    query_params: list[dict[str, Any]] = Field(default_factory=list)
    path_params: list[dict[str, Any]] = Field(default_factory=list)
    auth_required: bool = True
    tags: list[str] = Field(default_factory=list)


class ServiceDefinition(BaseModel):
    """Service definition."""

    name: str
    description: str = ""
    methods: list[dict[str, Any]] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)


class Template(BaseModel):
    """Code template."""

    template_id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    template_type: TemplateType
    language: Language
    framework: Framework | None = None
    content: str
    variables: list[str] = Field(default_factory=list)
    description: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)


class GeneratedFile(BaseModel):
    """Generated file."""

    file_id: str = Field(default_factory=lambda: str(uuid4()))
    path: str
    content: str
    template_id: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)
    overwrite: bool = False


class ScaffoldPlan(BaseModel):
    """Scaffold generation plan."""

    plan_id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    description: str = ""
    files: list[GeneratedFile] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)


# =============================================================================
# Template Registry
# =============================================================================


@dataclass
class TemplateRegistry:
    """Manages code templates."""

    templates: dict[str, Template] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Register default templates."""
        self._register_python_templates()
        self._register_typescript_templates()

    def register(self, template: Template) -> None:
        """Register template."""
        self.templates[template.template_id] = template

    def get(self, template_id: str) -> Template | None:
        """Get template by ID."""
        return self.templates.get(template_id)

    def find(
        self,
        template_type: TemplateType,
        language: Language,
        framework: Framework | None = None,
    ) -> Template | None:
        """Find matching template."""
        for template in self.templates.values():
            if template.template_type == template_type and template.language == language:
                if framework is None or template.framework == framework:
                    return template
        return None

    def _register_python_templates(self) -> None:
        """Register Python templates."""
        # Pydantic Model Template
        self.register(
            Template(
                name="Pydantic Model",
                template_type=TemplateType.MODEL,
                language=Language.PYTHON,
                content='''"""
{description}
"""

from datetime import datetime
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class {class_name}(BaseModel):
    """{description}"""
{fields}

    class Config:
        from_attributes = True
''',
                variables=["class_name", "description", "fields"],
            )
        )

        # FastAPI Endpoint Template
        self.register(
            Template(
                name="FastAPI Endpoint",
                template_type=TemplateType.API_ENDPOINT,
                language=Language.PYTHON,
                framework=Framework.FASTAPI,
                content='''"""
{description}
"""

from fastapi import APIRouter, Depends, HTTPException, status
from typing import List

from app.models import {request_model}, {response_model}
from app.services import {service_name}
from app.auth import get_current_user

router = APIRouter(prefix="/{route_prefix}", tags={tags})


@router.{method}("/{path}")
async def {function_name}(
{params}
) -> {response_model}:
    """{description}"""
    try:
        result = await {service_name}.{method_name}({args})
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
''',
                variables=[
                    "description",
                    "request_model",
                    "response_model",
                    "service_name",
                    "route_prefix",
                    "tags",
                    "method",
                    "path",
                    "function_name",
                    "params",
                    "method_name",
                    "args",
                ],
            )
        )

        # Service Template
        self.register(
            Template(
                name="Service Class",
                template_type=TemplateType.SERVICE,
                language=Language.PYTHON,
                content='''"""
{description}
"""

from dataclasses import dataclass
from typing import List, Optional

from app.repositories import {repository_name}
from app.models import {model_name}


@dataclass
class {class_name}:
    """{description}"""

    repository: {repository_name}

{methods}


# Global instance
{instance_name} = {class_name}(repository={repository_name}())
''',
                variables=[
                    "description",
                    "class_name",
                    "repository_name",
                    "model_name",
                    "methods",
                    "instance_name",
                ],
            )
        )

        # Test Template
        self.register(
            Template(
                name="Pytest Test",
                template_type=TemplateType.TEST,
                language=Language.PYTHON,
                content='''"""
Tests for {module_name}.
"""

import pytest
from unittest.mock import Mock, patch

from app.{module_path} import {class_name}


class Test{class_name}:
    """Tests for {class_name}."""

    @pytest.fixture
    def instance(self):
        """Create test instance."""
        return {class_name}()

{test_methods}
''',
                variables=["module_name", "module_path", "class_name", "test_methods"],
            )
        )

        # SQLAlchemy Model Template
        self.register(
            Template(
                name="SQLAlchemy Model",
                template_type=TemplateType.MODEL,
                language=Language.PYTHON,
                framework=Framework.FASTAPI,
                content='''"""
{description}
"""

from datetime import datetime
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship

from app.database import Base


class {class_name}(Base):
    """{description}"""

    __tablename__ = "{table_name}"

{columns}
{relationships}

    def __repr__(self) -> str:
        return f"<{class_name}(id={{self.id}})>"
''',
                variables=["description", "class_name", "table_name", "columns", "relationships"],
            )
        )

    def _register_typescript_templates(self) -> None:
        """Register TypeScript templates."""
        # Interface Template
        self.register(
            Template(
                name="TypeScript Interface",
                template_type=TemplateType.MODEL,
                language=Language.TYPESCRIPT,
                content="""/**
 * {description}
 */
export interface {interface_name} {{
{fields}
}}
""",
                variables=["description", "interface_name", "fields"],
            )
        )

        # Service Template
        self.register(
            Template(
                name="TypeScript Service",
                template_type=TemplateType.SERVICE,
                language=Language.TYPESCRIPT,
                content="""/**
 * {description}
 */

import {{ {imports} }} from './{import_path}';

export class {class_name} {{
  private readonly baseUrl: string;

  constructor(baseUrl: string = '/api') {{
    this.baseUrl = baseUrl;
  }}

{methods}
}}

export const {instance_name} = new {class_name}();
""",
                variables=[
                    "description",
                    "imports",
                    "import_path",
                    "class_name",
                    "methods",
                    "instance_name",
                ],
            )
        )


# =============================================================================
# Code Generator
# =============================================================================


@dataclass
class CodeGenerator:
    """Generates code from definitions."""

    registry: TemplateRegistry = field(default_factory=TemplateRegistry)

    def generate_model(
        self,
        definition: ModelDefinition,
        language: Language,
        framework: Framework | None = None,
    ) -> GeneratedFile:
        """Generate model code."""
        template = self.registry.find(TemplateType.MODEL, language, framework)
        if not template:
            raise ValueError(f"No template found for model in {language}")

        # Generate fields
        if language == Language.PYTHON:
            fields = self._generate_python_fields(definition.fields)
        elif language == Language.TYPESCRIPT:
            fields = self._generate_typescript_fields(definition.fields)
        else:
            fields = ""

        # Render template
        content = template.content.format(
            class_name=self._to_pascal_case(definition.name),
            interface_name=self._to_pascal_case(definition.name),
            description=definition.description or f"{definition.name} model",
            fields=fields,
            table_name=definition.table_name or self._to_snake_case(definition.name) + "s",
            columns=fields,
            relationships="",
        )

        # Determine file path
        if language == Language.PYTHON:
            path = f"app/models/{self._to_snake_case(definition.name)}.py"
        elif language == Language.TYPESCRIPT:
            path = f"src/models/{self._to_kebab_case(definition.name)}.ts"
        else:
            path = f"models/{definition.name}"

        return GeneratedFile(
            path=path,
            content=content,
            template_id=template.template_id,
        )

    def generate_service(
        self,
        definition: ServiceDefinition,
        language: Language,
        framework: Framework | None = None,
    ) -> GeneratedFile:
        """Generate service code."""
        template = self.registry.find(TemplateType.SERVICE, language, framework)
        if not template:
            raise ValueError(f"No template found for service in {language}")

        # Generate methods
        methods = self._generate_service_methods(definition.methods, language)

        class_name = self._to_pascal_case(definition.name) + "Service"
        instance_name = self._to_snake_case(definition.name) + "_service"

        content = template.content.format(
            class_name=class_name,
            description=definition.description or f"{definition.name} service",
            methods=methods,
            instance_name=instance_name,
            repository_name=self._to_pascal_case(definition.name) + "Repository",
            model_name=self._to_pascal_case(definition.name),
            imports="",
            import_path="./types",
        )

        if language == Language.PYTHON:
            path = f"app/services/{self._to_snake_case(definition.name)}_service.py"
        elif language == Language.TYPESCRIPT:
            path = f"src/services/{self._to_kebab_case(definition.name)}-service.ts"
        else:
            path = f"services/{definition.name}"

        return GeneratedFile(
            path=path,
            content=content,
            template_id=template.template_id,
        )

    def generate_endpoint(
        self,
        definition: EndpointDefinition,
        language: Language,
        framework: Framework,
    ) -> GeneratedFile:
        """Generate API endpoint code."""
        template = self.registry.find(TemplateType.API_ENDPOINT, language, framework)
        if not template:
            raise ValueError(f"No template found for endpoint in {language}/{framework}")

        # Generate params
        params = self._generate_endpoint_params(definition, language)

        function_name = self._to_snake_case(definition.name) if definition.name else "handler"

        content = template.content.format(
            description=definition.description or f"{definition.method} {definition.path}",
            request_model=definition.request_model or "dict",
            response_model=definition.response_model or "dict",
            service_name=self._to_snake_case(definition.name) + "_service",
            route_prefix=definition.path.split("/")[0]
            if "/" in definition.path
            else definition.path,
            tags=str(definition.tags),
            method=definition.method.lower(),
            path=definition.path,
            function_name=function_name,
            params=params,
            method_name=function_name,
            args="",
        )

        if language == Language.PYTHON:
            path = f"app/routes/{self._to_snake_case(definition.name)}.py"
        else:
            path = f"routes/{definition.name}"

        return GeneratedFile(
            path=path,
            content=content,
            template_id=template.template_id,
        )

    def _generate_python_fields(self, fields: list[FieldDefinition]) -> str:
        """Generate Python field definitions."""
        lines = []
        for f in fields:
            type_mapping = {
                "string": "str",
                "integer": "int",
                "float": "float",
                "boolean": "bool",
                "datetime": "datetime",
                "uuid": "str",
            }
            python_type = type_mapping.get(f.field_type.lower(), f.field_type)

            if f.nullable:
                python_type = f"Optional[{python_type}]"

            if f.default is not None:
                default_str = f'"{f.default}"' if isinstance(f.default, str) else str(f.default)
                lines.append(f"    {f.name}: {python_type} = {default_str}")
            elif f.is_primary_key:
                lines.append(
                    f"    {f.name}: {python_type} = Field(default_factory=lambda: str(uuid4()))"
                )
            elif not f.required:
                lines.append(f"    {f.name}: {python_type} = None")
            else:
                lines.append(f"    {f.name}: {python_type}")

        return "\n".join(lines)

    def _generate_typescript_fields(self, fields: list[FieldDefinition]) -> str:
        """Generate TypeScript field definitions."""
        lines = []
        for f in fields:
            type_mapping = {
                "string": "string",
                "integer": "number",
                "float": "number",
                "boolean": "boolean",
                "datetime": "Date",
                "uuid": "string",
            }
            ts_type = type_mapping.get(f.field_type.lower(), f.field_type)

            optional = "?" if not f.required or f.nullable else ""
            lines.append(f"  {f.name}{optional}: {ts_type};")

        return "\n".join(lines)

    def _generate_service_methods(self, methods: list[dict[str, Any]], language: Language) -> str:
        """Generate service method stubs."""
        lines = []
        for method in methods:
            name = method.get("name", "method")
            params = method.get("params", [])
            return_type = method.get("return_type", "Any")

            if language == Language.PYTHON:
                param_str = ", ".join(f"{p['name']}: {p.get('type', 'Any')}" for p in params)
                lines.append(f"    async def {name}(self, {param_str}) -> {return_type}:")
                lines.append(f'        """TODO: Implement {name}."""')
                lines.append("        raise NotImplementedError()")
                lines.append("")
            elif language == Language.TYPESCRIPT:
                param_str = ", ".join(f"{p['name']}: {p.get('type', 'any')}" for p in params)
                lines.append(f"  async {name}({param_str}): Promise<{return_type}> {{")
                lines.append(f"    // TODO: Implement {name}")
                lines.append("    throw new Error('Not implemented');")
                lines.append("  }")
                lines.append("")

        return "\n".join(lines)

    def _generate_endpoint_params(self, definition: EndpointDefinition, language: Language) -> str:
        """Generate endpoint parameters."""
        params = []

        for p in definition.path_params:
            if language == Language.PYTHON:
                params.append(f"    {p['name']}: {p.get('type', 'str')}")

        for p in definition.query_params:
            if language == Language.PYTHON:
                default = f" = {p.get('default', 'None')}"
                params.append(f"    {p['name']}: {p.get('type', 'str')}{default}")

        if definition.request_model and definition.method in ("POST", "PUT", "PATCH"):
            if language == Language.PYTHON:
                params.append(f"    body: {definition.request_model}")

        if definition.auth_required:
            if language == Language.PYTHON:
                params.append("    current_user: dict = Depends(get_current_user)")

        return ",\n".join(params)

    def _to_pascal_case(self, name: str) -> str:
        """Convert to PascalCase."""
        words = re.split(r"[-_\s]+", name)
        return "".join(word.capitalize() for word in words)

    def _to_snake_case(self, name: str) -> str:
        """Convert to snake_case."""
        s1 = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
        return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s1).lower()

    def _to_kebab_case(self, name: str) -> str:
        """Convert to kebab-case."""
        return self._to_snake_case(name).replace("_", "-")


# =============================================================================
# Scaffold Generator
# =============================================================================


@dataclass
class ScaffoldGenerator:
    """Generates complete project scaffolds."""

    code_generator: CodeGenerator = field(default_factory=CodeGenerator)

    def generate_crud_scaffold(
        self,
        model: ModelDefinition,
        language: Language,
        framework: Framework,
    ) -> ScaffoldPlan:
        """Generate complete CRUD scaffold."""
        files = []

        # Generate model
        model_file = self.code_generator.generate_model(model, language, framework)
        files.append(model_file)

        # Generate service
        service_def = ServiceDefinition(
            name=model.name,
            description=f"Service for {model.name} operations",
            methods=[
                {
                    "name": "create",
                    "params": [{"name": "data", "type": "dict"}],
                    "return_type": model.name,
                },
                {
                    "name": "get_by_id",
                    "params": [{"name": "id", "type": "str"}],
                    "return_type": f"Optional[{model.name}]",
                },
                {"name": "list_all", "params": [], "return_type": f"List[{model.name}]"},
                {
                    "name": "update",
                    "params": [{"name": "id", "type": "str"}, {"name": "data", "type": "dict"}],
                    "return_type": model.name,
                },
                {
                    "name": "delete",
                    "params": [{"name": "id", "type": "str"}],
                    "return_type": "bool",
                },
            ],
        )
        service_file = self.code_generator.generate_service(service_def, language, framework)
        files.append(service_file)

        # Generate endpoints
        endpoints = [
            EndpointDefinition(
                path=f"{model.name.lower()}s",
                method="GET",
                name=f"list_{model.name.lower()}s",
                description=f"List all {model.name}s",
                response_model=f"List[{model.name}]",
                tags=[model.name],
            ),
            EndpointDefinition(
                path=f"{model.name.lower()}s/{{id}}",
                method="GET",
                name=f"get_{model.name.lower()}",
                description=f"Get {model.name} by ID",
                response_model=model.name,
                path_params=[{"name": "id", "type": "str"}],
                tags=[model.name],
            ),
            EndpointDefinition(
                path=f"{model.name.lower()}s",
                method="POST",
                name=f"create_{model.name.lower()}",
                description=f"Create new {model.name}",
                request_model=f"Create{model.name}",
                response_model=model.name,
                tags=[model.name],
            ),
            EndpointDefinition(
                path=f"{model.name.lower()}s/{{id}}",
                method="PUT",
                name=f"update_{model.name.lower()}",
                description=f"Update {model.name}",
                request_model=f"Update{model.name}",
                response_model=model.name,
                path_params=[{"name": "id", "type": "str"}],
                tags=[model.name],
            ),
            EndpointDefinition(
                path=f"{model.name.lower()}s/{{id}}",
                method="DELETE",
                name=f"delete_{model.name.lower()}",
                description=f"Delete {model.name}",
                path_params=[{"name": "id", "type": "str"}],
                tags=[model.name],
            ),
        ]

        for endpoint in endpoints:
            try:
                endpoint_file = self.code_generator.generate_endpoint(endpoint, language, framework)
                files.append(endpoint_file)
            except ValueError:
                pass  # Skip if no template

        return ScaffoldPlan(
            name=f"CRUD Scaffold for {model.name}",
            description=f"Complete CRUD operations for {model.name}",
            files=files,
        )


# =============================================================================
# Global Instances
# =============================================================================


template_registry = TemplateRegistry()
code_generator = CodeGenerator(registry=template_registry)
scaffold_generator = ScaffoldGenerator(code_generator=code_generator)


__all__ = [
    # Enums
    "TemplateType",
    "Language",
    "Framework",
    # Models
    "FieldDefinition",
    "ModelDefinition",
    "EndpointDefinition",
    "ServiceDefinition",
    "Template",
    "GeneratedFile",
    "ScaffoldPlan",
    # Components
    "TemplateRegistry",
    "CodeGenerator",
    "ScaffoldGenerator",
    # Global instances
    "template_registry",
    "code_generator",
    "scaffold_generator",
]
