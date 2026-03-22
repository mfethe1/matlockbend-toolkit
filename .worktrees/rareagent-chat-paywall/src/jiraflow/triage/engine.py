"""
AI Triage Engine
Core intelligence for ticket analysis and routing.
"""

import json
import time
from typing import Any
from uuid import UUID

import anthropic
from pydantic import BaseModel

from jiraflow.core.config import settings
from jiraflow.triage.models import (
    CodeLocation,
    ComplexityLevel,
    RiskLevel,
    SimilarTicket,
    TicketAnalysis,
    TicketCategory,
    TicketPriority,
    TriageConfig,
    TriageRecommendation,
    TriageResult,
    TriageScore,
)


class TriageReason(BaseModel):
    """Individual reason for a triage decision."""

    rule: str
    score: float
    description: str


class TriageDecision(BaseModel):
    """Simplified triage decision for tests and API compatibility."""

    ticket_id: str
    action: str  # "automate", "review", "manual", "clarify"
    confidence: float
    reasons: list[TriageReason] = []
    suggested_labels: list[str] = []
    estimated_effort_hours: float = 0.0


class TicketInput(BaseModel):
    """Input ticket data for triage."""

    ticket_id: str
    project_key: str
    title: str
    description: str
    issue_type: str
    priority: str | None = None
    labels: list[str] = []
    components: list[str] = []
    reporter: str | None = None
    created_at: str | None = None
    attachments: list[str] = []  # Attachment names/URLs
    comments: list[dict[str, Any]] = []


TRIAGE_SYSTEM_PROMPT = """You are an expert software engineering triage specialist. Your job is to analyze support tickets and determine:

1. What type of issue this is (bug, feature, enhancement, etc.)
2. How complex the work will be
3. What code areas are likely affected
4. Whether this can be safely automated by an AI coding agent
5. What risks exist

You must be conservative - when in doubt, recommend human review.

IMPORTANT:
- Security-related tickets should ALWAYS require human review
- Infrastructure changes should require human review
- Tickets with unclear requirements should request clarification
- If you can't identify specific code locations, say so

Respond ONLY with valid JSON matching the schema provided."""


TRIAGE_USER_PROMPT = """Analyze this ticket and provide a structured triage assessment:

## Ticket Information
- **ID**: {ticket_id}
- **Project**: {project_key}
- **Title**: {title}
- **Type**: {issue_type}
- **Priority**: {priority}
- **Labels**: {labels}
- **Components**: {components}

## Description
{description}

## Additional Comments
{comments}

---

Provide your analysis as JSON with this structure:
{{
    "category": "bug_fix|feature|enhancement|refactor|documentation|configuration|security|performance|ui_ux|infrastructure|test|unknown",
    "priority": "critical|high|medium|low|none",
    "complexity": "trivial|simple|moderate|complex|very_complex",
    "problem_summary": "Brief summary of the issue (max 500 chars)",
    "root_cause_hypothesis": "Your hypothesis about the root cause, if applicable",
    "affected_areas": ["list", "of", "affected", "areas"],
    "code_locations": [
        {{
            "file_path": "path/to/file.py",
            "function_name": "function_name",
            "class_name": "ClassName",
            "confidence": 0.8,
            "source": "explicit|inferred|stack_trace"
        }}
    ],
    "technologies_involved": ["Python", "FastAPI", "etc"],
    "has_clear_requirements": true|false,
    "acceptance_criteria": ["criterion 1", "criterion 2"],
    "test_requirements": ["test requirement 1"],
    "reproduction_steps": ["step 1", "step 2"],
    "expected_behavior": "What should happen",
    "actual_behavior": "What actually happens",
    "identified_risks": ["risk 1", "risk 2"],
    "security_concerns": ["concern 1"],
    "suggested_approach": "How to fix this",
    "estimated_effort_hours": 2.5,
    "extraction_confidence": 0.75,
    "automation_suitable": true|false,
    "automation_blockers": ["blocker 1"],
    "questions_for_requester": ["clarifying question 1"]
}}"""


