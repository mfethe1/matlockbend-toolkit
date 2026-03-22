"""
Code Generation Template Plugin Interface

Allows external agents to customize PR generation style and patterns.
"""

from abc import abstractmethod
from typing import Any

from pydantic import BaseModel, Field

from jiraflow.plugins.base import Plugin, PluginType


class CodegenContext(BaseModel):
    """Context for code generation."""

    # Ticket information
    ticket_id: str
    ticket_title: str
    ticket_description: str = ""

    # Repository information
    repo_url: str
    repo_name: str = ""
    repo_branch: str = "main"

    # Code style preferences
    indent_size: int = 4
    use_tabs: bool = False
    max_line_length: int = 88

    # Language-specific settings
    language: str = "python"
    framework: str | None = None

    # Existing code context (optional)
    existing_imports: list[str] = Field(default_factory=list)
    existing_functions: list[str] = Field(default_factory=list)
    existing_classes: list[str] = Field(default_factory=list)

    # Target file path
    target_file: str | None = None

    # Custom metadata
    metadata: dict[str, Any] = Field(default_factory=dict)


class GeneratedCode(BaseModel):
    """Result of code generation."""

    # Generated content
    content: str

    # File path (relative to repo root)
    file_path: str

    # Language/type
    language: str = "python"

    # Operation type
    operation: str = "create"  # create, modify, append

    # Line numbers for modifications
    start_line: int | None = None
    end_line: int | None = None

    # Metadata
    metadata: dict[str, Any] = Field(default_factory=dict)


class CodegenTemplatePlugin(Plugin):
    """
        Base class for code generation template plugins.

        Implement this to customize how JiraFlow generates code
        for different languages, frameworks, or coding styles.

        Example:
            class FastAPITemplate(CodegenTemplatePlugin):
                name = "fastapi-template"
                version = "1.0.0"
                languages = ["python"]
                frameworks = ["fastapi"]

                async def generate_endpoint(
                    self,
                    context: CodegenContext,
                    method: str,
                    path: str,
                    params: list[str],
                ) -> GeneratedCode:
                    code = f'''
    @app.{method.lower()}("{path}")
    async def {self._path_to_func(path)}({", ".join(params)}):
        \"\"\"
        {context.ticket_title}

        Ticket: {context.ticket_id}
        \"\"\"
        return {{"status": "ok"}}
    '''
                    return GeneratedCode(
                        content=code,
                        file_path=context.target_file or "app/routes.py",
                        language="python",
                    )
    """

    plugin_type: PluginType = PluginType.CODEGEN_TEMPLATE

    # Languages this template supports
    languages: list[str] = ["python"]

    # Frameworks this template is designed for (optional)
    frameworks: list[str] = []

    # Template priority (higher = preferred when multiple match)
    template_priority: int = 0

    def supports_language(self, language: str) -> bool:
        """Check if this template supports a language."""
        return language.lower() in [lang.lower() for lang in self.languages]

    def supports_framework(self, framework: str | None) -> bool:
        """Check if this template supports a framework."""
        if not framework:
            return True  # No framework requirement
        if not self.frameworks:
            return True  # Template works with any framework
        return framework.lower() in [fw.lower() for fw in self.frameworks]

    @abstractmethod
    async def generate_file_header(self, context: CodegenContext) -> str:
        """
        Generate file header content (imports, docstring, etc.)

        Args:
            context: Code generation context

        Returns:
            Header content as string
        """
        raise NotImplementedError

    @abstractmethod
    async def generate_function(
        self,
        context: CodegenContext,
        function_name: str,
        params: list[str],
        return_type: str = "None",
        docstring: str = "",
    ) -> GeneratedCode:
        """
        Generate a function skeleton.

        Args:
            context: Code generation context
            function_name: Name of the function
            params: List of parameter strings (e.g., ["arg1: str", "arg2: int = 0"])
            return_type: Return type annotation
            docstring: Function documentation

        Returns:
            GeneratedCode with the function content
        """
        raise NotImplementedError

    @abstractmethod
    async def generate_class(
        self,
        context: CodegenContext,
        class_name: str,
        base_classes: list[str] | None = None,
        docstring: str = "",
    ) -> GeneratedCode:
        """
        Generate a class skeleton.

        Args:
            context: Code generation context
            class_name: Name of the class
            base_classes: List of base class names
            docstring: Class documentation

        Returns:
            GeneratedCode with the class content
        """
        raise NotImplementedError

    @abstractmethod
    async def generate_test(
        self,
        context: CodegenContext,
        target_function: str,
        test_cases: list[dict[str, Any]] | None = None,
    ) -> GeneratedCode:
        """
        Generate test code for a function.

        Args:
            context: Code generation context
            target_function: Name of the function to test
            test_cases: Optional list of test case specifications

        Returns:
            GeneratedCode with the test content
        """
        raise NotImplementedError

    async def generate_import(
        self,
        context: CodegenContext,
        module: str,
        names: list[str] | None = None,
    ) -> str:
        """
        Generate an import statement.

        Args:
            context: Code generation context
            module: Module to import from
            names: Specific names to import (None for module import)

        Returns:
            Import statement as string
        """
        if names:
            return f"from {module} import {', '.join(names)}"
        return f"import {module}"


# Built-in templates


