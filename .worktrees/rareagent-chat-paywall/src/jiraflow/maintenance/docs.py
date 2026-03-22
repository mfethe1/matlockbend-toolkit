"""
Automated documentation generation.
"""

import ast
import inspect
import re
from collections.abc import Callable
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import Any, get_type_hints

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class DocFormat(str, Enum):
    """Documentation output formats."""

    MARKDOWN = "markdown"
    HTML = "html"
    RST = "restructuredtext"
    JSON = "json"


class FunctionDoc(BaseModel):
    """Documentation for a function."""

    name: str
    module: str
    signature: str
    docstring: str | None = None
    parameters: list[dict[str, Any]] = Field(default_factory=list)
    return_type: str | None = None
    decorators: list[str] = Field(default_factory=list)
    is_async: bool = False
    source_file: str | None = None
    line_number: int | None = None


class ClassDoc(BaseModel):
    """Documentation for a class."""

    name: str
    module: str
    docstring: str | None = None
    bases: list[str] = Field(default_factory=list)
    methods: list[FunctionDoc] = Field(default_factory=list)
    attributes: list[dict[str, Any]] = Field(default_factory=list)
    source_file: str | None = None
    line_number: int | None = None


class ModuleDoc(BaseModel):
    """Documentation for a module."""

    name: str
    path: str
    docstring: str | None = None
    classes: list[ClassDoc] = Field(default_factory=list)
    functions: list[FunctionDoc] = Field(default_factory=list)
    imports: list[str] = Field(default_factory=list)
    exports: list[str] = Field(default_factory=list)


class EndpointDoc(BaseModel):
    """Documentation for an API endpoint."""

    path: str
    method: str
    summary: str = ""
    description: str = ""
    parameters: list[dict[str, Any]] = Field(default_factory=list)
    request_body: dict[str, Any] | None = None
    responses: dict[str, dict[str, Any]] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)
    deprecated: bool = False


