# SPDX-License-Identifier: MIT
"""
Design-to-Ticket Generator

Automatically generates structured tickets from design analysis.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from jiraflow.design.analyzer import (
    AccessibilityIssue,
    AnalysisResult,
    ComponentAnalysis,
    ComponentType,
    FrameAnalysis,
)
from jiraflow.design.parser import DesignFile


class TicketType(str, Enum):
    """Types of generated tickets."""

    COMPONENT = "component"  # Implement a UI component
    PAGE = "page"  # Implement a page/screen
    FEATURE = "feature"  # Implement a feature
    ACCESSIBILITY = "accessibility"  # Fix accessibility issue
    DESIGN_SYSTEM = "design_system"  # Design system setup
    INTEGRATION = "integration"  # Design integration task


class TicketPriority(str, Enum):
    """Ticket priority levels."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class AcceptanceCriterion:
    """A single acceptance criterion."""

    description: str
    testable: bool = True
    automated: bool = False


@dataclass
class DesignReference:
    """Reference to design file/node."""

    source_url: str
    node_id: str | None = None
    frame_name: str | None = None
    thumbnail_url: str | None = None


@dataclass
class ComponentSpec:
    """Component specification for ticket."""

    component_type: ComponentType
    name: str

    # Visual specs
    colors: list[str] = field(default_factory=list)
    typography: list[str] = field(default_factory=list)
    spacing: list[str] = field(default_factory=list)

    # States
    states: list[str] = field(default_factory=list)
    variants: list[str] = field(default_factory=list)

    # Interaction
    is_interactive: bool = False
    interactions: list[str] = field(default_factory=list)

    # Accessibility
    aria_requirements: list[str] = field(default_factory=list)


@dataclass
class GeneratedTicket:
    """A generated ticket from design."""

    id: UUID
    type: TicketType
    title: str
    description: str
    priority: TicketPriority

    # Requirements
    acceptance_criteria: list[AcceptanceCriterion] = field(default_factory=list)
    technical_notes: list[str] = field(default_factory=list)

    # Design reference
    design_reference: DesignReference | None = None
    component_spec: ComponentSpec | None = None

    # Relationships
    parent_id: UUID | None = None
    blocked_by: list[UUID] = field(default_factory=list)
    blocks: list[UUID] = field(default_factory=list)
    related_to: list[UUID] = field(default_factory=list)

    # Metadata
    labels: list[str] = field(default_factory=list)
    story_points: int | None = None
    estimated_hours: float | None = None

    # Source
    source_node_ids: list[str] = field(default_factory=list)
    source_frame_name: str | None = None

    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_jira_dict(self) -> dict[str, Any]:
        """Convert to Jira-compatible format."""
        return {
            "fields": {
                "summary": self.title,
                "description": self._format_description(),
                "issuetype": {"name": self._map_ticket_type()},
                "priority": {"name": self._map_priority()},
                "labels": self.labels,
            }
        }

    def _format_description(self) -> str:
        """Format description with all details."""
        parts = [self.description, ""]

        # Design reference
        if self.design_reference:
            parts.append("## Design Reference")
            parts.append(f"[View in Figma]({self.design_reference.source_url})")
            parts.append("")

        # Component spec
        if self.component_spec:
            parts.append("## Component Specification")
            parts.append(f"- **Type:** {self.component_spec.component_type.value}")
            if self.component_spec.states:
                parts.append(f"- **States:** {', '.join(self.component_spec.states)}")
            if self.component_spec.variants:
                parts.append(f"- **Variants:** {', '.join(self.component_spec.variants)}")
            parts.append("")

        # Acceptance criteria
        if self.acceptance_criteria:
            parts.append("## Acceptance Criteria")
            for _i, criterion in enumerate(self.acceptance_criteria, 1):
                parts.append(f"- [ ] {criterion.description}")
            parts.append("")

        # Technical notes
        if self.technical_notes:
            parts.append("## Technical Notes")
            for note in self.technical_notes:
                parts.append(f"- {note}")
            parts.append("")

        return "\n".join(parts)

    def _map_ticket_type(self) -> str:
        """Map to Jira issue type."""
        type_map = {
            TicketType.COMPONENT: "Task",
            TicketType.PAGE: "Story",
            TicketType.FEATURE: "Story",
            TicketType.ACCESSIBILITY: "Bug",
            TicketType.DESIGN_SYSTEM: "Task",
            TicketType.INTEGRATION: "Task",
        }
        return type_map.get(self.type, "Task")

    def _map_priority(self) -> str:
        """Map to Jira priority."""
        priority_map = {
            TicketPriority.CRITICAL: "Highest",
            TicketPriority.HIGH: "High",
            TicketPriority.MEDIUM: "Medium",
            TicketPriority.LOW: "Low",
        }
        return priority_map.get(self.priority, "Medium")


