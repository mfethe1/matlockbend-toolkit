"""
API Client Generator.

SDK generation from OpenAPI specs, client libraries,
request/response handling, and API versioning.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

# =============================================================================
# Enums
# =============================================================================


class HTTPMethod(str, Enum):
    """HTTP methods."""

    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    PATCH = "PATCH"
    DELETE = "DELETE"
    HEAD = "HEAD"
    OPTIONS = "OPTIONS"


class ParameterLocation(str, Enum):
    """Parameter locations."""

    PATH = "path"
    QUERY = "query"
    HEADER = "header"
    COOKIE = "cookie"
    BODY = "body"


class AuthType(str, Enum):
    """Authentication types."""

    NONE = "none"
    API_KEY = "api_key"
    BEARER = "bearer"
    BASIC = "basic"
    OAUTH2 = "oauth2"


class ClientLanguage(str, Enum):
    """Client SDK languages."""

    PYTHON = "python"
    TYPESCRIPT = "typescript"
    JAVASCRIPT = "javascript"
    GO = "go"
    JAVA = "java"
    CSHARP = "csharp"
    RUST = "rust"


# =============================================================================
# Models
# =============================================================================


class SchemaProperty(BaseModel):
    """Schema property definition."""

    name: str
    type: str
    format: str = ""
    description: str = ""
    required: bool = False
    nullable: bool = False
    default: Any = None
    enum: list[str] = Field(default_factory=list)
    items: dict[str, Any] | None = None  # For arrays
    ref: str = ""  # Reference to another schema


class Schema(BaseModel):
    """Data schema definition."""

    name: str
    description: str = ""
    type: str = "object"
    properties: list[SchemaProperty] = Field(default_factory=list)
    required_fields: list[str] = Field(default_factory=list)


class Parameter(BaseModel):
    """API parameter definition."""

    name: str
    location: ParameterLocation
    type: str = "string"
    format: str = ""
    description: str = ""
    required: bool = False
    default: Any = None
    schema_ref: str = ""


class Response(BaseModel):
    """API response definition."""

    status_code: int
    description: str = ""
    schema_ref: str = ""
    headers: dict[str, str] = Field(default_factory=dict)


class Operation(BaseModel):
    """API operation definition."""

    operation_id: str
    method: HTTPMethod
    path: str
    summary: str = ""
    description: str = ""
    tags: list[str] = Field(default_factory=list)
    parameters: list[Parameter] = Field(default_factory=list)
    request_body: str = ""  # Schema reference
    responses: list[Response] = Field(default_factory=list)
    security: list[str] = Field(default_factory=list)
    deprecated: bool = False


class APISpec(BaseModel):
    """Complete API specification."""

    spec_id: str = Field(default_factory=lambda: str(uuid4()))
    title: str
    version: str
    description: str = ""
    base_url: str = ""
    schemas: list[Schema] = Field(default_factory=list)
    operations: list[Operation] = Field(default_factory=list)
    auth_type: AuthType = AuthType.NONE
    auth_config: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class GeneratedClient(BaseModel):
    """Generated client SDK."""

    client_id: str = Field(default_factory=lambda: str(uuid4()))
    spec_id: str
    language: ClientLanguage
    files: dict[str, str] = Field(default_factory=dict)  # path -> content
    package_name: str = ""
    version: str = "1.0.0"
    created_at: datetime = Field(default_factory=datetime.utcnow)


# =============================================================================
# OpenAPI Parser
# =============================================================================


@dataclass
class OpenAPIParser:
    """Parses OpenAPI specifications."""

    def parse(self, spec: dict[str, Any]) -> APISpec:
        """Parse OpenAPI spec to internal format."""
        info = spec.get("info", {})
        servers = spec.get("servers", [])

        api_spec = APISpec(
            title=info.get("title", "API"),
            version=info.get("version", "1.0.0"),
            description=info.get("description", ""),
            base_url=servers[0].get("url", "") if servers else "",
        )

        # Parse schemas
        components = spec.get("components", {})
        schemas = components.get("schemas", {})
        for name, schema_def in schemas.items():
            api_spec.schemas.append(self._parse_schema(name, schema_def))

        # Parse paths/operations
        paths = spec.get("paths", {})
        for path, methods in paths.items():
            for method, operation_def in methods.items():
                if method.upper() in HTTPMethod.__members__:
                    api_spec.operations.append(
                        self._parse_operation(path, method.upper(), operation_def)
                    )

        # Parse security
        security = components.get("securitySchemes", {})
        if security:
            for name, scheme in security.items():
                scheme_type = scheme.get("type", "")
                if scheme_type == "apiKey":
                    api_spec.auth_type = AuthType.API_KEY
                elif scheme_type == "http" and scheme.get("scheme") == "bearer":
                    api_spec.auth_type = AuthType.BEARER
                elif scheme_type == "http" and scheme.get("scheme") == "basic":
                    api_spec.auth_type = AuthType.BASIC
                elif scheme_type == "oauth2":
                    api_spec.auth_type = AuthType.OAUTH2
                api_spec.auth_config = scheme

        return api_spec

    def _parse_schema(self, name: str, schema_def: dict[str, Any]) -> Schema:
        """Parse schema definition."""
        properties = []
        for prop_name, prop_def in schema_def.get("properties", {}).items():
            properties.append(
                SchemaProperty(
                    name=prop_name,
                    type=prop_def.get("type", "string"),
                    format=prop_def.get("format", ""),
                    description=prop_def.get("description", ""),
                    nullable=prop_def.get("nullable", False),
                    default=prop_def.get("default"),
                    enum=prop_def.get("enum", []),
                    ref=prop_def.get("$ref", ""),
                )
            )

        return Schema(
            name=name,
            description=schema_def.get("description", ""),
            type=schema_def.get("type", "object"),
            properties=properties,
            required_fields=schema_def.get("required", []),
        )

    def _parse_operation(
        self,
        path: str,
        method: str,
        operation_def: dict[str, Any],
    ) -> Operation:
        """Parse operation definition."""
        parameters = []
        for param_def in operation_def.get("parameters", []):
            parameters.append(
                Parameter(
                    name=param_def.get("name", ""),
                    location=ParameterLocation(param_def.get("in", "query")),
                    type=param_def.get("schema", {}).get("type", "string"),
                    description=param_def.get("description", ""),
                    required=param_def.get("required", False),
                )
            )

        responses = []
        for status, resp_def in operation_def.get("responses", {}).items():
            schema_ref = ""
            content = resp_def.get("content", {})
            if "application/json" in content:
                schema_ref = content["application/json"].get("schema", {}).get("$ref", "")

            responses.append(
                Response(
                    status_code=int(status) if status.isdigit() else 200,
                    description=resp_def.get("description", ""),
                    schema_ref=schema_ref,
                )
            )

        request_body = ""
        if "requestBody" in operation_def:
            content = operation_def["requestBody"].get("content", {})
            if "application/json" in content:
                request_body = content["application/json"].get("schema", {}).get("$ref", "")

        return Operation(
            operation_id=operation_def.get("operationId", f"{method.lower()}_{path}"),
            method=HTTPMethod(method),
            path=path,
            summary=operation_def.get("summary", ""),
            description=operation_def.get("description", ""),
            tags=operation_def.get("tags", []),
            parameters=parameters,
            request_body=request_body,
            responses=responses,
            deprecated=operation_def.get("deprecated", False),
        )


# =============================================================================
# Client Generator
# =============================================================================


@dataclass
class ClientGenerator:
    """Generates API client SDKs."""

    def generate(
        self,
        spec: APISpec,
        language: ClientLanguage,
        package_name: str = "",
    ) -> GeneratedClient:
        """Generate client SDK."""
        if language == ClientLanguage.PYTHON:
            files = self._generate_python_client(spec, package_name)
        elif language == ClientLanguage.TYPESCRIPT:
            files = self._generate_typescript_client(spec, package_name)
        else:
            raise ValueError(f"Unsupported language: {language}")

        return GeneratedClient(
            spec_id=spec.spec_id,
            language=language,
            files=files,
            package_name=package_name or spec.title.lower().replace(" ", "_"),
            version=spec.version,
        )

    def _generate_python_client(
        self,
        spec: APISpec,
        package_name: str,
    ) -> dict[str, str]:
        """Generate Python client."""
        files = {}
        pkg = package_name or "api_client"

        # Generate models
        models_content = self._generate_python_models(spec.schemas)
        files[f"{pkg}/models.py"] = models_content

        # Generate client
        client_content = self._generate_python_client_class(spec)
        files[f"{pkg}/client.py"] = client_content

        # Generate __init__.py
        init_content = f'''"""
{spec.title} Client SDK.

