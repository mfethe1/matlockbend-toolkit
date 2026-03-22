# SPDX-License-Identifier: MIT
"""
Test Framework Adapters

Generates test code for various frameworks (pytest, jest, playwright, etc.).
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass

from jiraflow.testing.generator import TestCase, TestScenario, TestSuite, TestType


@dataclass
class GeneratedCode:
    """Generated test code."""

    filename: str
    content: str
    language: str
    framework: str


class FrameworkAdapter(ABC):
    """Base class for test framework adapters."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Get framework name."""
        pass

    @property
    @abstractmethod
    def language(self) -> str:
        """Get programming language."""
        pass

    @property
    @abstractmethod
    def file_extension(self) -> str:
        """Get file extension."""
        pass

    @abstractmethod
    def generate_test_file(
        self,
        scenario: TestScenario,
        include_setup: bool = True,
    ) -> GeneratedCode:
        """Generate test file for a scenario."""
        pass

    @abstractmethod
    def generate_test_case(self, test_case: TestCase) -> str:
        """Generate code for a single test case."""
        pass

    def generate_suite(self, test_suite: TestSuite) -> list[GeneratedCode]:
        """Generate all test files for a suite."""
        files = []
        for scenario in test_suite.scenarios:
            code = self.generate_test_file(scenario)
            files.append(code)
        return files

    def _to_function_name(self, name: str) -> str:
        """Convert name to valid function name."""
        # Remove special characters
        name = re.sub(r"[^\w\s]", "", name)
        # Convert to snake_case
        name = re.sub(r"\s+", "_", name.lower())
        # Ensure it starts with a letter
        if name and name[0].isdigit():
            name = "test_" + name
        return name[:60]  # Limit length


class PytestAdapter(FrameworkAdapter):
    """Pytest framework adapter."""

    @property
    def name(self) -> str:
        return "pytest"

    @property
    def language(self) -> str:
        return "python"

    @property
    def file_extension(self) -> str:
        return ".py"

    def generate_test_file(
        self,
        scenario: TestScenario,
        include_setup: bool = True,
    ) -> GeneratedCode:
        """Generate pytest test file."""
        lines = [
            '"""',
            f"Test Scenario: {scenario.name}",
            f"{scenario.description}",
            "",
            f"Source: {scenario.source_ticket_id}",
            '"""',
            "",
            "import pytest",
            "",
        ]

        # Add fixture if needed
        if include_setup:
            lines.extend(
                [
                    "",
                    "@pytest.fixture",
                    "def setup():",
                    '    """Set up test fixtures."""',
                    "    # TODO: Add setup logic",
                    "    yield",
                    "    # TODO: Add teardown logic",
                    "",
                ]
            )

        # Generate test class
        class_name = self._to_class_name(scenario.name)
        lines.extend(
            [
                "",
                f"class Test{class_name}:",
                f'    """{scenario.description}"""',
                "",
            ]
        )

        # Generate test methods
        for tc in scenario.test_cases:
            test_code = self.generate_test_case(tc)
            # Indent for class
            indented = "\n".join("    " + line for line in test_code.split("\n"))
            lines.append(indented)
            lines.append("")

        content = "\n".join(lines)
        filename = f"test_{self._to_function_name(scenario.name)}{self.file_extension}"

        return GeneratedCode(
            filename=filename,
            content=content,
            language=self.language,
            framework=self.name,
        )

    def generate_test_case(self, test_case: TestCase) -> str:
        """Generate pytest test method."""
        func_name = f"test_{self._to_function_name(test_case.name)}"

        lines = []

        # Add markers
        if "critical" in test_case.tags:
            lines.append("@pytest.mark.critical")
        if test_case.test_type == TestType.SMOKE:
            lines.append("@pytest.mark.smoke")
        if test_case.test_type == TestType.E2E:
            lines.append("@pytest.mark.e2e")

        # Function definition
        lines.append(f"def {func_name}(self):")
        lines.append(f'    """{test_case.description}"""')

        # Preconditions as comments
        if test_case.preconditions:
            lines.append("    # Preconditions:")
            for pre in test_case.preconditions:
                lines.append(f"    # - {pre}")
            lines.append("")

        # Arrange
        lines.append("    # Arrange")
        lines.append("    # TODO: Set up test data and conditions")
        lines.append("")

        # Act
        lines.append("    # Act")
        for step in test_case.steps:
            lines.append(f"    # Step {step.order}: {step.action}")

        lines.append("    # TODO: Implement action")
        lines.append("")

        # Assert
        lines.append("    # Assert")
        for step in test_case.steps:
            if step.expected_result:
                lines.append(f"    # Verify: {step.expected_result}")

        lines.append("    # TODO: Add assertions")
        lines.append("    assert True  # Replace with actual assertion")

        return "\n".join(lines)

    def _to_class_name(self, name: str) -> str:
        """Convert to valid class name."""
        # Remove special characters
        name = re.sub(r"[^\w\s]", "", name)
        # Convert to PascalCase
        words = name.split()
        return "".join(word.capitalize() for word in words)[:50]