@dataclass
class ComponentTicket(GeneratedTicket):
    """Specialized ticket for component implementation."""

    component_analysis: ComponentAnalysis | None = None


@dataclass
class TicketTemplate:
    """Template for generating tickets."""

    name: str
    ticket_type: TicketType
    title_pattern: str
    description_template: str
    default_labels: list[str] = field(default_factory=list)
    acceptance_criteria_templates: list[str] = field(default_factory=list)


@dataclass
class GenerationConfig:
    """Configuration for ticket generation."""

    # What to generate
    generate_component_tickets: bool = True
    generate_page_tickets: bool = True
    generate_accessibility_tickets: bool = True
    generate_design_system_ticket: bool = True

    # Grouping
    group_related_components: bool = True
    create_epic_for_page: bool = True

    # Detail level
    include_design_specs: bool = True
    include_accessibility_requirements: bool = True
    include_technical_notes: bool = True

    # Estimation
    auto_estimate: bool = True

    # Labels
    default_labels: list[str] = field(default_factory=lambda: ["from-design"])

    # Templates
    custom_templates: list[TicketTemplate] = field(default_factory=list)


@dataclass
class GenerationResult:
    """Result of ticket generation."""

    design_file_id: UUID
    analysis_id: UUID

    # Generated tickets
    tickets: list[GeneratedTicket] = field(default_factory=list)
    epics: list[GeneratedTicket] = field(default_factory=list)

    # Statistics
    total_tickets: int = 0
    by_type: dict[str, int] = field(default_factory=dict)
    total_story_points: int = 0

    # Warnings
    warnings: list[str] = field(default_factory=list)