class TriageEngine:
    """
    AI-powered ticket triage engine.

    Features:
    - Multi-factor scoring
    - Confidence estimation
    - Risk assessment
    - Historical learning
    - Configurable thresholds
    """

    def __init__(
        self,
        config: TriageConfig | None = None,
        client: anthropic.AsyncAnthropic | None = None,
    ):
        self.config = config or TriageConfig()
        self.client = client

    async def _get_client(self) -> anthropic.AsyncAnthropic:
        """Get or create Anthropic client."""
        if self.client is None:
            api_key = settings.ai.anthropic_api_key
            if api_key is None:
                raise ValueError("ANTHROPIC_API_KEY not configured")
            self.client = anthropic.AsyncAnthropic(api_key=api_key.get_secret_value())
        return self.client

    async def analyze_ticket(self, ticket: TicketInput) -> TicketAnalysis:
        """
        Perform AI analysis of a ticket.

        Uses Claude to extract structured information.
        """
        client = await self._get_client()

        # Format comments for prompt
        comments_text = ""
        if ticket.comments:
            comments_text = "\n".join(
                f"- [{c.get('author', 'Unknown')}]: {c.get('body', '')}"
                for c in ticket.comments[:5]  # Limit to 5 most recent
            )

        prompt = TRIAGE_USER_PROMPT.format(
            ticket_id=ticket.ticket_id,
            project_key=ticket.project_key,
            title=ticket.title,
            issue_type=ticket.issue_type,
            priority=ticket.priority or "Not set",
            labels=", ".join(ticket.labels) or "None",
            components=", ".join(ticket.components) or "None",
            description=ticket.description or "No description provided",
            comments=comments_text or "No comments",
        )

        response = await client.messages.create(
            model=self.config.model,
            max_tokens=self.config.max_tokens,
            temperature=self.config.temperature,
            system=TRIAGE_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )

        # Parse response
        response_text = response.content[0].text
        try:
            data = json.loads(response_text)
        except json.JSONDecodeError:
            # Try to extract JSON from response
            import re

            json_match = re.search(r"\{[\s\S]*\}", response_text)
            if json_match:
                data = json.loads(json_match.group())
            else:
                # Return minimal analysis on parse failure
                return TicketAnalysis(
                    category=TicketCategory.UNKNOWN,
                    priority=TicketPriority.MEDIUM,
                    complexity=ComplexityLevel.MODERATE,
                    problem_summary=ticket.title,
                    extraction_confidence=0.1,
                )

        # Convert to TicketAnalysis
        code_locations = [CodeLocation(**loc) for loc in data.get("code_locations", [])]

        return TicketAnalysis(
            category=TicketCategory(data.get("category", "unknown")),
            priority=TicketPriority(data.get("priority", "medium")),
            complexity=ComplexityLevel(data.get("complexity", "moderate")),
            problem_summary=data.get("problem_summary", ticket.title)[:500],
            root_cause_hypothesis=data.get("root_cause_hypothesis"),
            affected_areas=data.get("affected_areas", []),
            code_locations=code_locations,
            technologies_involved=data.get("technologies_involved", []),
            has_clear_requirements=data.get("has_clear_requirements", False),
            acceptance_criteria=data.get("acceptance_criteria", []),
            test_requirements=data.get("test_requirements", []),
            reproduction_steps=data.get("reproduction_steps", []),
            expected_behavior=data.get("expected_behavior"),
            actual_behavior=data.get("actual_behavior"),
            identified_risks=data.get("identified_risks", []),
            security_concerns=data.get("security_concerns", []),
            suggested_approach=data.get("suggested_approach"),
            estimated_effort_hours=data.get("estimated_effort_hours"),
            extraction_confidence=data.get("extraction_confidence", 0.5),
        )

    def _score_description_quality(self, analysis: TicketAnalysis) -> TriageScore:
        """Score the quality of the ticket description."""
        score = 0
        reasons = []

        # Has clear problem summary
        if analysis.problem_summary and len(analysis.problem_summary) > 50:
            score += 25
            reasons.append("Clear problem summary")

        # Has reproduction steps
        if analysis.reproduction_steps and len(analysis.reproduction_steps) >= 2:
            score += 25
            reasons.append(f"{len(analysis.reproduction_steps)} reproduction steps")
        elif analysis.reproduction_steps:
            score += 10

        # Has expected vs actual behavior
        if analysis.expected_behavior and analysis.actual_behavior:
            score += 25
            reasons.append("Clear expected/actual behavior")
        elif analysis.expected_behavior or analysis.actual_behavior:
            score += 10

        # Has technical context
        if analysis.technologies_involved:
            score += 15
            reasons.append(f"Technologies: {', '.join(analysis.technologies_involved[:3])}")

        # Has code references
        if analysis.code_locations:
            score += 10
            reasons.append(f"{len(analysis.code_locations)} code location(s)")

        weighted = score * self.config.weight_description_quality

        return TriageScore(
            factor="Description Quality",
            score=min(score, 100),
            weight=self.config.weight_description_quality,
            weighted_score=weighted,
            reasoning="; ".join(reasons) if reasons else "Limited description",
        )

    def _score_acceptance_criteria(self, analysis: TicketAnalysis) -> TriageScore:
        """Score the presence and quality of acceptance criteria."""
        score = 0
        reasons = []

        if analysis.has_clear_requirements:
            score += 40
            reasons.append("Clear requirements identified")

        if analysis.acceptance_criteria:
            ac_count = len(analysis.acceptance_criteria)
            score += min(ac_count * 15, 40)
            reasons.append(f"{ac_count} acceptance criteria")

        if analysis.test_requirements:
            score += 20
            reasons.append(f"{len(analysis.test_requirements)} test requirements")

        weighted = score * self.config.weight_acceptance_criteria

        return TriageScore(
            factor="Acceptance Criteria",
            score=min(score, 100),
            weight=self.config.weight_acceptance_criteria,
            weighted_score=weighted,
            reasoning="; ".join(reasons) if reasons else "No clear acceptance criteria",
        )

    def _score_code_localization(self, analysis: TicketAnalysis) -> TriageScore:
        """Score how well we can identify affected code."""
        score = 0
        reasons = []

        if analysis.code_locations:
            # Score based on confidence and specificity
            for loc in analysis.code_locations[:5]:
                loc_score = loc.confidence * 100

                if loc.file_path:
                    loc_score *= 1.0
                if loc.function_name:
                    loc_score *= 1.1
                if loc.class_name:
                    loc_score *= 1.05
                if loc.line_number:
                    loc_score *= 1.1

                score += min(loc_score / len(analysis.code_locations), 30)

            reasons.append(
                f"{len(analysis.code_locations)} location(s) with "
                f"avg confidence {sum(l.confidence for l in analysis.code_locations) / len(analysis.code_locations):.0%}"
            )

        if analysis.affected_areas:
            score += min(len(analysis.affected_areas) * 5, 20)
            reasons.append(f"Affected: {', '.join(analysis.affected_areas[:3])}")

        weighted = score * self.config.weight_code_localization

        return TriageScore(
            factor="Code Localization",
            score=min(int(score), 100),
            weight=self.config.weight_code_localization,
            weighted_score=weighted,
            reasoning="; ".join(reasons) if reasons else "Code location unclear",
        )

    def _score_complexity(self, analysis: TicketAnalysis) -> TriageScore:
        """Score based on estimated complexity (lower is better for automation)."""
        complexity_scores = {
            ComplexityLevel.TRIVIAL: 100,
            ComplexityLevel.SIMPLE: 80,
            ComplexityLevel.MODERATE: 50,
            ComplexityLevel.COMPLEX: 25,
            ComplexityLevel.VERY_COMPLEX: 10,
        }

        score = complexity_scores.get(analysis.complexity, 50)
        reasons = [f"Complexity: {analysis.complexity.value}"]

        if analysis.estimated_effort_hours:
            if analysis.estimated_effort_hours <= 1:
                score += 10
                reasons.append(f"Est. {analysis.estimated_effort_hours}h")
            elif analysis.estimated_effort_hours <= 4:
                reasons.append(f"Est. {analysis.estimated_effort_hours}h")
            else:
                score -= 10
                reasons.append(f"Est. {analysis.estimated_effort_hours}h (long)")

        # Penalize for risks
        if analysis.identified_risks:
            score -= len(analysis.identified_risks) * 5
            reasons.append(f"{len(analysis.identified_risks)} risk(s)")

        if analysis.security_concerns:
            score -= len(analysis.security_concerns) * 15
            reasons.append(f"{len(analysis.security_concerns)} security concern(s)")

        weighted = max(0, min(score, 100)) * self.config.weight_complexity

        return TriageScore(
            factor="Complexity",
            score=max(0, min(score, 100)),
            weight=self.config.weight_complexity,
            weighted_score=weighted,
            reasoning="; ".join(reasons),
        )

    def _score_historical(
        self, analysis: TicketAnalysis, similar_tickets: list[SimilarTicket]
    ) -> TriageScore:
        """Score based on historical success with similar tickets."""
        if not similar_tickets:
            return TriageScore(
                factor="Historical Success",
                score=50,  # Neutral
                weight=self.config.weight_historical,
                weighted_score=50 * self.config.weight_historical,
                reasoning="No similar tickets found",
            )

        # Calculate success rate weighted by similarity
        total_weight = 0
        success_weight = 0

        for ticket in similar_tickets[:10]:
            weight = ticket.similarity_score
            total_weight += weight
            if ticket.resolution_success:
                success_weight += weight
                if ticket.was_automated:
                    success_weight += weight * 0.2  # Bonus for automated success

        if total_weight == 0:
            score = 50
        else:
            score = int((success_weight / total_weight) * 100)

        automated_count = sum(1 for t in similar_tickets if t.was_automated)
        successful_auto = sum(
            1 for t in similar_tickets if t.was_automated and t.resolution_success
        )

        weighted = score * self.config.weight_historical

        return TriageScore(
            factor="Historical Success",
            score=score,
            weight=self.config.weight_historical,
            weighted_score=weighted,
            reasoning=(
                f"{len(similar_tickets)} similar tickets; "
                f"{successful_auto}/{automated_count} automated successfully"
            ),
            details={
                "similar_count": len(similar_tickets),
                "automated_count": automated_count,
                "automated_success": successful_auto,
            },
        )

    def _determine_risk(self, analysis: TicketAnalysis) -> RiskLevel:
        """Determine overall risk level."""
        if analysis.security_concerns:
            return RiskLevel.CRITICAL

        if analysis.category == TicketCategory.SECURITY:
            return RiskLevel.CRITICAL

        if analysis.category == TicketCategory.INFRASTRUCTURE:
            return RiskLevel.HIGH

        if len(analysis.identified_risks) >= 3:
            return RiskLevel.HIGH

        if len(analysis.identified_risks) >= 1:
            return RiskLevel.MEDIUM

        if analysis.complexity in [ComplexityLevel.COMPLEX, ComplexityLevel.VERY_COMPLEX]:
            return RiskLevel.MEDIUM

        return RiskLevel.LOW

    def _get_recommendation(
        self,
        score: int,
        risk: RiskLevel,
        analysis: TicketAnalysis,
        blockers: list[str],
    ) -> TriageRecommendation:
        """Determine the triage recommendation."""

        # Always require human review for certain categories
        if analysis.category in self.config.excluded_categories:
            return TriageRecommendation.MANUAL

        if analysis.category in self.config.require_review_categories:
            return TriageRecommendation.REVIEW

        # Check for blockers
        if blockers:
            if any("clarif" in b.lower() for b in blockers):
                return TriageRecommendation.CLARIFY
            return TriageRecommendation.MANUAL

        # Check risk tolerance
        risk_order = [RiskLevel.LOW, RiskLevel.MEDIUM, RiskLevel.HIGH, RiskLevel.CRITICAL]
        if risk_order.index(risk) > risk_order.index(self.config.max_auto_risk):
            if risk_order.index(risk) > risk_order.index(self.config.max_review_risk):
                return TriageRecommendation.MANUAL
            return TriageRecommendation.REVIEW

        # Check complexity tolerance
        complexity_order = [
            ComplexityLevel.TRIVIAL,
            ComplexityLevel.SIMPLE,
            ComplexityLevel.MODERATE,
            ComplexityLevel.COMPLEX,
            ComplexityLevel.VERY_COMPLEX,
        ]
        if complexity_order.index(analysis.complexity) > complexity_order.index(
            self.config.max_auto_complexity
        ):
            if complexity_order.index(analysis.complexity) > complexity_order.index(
                self.config.max_review_complexity
            ):
                return TriageRecommendation.MANUAL
            return TriageRecommendation.REVIEW

        # Score-based recommendation
        if score >= self.config.auto_threshold:
            return TriageRecommendation.AUTO
        elif score >= self.config.review_threshold:
            return TriageRecommendation.REVIEW
        elif score >= self.config.assist_threshold:
            return TriageRecommendation.ASSIST
        else:
            return TriageRecommendation.MANUAL

    def _identify_blockers(self, analysis: TicketAnalysis) -> list[str]:
        """Identify blockers preventing automation."""
        blockers = []

        if not analysis.has_clear_requirements:
            blockers.append("Requirements are unclear or missing")

        if not analysis.code_locations:
            blockers.append("Cannot identify affected code areas")

        if analysis.category == TicketCategory.SECURITY:
            blockers.append("Security changes require human review")

        if analysis.complexity == ComplexityLevel.VERY_COMPLEX:
            blockers.append("Complexity too high for automation")

        if analysis.security_concerns:
            blockers.append(f"Security concerns: {', '.join(analysis.security_concerns)}")

        if analysis.extraction_confidence < 0.3:
            blockers.append("Low confidence in ticket analysis")

        return blockers

    def _generate_next_steps(
        self,
        recommendation: TriageRecommendation,
        analysis: TicketAnalysis,
    ) -> list[str]:
        """Generate recommended next steps."""
        steps = []

        if recommendation == TriageRecommendation.CLARIFY:
            steps.append("Request clarification from ticket reporter")
            if (
                analysis.questions_for_requester
                if hasattr(analysis, "questions_for_requester")
                else []
            ):
                steps.append("Ask specific questions identified in analysis")

        elif recommendation == TriageRecommendation.AUTO:
            steps.append("Dispatch AI agent for autonomous resolution")
            steps.append("Agent will create PR for review")

        elif recommendation == TriageRecommendation.REVIEW:
            steps.append("Dispatch AI agent with human review gate")
            steps.append("Developer must approve changes before PR merge")

        elif recommendation == TriageRecommendation.ASSIST:
            steps.append("Use AI to generate solution suggestions")
            steps.append("Developer implements with AI assistance")

        elif recommendation == TriageRecommendation.MANUAL:
            steps.append("Assign to appropriate team member")
            if analysis.suggested_assignee if hasattr(analysis, "suggested_assignee") else None:
                steps.append(f"Consider assigning to: {analysis.suggested_assignee}")

        elif recommendation == TriageRecommendation.ESCALATE:
            steps.append("Escalate to senior engineer or architect")
            steps.append("Review security implications")

        return steps

    async def triage(
        self,
        ticket: TicketInput,
        organization_id: UUID,
        similar_tickets: list[SimilarTicket] | None = None,
    ) -> TriageResult:
        """
        Perform full triage on a ticket.

        Args:
            ticket: Input ticket data
            organization_id: Organization context
            similar_tickets: Optional historical similar tickets

        Returns:
            Complete triage result with scores and recommendations
        """
        start_time = time.time()

        # Perform AI analysis
        analysis = await self.analyze_ticket(ticket)

        # Calculate scores
        scores = [
            self._score_description_quality(analysis),
            self._score_acceptance_criteria(analysis),
            self._score_code_localization(analysis),
            self._score_complexity(analysis),
            self._score_historical(analysis, similar_tickets or []),
        ]

        # Calculate overall score
        overall_score = int(sum(s.weighted_score for s in scores))

        # Determine risk
        risk = self._determine_risk(analysis)

        # Identify blockers
        blockers = self._identify_blockers(analysis)

        # Get recommendation
        recommendation = self._get_recommendation(overall_score, risk, analysis, blockers)

        # Generate next steps
        next_steps = self._generate_next_steps(recommendation, analysis)

        # Calculate confidence
        confidence = analysis.extraction_confidence * (overall_score / 100)

        processing_time_ms = int((time.time() - start_time) * 1000)

        return TriageResult(
            ticket_id=ticket.ticket_id,
            organization_id=organization_id,
            overall_score=overall_score,
            score_breakdown=scores,
            recommendation=recommendation,
            confidence=confidence,
            risk_level=risk,
            analysis=analysis,
            automation_ready=(
                recommendation in [TriageRecommendation.AUTO, TriageRecommendation.REVIEW]
                and len(blockers) == 0
            ),
            automation_blockers=blockers,
            next_steps=next_steps,
            questions_for_requester=[],  # Would come from analysis
            suggested_labels=analysis.technologies_involved[:3],
            model_used=self.config.model,
            processing_time_ms=processing_time_ms,
        )