class JestAdapter(FrameworkAdapter):
    """Jest framework adapter for JavaScript/TypeScript."""

    @property
    def name(self) -> str:
        return "jest"

    @property
    def language(self) -> str:
        return "typescript"

    @property
    def file_extension(self) -> str:
        return ".test.ts"

    def generate_test_file(
        self,
        scenario: TestScenario,
        include_setup: bool = True,
    ) -> GeneratedCode:
        """Generate Jest test file."""
        lines = [
            "/**",
            f" * Test Scenario: {scenario.name}",
            f" * {scenario.description}",
            " *",
            f" * Source: {scenario.source_ticket_id}",
            " */",
            "",
        ]

        # Generate describe block
        describe_name = scenario.name.replace('"', '\\"')
        lines.append(f'describe("{describe_name}", () => {{')

        # Add setup/teardown
        if include_setup:
            lines.extend(
                [
                    "",
                    "  beforeEach(() => {",
                    "    // TODO: Set up test fixtures",
                    "  });",
                    "",
                    "  afterEach(() => {",
                    "    // TODO: Clean up",
                    "  });",
                    "",
                ]
            )

        # Generate test cases
        for tc in scenario.test_cases:
            test_code = self.generate_test_case(tc)
            # Indent for describe
            indented = "\n".join("  " + line for line in test_code.split("\n"))
            lines.append(indented)
            lines.append("")

        lines.append("});")

        content = "\n".join(lines)
        filename = f"{self._to_function_name(scenario.name)}{self.file_extension}"

        return GeneratedCode(
            filename=filename,
            content=content,
            language=self.language,
            framework=self.name,
        )

    def generate_test_case(self, test_case: TestCase) -> str:
        """Generate Jest test case."""
        test_name = test_case.name.replace('"', '\\"')

        lines = []

        # Test function
        if "skip" in test_case.tags:
            lines.append(f'it.skip("{test_name}", async () => {{')
        else:
            lines.append(f'it("{test_name}", async () => {{')

        # Description as comment
        lines.append(f"  // {test_case.description}")
        lines.append("")

        # Arrange
        lines.append("  // Arrange")
        lines.append("  // TODO: Set up test data")
        lines.append("")

        # Act
        lines.append("  // Act")
        for step in test_case.steps:
            lines.append(f"  // Step {step.order}: {step.action}")
        lines.append("  // TODO: Execute action")
        lines.append("")

        # Assert
        lines.append("  // Assert")
        for step in test_case.steps:
            if step.expected_result:
                lines.append(f"  // Verify: {step.expected_result}")
        lines.append("  expect(true).toBe(true); // Replace with actual assertion")

        lines.append("});")

        return "\n".join(lines)


class PlaywrightAdapter(FrameworkAdapter):
    """Playwright E2E testing adapter."""

    @property
    def name(self) -> str:
        return "playwright"

    @property
    def language(self) -> str:
        return "typescript"

    @property
    def file_extension(self) -> str:
        return ".spec.ts"

    def generate_test_file(
        self,
        scenario: TestScenario,
        include_setup: bool = True,
    ) -> GeneratedCode:
        """Generate Playwright test file."""
        lines = [
            "/**",
            f" * E2E Test: {scenario.name}",
            f" * {scenario.description}",
            f" * Source: {scenario.source_ticket_id}",
            " */",
            "",
            "import { test, expect } from '@playwright/test';",
            "",
        ]

        # Generate describe block
        describe_name = scenario.name.replace('"', '\\"')
        lines.append(f'test.describe("{describe_name}", () => {{')

        # Add setup
        if include_setup:
            lines.extend(
                [
                    "",
                    "  test.beforeEach(async ({ page }) => {",
                    "    // TODO: Navigate to starting page",
                    "    // await page.goto('/');",
                    "  });",
                    "",
                ]
            )

        # Generate test cases
        for tc in scenario.test_cases:
            test_code = self.generate_test_case(tc)
            indented = "\n".join("  " + line for line in test_code.split("\n"))
            lines.append(indented)
            lines.append("")

        lines.append("});")

        content = "\n".join(lines)
        filename = f"{self._to_function_name(scenario.name)}{self.file_extension}"

        return GeneratedCode(
            filename=filename,
            content=content,
            language=self.language,
            framework=self.name,
        )

    def generate_test_case(self, test_case: TestCase) -> str:
        """Generate Playwright test case."""
        test_name = test_case.name.replace('"', '\\"')

        lines = []
        lines.append(f'test("{test_name}", async ({{ page }}) => {{')

        # Steps
        for step in test_case.steps:
            lines.append(f"  // Step {step.order}: {step.action}")

            # Try to generate Playwright-specific code based on action
            action_lower = step.action.lower()

            if "click" in action_lower:
                lines.append("  // await page.click('selector');")
            elif "type" in action_lower or "enter" in action_lower:
                lines.append("  // await page.fill('input', 'value');")
            elif "navigate" in action_lower or "go to" in action_lower:
                lines.append("  // await page.goto('/path');")
            elif "see" in action_lower or "display" in action_lower or "visible" in action_lower:
                lines.append("  // await expect(page.locator('selector')).toBeVisible();")
            elif "verify" in action_lower or "assert" in action_lower:
                lines.append("  // await expect(page).toHaveURL(/pattern/);")

            lines.append("")

        # Assertion
        lines.append("  // Final assertion")
        if test_case.steps and test_case.steps[-1].expected_result:
            lines.append(f"  // Verify: {test_case.steps[-1].expected_result}")
        lines.append("  await expect(page).toHaveTitle(/./);  // Replace with actual assertion")

        lines.append("});")

        return "\n".join(lines)


