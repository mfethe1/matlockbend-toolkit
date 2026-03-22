# SPDX-License-Identifier: MIT
"""
JiraFlow Design-to-Ticket Pipeline

Automatically creates structured tickets from design files.
Supports Figma, Sketch, Adobe XD, and image uploads.

Key Features:
- Design file parsing and analysis
- AI-powered component detection
- Automatic ticket generation
- Design spec extraction
- Accessibility analysis
- Multi-platform support
"""

from jiraflow.design.analyzer import (
    AccessibilityCategory,
    AccessibilityIssue,
    AccessibilitySeverity,
    AnalysisResult,
    ColorSpec,
    ComponentAnalysis,
    ComponentType,
    DesignAnalyzer,
    FrameAnalysis,
    LayoutAnalysis,
    LayoutType,
    SpacingSpec,
    TypographySpec,
)
from jiraflow.design.figma import (
    FigmaClient,
    FigmaComment,
    FigmaComponent,
    FigmaComponentSet,
    FigmaDevModeClient,
    FigmaDevResource,
    FigmaFile,
    FigmaNode,
    FigmaStyle,
    FigmaUser,
    FigmaVersion,
    FigmaWebhookHandler,
)
from jiraflow.design.parser import (
    BaseDesignParser,
    BoundingBox,
    Color,
    DesignComponent,
    DesignFile,
    DesignFrame,
    DesignNode,
    DesignParser,
    DesignSource,
    DesignStyle,
    NodeType,
    TextStyle,
)
from jiraflow.design.pipeline import (
    BatchPipeline,
    DesignPipeline,
    ExportFormat,
    PipelineConfig,
    PipelineFactory,
    PipelineProgress,
    PipelineResult,
    PipelineStage,
)
from jiraflow.design.ticket_generator import (
    AcceptanceCriterion,
    ComponentSpec,
    ComponentTicket,
    DesignReference,
    GeneratedTicket,
    GenerationConfig,
    GenerationResult,
    TicketGenerator,
    TicketPriority,
    TicketTemplate,
    TicketType,
)

__all__ = [
    # Parser - Enums
    "DesignSource",
    "NodeType",
    # Parser - Models
    "BoundingBox",
    "Color",
    "TextStyle",
    "DesignStyle",
    "DesignNode",
    "DesignComponent",
    "DesignFrame",
    "DesignFile",
    "BaseDesignParser",
    "DesignParser",
    # Analyzer - Enums
    "ComponentType",
    "LayoutType",
    "AccessibilitySeverity",
    "AccessibilityCategory",
    # Analyzer - Models
    "AccessibilityIssue",
    "ColorSpec",
    "TypographySpec",
    "SpacingSpec",
    "ComponentAnalysis",
    "LayoutAnalysis",
    "FrameAnalysis",
    "AnalysisResult",
    "DesignAnalyzer",
    # Ticket Generator - Enums
    "TicketType",
    "TicketPriority",
    # Ticket Generator - Models
    "AcceptanceCriterion",
    "DesignReference",
    "ComponentSpec",
    "GeneratedTicket",
    "ComponentTicket",
    "TicketTemplate",
    "GenerationConfig",
    "GenerationResult",
    "TicketGenerator",
    # Figma - Models
    "FigmaUser",
    "FigmaVersion",
    "FigmaComment",
    "FigmaNode",
    "FigmaComponent",
    "FigmaComponentSet",
    "FigmaStyle",
    "FigmaFile",
    "FigmaClient",
    "FigmaWebhookHandler",
    "FigmaDevResource",
    "FigmaDevModeClient",
    # Pipeline - Enums
    "PipelineStage",
    "ExportFormat",
    # Pipeline - Models
    "PipelineConfig",
    "PipelineProgress",
    "PipelineResult",
    "DesignPipeline",
    "BatchPipeline",
    "PipelineFactory",
]
