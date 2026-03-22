# SPDX-License-Identifier: MIT
"""
Design Analyzer

AI-powered analysis of design files to detect components,
layout patterns, accessibility issues, and generate specifications.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from jiraflow.design.parser import (
    BoundingBox,
    Color,
    DesignFile,
    DesignFrame,
    DesignNode,
    NodeType,
    TextStyle,
)


class ComponentType(str, Enum):
    """Detected UI component types."""

    BUTTON = "button"
    INPUT = "input"
    CHECKBOX = "checkbox"
    RADIO = "radio"
    TOGGLE = "toggle"
    DROPDOWN = "dropdown"
    SLIDER = "slider"
    CARD = "card"
    MODAL = "modal"
    NAVIGATION = "navigation"
    HEADER = "header"
    FOOTER = "footer"
    SIDEBAR = "sidebar"
    LIST = "list"
    TABLE = "table"
    FORM = "form"
    SEARCH = "search"
    TABS = "tabs"
    PAGINATION = "pagination"
    BREADCRUMB = "breadcrumb"
    AVATAR = "avatar"
    BADGE = "badge"
    TOOLTIP = "tooltip"
    PROGRESS = "progress"
    ALERT = "alert"
    ICON = "icon"
    IMAGE = "image"
    VIDEO = "video"
    CHART = "chart"
    UNKNOWN = "unknown"


class LayoutType(str, Enum):
    """Layout pattern types."""

    FLEX_ROW = "flex_row"
    FLEX_COLUMN = "flex_column"
    GRID = "grid"
    ABSOLUTE = "absolute"
    STACK = "stack"
    MASONRY = "masonry"


class AccessibilitySeverity(str, Enum):
    """Accessibility issue severity."""

    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class AccessibilityCategory(str, Enum):
    """Accessibility issue category (WCAG-based)."""

    PERCEIVABLE = "perceivable"  # 1.x
    OPERABLE = "operable"  # 2.x
    UNDERSTANDABLE = "understandable"  # 3.x
    ROBUST = "robust"  # 4.x


@dataclass
class AccessibilityIssue:
    """An accessibility issue detected in the design."""

    id: str
    node_id: str
    node_name: str
    severity: AccessibilitySeverity
    category: AccessibilityCategory

    # Issue details
    title: str
    description: str
    wcag_criterion: str  # e.g., "1.4.3"
    wcag_level: str  # A, AA, AAA

    # Remediation
    suggestion: str
    auto_fixable: bool = False

    # Context
    affected_users: list[str] = field(default_factory=list)  # Screen reader users, etc.


@dataclass
class ColorSpec:
    """Extracted color specification."""

    name: str
    color: Color
    usage: str  # "background", "text", "border", etc.
    occurrences: int = 1


@dataclass
class TypographySpec:
    """Extracted typography specification."""

    name: str
    style: TextStyle
    semantic_role: str  # "heading1", "body", "caption", etc.
    occurrences: int = 1


@dataclass
class SpacingSpec:
    """Extracted spacing specification."""

    value: float
    unit: str = "px"
    usage: str = ""  # "margin", "padding", "gap"
    occurrences: int = 1


@dataclass
class ComponentAnalysis:
    """Analysis result for a detected component."""

    id: str
    node_id: str
    component_type: ComponentType
    confidence: float  # 0-1

    # Component details
    name: str
    bounds: BoundingBox
    states: list[str] = field(default_factory=list)  # "default", "hover", "active", etc.
    variants: list[str] = field(default_factory=list)  # "primary", "secondary", etc.

    # Design specs
    colors: list[ColorSpec] = field(default_factory=list)
    typography: list[TypographySpec] = field(default_factory=list)
    spacing: list[SpacingSpec] = field(default_factory=list)

    # Interaction
    is_interactive: bool = False
    interaction_type: str | None = None  # "click", "hover", "drag", etc.

    # Accessibility
    accessibility_issues: list[AccessibilityIssue] = field(default_factory=list)

    # Child components
    child_components: list[str] = field(default_factory=list)

    # Raw node reference
    source_node: DesignNode | None = None


@dataclass
class LayoutAnalysis:
    """Analysis of layout patterns."""

    id: str
    frame_id: str
    layout_type: LayoutType

    # Layout details
    direction: str = "horizontal"  # or "vertical"
    gap: float = 0
    padding: dict[str, float] = field(default_factory=dict)  # top, right, bottom, left
    alignment: str = "start"  # start, center, end, stretch
    justify: str = "start"

    # Grid-specific
    columns: int | None = None
    rows: int | None = None
    column_gap: float | None = None
    row_gap: float | None = None

    # Responsive hints
    breakpoints: list[dict[str, Any]] = field(default_factory=list)
    is_responsive: bool = False


@dataclass
class FrameAnalysis:
    """Analysis result for a design frame."""

    frame_id: str
    frame_name: str

    # Detected components
    components: list[ComponentAnalysis] = field(default_factory=list)

    # Layout
    layout: LayoutAnalysis | None = None

    # Design specs
    colors: list[ColorSpec] = field(default_factory=list)
    typography: list[TypographySpec] = field(default_factory=list)
    spacing: list[SpacingSpec] = field(default_factory=list)

    # Accessibility
    accessibility_issues: list[AccessibilityIssue] = field(default_factory=list)
    accessibility_score: float = 100.0  # 0-100

    # Screen type
    device_type: str | None = None  # "mobile", "tablet", "desktop"
    screen_type: str | None = None  # "login", "dashboard", "settings", etc.


@dataclass
class AnalysisResult:
    """Complete design analysis result."""

    id: UUID
    design_file_id: UUID

    # Frame analyses
    frames: list[FrameAnalysis] = field(default_factory=list)

    # Design system extraction
    color_palette: list[ColorSpec] = field(default_factory=list)
    typography_scale: list[TypographySpec] = field(default_factory=list)
    spacing_scale: list[SpacingSpec] = field(default_factory=list)

    # Component library
    component_library: list[ComponentAnalysis] = field(default_factory=list)

    # Accessibility summary
    total_accessibility_issues: int = 0
    accessibility_by_severity: dict[str, int] = field(default_factory=dict)
    overall_accessibility_score: float = 100.0

    # Complexity metrics
    total_components: int = 0
    total_unique_components: int = 0
    estimated_implementation_effort: str = "medium"  # low, medium, high


class DesignAnalyzer:
    """
    AI-powered design analyzer.

    Features:
    - Component detection using pattern matching and ML
    - Layout analysis
    - Design specification extraction
    - Accessibility auditing
    - Complexity estimation
    """

    def __init__(self) -> None:
        # Component detection patterns
        self._button_patterns = ["button", "btn", "cta", "submit", "action"]
        self._input_patterns = ["input", "field", "textbox", "search"]
        self._card_patterns = ["card", "tile", "item"]
        self._nav_patterns = ["nav", "menu", "sidebar", "header", "footer"]

        # Accessibility thresholds
        self._min_contrast_ratio_aa = 4.5
        self._min_contrast_ratio_aaa = 7.0
        self._min_touch_target_size = 44  # px

    async def analyze(self, design_file: DesignFile) -> AnalysisResult:
        """Perform complete design analysis."""
        result = AnalysisResult(
            id=uuid4(),
            design_file_id=design_file.id,
        )

        # Analyze each frame
        for frame in design_file.frames:
            frame_analysis = await self._analyze_frame(frame)
            result.frames.append(frame_analysis)

            # Aggregate issues
            result.total_accessibility_issues += len(frame_analysis.accessibility_issues)
            for issue in frame_analysis.accessibility_issues:
                severity = issue.severity.value
                result.accessibility_by_severity[severity] = (
                    result.accessibility_by_severity.get(severity, 0) + 1
                )

        # Extract design system
        result.color_palette = self._extract_color_palette(design_file)
        result.typography_scale = self._extract_typography_scale(design_file)
        result.spacing_scale = self._extract_spacing_scale(design_file)

        # Build component library
        result.component_library = self._build_component_library(result.frames)

        # Calculate metrics
        result.total_components = sum(len(f.components) for f in result.frames)
        result.total_unique_components = len(
            {c.component_type for f in result.frames for c in f.components}
        )
        result.overall_accessibility_score = self._calculate_accessibility_score(result)
        result.estimated_implementation_effort = self._estimate_effort(result)

        return result

    async def _analyze_frame(self, frame: DesignFrame) -> FrameAnalysis:
        """Analyze a single frame."""
        analysis = FrameAnalysis(
            frame_id=frame.id,
            frame_name=frame.name,
        )

        # Detect components
        analysis.components = self._detect_components(frame.root_node)

        # Analyze layout
        analysis.layout = self._analyze_layout(frame.root_node)

        # Extract specs
        analysis.colors = self._extract_frame_colors(frame.root_node)
        analysis.typography = self._extract_frame_typography(frame.root_node)
        analysis.spacing = self._extract_frame_spacing(frame.root_node)

        # Accessibility audit
        analysis.accessibility_issues = await self._audit_accessibility(frame.root_node)
        analysis.accessibility_score = self._calculate_frame_accessibility_score(
            analysis.accessibility_issues
        )

        # Detect screen type
        analysis.device_type = self._detect_device_type(frame.bounds)
        analysis.screen_type = self._detect_screen_type(frame.name, analysis.components)

        return analysis

    def _detect_components(self, node: DesignNode) -> list[ComponentAnalysis]:
        """Detect UI components in a node tree."""
        components = []

        # Check if this node is a component
        component = self._classify_node_as_component(node)
        if component:
            components.append(component)

        # Recursively check children
        for child in node.children:
            child_components = self._detect_components(child)
            components.extend(child_components)

        return components

    def _classify_node_as_component(self, node: DesignNode) -> ComponentAnalysis | None:
        """Classify a node as a UI component type."""
        name_lower = node.name.lower()

        # Skip invisible or too small nodes
        if not node.visible or node.bounds.area < 100:
            return None

        # Detect component type based on name patterns and structure
        component_type = ComponentType.UNKNOWN
        confidence = 0.0

        # Button detection
        if any(p in name_lower for p in self._button_patterns):
            component_type = ComponentType.BUTTON
            confidence = 0.9
        # Input detection
        elif any(p in name_lower for p in self._input_patterns):
            component_type = ComponentType.INPUT
            confidence = 0.85
        # Card detection
        elif any(p in name_lower for p in self._card_patterns):
            component_type = ComponentType.CARD
            confidence = 0.8
        # Navigation detection
        elif any(p in name_lower for p in self._nav_patterns):
            if "header" in name_lower:
                component_type = ComponentType.HEADER
            elif "footer" in name_lower:
                component_type = ComponentType.FOOTER
            elif "sidebar" in name_lower or "side" in name_lower:
                component_type = ComponentType.SIDEBAR
            else:
                component_type = ComponentType.NAVIGATION
            confidence = 0.85
        # Icon detection
        elif "icon" in name_lower or node.bounds.width == node.bounds.height < 48:
            component_type = ComponentType.ICON
            confidence = 0.7
        # Image detection
        elif node.node_type == NodeType.IMAGE or "image" in name_lower or "img" in name_lower:
            component_type = ComponentType.IMAGE
            confidence = 0.9
        # Modal detection
        elif "modal" in name_lower or "dialog" in name_lower or "popup" in name_lower:
            component_type = ComponentType.MODAL
            confidence = 0.85
        # Form detection
        elif "form" in name_lower:
            component_type = ComponentType.FORM
            confidence = 0.8
        # Checkbox/Radio detection
        elif "checkbox" in name_lower or "check" in name_lower:
            component_type = ComponentType.CHECKBOX
            confidence = 0.85
        elif "radio" in name_lower:
            component_type = ComponentType.RADIO
            confidence = 0.85
        # Toggle detection
        elif "toggle" in name_lower or "switch" in name_lower:
            component_type = ComponentType.TOGGLE
            confidence = 0.85
        # Tabs detection
        elif "tab" in name_lower:
            component_type = ComponentType.TABS
            confidence = 0.8
        # Alert/notification detection
        elif "alert" in name_lower or "notification" in name_lower or "toast" in name_lower:
            component_type = ComponentType.ALERT
            confidence = 0.85
        # Badge detection
        elif "badge" in name_lower or "tag" in name_lower or "chip" in name_lower:
            component_type = ComponentType.BADGE
            confidence = 0.8
        # Avatar detection
        elif "avatar" in name_lower or "profile" in name_lower:
            component_type = ComponentType.AVATAR
            confidence = 0.75
        # Progress detection
        elif "progress" in name_lower or "loading" in name_lower or "spinner" in name_lower:
            component_type = ComponentType.PROGRESS
            confidence = 0.85
        # Table detection
        elif "table" in name_lower or "grid" in name_lower:
            component_type = ComponentType.TABLE
            confidence = 0.75
        # List detection
        elif "list" in name_lower:
            component_type = ComponentType.LIST
            confidence = 0.75

        # Skip unknown components with low confidence
        if component_type == ComponentType.UNKNOWN:
            # Try to infer from structure
            component_type = self._infer_component_from_structure(node)
            if component_type == ComponentType.UNKNOWN:
                return None
            confidence = 0.5

        # Build component analysis
        return ComponentAnalysis(
            id=str(uuid4()),
            node_id=node.id,
            component_type=component_type,
            confidence=confidence,
            name=node.name,
            bounds=node.bounds,
            states=self._detect_states(node),
            variants=self._detect_variants(node),
            colors=self._extract_component_colors(node),
            typography=self._extract_component_typography(node),
            spacing=self._extract_component_spacing(node),
            is_interactive=component_type
            in {
                ComponentType.BUTTON,
                ComponentType.INPUT,
                ComponentType.CHECKBOX,
                ComponentType.RADIO,
                ComponentType.TOGGLE,
                ComponentType.DROPDOWN,
                ComponentType.SLIDER,
                ComponentType.TABS,
            },
            source_node=node,
        )

    def _infer_component_from_structure(self, node: DesignNode) -> ComponentType:
        """Infer component type from node structure."""
        # Button-like: small rectangle with text child
        if node.node_type == NodeType.FRAME:
            text_children = [c for c in node.children if c.node_type == NodeType.TEXT]
            if len(text_children) == 1 and node.bounds.height < 60 and node.bounds.width < 300:
                if node.style and node.style.border_radius > 0:
                    return ComponentType.BUTTON

        return ComponentType.UNKNOWN

    def _detect_states(self, node: DesignNode) -> list[str]:
        """Detect component states from name or variants."""
        states = ["default"]
        name_lower = node.name.lower()

        state_keywords = ["hover", "active", "focus", "disabled", "pressed", "selected", "error"]
        for keyword in state_keywords:
            if keyword in name_lower:
                states.append(keyword)

        return states

    def _detect_variants(self, node: DesignNode) -> list[str]:
        """Detect component variants from name."""
        variants = []
        name_lower = node.name.lower()

        variant_keywords = [
            "primary",
            "secondary",
            "tertiary",
            "outline",
            "ghost",
            "link",
            "small",
            "medium",
            "large",
            "sm",
            "md",
            "lg",
        ]
        for keyword in variant_keywords:
            if keyword in name_lower:
                variants.append(keyword)

        return variants if variants else ["default"]

    def _analyze_layout(self, node: DesignNode) -> LayoutAnalysis:
        """Analyze layout pattern of a node."""
        children = [c for c in node.children if c.visible]

        if len(children) < 2:
            return LayoutAnalysis(
                id=str(uuid4()),
                frame_id=node.id,
                layout_type=LayoutType.ABSOLUTE,
            )

        # Analyze child positions to determine layout type
        is_horizontal = self._is_horizontal_layout(children)
        is_vertical = self._is_vertical_layout(children)
        is_grid = self._is_grid_layout(children)

        if is_grid:
            layout_type = LayoutType.GRID
            columns, rows = self._detect_grid_dimensions(children)
        elif is_horizontal:
            layout_type = LayoutType.FLEX_ROW
            columns, rows = None, None
        elif is_vertical:
            layout_type = LayoutType.FLEX_COLUMN
            columns, rows = None, None
        else:
            layout_type = LayoutType.ABSOLUTE
            columns, rows = None, None

        gap = self._calculate_gap(children, is_horizontal)

        return LayoutAnalysis(
            id=str(uuid4()),
            frame_id=node.id,
            layout_type=layout_type,
            direction="horizontal" if is_horizontal else "vertical",
            gap=gap,
            columns=columns,
            rows=rows,
        )

    def _is_horizontal_layout(self, children: list[DesignNode]) -> bool:
        """Check if children are arranged horizontally."""
        if len(children) < 2:
            return False

        sorted_children = sorted(children, key=lambda n: n.bounds.x)
        y_positions = [c.bounds.y for c in sorted_children]
        y_variance = max(y_positions) - min(y_positions)

        # If Y positions vary less than 50% of average height, it's horizontal
        avg_height = sum(c.bounds.height for c in sorted_children) / len(sorted_children)
        return y_variance < avg_height * 0.5

    def _is_vertical_layout(self, children: list[DesignNode]) -> bool:
        """Check if children are arranged vertically."""
        if len(children) < 2:
            return False

        sorted_children = sorted(children, key=lambda n: n.bounds.y)
        x_positions = [c.bounds.x for c in sorted_children]
        x_variance = max(x_positions) - min(x_positions)

        # If X positions vary less than 50% of average width, it's vertical
        avg_width = sum(c.bounds.width for c in sorted_children) / len(sorted_children)
        return x_variance < avg_width * 0.5

    def _is_grid_layout(self, children: list[DesignNode]) -> bool:
        """Check if children form a grid pattern."""
        if len(children) < 4:
            return False

        # Check for repeated X and Y positions
        x_positions = sorted({round(c.bounds.x, -1) for c in children})
        y_positions = sorted({round(c.bounds.y, -1) for c in children})

        return len(x_positions) > 1 and len(y_positions) > 1

    def _detect_grid_dimensions(self, children: list[DesignNode]) -> tuple[int, int]:
        """Detect grid columns and rows."""
        x_positions = sorted({round(c.bounds.x, -1) for c in children})
        y_positions = sorted({round(c.bounds.y, -1) for c in children})
        return len(x_positions), len(y_positions)

    def _calculate_gap(self, children: list[DesignNode], horizontal: bool) -> float:
        """Calculate gap between children."""
        if len(children) < 2:
            return 0

        if horizontal:
            sorted_children = sorted(children, key=lambda n: n.bounds.x)
            gaps = []
            for i in range(1, len(sorted_children)):
                prev = sorted_children[i - 1]
                curr = sorted_children[i]
                gap = curr.bounds.x - (prev.bounds.x + prev.bounds.width)
                if gap > 0:
                    gaps.append(gap)
        else:
            sorted_children = sorted(children, key=lambda n: n.bounds.y)
            gaps = []
            for i in range(1, len(sorted_children)):
                prev = sorted_children[i - 1]
                curr = sorted_children[i]
                gap = curr.bounds.y - (prev.bounds.y + prev.bounds.height)
                if gap > 0:
                    gaps.append(gap)

        return round(sum(gaps) / len(gaps), 1) if gaps else 0

    async def _audit_accessibility(self, node: DesignNode) -> list[AccessibilityIssue]:
        """Audit accessibility issues in a node tree."""
        issues = []

        # Check this node
        node_issues = self._check_node_accessibility(node)
        issues.extend(node_issues)

        # Check children
        for child in node.children:
            child_issues = await self._audit_accessibility(child)
            issues.extend(child_issues)

        return issues

    def _check_node_accessibility(self, node: DesignNode) -> list[AccessibilityIssue]:
        """Check accessibility for a single node."""
        issues = []

        # Text contrast check
        if node.node_type == NodeType.TEXT and node.text_style and node.text_style.color:
            # Would calculate actual contrast ratio with background
            # Placeholder: assume issue if text is very light
            color = node.text_style.color
            if color.r > 0.9 and color.g > 0.9 and color.b > 0.9:
                issues.append(
                    AccessibilityIssue(
                        id=str(uuid4()),
                        node_id=node.id,
                        node_name=node.name,
                        severity=AccessibilitySeverity.ERROR,
                        category=AccessibilityCategory.PERCEIVABLE,
                        title="Low color contrast",
                        description=f"Text '{node.text_content[:30] if node.text_content else ''}...' may have insufficient contrast.",
                        wcag_criterion="1.4.3",
                        wcag_level="AA",
                        suggestion="Increase contrast ratio to at least 4.5:1 for normal text.",
                        auto_fixable=True,
                        affected_users=["Low vision users", "Color blind users"],
                    )
                )

        # Touch target size check
        if (
            node.bounds.width < self._min_touch_target_size
            or node.bounds.height < self._min_touch_target_size
        ):
            # Only flag for interactive elements
            name_lower = node.name.lower()
            if any(p in name_lower for p in ["button", "btn", "link", "icon"]):
                issues.append(
                    AccessibilityIssue(
                        id=str(uuid4()),
                        node_id=node.id,
                        node_name=node.name,
                        severity=AccessibilitySeverity.WARNING,
                        category=AccessibilityCategory.OPERABLE,
                        title="Touch target too small",
                        description=f"Interactive element '{node.name}' is {node.bounds.width}x{node.bounds.height}px.",
                        wcag_criterion="2.5.5",
                        wcag_level="AAA",
                        suggestion="Increase touch target size to at least 44x44px.",
                        auto_fixable=True,
                        affected_users=["Motor impaired users", "Mobile users"],
                    )
                )

        # Missing text alternatives for images
        if node.node_type == NodeType.IMAGE:
            # Would check for alt text in metadata
            issues.append(
                AccessibilityIssue(
                    id=str(uuid4()),
                    node_id=node.id,
                    node_name=node.name,
                    severity=AccessibilitySeverity.INFO,
                    category=AccessibilityCategory.PERCEIVABLE,
                    title="Image needs alt text",
                    description=f"Image '{node.name}' needs alternative text for screen readers.",
                    wcag_criterion="1.1.1",
                    wcag_level="A",
                    suggestion="Add descriptive alt text during implementation.",
                    auto_fixable=False,
                    affected_users=["Blind users", "Screen reader users"],
                )
            )

        # Font size check
        if node.text_style and node.text_style.font_size < 12:
            issues.append(
                AccessibilityIssue(
                    id=str(uuid4()),
                    node_id=node.id,
                    node_name=node.name,
                    severity=AccessibilitySeverity.WARNING,
                    category=AccessibilityCategory.PERCEIVABLE,
                    title="Text may be too small",
                    description=f"Text '{node.name}' has font size {node.text_style.font_size}px.",
                    wcag_criterion="1.4.4",
                    wcag_level="AA",
                    suggestion="Consider increasing font size to at least 12px.",
                    auto_fixable=True,
                    affected_users=["Low vision users"],
                )
            )

        return issues

    def _extract_frame_colors(self, node: DesignNode) -> list[ColorSpec]:
        """Extract colors used in a frame."""
        colors: dict[str, ColorSpec] = {}

        def extract_from_node(n: DesignNode) -> None:
            if n.style:
                if n.style.background_color:
                    hex_color = n.style.background_color.to_hex()
                    if hex_color in colors:
                        colors[hex_color].occurrences += 1
                    else:
                        colors[hex_color] = ColorSpec(
                            name=hex_color,
                            color=n.style.background_color,
                            usage="background",
                        )

                if n.style.border_color:
                    hex_color = n.style.border_color.to_hex()
                    if hex_color in colors:
                        colors[hex_color].occurrences += 1
                    else:
                        colors[hex_color] = ColorSpec(
                            name=hex_color,
                            color=n.style.border_color,
                            usage="border",
                        )

            if n.text_style and n.text_style.color:
                hex_color = n.text_style.color.to_hex()
                if hex_color in colors:
                    colors[hex_color].occurrences += 1
                else:
                    colors[hex_color] = ColorSpec(
                        name=hex_color,
                        color=n.text_style.color,
                        usage="text",
                    )

            for child in n.children:
                extract_from_node(child)

        extract_from_node(node)
        return sorted(colors.values(), key=lambda c: c.occurrences, reverse=True)

    def _extract_frame_typography(self, node: DesignNode) -> list[TypographySpec]:
        """Extract typography used in a frame."""
        typography: dict[str, TypographySpec] = {}

        def extract_from_node(n: DesignNode) -> None:
            if n.text_style:
                key = f"{n.text_style.font_family}-{n.text_style.font_size}-{n.text_style.font_weight}"
                if key in typography:
                    typography[key].occurrences += 1
                else:
                    typography[key] = TypographySpec(
                        name=key,
                        style=n.text_style,
                        semantic_role=self._infer_semantic_role(n.text_style),
                    )

            for child in n.children:
                extract_from_node(child)

        extract_from_node(node)
        return sorted(typography.values(), key=lambda t: t.occurrences, reverse=True)

    def _infer_semantic_role(self, style: TextStyle) -> str:
        """Infer semantic role from text style."""
        if style.font_size >= 32:
            return "heading1"
        elif style.font_size >= 24:
            return "heading2"
        elif style.font_size >= 18:
            return "heading3"
        elif style.font_size >= 14:
            return "body"
        elif style.font_size >= 12:
            return "body-small"
        else:
            return "caption"

    def _extract_frame_spacing(self, node: DesignNode) -> list[SpacingSpec]:
        """Extract spacing values used in a frame."""
        spacing: dict[float, SpacingSpec] = {}

        # Would analyze padding and margins from node structure
        common_spacing = [4, 8, 12, 16, 24, 32, 48, 64]

        for value in common_spacing:
            spacing[value] = SpacingSpec(value=value, occurrences=1)

        return sorted(spacing.values(), key=lambda s: s.value)

    def _extract_component_colors(self, node: DesignNode) -> list[ColorSpec]:
        """Extract colors from a component."""
        return self._extract_frame_colors(node)[:5]  # Limit to top 5

    def _extract_component_typography(self, node: DesignNode) -> list[TypographySpec]:
        """Extract typography from a component."""
        return self._extract_frame_typography(node)[:3]  # Limit to top 3

    def _extract_component_spacing(self, node: DesignNode) -> list[SpacingSpec]:
        """Extract spacing from a component."""
        return self._extract_frame_spacing(node)[:5]  # Limit to top 5

    def _extract_color_palette(self, design_file: DesignFile) -> list[ColorSpec]:
        """Extract design system color palette."""
        all_colors: dict[str, ColorSpec] = {}

        for frame in design_file.frames:
            frame_colors = self._extract_frame_colors(frame.root_node)
            for color in frame_colors:
                hex_color = color.color.to_hex()
                if hex_color in all_colors:
                    all_colors[hex_color].occurrences += color.occurrences
                else:
                    all_colors[hex_color] = color

        return sorted(all_colors.values(), key=lambda c: c.occurrences, reverse=True)[:20]

    def _extract_typography_scale(self, design_file: DesignFile) -> list[TypographySpec]:
        """Extract design system typography scale."""
        all_typography: dict[str, TypographySpec] = {}

        for frame in design_file.frames:
            frame_typography = self._extract_frame_typography(frame.root_node)
            for typo in frame_typography:
                key = f"{typo.style.font_family}-{typo.style.font_size}"
                if key in all_typography:
                    all_typography[key].occurrences += typo.occurrences
                else:
                    all_typography[key] = typo

        return sorted(all_typography.values(), key=lambda t: t.style.font_size, reverse=True)[:10]

    def _extract_spacing_scale(self, design_file: DesignFile) -> list[SpacingSpec]:
        """Extract design system spacing scale."""
        return [
            SpacingSpec(value=4, usage="xs"),
            SpacingSpec(value=8, usage="sm"),
            SpacingSpec(value=16, usage="md"),
            SpacingSpec(value=24, usage="lg"),
            SpacingSpec(value=32, usage="xl"),
            SpacingSpec(value=48, usage="2xl"),
            SpacingSpec(value=64, usage="3xl"),
        ]

    def _build_component_library(self, frames: list[FrameAnalysis]) -> list[ComponentAnalysis]:
        """Build deduplicated component library."""
        seen_types: dict[ComponentType, ComponentAnalysis] = {}

        for frame in frames:
            for component in frame.components:
                if component.component_type not in seen_types:
                    seen_types[component.component_type] = component
                elif component.confidence > seen_types[component.component_type].confidence:
                    seen_types[component.component_type] = component

        return list(seen_types.values())

    def _calculate_frame_accessibility_score(self, issues: list[AccessibilityIssue]) -> float:
        """Calculate accessibility score for a frame."""
        if not issues:
            return 100.0

        # Weighted scoring
        weights = {
            AccessibilitySeverity.ERROR: 10,
            AccessibilitySeverity.WARNING: 5,
            AccessibilitySeverity.INFO: 1,
        }

        total_penalty = sum(weights.get(issue.severity, 1) for issue in issues)
        score = max(0, 100 - total_penalty)

        return round(score, 1)

    def _calculate_accessibility_score(self, result: AnalysisResult) -> float:
        """Calculate overall accessibility score."""
        if not result.frames:
            return 100.0

        scores = [f.accessibility_score for f in result.frames]
        return round(sum(scores) / len(scores), 1)

    def _detect_device_type(self, bounds: BoundingBox) -> str:
        """Detect device type from frame dimensions."""
        width = bounds.width

        if width <= 428:
            return "mobile"
        elif width <= 768:
            return "tablet"
        else:
            return "desktop"

    def _detect_screen_type(
        self,
        frame_name: str,
        components: list[ComponentAnalysis],
    ) -> str:
        """Detect screen type from name and components."""
        name_lower = frame_name.lower()

        # Check frame name
        screen_types = [
            ("login", "login"),
            ("signin", "login"),
            ("sign in", "login"),
            ("signup", "registration"),
            ("sign up", "registration"),
            ("register", "registration"),
            ("dashboard", "dashboard"),
            ("home", "home"),
            ("settings", "settings"),
            ("profile", "profile"),
            ("checkout", "checkout"),
            ("cart", "cart"),
            ("product", "product"),
            ("search", "search"),
            ("404", "error"),
            ("error", "error"),
            ("onboarding", "onboarding"),
        ]

        for keyword, screen_type in screen_types:
            if keyword in name_lower:
                return screen_type

        # Infer from components
        component_types = {c.component_type for c in components}

        if ComponentType.FORM in component_types and ComponentType.INPUT in component_types:
            if ComponentType.NAVIGATION not in component_types:
                return "form"

        if ComponentType.TABLE in component_types:
            return "data-table"

        if ComponentType.CARD in component_types and len(components) > 5:
            return "listing"

        return "page"

    def _estimate_effort(self, result: AnalysisResult) -> str:
        """Estimate implementation effort."""
        # Simple heuristic based on component count and complexity
        total = result.total_components
        unique = result.total_unique_components

        if total < 10 and unique < 5:
            return "low"
        elif total < 30 and unique < 10:
            return "medium"
        else:
            return "high"