Version: {spec.version}
"""

from {pkg}.client import APIClient
from {pkg}.models import *

__version__ = "{spec.version}"
__all__ = ["APIClient"]
'''
        files[f"{pkg}/__init__.py"] = init_content

        return files

    def _generate_python_models(self, schemas: list[Schema]) -> str:
        """Generate Python model classes."""
        lines = [
            '"""Auto-generated models."""',
            "",
            "from typing import Optional, List, Any",
            "from pydantic import BaseModel, Field",
            "",
        ]

        for schema in schemas:
            lines.append(f"\nclass {schema.name}(BaseModel):")
            lines.append(f'    """{schema.description or schema.name}"""')

            if not schema.properties:
                lines.append("    pass")
            else:
                for prop in schema.properties:
                    py_type = self._python_type(prop.type, prop.format)
                    if prop.nullable or prop.name not in schema.required_fields:
                        py_type = f"Optional[{py_type}]"
                        default = " = None"
                    else:
                        default = ""

                    lines.append(f"    {prop.name}: {py_type}{default}")

        return "\n".join(lines)

    def _generate_python_client_class(self, spec: APISpec) -> str:
        """Generate Python client class."""
        lines = [
            '"""Auto-generated API client."""',
            "",
            "from typing import Optional, Any, Dict",
            "import httpx",
            "",
            "from .models import *",
            "",
            "",
            "class APIClient:",
            f'    """{spec.title} client."""',
            "",
            f'    def __init__(self, base_url: str = "{spec.base_url}", api_key: str = ""):',
            "        self.base_url = base_url.rstrip('/')",
            "        self.api_key = api_key",
            "        self._client = httpx.Client()",
            "",
            "    def _request(",
            "        self,",
            "        method: str,",
            "        path: str,",
            "        params: Optional[Dict] = None,",
            "        json: Optional[Dict] = None,",
            "    ) -> Any:",
            '        """Make HTTP request."""',
            '        url = f"{self.base_url}{path}"',
            "        headers = {}",
        ]

        # Add auth headers
        if spec.auth_type == AuthType.API_KEY:
            lines.append("        if self.api_key:")
            lines.append('            headers["X-API-Key"] = self.api_key')
        elif spec.auth_type == AuthType.BEARER:
            lines.append("        if self.api_key:")
            lines.append('            headers["Authorization"] = f"Bearer {self.api_key}"')

        lines.extend(
            [
                "        response = self._client.request(",
                "            method=method,",
                "            url=url,",
                "            params=params,",
                "            json=json,",
                "            headers=headers,",
                "        )",
                "        response.raise_for_status()",
                "        return response.json() if response.content else None",
                "",
            ]
        )

        # Generate methods for each operation
        for op in spec.operations:
            method_name = self._to_snake_case(op.operation_id)
            params = []
            call_params = []
            call_json = None

            for param in op.parameters:
                py_type = self._python_type(param.type, param.format)
                if not param.required:
                    py_type = f"Optional[{py_type}]"
                    params.append(f"{param.name}: {py_type} = None")
                else:
                    params.append(f"{param.name}: {py_type}")

                if param.location == ParameterLocation.PATH:
                    pass  # Handled in path formatting
                elif param.location == ParameterLocation.QUERY:
                    call_params.append(f'"{param.name}": {param.name}')

            if op.request_body:
                params.append("body: Dict[str, Any]")
                call_json = "body"

            params_str = ", ".join(["self"] + params)

            # Format path with path parameters
            path = op.path
            for param in op.parameters:
                if param.location == ParameterLocation.PATH:
                    path = path.replace(f"{{{param.name}}}", f"{{{param.name}}}")

            lines.append(f"    def {method_name}({params_str}) -> Any:")
            lines.append(f'        """{op.summary or op.description or op.operation_id}"""')

            if call_params:
                lines.append(f"        params = {{{', '.join(call_params)}}}")
                lines.append("        params = {k: v for k, v in params.items() if v is not None}")
            else:
                lines.append("        params = None")

            json_arg = call_json if call_json else "None"
            lines.append(
                f'        return self._request("{op.method.value}", f"{path}", params=params, json={json_arg})'
            )
            lines.append("")

        return "\n".join(lines)

    def _generate_typescript_client(
        self,
        spec: APISpec,
        package_name: str,
    ) -> dict[str, str]:
        """Generate TypeScript client."""
        files = {}

        # Generate types
        types_content = self._generate_typescript_types(spec.schemas)
        files["src/types.ts"] = types_content

        # Generate client
        client_content = self._generate_typescript_client_class(spec)
        files["src/client.ts"] = client_content

        # Generate index
        index_content = f"""/**
 * {spec.title} Client SDK
 * Version: {spec.version}
 */