class CypressAdapter(FrameworkAdapter):
    """Cypress E2E testing adapter."""

    @property
    def name(self) -> str:
        return "cypress"

    @property
    def language(self) -> str:
        return "javascript"

    @property
    def file_extension(self) -> str:
        return ".cy.js"

    def generate_test_file(
        self,
        scenario: TestScenario,
        include_setup: bool = True,
    ) -> GeneratedCode:
        """Generate Cypress test file."""
        lines = [
            "/**",
            f" * E2E Test: {scenario.name}",
            f" * {scenario.description}",
            f" * Source: {scenario.source_ticket_id}",
            " */",
            "",
        ]

        describe_name = scenario.name.replace("'", "\\'")
        lines.append(f"describe('{describe_name}', () => {{")

        # Setup
        if include_setup:
            lines.extend(
                [
                    "",
                    "  beforeEach(() => {",
                    "    // TODO: Navigate to starting page",
                    "    // cy.visit('/');",
                    "  });",
                    "",
                ]
            )

        # Test cases
        for tc in scenario.test_cases:
            test_code = self.generate_test_case(tc)
            indented = "\n".join("  " + line for line in test_code.split("\n"))
            lines.append(indented)
            lines.append("")

        lines.append("});")

        content = "\n".join(lines)
        filename = f"{self._to_function_name(scenario.name)}{self.file_extension}"

        return GeneratedCode(
            filename=filename,
            content=content,
            language=self.language,
            framework=self.name,
        )

    def generate_test_case(self, test_case: TestCase) -> str:
        """Generate Cypress test case."""
        test_name = test_case.name.replace("'", "\\'")

        lines = []
        lines.append(f"it('{test_name}', () => {{")

        # Steps
        for step in test_case.steps:
            lines.append(f"  // Step {step.order}: {step.action}")

            action_lower = step.action.lower()

            if "click" in action_lower:
                lines.append("  // cy.get('selector').click();")
            elif "type" in action_lower or "enter" in action_lower:
                lines.append("  // cy.get('input').type('value');")
            elif "navigate" in action_lower or "go to" in action_lower:
                lines.append("  // cy.visit('/path');")
            elif "see" in action_lower or "visible" in action_lower:
                lines.append("  // cy.get('selector').should('be.visible');")
            elif "contain" in action_lower:
                lines.append("  // cy.get('selector').should('contain', 'text');")

            lines.append("")

        # Assertion
        lines.append("  // Final assertion")
        lines.append("  cy.url().should('include', '/');  // Replace with actual assertion")

        lines.append("});")

        return "\n".join(lines)


class VitestAdapter(JestAdapter):
    """Vitest adapter (Jest-compatible but for Vite projects)."""

    @property
    def name(self) -> str:
        return "vitest"

    def generate_test_file(
        self,
        scenario: TestScenario,
        include_setup: bool = True,
    ) -> GeneratedCode:
        """Generate Vitest test file."""
        # Similar to Jest but with vitest import
        code = super().generate_test_file(scenario, include_setup)

        # Replace import
        content = code.content.replace(
            "import { describe, it, expect, beforeEach, afterEach } from '@jest/globals';",
            "import { describe, it, expect, beforeEach, afterEach } from 'vitest';",
        )

        return GeneratedCode(
            filename=code.filename,
            content=content,
            language=code.language,
            framework="vitest",
        )


class FrameworkFactory:
    """Factory for creating framework adapters."""

    _adapters: dict[str, type[FrameworkAdapter]] = {
        "pytest": PytestAdapter,
        "jest": JestAdapter,
        "playwright": PlaywrightAdapter,
        "cypress": CypressAdapter,
        "vitest": VitestAdapter,
    }

    @classmethod
    def create(cls, framework: str) -> FrameworkAdapter:
        """Create a framework adapter."""
        adapter_class = cls._adapters.get(framework.lower())
        if not adapter_class:
            raise ValueError(f"Unknown framework: {framework}")
        return adapter_class()

    @classmethod
    def available_frameworks(cls) -> list[str]:
        """Get list of available frameworks."""
        return list(cls._adapters.keys())

    @classmethod
    def register(
        cls,
        name: str,
        adapter_class: type[FrameworkAdapter],
    ) -> None:
        """Register a custom adapter."""
        cls._adapters[name.lower()] = adapter_class
