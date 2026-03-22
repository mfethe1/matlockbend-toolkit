# SPDX-License-Identifier: MIT
"""
BDD/Gherkin Specification Generator

Generates Gherkin-format specifications from tickets
for behavior-driven development workflows.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any
from uuid import UUID, uuid4


class StepType(str, Enum):
    """Gherkin step types."""

    GIVEN = "Given"
    WHEN = "When"
    THEN = "Then"
    AND = "And"
    BUT = "But"


@dataclass
class Step:
    """A Gherkin step."""

    step_type: StepType
    text: str
    data_table: list[list[str]] | None = None
    doc_string: str | None = None

    def to_gherkin(self) -> str:
        """Convert to Gherkin format."""
        result = f"    {self.step_type.value} {self.text}"

        if self.data_table:
            # Format data table
            for row in self.data_table:
                result += f"\n      | {' | '.join(row)} |"

        if self.doc_string:
            result += f'\n      """\n      {self.doc_string}\n      """'

        return result


@dataclass
class Example:
    """Scenario outline example."""

    headers: list[str]
    rows: list[list[str]]

    def to_gherkin(self) -> str:
        """Convert to Gherkin format."""
        lines = ["    Examples:"]
        lines.append(f"      | {' | '.join(self.headers)} |")
        for row in self.rows:
            lines.append(f"      | {' | '.join(row)} |")
        return "\n".join(lines)


@dataclass
class Scenario:
    """A Gherkin scenario."""

    name: str
    steps: list[Step] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    description: str | None = None

    # For scenario outlines
    is_outline: bool = False
    examples: Example | None = None

    def to_gherkin(self) -> str:
        """Convert to Gherkin format."""
        lines = []

        # Tags
        if self.tags:
            lines.append("  " + " ".join(f"@{tag}" for tag in self.tags))

        # Scenario keyword
        keyword = "Scenario Outline" if self.is_outline else "Scenario"
        lines.append(f"  {keyword}: {self.name}")

        # Description
        if self.description:
            for line in self.description.split("\n"):
                lines.append(f"    {line}")
            lines.append("")

        # Steps
        for step in self.steps:
            lines.append(step.to_gherkin())

        # Examples for outline
        if self.is_outline and self.examples:
            lines.append("")
            lines.append(self.examples.to_gherkin())

        return "\n".join(lines)


@dataclass
class Background:
    """Feature background."""

    steps: list[Step] = field(default_factory=list)

    def to_gherkin(self) -> str:
        """Convert to Gherkin format."""
        lines = ["  Background:"]
        for step in self.steps:
            lines.append(step.to_gherkin())
        return "\n".join(lines)


@dataclass
class Rule:
    """Gherkin rule (grouping scenarios)."""

    name: str
    scenarios: list[Scenario] = field(default_factory=list)
    background: Background | None = None
    description: str | None = None

    def to_gherkin(self) -> str:
        """Convert to Gherkin format."""
        lines = [f"  Rule: {self.name}"]

        if self.description:
            lines.append(f"    {self.description}")
            lines.append("")

        if self.background:
            lines.append(self.background.to_gherkin())
            lines.append("")

        for scenario in self.scenarios:
            lines.append(scenario.to_gherkin())
            lines.append("")

        return "\n".join(lines)


@dataclass
class Feature:
    """A Gherkin feature."""

    id: UUID
    name: str
    description: str
    tags: list[str] = field(default_factory=list)

    # Content
    background: Background | None = None
    scenarios: list[Scenario] = field(default_factory=list)
    rules: list[Rule] = field(default_factory=list)

    # Metadata
    source_ticket_id: str | None = None

    def to_gherkin(self) -> str:
        """Convert to Gherkin format."""
        lines = []

        # Tags
        if self.tags:
            lines.append(" ".join(f"@{tag}" for tag in self.tags))

        # Feature
        lines.append(f"Feature: {self.name}")

        # Description
        if self.description:
            for line in self.description.split("\n"):
                lines.append(f"  {line}")
        lines.append("")

        # Background
        if self.background:
            lines.append(self.background.to_gherkin())
            lines.append("")

        # Scenarios
        for scenario in self.scenarios:
            lines.append(scenario.to_gherkin())
            lines.append("")

        # Rules
        for rule in self.rules:
            lines.append(rule.to_gherkin())

        return "\n".join(lines)


@dataclass
class GherkinSpec:
    """Complete Gherkin specification."""

    features: list[Feature] = field(default_factory=list)

    def to_gherkin(self) -> str:
        """Convert all features to Gherkin."""
        return "\n\n".join(f.to_gherkin() for f in self.features)

    def to_files(self) -> dict[str, str]:
        """Convert to dictionary of filename -> content."""
        files = {}
        for feature in self.features:
            filename = self._feature_to_filename(feature.name)
            files[filename] = feature.to_gherkin()
        return files

    def _feature_to_filename(self, name: str) -> str:
        """Convert feature name to filename."""
        # Convert to snake_case
        filename = re.sub(r"[^\w\s]", "", name.lower())
        filename = re.sub(r"\s+", "_", filename)
        return f"{filename}.feature"


@dataclass
class BDDConfig:
    """Configuration for BDD generation."""

    # Generation options
    include_background: bool = True
    use_scenario_outlines: bool = True
    group_by_rules: bool = False

    # Tagging
    auto_tag_priority: bool = True
    auto_tag_type: bool = True
    custom_tags: list[str] = field(default_factory=list)

    # Language
    language: str = "en"

    # Examples
    min_examples: int = 2
    max_examples: int = 5


class BDDGenerator:
    """
    Generates BDD/Gherkin specifications from tickets.

    Features:
    - Natural language to Gherkin conversion
    - Scenario outline generation
    - Background extraction
    - Rule grouping
    - Data table generation
    """

    def __init__(self, config: BDDConfig | None = None) -> None:
        self.config = config or BDDConfig()

        # Patterns for parsing
        self._given_patterns = [
            r"(?:given|assuming|provided that|with) (.+)",
            r"user (?:is|has|was) (.+)",
            r"system (?:is|has|contains) (.+)",
        ]

        self._when_patterns = [
            r"(?:when|if|after) (?:the )?user (.+)",
            r"user (?:clicks?|selects?|enters?|submits?|navigates?) (.+)",
            r"(?:when|upon) (.+)",
        ]

        self._then_patterns = [
            r"(?:then|should|must|will|expect) (.+)",
            r"(?:the )?system (?:should|must|will) (.+)",
            r"(?:user|they) (?:should |can |will )?(?:see|view|receive) (.+)",
        ]

    async def generate(self, ticket: Any) -> GherkinSpec:
        """Generate Gherkin spec from a ticket."""
        spec = GherkinSpec()

        # Create feature from ticket
        feature = await self._create_feature(ticket)
        spec.features.append(feature)

        return spec

    async def generate_batch(self, tickets: list[Any]) -> GherkinSpec:
        """Generate Gherkin spec from multiple tickets."""
        spec = GherkinSpec()

        for ticket in tickets:
            feature = await self._create_feature(ticket)
            spec.features.append(feature)

        return spec

    async def _create_feature(self, ticket: Any) -> Feature:
        """Create feature from ticket."""
        # Build tags
        tags = list(self.config.custom_tags)

        if self.config.auto_tag_priority:
            tags.append(f"priority-{ticket.priority}")

        if self.config.auto_tag_type:
            tags.append(ticket.issue_type)

        tags.append(f"ticket-{ticket.id}")

        feature = Feature(
            id=uuid4(),
            name=ticket.title,
            description=ticket.description[:500],
            tags=tags,
            source_ticket_id=ticket.id,
        )

        # Create background from common preconditions
        if self.config.include_background:
            background = self._create_background(ticket)
            if background.steps:
                feature.background = background

        # Create scenarios from acceptance criteria
        for i, criterion in enumerate(ticket.acceptance_criteria):
            scenario = await self._create_scenario_from_criterion(
                criterion,
                ticket,
                i + 1,
            )
            feature.scenarios.append(scenario)

        # Create scenarios from requirements
        for req in ticket.requirements:
            scenario = await self._create_scenario_from_requirement(req, ticket)
            if scenario:
                feature.scenarios.append(scenario)

        # If no scenarios, create from description
        if not feature.scenarios:
            scenarios = await self._create_scenarios_from_description(ticket)
            feature.scenarios.extend(scenarios)

        return feature

    def _create_background(self, ticket: Any) -> Background:
        """Create background from ticket context."""
        steps = []

        # Common preconditions based on ticket type
        if ticket.issue_type in ("story", "feature"):
            steps.append(Step(StepType.GIVEN, "the system is running"))

            if any(word in ticket.description.lower() for word in ["login", "auth", "user"]):
                steps.append(Step(StepType.AND, "a user is logged in"))

            if ticket.component:
                steps.append(Step(StepType.AND, f'the user is on the "{ticket.component}" page'))

        return Background(steps=steps)

    async def _create_scenario_from_criterion(
        self,
        criterion: str,
        ticket: Any,
        index: int,
    ) -> Scenario:
        """Create scenario from acceptance criterion."""
        # Parse criterion to extract Given/When/Then
        given_steps, when_steps, then_steps = self._parse_criterion(criterion)

        # Determine if we should use scenario outline
        use_outline = self.config.use_scenario_outlines and self._has_variations(criterion)

        steps = []

        # Add Given steps
        for i, given in enumerate(given_steps):
            step_type = StepType.GIVEN if i == 0 else StepType.AND
            steps.append(Step(step_type, given))

        # Add When steps
        for i, when in enumerate(when_steps):
            step_type = StepType.WHEN if i == 0 else StepType.AND
            steps.append(Step(step_type, when))

        # Add Then steps
        for i, then in enumerate(then_steps):
            step_type = StepType.THEN if i == 0 else StepType.AND
            steps.append(Step(step_type, then))

        # Build tags
        tags = [f"ac-{index}"]
        if self._is_critical_path(criterion):
            tags.append("critical")

        scenario = Scenario(
            name=f"AC{index}: {self._summarize_criterion(criterion)}",
            steps=steps,
            tags=tags,
            is_outline=use_outline,
        )

        # Add examples for outline
        if use_outline:
            scenario.examples = self._create_examples(criterion)

        return scenario

    async def _create_scenario_from_requirement(
        self,
        requirement: str,
        ticket: Any,
    ) -> Scenario | None:
        """Create scenario from requirement."""
        # Skip if too short
        if len(requirement) < 20:
            return None

        given_steps, when_steps, then_steps = self._parse_criterion(requirement)

        if not (given_steps or when_steps or then_steps):
            return None

        steps = []

        for i, given in enumerate(given_steps):
            step_type = StepType.GIVEN if i == 0 else StepType.AND
            steps.append(Step(step_type, given))

        for i, when in enumerate(when_steps):
            step_type = StepType.WHEN if i == 0 else StepType.AND
            steps.append(Step(step_type, when))

        for i, then in enumerate(then_steps):
            step_type = StepType.THEN if i == 0 else StepType.AND
            steps.append(Step(step_type, then))

        return Scenario(
            name=self._summarize_criterion(requirement),
            steps=steps,
            tags=["requirement"],
        )

    async def _create_scenarios_from_description(
        self,
        ticket: Any,
    ) -> list[Scenario]:
        """Create scenarios from description."""
        scenarios = []

        # Extract bullet points or sentences
        items = self._extract_items(ticket.description)

        for i, item in enumerate(items[:5]):  # Limit to 5
            given_steps, when_steps, then_steps = self._parse_criterion(item)

            # Skip if no actionable content
            if not (when_steps or then_steps):
                continue

            steps = []

            # Default given if none found
            if not given_steps:
                steps.append(Step(StepType.GIVEN, "the system is in a valid state"))
            else:
                for j, given in enumerate(given_steps):
                    step_type = StepType.GIVEN if j == 0 else StepType.AND
                    steps.append(Step(step_type, given))

            for j, when in enumerate(when_steps):
                step_type = StepType.WHEN if j == 0 else StepType.AND
                steps.append(Step(step_type, when))

            for j, then in enumerate(then_steps):
                step_type = StepType.THEN if j == 0 else StepType.AND
                steps.append(Step(step_type, then))

            scenarios.append(
                Scenario(
                    name=f"Scenario {i + 1}: {self._summarize_criterion(item)}",
                    steps=steps,
                )
            )

        return scenarios

    def _parse_criterion(
        self,
        criterion: str,
    ) -> tuple[list[str], list[str], list[str]]:
        """Parse criterion into Given/When/Then."""
        given_steps = []
        when_steps = []
        then_steps = []

        text_lower = criterion.lower()

        # Try explicit Given/When/Then
        if "given" in text_lower or "when" in text_lower or "then" in text_lower:
            parts = re.split(r"\b(given|when|then)\b", criterion, flags=re.IGNORECASE)

            current_type = None
            for part in parts:
                part = part.strip()
                if not part:
                    continue

                part_lower = part.lower()
                if part_lower == "given":
                    current_type = "given"
                elif part_lower == "when":
                    current_type = "when"
                elif part_lower == "then":
                    current_type = "then"
                elif current_type == "given":
                    given_steps.append(self._clean_step(part))
                elif current_type == "when":
                    when_steps.append(self._clean_step(part))
                elif current_type == "then":
                    then_steps.append(self._clean_step(part))

            return given_steps, when_steps, then_steps

        # Try pattern matching
        for pattern in self._given_patterns:
            match = re.search(pattern, text_lower)
            if match:
                given_steps.append(self._clean_step(match.group(1)))
                break

        for pattern in self._when_patterns:
            match = re.search(pattern, text_lower)
            if match:
                when_steps.append(self._clean_step(match.group(1)))
                break

        for pattern in self._then_patterns:
            match = re.search(pattern, text_lower)
            if match:
                then_steps.append(self._clean_step(match.group(1)))
                break

        # Fallback: treat as When + Then
        if not when_steps and not then_steps:
            if "should" in text_lower or "must" in text_lower:
                # Split on should/must
                parts = re.split(r"\b(should|must)\b", criterion, flags=re.IGNORECASE)
                if len(parts) >= 2:
                    when_steps.append(self._clean_step(parts[0]))
                    then_steps.append(self._clean_step("".join(parts[1:])))
            else:
                # Treat whole thing as a When
                when_steps.append(self._clean_step(criterion))
                then_steps.append("the expected behavior occurs")

        return given_steps, when_steps, then_steps

    def _clean_step(self, text: str) -> str:
        """Clean and format a step."""
        # Remove leading/trailing punctuation
        text = text.strip(" .,;:")

        # Capitalize first letter
        if text:
            text = text[0].upper() + text[1:]

        # Remove redundant words
        text = re.sub(r"^(the |a |an )", "", text, flags=re.IGNORECASE)

        return text

    def _summarize_criterion(self, criterion: str) -> str:
        """Create a short summary of criterion."""
        # Take first meaningful part
        summary = criterion.split(",")[0].split(".")[0]

        # Limit length
        if len(summary) > 60:
            summary = summary[:57] + "..."

        return summary.strip()

    def _has_variations(self, criterion: str) -> bool:
        """Check if criterion has data variations."""
        variation_indicators = [
            r"\bor\b",
            r"\beither\b",
            r"\bmultiple\b",
            r"\bvarious\b",
            r"\bdifferent\b",
            r"\b(any|all|each)\b",
        ]

        for pattern in variation_indicators:
            if re.search(pattern, criterion, re.IGNORECASE):
                return True

        return False

    def _create_examples(self, criterion: str) -> Example:
        """Create examples for scenario outline."""
        # Extract potential parameters
        params = self._extract_parameters(criterion)

        if not params:
            params = ["input", "expected"]

        # Generate example values
        rows = []
        for i in range(self.config.min_examples):
            row = [f"value{i + 1}" for _ in params]
            rows.append(row)

        return Example(headers=params, rows=rows)

    def _extract_parameters(self, criterion: str) -> list[str]:
        """Extract potential parameters from criterion."""
        params = []

        # Look for quoted values
        quotes = re.findall(r'"([^"]+)"', criterion)
        for q in quotes:
            param_name = re.sub(r"[^\w]", "_", q.lower())
            params.append(param_name)

        # Look for placeholder patterns
        placeholders = re.findall(r"<([^>]+)>", criterion)
        params.extend(placeholders)

        # Look for common parameter indicators
        indicators = [
            (r"\bname\b", "name"),
            (r"\bemail\b", "email"),
            (r"\bpassword\b", "password"),
            (r"\bvalue\b", "value"),
            (r"\bamount\b", "amount"),
            (r"\bdate\b", "date"),
            (r"\bstatus\b", "status"),
        ]

        for pattern, param in indicators:
            if re.search(pattern, criterion, re.IGNORECASE) and param not in params:
                params.append(param)

        return params[:5]  # Limit to 5 parameters

    def _is_critical_path(self, criterion: str) -> bool:
        """Check if criterion is critical path."""
        critical_indicators = [
            "must",
            "critical",
            "required",
            "essential",
            "login",
            "authentication",
            "payment",
            "security",
        ]

        text_lower = criterion.lower()
        return any(ind in text_lower for ind in critical_indicators)

    def _extract_items(self, text: str) -> list[str]:
        """Extract testable items from text."""
        items = []

        lines = text.split("\n")
        for line in lines:
            line = line.strip()

            # Skip empty lines
            if not line or len(line) < 20:
                continue

            # Look for bullet points
            if line.startswith(("-", "*", "•")):
                item = re.sub(r"^[-*•]\s*", "", line)
                items.append(item)
            # Look for numbered items
            elif re.match(r"^\d+\.", line):
                item = re.sub(r"^\d+\.\s*", "", line)
                items.append(item)
            # Look for sentences with action words
            elif any(
                word in line.lower() for word in ["should", "must", "can", "will", "user", "system"]
            ):
                items.append(line)

        return items
