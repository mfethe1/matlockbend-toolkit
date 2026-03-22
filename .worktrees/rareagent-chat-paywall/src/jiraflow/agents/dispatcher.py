"""Agent dispatcher for intelligent task routing.

This module provides the AgentDispatcher class that converts AI triage results
into executable agent tasks. It handles the mapping between triage analysis
and the appropriate task type, priority, and constraints.

Architecture:
    TriageResult -> AgentDispatcher -> AgentTask -> Orchestrator

The dispatcher acts as a bridge between the triage engine (which analyzes tickets)
and the orchestrator (which executes tasks). It:

- Determines the appropriate task type (bug fix, feature, refactor, etc.)
- Calculates priority based on risk level and triage score
- Prepares context with code hints and acceptance criteria
- Sets constraints (max files, lines, test requirements)

Usage::

    from jiraflow.agents.dispatcher import dispatcher

    # Create task from triage result
    task = await dispatcher.dispatch_from_triage(
        ticket_id="PROJ-123",
        triage_result=triage_result,
        organization_id=org_uuid,
        repository_url="https://github.com/org/repo",
        auto_execute=True,  # Queue for immediate execution
    )

    if task:
        print(f"Created task: {task.id}")
    else:
        print("Ticket not automation-ready")

See Also:
    jiraflow.agents.orchestrator: Executes dispatched tasks
    jiraflow.triage.engine: Produces triage results
    jiraflow.agents.task: Task and result models

"""

from typing import Any
from uuid import UUID

import structlog

from jiraflow.agents.orchestrator import orchestrator
from jiraflow.agents.task import AgentTask, TaskPriority, TaskType
from jiraflow.triage.models import TriageResult

logger = structlog.get_logger()