export * from './types';
export {{ APIClient }} from './client';
"""
        files["src/index.ts"] = index_content

        return files

    def _generate_typescript_types(self, schemas: list[Schema]) -> str:
        """Generate TypeScript types."""
        lines = ["// Auto-generated types", ""]

        for schema in schemas:
            lines.append(f"export interface {schema.name} {{")
            for prop in schema.properties:
                ts_type = self._typescript_type(prop.type, prop.format)
                optional = "?" if prop.nullable or prop.name not in schema.required_fields else ""
                lines.append(f"  {prop.name}{optional}: {ts_type};")
            lines.append("}")
            lines.append("")

        return "\n".join(lines)

    def _generate_typescript_client_class(self, spec: APISpec) -> str:
        """Generate TypeScript client class."""
        lines = [
            "// Auto-generated API client",
            "",
            "import * as types from './types';",
            "",
            "export class APIClient {",
            "  private baseUrl: string;",
            "  private apiKey: string;",
            "",
            f'  constructor(baseUrl: string = "{spec.base_url}", apiKey: string = "") {{',
            "    this.baseUrl = baseUrl.replace(/\\/$/, '');",
            "    this.apiKey = apiKey;",
            "  }",
            "",
            "  private async request<T>(",
            "    method: string,",
            "    path: string,",
            "    params?: Record<string, any>,",
            "    body?: any,",
            "  ): Promise<T> {",
            "    const url = new URL(`${this.baseUrl}${path}`);",
            "    if (params) {",
            "      Object.entries(params).forEach(([k, v]) => {",
            "        if (v !== undefined) url.searchParams.append(k, String(v));",
            "      });",
            "    }",
            "    const headers: Record<string, string> = {",
            "      'Content-Type': 'application/json',",
            "    };",
        ]

        if spec.auth_type == AuthType.API_KEY:
            lines.append("    if (this.apiKey) headers['X-API-Key'] = this.apiKey;")
        elif spec.auth_type == AuthType.BEARER:
            lines.append("    if (this.apiKey) headers['Authorization'] = `Bearer ${this.apiKey}`;")

        lines.extend(
            [
                "    const response = await fetch(url.toString(), {",
                "      method,",
                "      headers,",
                "      body: body ? JSON.stringify(body) : undefined,",
                "    });",
                "    if (!response.ok) throw new Error(`HTTP ${response.status}`);",
                "    return response.json();",
                "  }",
                "",
            ]
        )

        # Generate methods
        for op in spec.operations:
            method_name = self._to_camel_case(op.operation_id)
            params = []
            query_params = []

            for param in op.parameters:
                ts_type = self._typescript_type(param.type, param.format)
                optional = "?" if not param.required else ""
                params.append(f"{param.name}{optional}: {ts_type}")

                if param.location == ParameterLocation.QUERY:
                    query_params.append(param.name)

            if op.request_body:
                params.append("body: any")

            params_str = ", ".join(params)
            path = op.path.replace("{", "${")

            lines.append(f"  async {method_name}({params_str}): Promise<any> {{")

            if query_params:
                lines.append(f"    const params = {{ {', '.join(query_params)} }};")
            else:
                lines.append("    const params = undefined;")

            body_arg = "body" if op.request_body else "undefined"
            lines.append(
                f'    return this.request("{op.method.value}", `{path}`, params, {body_arg});'
            )
            lines.append("  }")
            lines.append("")

        lines.append("}")
        return "\n".join(lines)

    def _python_type(self, api_type: str, format: str = "") -> str:
        """Convert API type to Python type."""
        type_map = {
            "string": "str",
            "integer": "int",
            "number": "float",
            "boolean": "bool",
            "array": "List",
            "object": "Dict[str, Any]",
        }
        if format == "date-time":
            return "str"  # Or datetime with proper handling
        return type_map.get(api_type, "Any")

    def _typescript_type(self, api_type: str, format: str = "") -> str:
        """Convert API type to TypeScript type."""
        type_map = {
            "string": "string",
            "integer": "number",
            "number": "number",
            "boolean": "boolean",
            "array": "any[]",
            "object": "Record<string, any>",
        }
        return type_map.get(api_type, "any")

    def _to_snake_case(self, name: str) -> str:
        """Convert to snake_case."""
        import re

        s1 = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
        return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s1).lower()

    def _to_camel_case(self, name: str) -> str:
        """Convert to camelCase."""
        words = name.replace("-", "_").split("_")
        return words[0].lower() + "".join(w.capitalize() for w in words[1:])


# =============================================================================
# Global Instances
# =============================================================================


openapi_parser = OpenAPIParser()
client_generator = ClientGenerator()


__all__ = [
    # Enums
    "HTTPMethod",
    "ParameterLocation",
    "AuthType",
    "ClientLanguage",
    # Models
    "SchemaProperty",
    "Schema",
    "Parameter",
    "Response",
    "Operation",
    "APISpec",
    "GeneratedClient",
    # Components
    "OpenAPIParser",
    "ClientGenerator",
    # Global instances
    "openapi_parser",
    "client_generator",
]
