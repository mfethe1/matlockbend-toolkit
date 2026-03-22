# SPDX-License-Identifier: MIT
"""
Design-to-Ticket Pipeline

Orchestrates the complete flow from design file to generated tickets.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from jiraflow.design.analyzer import AnalysisResult, DesignAnalyzer
from jiraflow.design.figma import FigmaClient
from jiraflow.design.parser import DesignFile, DesignParser, DesignSource
from jiraflow.design.ticket_generator import (
    GeneratedTicket,
    GenerationConfig,
    GenerationResult,
    TicketGenerator,
)


class PipelineStage(str, Enum):
    """Pipeline execution stages."""

    INITIALIZED = "initialized"
    FETCHING = "fetching"
    PARSING = "parsing"
    ANALYZING = "analyzing"
    GENERATING = "generating"
    EXPORTING = "exporting"
    COMPLETED = "completed"
    FAILED = "failed"


class ExportFormat(str, Enum):
    """Ticket export formats."""

    JIRA_JSON = "jira_json"
    JIRA_CSV = "jira_csv"
    GITHUB_ISSUES = "github_issues"
    LINEAR = "linear"
    MARKDOWN = "markdown"
    YAML = "yaml"


@dataclass
class PipelineConfig:
    """Configuration for the design pipeline."""

    # Source configuration
    figma_token: str | None = None

    # Analysis configuration
    skip_accessibility_audit: bool = False
    min_component_confidence: float = 0.5

    # Generation configuration
    generation_config: GenerationConfig | None = None

    # Export configuration
    export_format: ExportFormat = ExportFormat.JIRA_JSON
    export_path: Path | None = None

    # Callbacks
    on_progress: Any = None  # Callable[[PipelineStage, float], None]

    # Options
    dry_run: bool = False
    verbose: bool = False


@dataclass
class PipelineProgress:
    """Pipeline progress information."""

    stage: PipelineStage
    progress: float  # 0-100
    message: str
    started_at: datetime
    updated_at: datetime


@dataclass
class PipelineResult:
    """Result of pipeline execution."""

    id: UUID
    success: bool

    # Stages completed
    design_file: DesignFile | None = None
    analysis: AnalysisResult | None = None
    generation: GenerationResult | None = None

    # Export
    exported_path: Path | None = None
    exported_data: dict[str, Any] | None = None

    # Timing
    started_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None
    duration_seconds: float = 0

    # Errors
    error: str | None = None
    error_stage: PipelineStage | None = None

    # Summary
    total_tickets: int = 0
    total_story_points: int = 0

    def to_summary_dict(self) -> dict[str, Any]:
        """Get summary as dictionary."""
        return {
            "id": str(self.id),
            "success": self.success,
            "duration_seconds": self.duration_seconds,
            "design_file": self.design_file.name if self.design_file else None,
            "frames_analyzed": len(self.analysis.frames) if self.analysis else 0,
            "components_detected": self.analysis.total_components if self.analysis else 0,
            "accessibility_issues": self.analysis.total_accessibility_issues
            if self.analysis
            else 0,
            "tickets_generated": self.total_tickets,
            "story_points": self.total_story_points,
            "error": self.error,
        }


class DesignPipeline:
    """
    Orchestrates design-to-ticket conversion.

    Pipeline stages:
    1. Fetch design (Figma API, file upload, URL)
    2. Parse design structure
    3. Analyze components and accessibility
    4. Generate tickets
    5. Export to desired format
    """

    def __init__(self, config: PipelineConfig | None = None) -> None:
        self.config = config or PipelineConfig()

        # Initialize components
        self._parser = DesignParser()
        self._analyzer = DesignAnalyzer()
        self._generator = TicketGenerator(self.config.generation_config)

        # Figma client (lazy init)
        self._figma_client: FigmaClient | None = None

        # State
        self._current_stage = PipelineStage.INITIALIZED
        self._progress = 0.0

    @property
    def figma_client(self) -> FigmaClient:
        """Get or create Figma client."""
        if not self._figma_client:
            if not self.config.figma_token:
                raise ValueError("Figma token required")
            self._figma_client = FigmaClient(self.config.figma_token)
        return self._figma_client

    async def run_from_figma_url(self, url: str) -> PipelineResult:
        """Run pipeline from Figma URL."""
        result = PipelineResult(id=uuid4(), success=False)

        try:
            # Fetch from Figma
            self._update_progress(PipelineStage.FETCHING, 0, "Fetching from Figma...")
            design_file = await self.figma_client.parse_url(url)
            self._update_progress(PipelineStage.FETCHING, 100, "Fetched from Figma")

            # Continue with common pipeline
            return await self._run_pipeline(design_file, result)

        except Exception as e:
            result.error = str(e)
            result.error_stage = self._current_stage
            return result

    async def run_from_file(self, file_path: Path | str) -> PipelineResult:
        """Run pipeline from local file."""
        result = PipelineResult(id=uuid4(), success=False)

        try:
            # Parse file
            self._update_progress(PipelineStage.PARSING, 0, "Parsing design file...")
            design_file = await self._parser.parse_file(file_path)
            self._update_progress(PipelineStage.PARSING, 100, "Parsed design file")

            # Continue with common pipeline
            return await self._run_pipeline(design_file, result)

        except Exception as e:
            result.error = str(e)
            result.error_stage = self._current_stage
            return result

    async def run_from_bytes(
        self,
        data: bytes,
        source: DesignSource,
        filename: str = "design",
    ) -> PipelineResult:
        """Run pipeline from bytes data."""
        result = PipelineResult(id=uuid4(), success=False)

        try:
            # Parse bytes
            self._update_progress(PipelineStage.PARSING, 0, "Parsing design data...")
            design_file = await self._parser.parse_bytes(data, source, filename)
            self._update_progress(PipelineStage.PARSING, 100, "Parsed design data")

            # Continue with common pipeline
            return await self._run_pipeline(design_file, result)

        except Exception as e:
            result.error = str(e)
            result.error_stage = self._current_stage
            return result

    async def _run_pipeline(
        self,
        design_file: DesignFile,
        result: PipelineResult,
    ) -> PipelineResult:
        """Run common pipeline stages."""
        result.design_file = design_file

        try:
            # Analyze
            self._update_progress(PipelineStage.ANALYZING, 0, "Analyzing design...")
            analysis = await self._analyzer.analyze(design_file)
            result.analysis = analysis
            self._update_progress(
                PipelineStage.ANALYZING,
                100,
                f"Analyzed {len(analysis.frames)} frames, {analysis.total_components} components",
            )

            # Generate tickets
            self._update_progress(PipelineStage.GENERATING, 0, "Generating tickets...")
            generation = await self._generator.generate(design_file, analysis)
            result.generation = generation
            result.total_tickets = generation.total_tickets
            result.total_story_points = generation.total_story_points
            self._update_progress(
                PipelineStage.GENERATING,
                100,
                f"Generated {generation.total_tickets} tickets",
            )

            # Export
            if not self.config.dry_run:
                self._update_progress(PipelineStage.EXPORTING, 0, "Exporting tickets...")
                exported = await self._export(generation)
                result.exported_data = exported
                if self.config.export_path:
                    result.exported_path = await self._write_export(
                        exported,
                        self.config.export_path,
                    )
                self._update_progress(PipelineStage.EXPORTING, 100, "Exported tickets")

            # Complete
            result.success = True
            result.completed_at = datetime.now(UTC)
            result.duration_seconds = (result.completed_at - result.started_at).total_seconds()
            self._update_progress(PipelineStage.COMPLETED, 100, "Pipeline completed")

        except Exception as e:
            result.error = str(e)
            result.error_stage = self._current_stage
            self._update_progress(PipelineStage.FAILED, 0, f"Failed: {e}")

        return result

    async def _export(self, generation: GenerationResult) -> dict[str, Any]:
        """Export generation result to configured format."""
        if self.config.export_format == ExportFormat.JIRA_JSON:
            return self._export_jira_json(generation)
        elif self.config.export_format == ExportFormat.JIRA_CSV:
            return self._export_jira_csv(generation)
        elif self.config.export_format == ExportFormat.GITHUB_ISSUES:
            return self._export_github_issues(generation)
        elif self.config.export_format == ExportFormat.LINEAR:
            return self._export_linear(generation)
        elif self.config.export_format == ExportFormat.MARKDOWN:
            return self._export_markdown(generation)
        elif self.config.export_format == ExportFormat.YAML:
            return self._export_yaml(generation)
        else:
            return self._export_jira_json(generation)

    def _export_jira_json(self, generation: GenerationResult) -> dict[str, Any]:
        """Export to Jira JSON import format."""
        issues = []

        # Export epics first
        for epic in generation.epics:
            issues.append(epic.to_jira_dict())

        # Export tickets
        for ticket in generation.tickets:
            issues.append(ticket.to_jira_dict())

        return {
            "projects": [
                {
                    "key": "PROJECT",  # Would be configured
                    "issues": issues,
                }
            ]
        }

    def _export_jira_csv(self, generation: GenerationResult) -> dict[str, Any]:
        """Export to Jira CSV import format."""
        rows = []
        headers = [
            "Summary",
            "Description",
            "Issue Type",
            "Priority",
            "Labels",
            "Story Points",
        ]

        for ticket in generation.epics + generation.tickets:
            rows.append(
                {
                    "Summary": ticket.title,
                    "Description": ticket.description[:32000],  # Jira limit
                    "Issue Type": ticket.to_jira_dict()["fields"]["issuetype"]["name"],
                    "Priority": ticket.to_jira_dict()["fields"]["priority"]["name"],
                    "Labels": ",".join(ticket.labels),
                    "Story Points": ticket.story_points or "",
                }
            )

        return {"headers": headers, "rows": rows}

    def _export_github_issues(self, generation: GenerationResult) -> dict[str, Any]:
        """Export to GitHub Issues format."""
        issues = []

        for ticket in generation.epics + generation.tickets:
            issue = {
                "title": ticket.title,
                "body": self._format_github_body(ticket),
                "labels": ticket.labels,
            }
            issues.append(issue)

        return {"issues": issues}

    def _format_github_body(self, ticket: GeneratedTicket) -> str:
        """Format ticket as GitHub issue body."""
        parts = [ticket.description]

        if ticket.acceptance_criteria:
            parts.append("\n## Acceptance Criteria")
            for ac in ticket.acceptance_criteria:
                parts.append(f"- [ ] {ac.description}")

        if ticket.design_reference:
            parts.append(f"\n## Design\n[View Design]({ticket.design_reference.source_url})")

        return "\n".join(parts)

    def _export_linear(self, generation: GenerationResult) -> dict[str, Any]:
        """Export to Linear format."""
        issues = []

        for ticket in generation.epics + generation.tickets:
            issue = {
                "title": ticket.title,
                "description": ticket.description,
                "priority": self._map_priority_to_linear(ticket.priority),
                "estimate": ticket.story_points,
                "labels": ticket.labels,
            }
            issues.append(issue)

        return {"issues": issues}

    def _map_priority_to_linear(self, priority: Any) -> int:
        """Map priority to Linear priority (1-4, 0=no priority)."""
        from jiraflow.design.ticket_generator import TicketPriority

        priority_map = {
            TicketPriority.CRITICAL: 1,
            TicketPriority.HIGH: 2,
            TicketPriority.MEDIUM: 3,
            TicketPriority.LOW: 4,
        }
        return priority_map.get(priority, 3)

    def _export_markdown(self, generation: GenerationResult) -> dict[str, Any]:
        """Export to Markdown format."""
        sections = ["# Generated Tickets\n"]

        # Summary
        sections.append(f"**Total Tickets:** {generation.total_tickets}")
        sections.append(f"**Total Story Points:** {generation.total_story_points}\n")

        # Epics
        if generation.epics:
            sections.append("## Epics\n")
            for epic in generation.epics:
                sections.append(f"### {epic.title}")
                sections.append(epic.description)
                sections.append("")

        # Tickets by type
        sections.append("## Tickets\n")
        for ticket in generation.tickets:
            sections.append(f"### {ticket.title}")
            sections.append(
                f"**Type:** {ticket.type.value} | **Priority:** {ticket.priority.value}"
            )
            if ticket.story_points:
                sections.append(f"**Story Points:** {ticket.story_points}")
            sections.append("")
            sections.append(ticket.description)
            sections.append("")

        return {"content": "\n".join(sections)}

    def _export_yaml(self, generation: GenerationResult) -> dict[str, Any]:
        """Export to YAML format."""
        import yaml

        data = {
            "epics": [
                {
                    "title": e.title,
                    "type": e.type.value,
                    "priority": e.priority.value,
                    "story_points": e.story_points,
                    "acceptance_criteria": [ac.description for ac in e.acceptance_criteria],
                }
                for e in generation.epics
            ],
            "tickets": [
                {
                    "title": t.title,
                    "type": t.type.value,
                    "priority": t.priority.value,
                    "story_points": t.story_points,
                    "labels": t.labels,
                    "acceptance_criteria": [ac.description for ac in t.acceptance_criteria],
                }
                for t in generation.tickets
            ],
        }

        return {"content": yaml.dump(data, default_flow_style=False)}

    async def _write_export(
        self,
        data: dict[str, Any],
        path: Path,
    ) -> Path:
        """Write export data to file."""
        import json

        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)

        if self.config.export_format in (
            ExportFormat.JIRA_JSON,
            ExportFormat.GITHUB_ISSUES,
            ExportFormat.LINEAR,
        ):
            path.write_text(json.dumps(data, indent=2))
        elif self.config.export_format == ExportFormat.JIRA_CSV:
            import csv
            import io

            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=data["headers"])
            writer.writeheader()
            writer.writerows(data["rows"])
            path.write_text(output.getvalue())
        elif self.config.export_format in (ExportFormat.MARKDOWN, ExportFormat.YAML):
            path.write_text(data["content"])

        return path

    def _update_progress(
        self,
        stage: PipelineStage,
        progress: float,
        message: str,
    ) -> None:
        """Update pipeline progress."""
        self._current_stage = stage
        self._progress = progress

        if self.config.on_progress:
            self.config.on_progress(stage, progress, message)

        if self.config.verbose:
            print(f"[{stage.value}] {progress:.0f}% - {message}")


class BatchPipeline:
    """
    Run pipeline on multiple design files.

    Useful for:
    - Processing entire design systems
    - Converting multiple screens
    - Bulk ticket generation
    """

    def __init__(self, config: PipelineConfig | None = None) -> None:
        self.config = config or PipelineConfig()
        self._pipeline = DesignPipeline(config)

    async def run_from_figma_urls(
        self,
        urls: list[str],
    ) -> list[PipelineResult]:
        """Run pipeline on multiple Figma URLs."""
        results = []
        for url in urls:
            result = await self._pipeline.run_from_figma_url(url)
            results.append(result)
        return results

    async def run_from_files(
        self,
        paths: list[Path | str],
    ) -> list[PipelineResult]:
        """Run pipeline on multiple files."""
        results = []
        for path in paths:
            result = await self._pipeline.run_from_file(path)
            results.append(result)
        return results

    def aggregate_results(
        self,
        results: list[PipelineResult],
    ) -> dict[str, Any]:
        """Aggregate results from batch run."""
        total_tickets = sum(r.total_tickets for r in results)
        total_points = sum(r.total_story_points for r in results)
        successful = sum(1 for r in results if r.success)
        failed = len(results) - successful

        return {
            "total_files": len(results),
            "successful": successful,
            "failed": failed,
            "total_tickets": total_tickets,
            "total_story_points": total_points,
            "results": [r.to_summary_dict() for r in results],
        }


class PipelineFactory:
    """Factory for creating configured pipelines."""

    @staticmethod
    def create_figma_pipeline(
        figma_token: str,
        **kwargs: Any,
    ) -> DesignPipeline:
        """Create pipeline for Figma designs."""
        config = PipelineConfig(
            figma_token=figma_token,
            **kwargs,
        )
        return DesignPipeline(config)

    @staticmethod
    def create_file_pipeline(**kwargs: Any) -> DesignPipeline:
        """Create pipeline for local files."""
        config = PipelineConfig(**kwargs)
        return DesignPipeline(config)

    @staticmethod
    def create_batch_pipeline(
        figma_token: str | None = None,
        **kwargs: Any,
    ) -> BatchPipeline:
        """Create batch pipeline."""
        config = PipelineConfig(
            figma_token=figma_token,
            **kwargs,
        )
        return BatchPipeline(config)