class AgentDispatcher:
    """Intelligently dispatches tasks to agents based on triage results.

    Features:
    - Automatic task type detection
    - Priority assignment based on triage
    - Context preparation for agents
    - Constraint calculation
    """

    async def dispatch_from_triage(
        self,
        ticket_id: str,
        triage_result: TriageResult,
        organization_id: UUID,
        repository_url: str,
        auto_execute: bool = False,
    ) -> AgentTask | None:
        """Create and optionally dispatch an agent task from triage results.

        Args:
            ticket_id: Jira ticket ID
            triage_result: AI triage result
            organization_id: Organization UUID
            repository_url: Git repository URL
            auto_execute: Whether to immediately queue for execution

        Returns:
            Created task or None if not automation-ready

        Raises:
            ValueError: If required parameters are invalid
            RuntimeError: If task creation or submission fails

        """
        try:
            # Validate inputs
            if not ticket_id:
                raise ValueError("ticket_id is required")
            if not triage_result:
                raise ValueError("triage_result is required")
            if not organization_id:
                raise ValueError("organization_id is required")
            if not repository_url:
                raise ValueError("repository_url is required for task dispatch")

            # Security: Validate repository URL is a valid GitHub URL (prevent SSRF)
            import re

            if not re.match(
                r"^https://github\.com/[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+(?:\.git)?$",
                repository_url,
            ):
                raise ValueError(
                    f"Invalid repository URL format: {repository_url}. Must be a GitHub HTTPS URL."
                )

            # Check automation readiness
            if not triage_result.automation_ready:
                logger.info(
                    "ticket_not_automation_ready",
                    ticket_id=ticket_id,
                    blockers=triage_result.automation_blockers,
                )
                return None

            # Determine task type
            task_type = self._determine_task_type(triage_result)

            # Calculate priority
            priority = self._calculate_priority(triage_result)

            # Prepare context
            context = self._prepare_context(triage_result)

            # Calculate constraints
            constraints = self._calculate_constraints(triage_result)

            # Extract target files from code locations
            target_files = [
                loc.file_path for loc in triage_result.analysis.code_locations if loc.file_path
            ]

            # Create task
            task = AgentTask(
                organization_id=organization_id,
                ticket_id=ticket_id,
                task_type=task_type,
                priority=priority,
                title=f"[{ticket_id}] {task_type.value.replace('_', ' ').title()}",
                description=triage_result.analysis.problem_summary,
                instructions=self._generate_instructions(triage_result, task_type),
                context=context,
                repository_url=repository_url,
                target_files=target_files,
                max_file_changes=constraints.get("max_files", 10),
                max_lines_changed=constraints.get("max_lines", 500),
                require_tests=constraints.get("require_tests", True),
                require_review=constraints.get("require_review", True),
            )

            logger.info(
                "task_created_from_triage",
                ticket_id=ticket_id,
                task_type=task_type.value,
                priority=priority.value,
            )

            if auto_execute:
                task = await orchestrator.submit_task(task)

            return task

        except ValueError:
            # Re-raise validation errors
            raise
        except Exception as e:
            logger.error(
                "dispatch_from_triage_failed",
                ticket_id=ticket_id,
                error=str(e),
                exc_info=True,
            )
            raise RuntimeError(f"Failed to dispatch task for {ticket_id}: {e}") from e

    def _determine_task_type(self, triage_result: TriageResult) -> TaskType:
        """Determine the appropriate task type from triage analysis.

        Maps triage categories to agent task types for proper routing.

        Args:
            triage_result: The triage analysis result

        Returns:
            TaskType: The appropriate task type for the agent

        """
        # Use analysis category from triage
        category = triage_result.analysis.category.value.lower()

        if category == "bug_fix":
            return TaskType.FIX_BUG
        elif category == "feature":
            return TaskType.IMPLEMENT_FEATURE
        elif category == "enhancement":
            return TaskType.IMPLEMENT_FEATURE
        elif category == "refactor":
            return TaskType.REFACTOR
        elif category == "test":
            return TaskType.WRITE_TESTS
        elif category == "documentation":
            return TaskType.DOCUMENTATION
        elif category == "security":
            return TaskType.SECURITY_SCAN
        elif category == "performance":
            return TaskType.REFACTOR
        else:
            # Default based on complexity
            complexity = triage_result.analysis.complexity.value
            if complexity in ["complex", "very_complex"]:
                return TaskType.IMPLEMENT_FEATURE
            return TaskType.FIX_BUG

    def _calculate_priority(self, triage_result: TriageResult) -> TaskPriority:
        """Calculate task priority from triage analysis.

        Considers multiple factors including ticket priority, risk level,
        and overall triage score to determine execution urgency.

        Args:
            triage_result: The triage analysis result

        Returns:
            TaskPriority: The calculated priority (CRITICAL, HIGH, MEDIUM, LOW)

        """
        # Consider multiple factors
        score = 0

        # Original ticket priority from analysis
        priority = triage_result.analysis.priority.value
        priority_scores = {
            "critical": 40,
            "high": 30,
            "medium": 20,
            "low": 10,
            "none": 5,
        }
        score += priority_scores.get(priority, 20)

        # Risk level
        risk_scores = {
            "critical": 40,
            "high": 30,
            "medium": 15,
            "low": 5,
        }
        score += risk_scores.get(triage_result.risk_level.value, 15)

        # Overall triage score (higher = more confident = higher priority)
        score += int((triage_result.overall_score / 100) * 20)

        # Map to priority
        if score >= 80:
            return TaskPriority.CRITICAL
        elif score >= 60:
            return TaskPriority.HIGH
        elif score >= 40:
            return TaskPriority.MEDIUM
        else:
            return TaskPriority.LOW

    def _prepare_context(self, triage_result: TriageResult) -> dict[str, Any]:
        """Prepare context dictionary for the agent task.

        Extracts relevant information from triage analysis to provide
        the agent with necessary context for code changes.

        Args:
            triage_result: The triage analysis result

        Returns:
            dict: Context containing triage data, suggestions, and criteria

        """
        analysis = triage_result.analysis

        context = {
            "triage_score": triage_result.overall_score,
            "complexity": analysis.complexity.value,
            "risk_level": triage_result.risk_level.value,
            "category": analysis.category.value,
        }

        if analysis.code_locations:
            context["code_hints"] = {
                "files": [loc.file_path for loc in analysis.code_locations if loc.file_path],
                "functions": [
                    loc.function_name for loc in analysis.code_locations if loc.function_name
                ],
                "classes": [loc.class_name for loc in analysis.code_locations if loc.class_name],
            }

        if analysis.acceptance_criteria:
            context["acceptance_criteria"] = analysis.acceptance_criteria

        if analysis.test_requirements:
            context["test_requirements"] = analysis.test_requirements

        if analysis.suggested_approach:
            context["suggested_approach"] = analysis.suggested_approach

        if analysis.reproduction_steps:
            context["reproduction_steps"] = analysis.reproduction_steps

        return context

    def _calculate_constraints(self, triage_result: TriageResult) -> dict[str, Any]:
        """Calculate execution constraints based on task complexity.

        Sets limits on file changes and lines modified to prevent
        scope creep and ensure manageable PRs.

        Args:
            triage_result: The triage analysis result

        Returns:
            dict: Constraints including max_files, max_lines, require_tests, require_review

        """
        complexity = triage_result.analysis.complexity.value

        constraints_map = {
            "trivial": {
                "max_files": 3,
                "max_lines": 100,
                "require_tests": True,
                "require_review": False,
            },
            "simple": {
                "max_files": 5,
                "max_lines": 200,
                "require_tests": True,
                "require_review": False,
            },
            "moderate": {
                "max_files": 10,
                "max_lines": 500,
                "require_tests": True,
                "require_review": True,
            },
            "complex": {
                "max_files": 20,
                "max_lines": 1000,
                "require_tests": True,
                "require_review": True,
            },
            "very_complex": {
                "max_files": 30,
                "max_lines": 2000,
                "require_tests": True,
                "require_review": True,
            },
        }

        return constraints_map.get(complexity, constraints_map["moderate"])

    def _generate_instructions(
        self,
        triage_result: TriageResult,
        task_type: TaskType,
    ) -> str:
        """Generate detailed instructions for the agent.

        Creates a comprehensive instruction set based on triage analysis,
        including problem summary, approach, target files, and acceptance criteria.

        Args:
            triage_result: The triage analysis result
            task_type: The determined task type

        Returns:
            str: Formatted instruction text for the agent

        """
        instructions = []
        analysis = triage_result.analysis

        # Add problem summary
        if analysis.problem_summary:
            instructions.append(f"## Problem Summary\n{analysis.problem_summary}\n")

        # Add suggested approach if available
        if analysis.suggested_approach:
            instructions.append(f"## Suggested Approach\n{analysis.suggested_approach}\n")

        # Task-specific instructions
        task_instructions = {
            TaskType.FIX_BUG: [
                "1. Identify the root cause of the bug",
                "2. Implement a minimal fix that addresses the issue",
                "3. Ensure the fix doesn't introduce regressions",
                "4. Add tests that verify the bug is fixed",
            ],
            TaskType.IMPLEMENT_FEATURE: [
                "1. Review the acceptance criteria carefully",
                "2. Design a clean implementation approach",
                "3. Implement the feature with appropriate abstractions",
                "4. Add comprehensive tests for the new functionality",
                "5. Update documentation if needed",
            ],
            TaskType.REFACTOR: [
                "1. Identify areas for improvement",
                "2. Make incremental, safe changes",
                "3. Ensure all existing tests pass",
                "4. Improve code readability and maintainability",
            ],
            TaskType.WRITE_TESTS: [
                "1. Analyze the code to be tested",
                "2. Write comprehensive unit tests",
                "3. Include edge cases and error scenarios",
                "4. Aim for high code coverage",
            ],
            TaskType.DOCUMENTATION: [
                "1. Review existing documentation",
                "2. Update or create documentation as needed",
                "3. Ensure examples are accurate and helpful",
                "4. Follow the project's documentation style",
            ],
            TaskType.SECURITY_SCAN: [
                "1. Analyze the code for security vulnerabilities",
                "2. Review authentication and authorization logic",
                "3. Check for common vulnerabilities (OWASP Top 10)",
                "4. Document any findings with severity ratings",
            ],
        }

        instructions.append("## Task Steps")
        instructions.extend(task_instructions.get(task_type, []))

        # Add code localization hints
        if analysis.code_locations:
            files = [loc.file_path for loc in analysis.code_locations[:5] if loc.file_path]
            if files:
                instructions.append(f"\n## Target Files\nStart by examining: {', '.join(files)}")

        # Add acceptance criteria
        if analysis.acceptance_criteria:
            instructions.append("\n## Acceptance Criteria")
            for i, criterion in enumerate(analysis.acceptance_criteria[:5], 1):
                instructions.append(f"  {i}. {criterion}")

        # Add test requirements
        if analysis.test_requirements:
            instructions.append("\n## Test Requirements")
            for i, req in enumerate(analysis.test_requirements[:5], 1):
                instructions.append(f"  {i}. {req}")

        # Add reproduction steps for bugs
        if task_type == TaskType.FIX_BUG and analysis.reproduction_steps:
            instructions.append("\n## Reproduction Steps")
            for i, step in enumerate(analysis.reproduction_steps, 1):
                instructions.append(f"  {i}. {step}")

        return "\n".join(instructions)


# Global dispatcher instance
dispatcher = AgentDispatcher()