class TicketGenerator:
    """
    Generates tickets from design analysis.

    Features:
    - Component-based ticket generation
    - Page/screen ticket generation
    - Accessibility issue tickets
    - Design system setup tickets
    - Automatic estimation
    - Template support
    """

    def __init__(self, config: GenerationConfig | None = None) -> None:
        self.config = config or GenerationConfig()

        # Component type to complexity mapping
        self._complexity_map = {
            ComponentType.BUTTON: 1,
            ComponentType.INPUT: 2,
            ComponentType.CHECKBOX: 1,
            ComponentType.RADIO: 1,
            ComponentType.TOGGLE: 1,
            ComponentType.DROPDOWN: 3,
            ComponentType.SLIDER: 2,
            ComponentType.CARD: 2,
            ComponentType.MODAL: 3,
            ComponentType.NAVIGATION: 4,
            ComponentType.HEADER: 3,
            ComponentType.FOOTER: 2,
            ComponentType.SIDEBAR: 3,
            ComponentType.LIST: 2,
            ComponentType.TABLE: 4,
            ComponentType.FORM: 4,
            ComponentType.SEARCH: 3,
            ComponentType.TABS: 3,
            ComponentType.PAGINATION: 2,
            ComponentType.AVATAR: 1,
            ComponentType.BADGE: 1,
            ComponentType.ALERT: 2,
            ComponentType.PROGRESS: 2,
        }

    async def generate(
        self,
        design_file: DesignFile,
        analysis: AnalysisResult,
    ) -> GenerationResult:
        """Generate tickets from design analysis."""
        result = GenerationResult(
            design_file_id=design_file.id,
            analysis_id=analysis.id,
        )

        # Generate design system setup ticket
        if self.config.generate_design_system_ticket:
            ds_ticket = self._generate_design_system_ticket(analysis)
            result.tickets.append(ds_ticket)

        # Generate page/epic tickets
        if self.config.generate_page_tickets:
            for frame_analysis in analysis.frames:
                epic = self._generate_page_epic(frame_analysis, design_file)
                result.epics.append(epic)

                # Generate component tickets under epic
                if self.config.generate_component_tickets:
                    component_tickets = self._generate_component_tickets(
                        frame_analysis,
                        design_file,
                        epic.id,
                    )
                    result.tickets.extend(component_tickets)

        # Generate accessibility tickets
        if self.config.generate_accessibility_tickets:
            for frame_analysis in analysis.frames:
                a11y_tickets = self._generate_accessibility_tickets(
                    frame_analysis,
                    design_file,
                )
                result.tickets.extend(a11y_tickets)

        # Calculate statistics
        result.total_tickets = len(result.tickets) + len(result.epics)
        for ticket in result.tickets + result.epics:
            type_key = ticket.type.value
            result.by_type[type_key] = result.by_type.get(type_key, 0) + 1
            if ticket.story_points:
                result.total_story_points += ticket.story_points

        return result

    def _generate_design_system_ticket(
        self,
        analysis: AnalysisResult,
    ) -> GeneratedTicket:
        """Generate design system setup ticket."""
        colors = [c.color.to_hex() for c in analysis.color_palette[:10]]
        typography = [
            f"{t.style.font_family} {t.style.font_size}px" for t in analysis.typography_scale[:5]
        ]

        description = f"""Set up the design system foundation based on the design analysis.

## Color Palette
{chr(10).join(f"- `{c}`" for c in colors)}

## Typography Scale
{chr(10).join(f"- {t}" for t in typography)}

## Spacing Scale
- 4px (xs)
- 8px (sm)
- 16px (md)
- 24px (lg)
- 32px (xl)
"""

        return GeneratedTicket(
            id=uuid4(),
            type=TicketType.DESIGN_SYSTEM,
            title="Set up design system tokens and foundation",
            description=description,
            priority=TicketPriority.HIGH,
            acceptance_criteria=[
                AcceptanceCriterion(
                    description="Color tokens defined in CSS variables",
                    testable=True,
                    automated=True,
                ),
                AcceptanceCriterion(
                    description="Typography scale implemented",
                    testable=True,
                    automated=True,
                ),
                AcceptanceCriterion(
                    description="Spacing scale tokens defined",
                    testable=True,
                    automated=True,
                ),
                AcceptanceCriterion(
                    description="Design tokens documented",
                    testable=True,
                ),
            ],
            technical_notes=[
                "Consider using CSS custom properties for theming support",
                "Set up Tailwind CSS or similar utility framework if applicable",
                "Create design token documentation",
            ],
            labels=self.config.default_labels + ["design-system"],
            story_points=3,
            estimated_hours=8.0,
        )

    def _generate_page_epic(
        self,
        frame_analysis: FrameAnalysis,
        design_file: DesignFile,
    ) -> GeneratedTicket:
        """Generate epic for a page/screen."""
        screen_type = frame_analysis.screen_type or "page"
        device_type = frame_analysis.device_type or "desktop"

        description = f"""Implement the {frame_analysis.frame_name} {screen_type}.

## Overview
- **Screen Type:** {screen_type}
- **Device:** {device_type}
- **Components:** {len(frame_analysis.components)}
- **Accessibility Score:** {frame_analysis.accessibility_score}%

## Component Breakdown
{chr(10).join(f"- {c.name} ({c.component_type.value})" for c in frame_analysis.components[:10])}
"""

        design_ref = DesignReference(
            source_url=design_file.source_url or "",
            frame_name=frame_analysis.frame_name,
        )

        story_points = self._estimate_page_points(frame_analysis)

        return GeneratedTicket(
            id=uuid4(),
            type=TicketType.PAGE,
            title=f"Implement {frame_analysis.frame_name} {screen_type}",
            description=description,
            priority=TicketPriority.HIGH,
            design_reference=design_ref,
            acceptance_criteria=[
                AcceptanceCriterion(
                    description=f"Page matches design for {device_type}",
                    testable=True,
                ),
                AcceptanceCriterion(
                    description="All interactive elements are functional",
                    testable=True,
                    automated=True,
                ),
                AcceptanceCriterion(
                    description="Page passes accessibility audit",
                    testable=True,
                    automated=True,
                ),
                AcceptanceCriterion(
                    description="Page is responsive (if applicable)",
                    testable=True,
                ),
            ],
            labels=self.config.default_labels + [screen_type, device_type],
            story_points=story_points,
            source_frame_name=frame_analysis.frame_name,
        )

    def _generate_component_tickets(
        self,
        frame_analysis: FrameAnalysis,
        design_file: DesignFile,
        epic_id: UUID,
    ) -> list[GeneratedTicket]:
        """Generate tickets for components."""
        tickets = []

        # Group components by type if configured
        if self.config.group_related_components:
            components_by_type = self._group_components(frame_analysis.components)
        else:
            components_by_type = {c.id: [c] for c in frame_analysis.components}

        for _group_key, components in components_by_type.items():
            if len(components) == 1:
                ticket = self._create_component_ticket(
                    components[0],
                    design_file,
                    epic_id,
                    frame_analysis.frame_name,
                )
            else:
                # Create single ticket for grouped components
                ticket = self._create_grouped_component_ticket(
                    components,
                    design_file,
                    epic_id,
                    frame_analysis.frame_name,
                )

            tickets.append(ticket)

        return tickets

    def _group_components(
        self,
        components: list[ComponentAnalysis],
    ) -> dict[str, list[ComponentAnalysis]]:
        """Group similar components together."""
        groups: dict[str, list[ComponentAnalysis]] = {}

        for component in components:
            # Group by component type
            key = component.component_type.value
            if key not in groups:
                groups[key] = []
            groups[key].append(component)

        return groups

    def _create_component_ticket(
        self,
        component: ComponentAnalysis,
        design_file: DesignFile,
        epic_id: UUID,
        frame_name: str | None,
    ) -> GeneratedTicket:
        """Create ticket for a single component."""
        spec = ComponentSpec(
            component_type=component.component_type,
            name=component.name,
            colors=[c.color.to_hex() for c in component.colors],
            typography=[
                f"{t.style.font_family} {t.style.font_size}px" for t in component.typography
            ],
            states=component.states,
            variants=component.variants,
            is_interactive=component.is_interactive,
            aria_requirements=self._get_aria_requirements(component.component_type),
        )

        description = f"""Implement the {component.name} component.

## Specifications
- **Type:** {component.component_type.value}
- **Size:** {component.bounds.width}x{component.bounds.height}px
"""

        if component.states and len(component.states) > 1:
            description += f"\n## States\n{chr(10).join(f'- {s}' for s in component.states)}\n"

        if component.variants and len(component.variants) > 1:
            description += f"\n## Variants\n{chr(10).join(f'- {v}' for v in component.variants)}\n"

        design_ref = DesignReference(
            source_url=design_file.source_url or "",
            node_id=component.node_id,
            frame_name=frame_name,
        )

        acceptance_criteria = self._get_component_acceptance_criteria(component)
        story_points = self._estimate_component_points(component)

        return GeneratedTicket(
            id=uuid4(),
            type=TicketType.COMPONENT,
            title=f"Implement {component.name} component",
            description=description,
            priority=self._get_component_priority(component),
            design_reference=design_ref,
            component_spec=spec,
            parent_id=epic_id,
            acceptance_criteria=acceptance_criteria,
            technical_notes=self._get_component_technical_notes(component),
            labels=self.config.default_labels + ["component", component.component_type.value],
            story_points=story_points,
            source_node_ids=[component.node_id],
            source_frame_name=frame_name,
        )

    def _create_grouped_component_ticket(
        self,
        components: list[ComponentAnalysis],
        design_file: DesignFile,
        epic_id: UUID,
        frame_name: str | None,
    ) -> GeneratedTicket:
        """Create ticket for grouped components."""
        component_type = components[0].component_type
        all_states = set()
        all_variants = set()

        for c in components:
            all_states.update(c.states)
            all_variants.update(c.variants)

        description = f"""Implement {component_type.value} components.

## Components to Implement
{chr(10).join(f"- {c.name}" for c in components)}

## States
{chr(10).join(f"- {s}" for s in all_states)}

## Variants
{chr(10).join(f"- {v}" for v in all_variants)}
"""

        design_ref = DesignReference(
            source_url=design_file.source_url or "",
            frame_name=frame_name,
        )

        # Combine story points
        story_points = sum(self._estimate_component_points(c) for c in components)
        # Reduce by 30% for grouped work
        story_points = max(1, int(story_points * 0.7))

        return GeneratedTicket(
            id=uuid4(),
            type=TicketType.COMPONENT,
            title=f"Implement {component_type.value} components ({len(components)})",
            description=description,
            priority=TicketPriority.MEDIUM,
            design_reference=design_ref,
            parent_id=epic_id,
            acceptance_criteria=[
                AcceptanceCriterion(
                    description=f"All {len(components)} {component_type.value} variants implemented",
                ),
                AcceptanceCriterion(
                    description="Component supports all states: " + ", ".join(all_states),
                ),
                AcceptanceCriterion(
                    description="Component supports all variants: " + ", ".join(all_variants),
                ),
                AcceptanceCriterion(
                    description="Components follow design system conventions",
                ),
            ],
            labels=self.config.default_labels + ["component", component_type.value],
            story_points=story_points,
            source_node_ids=[c.node_id for c in components],
            source_frame_name=frame_name,
        )

    def _generate_accessibility_tickets(
        self,
        frame_analysis: FrameAnalysis,
        design_file: DesignFile,
    ) -> list[GeneratedTicket]:
        """Generate tickets for accessibility issues."""
        tickets = []

        # Group issues by severity
        issues_by_severity: dict[str, list[AccessibilityIssue]] = {}
        for issue in frame_analysis.accessibility_issues:
            severity = issue.severity.value
            if severity not in issues_by_severity:
                issues_by_severity[severity] = []
            issues_by_severity[severity].append(issue)

        # Generate tickets for error-level issues
        for issue in issues_by_severity.get("error", []):
            ticket = self._create_accessibility_ticket(
                issue,
                design_file,
                frame_analysis.frame_name,
            )
            tickets.append(ticket)

        # Group warnings into single ticket
        warnings = issues_by_severity.get("warning", [])
        if warnings:
            ticket = self._create_grouped_accessibility_ticket(
                warnings,
                design_file,
                frame_analysis.frame_name,
            )
            tickets.append(ticket)

        return tickets

    def _create_accessibility_ticket(
        self,
        issue: AccessibilityIssue,
        design_file: DesignFile,
        frame_name: str | None,
    ) -> GeneratedTicket:
        """Create ticket for a single accessibility issue."""
        description = f"""Fix accessibility issue in {issue.node_name}.

## Issue
{issue.description}

## WCAG Reference
- **Criterion:** {issue.wcag_criterion}
- **Level:** {issue.wcag_level}
- **Category:** {issue.category.value}

## Affected Users
{chr(10).join(f"- {u}" for u in issue.affected_users)}

## Suggested Fix
{issue.suggestion}
"""

        return GeneratedTicket(
            id=uuid4(),
            type=TicketType.ACCESSIBILITY,
            title=f"A11y: {issue.title}",
            description=description,
            priority=TicketPriority.HIGH
            if issue.severity.value == "error"
            else TicketPriority.MEDIUM,
            design_reference=DesignReference(
                source_url=design_file.source_url or "",
                node_id=issue.node_id,
                frame_name=frame_name,
            ),
            acceptance_criteria=[
                AcceptanceCriterion(
                    description=f"Issue fixed: {issue.title}",
                    testable=True,
                    automated=issue.auto_fixable,
                ),
                AcceptanceCriterion(
                    description=f"Passes WCAG {issue.wcag_criterion} ({issue.wcag_level})",
                    testable=True,
                    automated=True,
                ),
            ],
            labels=self.config.default_labels
            + ["accessibility", f"wcag-{issue.wcag_level.lower()}"],
            story_points=1 if issue.auto_fixable else 2,
            source_node_ids=[issue.node_id],
            source_frame_name=frame_name,
        )

    def _create_grouped_accessibility_ticket(
        self,
        issues: list[AccessibilityIssue],
        design_file: DesignFile,
        frame_name: str | None,
    ) -> GeneratedTicket:
        """Create ticket for grouped accessibility issues."""
        description = f"""Address accessibility warnings in {frame_name or "design"}.

## Issues ({len(issues)})
{chr(10).join(f"- **{i.title}** ({i.node_name}): {i.description[:100]}" for i in issues[:10])}
"""

        return GeneratedTicket(
            id=uuid4(),
            type=TicketType.ACCESSIBILITY,
            title=f"A11y: Address {len(issues)} accessibility warnings",
            description=description,
            priority=TicketPriority.MEDIUM,
            design_reference=DesignReference(
                source_url=design_file.source_url or "",
                frame_name=frame_name,
            ),
            acceptance_criteria=[
                AcceptanceCriterion(
                    description=f"All {len(issues)} warnings addressed",
                ),
                AcceptanceCriterion(
                    description="Passes automated accessibility audit",
                    automated=True,
                ),
            ],
            labels=self.config.default_labels + ["accessibility", "batch"],
            story_points=max(1, len(issues) // 3),
            source_node_ids=[i.node_id for i in issues],
            source_frame_name=frame_name,
        )

    def _get_component_acceptance_criteria(
        self,
        component: ComponentAnalysis,
    ) -> list[AcceptanceCriterion]:
        """Get acceptance criteria for a component."""
        criteria = [
            AcceptanceCriterion(
                description="Component matches design specifications",
                testable=True,
            ),
        ]

        if len(component.states) > 1:
            criteria.append(
                AcceptanceCriterion(
                    description=f"All states implemented: {', '.join(component.states)}",
                    testable=True,
                    automated=True,
                )
            )

        if len(component.variants) > 1:
            criteria.append(
                AcceptanceCriterion(
                    description=f"All variants implemented: {', '.join(component.variants)}",
                    testable=True,
                )
            )

        if component.is_interactive:
            criteria.append(
                AcceptanceCriterion(
                    description="Interactive behavior works as expected",
                    testable=True,
                    automated=True,
                )
            )
            criteria.append(
                AcceptanceCriterion(
                    description="Keyboard navigation supported",
                    testable=True,
                    automated=True,
                )
            )

        criteria.append(
            AcceptanceCriterion(
                description="Component is accessible (ARIA attributes, focus management)",
                testable=True,
                automated=True,
            )
        )

        return criteria

    def _get_component_technical_notes(
        self,
        component: ComponentAnalysis,
    ) -> list[str]:
        """Get technical notes for a component."""
        notes = []

        if component.component_type == ComponentType.BUTTON:
            notes.append("Consider using native <button> element for accessibility")
        elif component.component_type == ComponentType.INPUT:
            notes.append("Ensure proper label association with for/id")
        elif component.component_type == ComponentType.MODAL:
            notes.append("Implement focus trap and escape key handling")
            notes.append("Use proper ARIA attributes (role=dialog, aria-modal)")
        elif component.component_type == ComponentType.DROPDOWN:
            notes.append("Consider using Headless UI or Radix for complex dropdown behavior")
        elif component.component_type == ComponentType.TABS:
            notes.append("Implement proper ARIA tab pattern with keyboard navigation")

        return notes

    def _get_aria_requirements(self, component_type: ComponentType) -> list[str]:
        """Get ARIA requirements for a component type."""
        aria_map = {
            ComponentType.BUTTON: ["role=button (if not using <button>)"],
            ComponentType.INPUT: ["aria-label or aria-labelledby", "aria-invalid for errors"],
            ComponentType.CHECKBOX: ["role=checkbox", "aria-checked"],
            ComponentType.RADIO: ["role=radio", "aria-checked"],
            ComponentType.TOGGLE: ["role=switch", "aria-checked"],
            ComponentType.DROPDOWN: ["aria-expanded", "aria-haspopup", "aria-controls"],
            ComponentType.MODAL: ["role=dialog", "aria-modal", "aria-labelledby"],
            ComponentType.TABS: ["role=tablist/tab/tabpanel", "aria-selected"],
            ComponentType.ALERT: ["role=alert", "aria-live=assertive"],
            ComponentType.PROGRESS: ["role=progressbar", "aria-valuenow/min/max"],
        }
        return aria_map.get(component_type, [])

    def _get_component_priority(
        self,
        component: ComponentAnalysis,
    ) -> TicketPriority:
        """Determine priority for a component."""
        # High priority for critical UI elements
        high_priority_types = {
            ComponentType.BUTTON,
            ComponentType.INPUT,
            ComponentType.FORM,
            ComponentType.NAVIGATION,
        }

        if component.component_type in high_priority_types:
            return TicketPriority.HIGH

        return TicketPriority.MEDIUM

    def _estimate_component_points(
        self,
        component: ComponentAnalysis,
    ) -> int:
        """Estimate story points for a component."""
        base = self._complexity_map.get(component.component_type, 2)

        # Adjust for states
        if len(component.states) > 2:
            base += 1

        # Adjust for variants
        if len(component.variants) > 2:
            base += 1

        # Adjust for interactivity
        if component.is_interactive:
            base += 1

        return min(8, base)  # Cap at 8

    def _estimate_page_points(
        self,
        frame_analysis: FrameAnalysis,
    ) -> int:
        """Estimate story points for a page."""
        # Base points based on component count
        component_count = len(frame_analysis.components)

        if component_count < 5:
            base = 5
        elif component_count < 10:
            base = 8
        elif component_count < 20:
            base = 13
        else:
            base = 21

        return base
