# SPDX-License-Identifier: MIT
"""
JiraFlow Test Scenario Generator

Automatically generates comprehensive test scenarios from tickets,
including unit tests, integration tests, E2E tests, and BDD specifications.

Key Features:
- AI-powered test case generation
- Multiple test framework support
- BDD/Gherkin specification generation
- Test data generation
- Coverage analysis
- Risk-based test prioritization
"""

from jiraflow.testing.analyzer import (
    CoverageAnalysis,
    CoverageMetric,
    GapType,
    RequirementMapping,
    RiskAssessment,
    RiskFactor,
    RiskLevel,
    TestAnalyzer,
    TestGap,
)
from jiraflow.testing.bdd import (
    Background,
    BDDConfig,
    BDDGenerator,
    Example,
    Feature,
    GherkinSpec,
    Rule,
    Scenario,
    Step,
    StepType,
)
from jiraflow.testing.data_generator import (
    ORDER_PROFILE,
    PRODUCT_PROFILE,
    USER_PROFILE,
    DataFactory,
    DataProfile,
    DataType,
    FieldSpec,
    GeneratedRecord,
    TestDataGenerator,
    get_test_data_generator,
)
from jiraflow.testing.frameworks import (
    CypressAdapter,
    FrameworkAdapter,
    FrameworkFactory,
    GeneratedCode,
    JestAdapter,
    PlaywrightAdapter,
    PytestAdapter,
    VitestAdapter,
)
from jiraflow.testing.generator import (
    GenerationResult,
    GeneratorConfig,
    TestCase,
    TestGenerator,
    TestPriority,
    TestScenario,
    TestStatus,
    TestStep,
    TestSuite,
    TestType,
    Ticket,
)

__all__ = [
    # Generator
    "TestType",
    "TestPriority",
    "TestStatus",
    "TestStep",
    "TestCase",
    "TestScenario",
    "TestSuite",
    "Ticket",
    "GeneratorConfig",
    "GenerationResult",
    "TestGenerator",
    # BDD
    "Background",
    "BDDConfig",
    "BDDGenerator",
    "Example",
    "Feature",
    "GherkinSpec",
    "Rule",
    "Scenario",
    "Step",
    "StepType",
    # Data Generation
    "DataFactory",
    "DataProfile",
    "DataType",
    "FieldSpec",
    "GeneratedRecord",
    "get_test_data_generator",
    "ORDER_PROFILE",
    "PRODUCT_PROFILE",
    "TestDataGenerator",
    "USER_PROFILE",
    # Analyzer
    "RiskLevel",
    "GapType",
    "CoverageMetric",
    "TestGap",
    "CoverageAnalysis",
    "RiskFactor",
    "RiskAssessment",
    "RequirementMapping",
    "TestAnalyzer",
    # Frameworks
    "GeneratedCode",
    "FrameworkAdapter",
    "PytestAdapter",
    "JestAdapter",
    "PlaywrightAdapter",
    "CypressAdapter",
    "VitestAdapter",
    "FrameworkFactory",
]