class DocGenerator:
    """
    Automated documentation generator.

    Features:
    - Parse Python source code
    - Extract docstrings and type hints
    - Generate Markdown/HTML/RST output
    - Support for API documentation
    - Schema documentation
    """

    def __init__(self, output_format: DocFormat = DocFormat.MARKDOWN):
        self.output_format = output_format
        self._modules: dict[str, ModuleDoc] = {}

    def _parse_docstring(self, docstring: str | None) -> dict[str, Any]:
        """Parse Google-style docstring."""
        if not docstring:
            return {"description": "", "params": {}, "returns": None, "raises": []}

        result = {
            "description": "",
            "params": {},
            "returns": None,
            "raises": [],
            "examples": [],
        }

        lines = docstring.strip().split("\n")
        current_section = "description"
        current_param = None

        for line in lines:
            line = line.strip()

            if line.lower().startswith("args:") or line.lower().startswith("parameters:"):
                current_section = "params"
                continue
            elif line.lower().startswith("returns:"):
                current_section = "returns"
                continue
            elif line.lower().startswith("raises:"):
                current_section = "raises"
                continue
            elif line.lower().startswith("example"):
                current_section = "examples"
                continue

            if current_section == "description":
                result["description"] += line + " "

            elif current_section == "params":
                # Match "param_name: description" or "param_name (type): description"
                match = re.match(r"(\w+)(?:\s*\(([^)]+)\))?\s*:\s*(.+)", line)
                if match:
                    current_param = match.group(1)
                    result["params"][current_param] = {
                        "type": match.group(2),
                        "description": match.group(3),
                    }
                elif current_param and line:
                    result["params"][current_param]["description"] += " " + line

            elif current_section == "returns":
                if result["returns"] is None:
                    result["returns"] = line
                else:
                    result["returns"] += " " + line

            elif current_section == "raises":
                match = re.match(r"(\w+):\s*(.+)", line)
                if match:
                    result["raises"].append(
                        {
                            "type": match.group(1),
                            "description": match.group(2),
                        }
                    )

            elif current_section == "examples":
                result["examples"].append(line)

        result["description"] = result["description"].strip()
        return result

    def parse_function(self, func: Callable) -> FunctionDoc:
        """Parse a function and extract documentation."""
        sig = inspect.signature(func)

        params = []
        try:
            hints = get_type_hints(func)
        except Exception:
            hints = {}

        for name, param in sig.parameters.items():
            param_info = {
                "name": name,
                "kind": str(param.kind),
                "default": str(param.default) if param.default != inspect.Parameter.empty else None,
                "type": str(hints.get(name, "Any")),
            }
            params.append(param_info)

        return_type = hints.get("return")

        try:
            source_file = inspect.getfile(func)
            source_lines = inspect.getsourcelines(func)
            line_number = source_lines[1]
        except Exception:
            source_file = None
            line_number = None

        return FunctionDoc(
            name=func.__name__,
            module=func.__module__,
            signature=str(sig),
            docstring=inspect.getdoc(func),
            parameters=params,
            return_type=str(return_type) if return_type else None,
            is_async=inspect.iscoroutinefunction(func),
            source_file=source_file,
            line_number=line_number,
        )

    def parse_class(self, cls: type) -> ClassDoc:
        """Parse a class and extract documentation."""
        methods = []
        for name, method in inspect.getmembers(cls, predicate=inspect.isfunction):
            if not name.startswith("_") or name in ("__init__", "__call__"):
                methods.append(self.parse_function(method))

        # Get class attributes
        attributes = []
        if hasattr(cls, "__annotations__"):
            for name, type_hint in cls.__annotations__.items():
                if not name.startswith("_"):
                    default = getattr(cls, name, None)
                    attributes.append(
                        {
                            "name": name,
                            "type": str(type_hint),
                            "default": str(default) if default is not None else None,
                        }
                    )

        try:
            source_file = inspect.getfile(cls)
            source_lines = inspect.getsourcelines(cls)
            line_number = source_lines[1]
        except Exception:
            source_file = None
            line_number = None

        return ClassDoc(
            name=cls.__name__,
            module=cls.__module__,
            docstring=inspect.getdoc(cls),
            bases=[base.__name__ for base in cls.__bases__ if base != object],
            methods=methods,
            attributes=attributes,
            source_file=source_file,
            line_number=line_number,
        )

    def parse_module(self, module_path: Path) -> ModuleDoc:
        """Parse a Python module file."""
        with open(module_path) as f:
            source = f.read()

        tree = ast.parse(source)

        # Get module docstring
        docstring = ast.get_docstring(tree)

        # Get imports
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(alias.name)
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                for alias in node.names:
                    imports.append(f"{module}.{alias.name}")

        # Get exports (__all__)
        exports = []
        for node in tree.body:
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id == "__all__":
                        if isinstance(node.value, ast.List):
                            for elt in node.value.elts:
                                if isinstance(elt, ast.Constant):
                                    exports.append(elt.value)

        # Parse classes and functions
        classes = []
        functions = []

        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                class_doc = ClassDoc(
                    name=node.name,
                    module=str(module_path),
                    docstring=ast.get_docstring(node),
                    bases=[
                        base.id if isinstance(base, ast.Name) else str(base) for base in node.bases
                    ],
                    source_file=str(module_path),
                    line_number=node.lineno,
                )
                classes.append(class_doc)

            elif isinstance(node, ast.FunctionDef) or isinstance(node, ast.AsyncFunctionDef):
                func_doc = FunctionDoc(
                    name=node.name,
                    module=str(module_path),
                    signature=self._get_function_signature(node),
                    docstring=ast.get_docstring(node),
                    is_async=isinstance(node, ast.AsyncFunctionDef),
                    source_file=str(module_path),
                    line_number=node.lineno,
                )
                functions.append(func_doc)

        return ModuleDoc(
            name=module_path.stem,
            path=str(module_path),
            docstring=docstring,
            classes=classes,
            functions=functions,
            imports=imports,
            exports=exports,
        )

    def _get_function_signature(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
        """Get function signature from AST node."""
        args = []

        for arg in node.args.args:
            arg_str = arg.arg
            if arg.annotation:
                arg_str += f": {ast.unparse(arg.annotation)}"
            args.append(arg_str)

        returns = ""
        if node.returns:
            returns = f" -> {ast.unparse(node.returns)}"

        return f"({', '.join(args)}){returns}"

    def generate_markdown(self, docs: list[ModuleDoc | ClassDoc | FunctionDoc]) -> str:
        """Generate Markdown documentation."""
        lines = [
            "# API Documentation",
            "",
            f"*Generated on {datetime.now(UTC).strftime('%Y-%m-%d %H:%M:%S')} UTC*",
            "",
        ]

        for doc in docs:
            if isinstance(doc, ModuleDoc):
                lines.extend(self._module_to_markdown(doc))
            elif isinstance(doc, ClassDoc):
                lines.extend(self._class_to_markdown(doc))
            elif isinstance(doc, FunctionDoc):
                lines.extend(self._function_to_markdown(doc))

        return "\n".join(lines)

    def _module_to_markdown(self, doc: ModuleDoc) -> list[str]:
        """Convert module doc to Markdown."""
        lines = [
            f"## Module: `{doc.name}`",
            "",
        ]

        if doc.docstring:
            lines.extend([doc.docstring, ""])

        if doc.classes:
            lines.append("### Classes")
            lines.append("")
            for cls in doc.classes:
                lines.extend(self._class_to_markdown(cls, level=4))

        if doc.functions:
            lines.append("### Functions")
            lines.append("")
            for func in doc.functions:
                lines.extend(self._function_to_markdown(func, level=4))

        return lines

    def _class_to_markdown(self, doc: ClassDoc, level: int = 3) -> list[str]:
        """Convert class doc to Markdown."""
        prefix = "#" * level
        lines = [
            f"{prefix} `{doc.name}`",
            "",
        ]

        if doc.bases:
            lines.append(f"*Inherits from: {', '.join(doc.bases)}*")
            lines.append("")

        if doc.docstring:
            lines.extend([doc.docstring, ""])

        if doc.attributes:
            lines.append(f"{'#' * (level + 1)} Attributes")
            lines.append("")
            for attr in doc.attributes:
                default = f" = `{attr['default']}`" if attr.get("default") else ""
                lines.append(f"- **{attr['name']}** (`{attr['type']}`){default}")
            lines.append("")

        if doc.methods:
            lines.append(f"{'#' * (level + 1)} Methods")
            lines.append("")
            for method in doc.methods:
                lines.extend(self._function_to_markdown(method, level=level + 2))

        return lines

    def _function_to_markdown(self, doc: FunctionDoc, level: int = 3) -> list[str]:
        """Convert function doc to Markdown."""
        prefix = "#" * level
        async_prefix = "async " if doc.is_async else ""

        lines = [
            f"{prefix} `{async_prefix}{doc.name}{doc.signature}`",
            "",
        ]

        if doc.docstring:
            parsed = self._parse_docstring(doc.docstring)

            if parsed["description"]:
                lines.extend([parsed["description"], ""])

            if parsed["params"]:
                lines.append("**Parameters:**")
                lines.append("")
                for name, info in parsed["params"].items():
                    type_str = f" (`{info['type']}`)" if info.get("type") else ""
                    lines.append(f"- `{name}`{type_str}: {info['description']}")
                lines.append("")

            if parsed["returns"]:
                lines.append(f"**Returns:** {parsed['returns']}")
                lines.append("")

            if parsed["raises"]:
                lines.append("**Raises:**")
                lines.append("")
                for exc in parsed["raises"]:
                    lines.append(f"- `{exc['type']}`: {exc['description']}")
                lines.append("")

        return lines


class APIDocGenerator:
    """Generate API documentation from FastAPI app."""

    def __init__(self, app: Any):
        self.app = app

    def extract_endpoints(self) -> list[EndpointDoc]:
        """Extract endpoint documentation from FastAPI app."""
        endpoints = []

        for route in self.app.routes:
            if hasattr(route, "methods"):
                for method in route.methods:
                    if method in ("HEAD", "OPTIONS"):
                        continue

                    endpoint_func = route.endpoint
                    docstring = inspect.getdoc(endpoint_func) or ""

                    # Parse parameters from route
                    parameters = []
                    for param_name in re.findall(r"\{(\w+)\}", route.path):
                        parameters.append(
                            {
                                "name": param_name,
                                "in": "path",
                                "required": True,
                            }
                        )

                    endpoints.append(
                        EndpointDoc(
                            path=route.path,
                            method=method,
                            summary=route.name or "",
                            description=docstring,
                            parameters=parameters,
                            tags=getattr(route, "tags", []),
                            deprecated=getattr(endpoint_func, "deprecated", False),
                        )
                    )

        return endpoints

    def generate_openapi(self) -> dict[str, Any]:
        """Generate OpenAPI specification."""
        endpoints = self.extract_endpoints()

        paths = {}
        for endpoint in endpoints:
            if endpoint.path not in paths:
                paths[endpoint.path] = {}

            paths[endpoint.path][endpoint.method.lower()] = {
                "summary": endpoint.summary,
                "description": endpoint.description,
                "parameters": endpoint.parameters,
                "responses": endpoint.responses or {"200": {"description": "Success"}},
                "tags": endpoint.tags,
                "deprecated": endpoint.deprecated,
            }

        return {
            "openapi": "3.0.0",
            "info": {
                "title": "JiraFlow API",
                "version": "1.0.0",
                "description": "AI-powered Jira ticket management",
            },
            "paths": paths,
        }


class SchemaDocGenerator:
    """Generate documentation for Pydantic schemas."""

    def __init__(self):
        self._schemas: list[type[BaseModel]] = []

    def add_schema(self, schema: type[BaseModel]) -> None:
        """Add a schema to document."""
        self._schemas.append(schema)

    def generate(self, format: DocFormat = DocFormat.MARKDOWN) -> str:
        """Generate schema documentation."""
        if format == DocFormat.MARKDOWN:
            return self._to_markdown()
        elif format == DocFormat.JSON:
            return self._to_json()
        else:
            raise ValueError(f"Unsupported format: {format}")

    def _to_markdown(self) -> str:
        """Generate Markdown documentation for schemas."""
        lines = [
            "# Data Schemas",
            "",
        ]

        for schema in self._schemas:
            lines.append(f"## `{schema.__name__}`")
            lines.append("")

            if schema.__doc__:
                lines.append(schema.__doc__)
                lines.append("")

            lines.append("| Field | Type | Required | Description |")
            lines.append("|-------|------|----------|-------------|")

            for field_name, field_info in schema.model_fields.items():
                required = "Yes" if field_info.is_required() else "No"
                description = field_info.description or ""
                type_str = str(field_info.annotation)

                lines.append(f"| `{field_name}` | `{type_str}` | {required} | {description} |")

            lines.append("")

        return "\n".join(lines)

    def _to_json(self) -> str:
        """Generate JSON schema documentation."""
        import json

        schemas = {}
        for schema in self._schemas:
            schemas[schema.__name__] = schema.model_json_schema()

        return json.dumps(schemas, indent=2)


def generate_docs(
    source_dir: Path,
    output_dir: Path,
    format: DocFormat = DocFormat.MARKDOWN,
) -> list[Path]:
    """
    Generate documentation for all Python files in a directory.

    Returns list of generated documentation files.
    """
    generator = DocGenerator(format)
    generated = []

    output_dir.mkdir(parents=True, exist_ok=True)

    for py_file in source_dir.rglob("*.py"):
        if py_file.name.startswith("_"):
            continue

        try:
            module_doc = generator.parse_module(py_file)

            # Generate output filename
            rel_path = py_file.relative_to(source_dir)
            output_file = output_dir / rel_path.with_suffix(".md")
            output_file.parent.mkdir(parents=True, exist_ok=True)

            # Generate and write documentation
            content = generator.generate_markdown([module_doc])
            output_file.write_text(content)

            generated.append(output_file)

            logger.info(
                "documentation_generated",
                source=str(py_file),
                output=str(output_file),
            )

        except Exception as e:
            logger.error(
                "documentation_generation_failed",
                source=str(py_file),
                error=str(e),
            )

    return generated