class PythonCodegenTemplate(CodegenTemplatePlugin):
    """
    Standard Python code generation template.

    Follows PEP 8 and modern Python conventions.
    """

    name = "python-standard"
    version = "1.0.0"
    description = "Standard Python code template following PEP 8"
    languages = ["python"]

    async def generate_file_header(self, context: CodegenContext) -> str:
        header = f'''"""
{context.ticket_title}

Generated for ticket: {context.ticket_id}

{context.ticket_description[:200]}{"..." if len(context.ticket_description) > 200 else ""}
"""

'''
        return header

    async def generate_function(
        self,
        context: CodegenContext,
        function_name: str,
        params: list[str],
        return_type: str = "None",
        docstring: str = "",
    ) -> GeneratedCode:
        params_str = ", ".join(params) if params else ""
        doc = docstring or context.ticket_title

        indent = " " * context.indent_size

        content = f'''
def {function_name}({params_str}) -> {return_type}:
{indent}"""
{indent}{doc}

{indent}Ticket: {context.ticket_id}
{indent}"""
{indent}# TODO: Implement {function_name}
{indent}raise NotImplementedError
'''

        return GeneratedCode(
            content=content,
            file_path=context.target_file or "src/module.py",
            language="python",
        )

    async def generate_class(
        self,
        context: CodegenContext,
        class_name: str,
        base_classes: list[str] | None = None,
        docstring: str = "",
    ) -> GeneratedCode:
        bases = ", ".join(base_classes) if base_classes else ""
        bases_str = f"({bases})" if bases else ""
        doc = docstring or context.ticket_title
        indent = " " * context.indent_size

        content = f'''
class {class_name}{bases_str}:
{indent}"""
{indent}{doc}

{indent}Ticket: {context.ticket_id}
{indent}"""

{indent}def __init__(self):
{indent}{indent}"""Initialize {class_name}."""
{indent}{indent}pass
'''

        return GeneratedCode(
            content=content,
            file_path=context.target_file or "src/module.py",
            language="python",
        )

    async def generate_test(
        self,
        context: CodegenContext,
        target_function: str,
        test_cases: list[dict[str, Any]] | None = None,
    ) -> GeneratedCode:
        indent = " " * context.indent_size

        # Generate test class name
        test_class = f"Test{target_function.title().replace('_', '')}"

        content = f'''
import pytest

class {test_class}:
{indent}"""Tests for {target_function}."""

{indent}def test_{target_function}_basic(self):
{indent}{indent}"""Test basic functionality of {target_function}."""
{indent}{indent}# TODO: Add test implementation
{indent}{indent}# Ticket: {context.ticket_id}
{indent}{indent}assert True

{indent}def test_{target_function}_edge_cases(self):
{indent}{indent}"""Test edge cases for {target_function}."""
{indent}{indent}# TODO: Add edge case tests
{indent}{indent}assert True

{indent}def test_{target_function}_error_handling(self):
{indent}{indent}"""Test error handling in {target_function}."""
{indent}{indent}# TODO: Add error handling tests
{indent}{indent}with pytest.raises(NotImplementedError):
{indent}{indent}{indent}pass  # Replace with actual call
'''

        return GeneratedCode(
            content=content,
            file_path=f"tests/test_{target_function}.py",
            language="python",
        )


class TypeScriptCodegenTemplate(CodegenTemplatePlugin):
    """TypeScript code generation template."""

    name = "typescript-standard"
    version = "1.0.0"
    description = "Standard TypeScript code template"
    languages = ["typescript", "javascript"]

    async def generate_file_header(self, context: CodegenContext) -> str:
        return f"""/**
 * {context.ticket_title}
 *
 * Generated for ticket: {context.ticket_id}
 */

"""

    async def generate_function(
        self,
        context: CodegenContext,
        function_name: str,
        params: list[str],
        return_type: str = "void",
        docstring: str = "",
    ) -> GeneratedCode:
        params_str = ", ".join(params) if params else ""
        doc = docstring or context.ticket_title

        content = f"""
/**
 * {doc}
 *
 * @ticket {context.ticket_id}
 */
export function {function_name}({params_str}): {return_type} {{
  // TODO: Implement {function_name}
  throw new Error('Not implemented');
}}
"""

        return GeneratedCode(
            content=content,
            file_path=context.target_file or "src/module.ts",
            language="typescript",
        )

    async def generate_class(
        self,
        context: CodegenContext,
        class_name: str,
        base_classes: list[str] | None = None,
        docstring: str = "",
    ) -> GeneratedCode:
        extends = f" extends {base_classes[0]}" if base_classes else ""
        implements = ""
        if base_classes and len(base_classes) > 1:
            implements = f" implements {', '.join(base_classes[1:])}"

        doc = docstring or context.ticket_title

        content = f"""
/**
 * {doc}
 *
 * @ticket {context.ticket_id}
 */
export class {class_name}{extends}{implements} {{
  constructor() {{
    // TODO: Initialize {class_name}
  }}
}}
"""

        return GeneratedCode(
            content=content,
            file_path=context.target_file or "src/module.ts",
            language="typescript",
        )

    async def generate_test(
        self,
        context: CodegenContext,
        target_function: str,
        test_cases: list[dict[str, Any]] | None = None,
    ) -> GeneratedCode:
        content = f"""
import {{ describe, it, expect }} from 'vitest';
import {{ {target_function} }} from '../src/module';

describe('{target_function}', () => {{
  it('should work correctly', () => {{
    // TODO: Add test implementation
    // Ticket: {context.ticket_id}
    expect(true).toBe(true);
  }});

  it('should handle edge cases', () => {{
    // TODO: Add edge case tests
    expect(true).toBe(true);
  }});

  it('should throw on invalid input', () => {{
    // TODO: Add error handling tests
    expect(() => {{}}).toThrow();
  }});
}});
"""

        return GeneratedCode(
            content=content,
            file_path=f"tests/{target_function}.test.ts",
            language="typescript",
        )
