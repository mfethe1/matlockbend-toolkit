"""
AI Triage Models
Comprehensive ticket analysis and scoring structures.
"""

from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class TriageRecommendation(str, Enum):
    """Triage action recommendations."""

    AUTO = "auto"  # Fully autonomous - AI handles everything
    REVIEW = "review"  # AI does work, human reviews before merge
    ASSIST = "assist"  # AI provides suggestions, human implements
    MANUAL = "manual"  # Not suitable for AI automation
    ESCALATE = "escalate"  # Needs human expert attention
    CLARIFY = "clarify"  # Need more information from requester


class TicketPriority(str, Enum):
    """Ticket priority levels."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    NONE = "none"


class TicketCategory(str, Enum):
    """AI-detected ticket categories."""

    BUG_FIX = "bug_fix"
    FEATURE = "feature"
    ENHANCEMENT = "enhancement"
    REFACTOR = "refactor"
    DOCUMENTATION = "documentation"
    CONFIGURATION = "configuration"
    SECURITY = "security"
    PERFORMANCE = "performance"
    UI_UX = "ui_ux"
    INFRASTRUCTURE = "infrastructure"
    TEST = "test"
    UNKNOWN = "unknown"


class ComplexityLevel(str, Enum):
    """Estimated complexity levels."""

    TRIVIAL = "trivial"  # < 30 minutes
    SIMPLE = "simple"  # 30 min - 2 hours
    MODERATE = "moderate"  # 2 - 8 hours
    COMPLEX = "complex"  # 1 - 3 days
    VERY_COMPLEX = "very_complex"  # > 3 days


class RiskLevel(str, Enum):
    """Risk assessment levels."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TriageScore(BaseModel):
    """
    Individual scoring component with explanation.

    Each factor is scored 0-100 with reasoning.
    """

    factor: str
    score: int = Field(ge=0, le=100)
    weight: float = Field(ge=0.0, le=1.0)
    weighted_score: float = Field(ge=0, le=100)
    reasoning: str
    details: dict[str, Any] = Field(default_factory=dict)


class CodeLocation(BaseModel):
    """Identified code location from ticket analysis."""

    file_path: str | None = None
    function_name: str | None = None
    class_name: str | None = None
    line_number: int | None = None
    confidence: float = Field(ge=0.0, le=1.0)
    source: str = "inferred"  # "explicit", "inferred", "stack_trace"


class SimilarTicket(BaseModel):
    """Similar historical ticket for context."""

    ticket_id: str
    title: str
    similarity_score: float = Field(ge=0.0, le=1.0)
    resolution_success: bool
    resolution_time_hours: float | None = None
    was_automated: bool = False


class TicketAnalysis(BaseModel):
    """
    Comprehensive AI analysis of a ticket.

    Extracts structured information for triage decisions.
    """

    # Classification
    category: TicketCategory
    priority: TicketPriority
    complexity: ComplexityLevel

    # Problem understanding
    problem_summary: str = Field(max_length=500)
    root_cause_hypothesis: str | None = None
    affected_areas: list[str] = Field(default_factory=list)

    # Technical details
    code_locations: list[CodeLocation] = Field(default_factory=list)
    technologies_involved: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)

    # Requirements
    acceptance_criteria: list[str] = Field(default_factory=list)
    test_requirements: list[str] = Field(default_factory=list)
    has_clear_requirements: bool = False

    # Context
    reproduction_steps: list[str] = Field(default_factory=list)
    expected_behavior: str | None = None
    actual_behavior: str | None = None

    # Historical
    similar_tickets: list[SimilarTicket] = Field(default_factory=list)

    # Risks
    identified_risks: list[str] = Field(default_factory=list)
    security_concerns: list[str] = Field(default_factory=list)

    # Suggested approach
    suggested_approach: str | None = None
    estimated_effort_hours: float | None = None

    # Raw extraction confidence
    extraction_confidence: float = Field(ge=0.0, le=1.0, default=0.5)


class TriageResult(BaseModel):
    """
    Complete triage result for a ticket.

    Combines all scoring factors and recommendations.
    """

    id: UUID = Field(default_factory=uuid4)
    ticket_id: str
    organization_id: UUID

    # Scores
    overall_score: int = Field(ge=0, le=100)
    score_breakdown: list[TriageScore] = Field(default_factory=list)

    # Recommendations
    recommendation: TriageRecommendation
    confidence: float = Field(ge=0.0, le=1.0)
    risk_level: RiskLevel

    # Analysis
    analysis: TicketAnalysis

    # Automation readiness
    automation_ready: bool = False
    automation_blockers: list[str] = Field(default_factory=list)

    # Suggested actions
    next_steps: list[str] = Field(default_factory=list)
    questions_for_requester: list[str] = Field(default_factory=list)

    # Routing
    suggested_assignee: str | None = None
    suggested_labels: list[str] = Field(default_factory=list)

    # Metadata
    model_used: str = "claude-haiku-3-5-latest"
    processing_time_ms: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)

    def should_auto_dispatch(self) -> bool:
        """Check if ticket should be automatically dispatched to AI agent."""
        return (
            self.automation_ready
            and self.recommendation in [TriageRecommendation.AUTO, TriageRecommendation.REVIEW]
            and self.overall_score >= 70
            and self.risk_level in [RiskLevel.LOW, RiskLevel.MEDIUM]
            and len(self.automation_blockers) == 0
        )


class TriageFeedback(BaseModel):
    """
    Human feedback on triage results for learning.

    Used to improve triage accuracy over time.
    """

    triage_result_id: UUID
    user_id: UUID

    # Was the recommendation accurate?
    recommendation_accurate: bool
    actual_recommendation: TriageRecommendation | None = None

    # Was the complexity estimate accurate?
    complexity_accurate: bool
    actual_complexity: ComplexityLevel | None = None

    # Was the time estimate accurate?
    time_estimate_accurate: bool
    actual_time_hours: float | None = None

    # Were code locations correct?
    code_locations_helpful: bool

    # Free-form feedback
    comments: str | None = None

    created_at: datetime = Field(default_factory=datetime.utcnow)


class TriageConfig(BaseModel):
    """
    Organization-level triage configuration.

    Allows customizing triage behavior per organization.
    """

    # Scoring weights (must sum to 1.0)
    weight_description_quality: float = Field(default=0.25, ge=0.0, le=1.0)
    weight_acceptance_criteria: float = Field(default=0.20, ge=0.0, le=1.0)
    weight_code_localization: float = Field(default=0.20, ge=0.0, le=1.0)
    weight_complexity: float = Field(default=0.20, ge=0.0, le=1.0)
    weight_historical: float = Field(default=0.15, ge=0.0, le=1.0)

    # Thresholds
    auto_threshold: int = Field(default=80, ge=0, le=100)
    review_threshold: int = Field(default=60, ge=0, le=100)
    assist_threshold: int = Field(default=40, ge=0, le=100)

    # Risk tolerance
    max_auto_risk: RiskLevel = Field(default=RiskLevel.LOW)
    max_review_risk: RiskLevel = Field(default=RiskLevel.MEDIUM)

    # Complexity limits
    max_auto_complexity: ComplexityLevel = Field(default=ComplexityLevel.SIMPLE)
    max_review_complexity: ComplexityLevel = Field(default=ComplexityLevel.MODERATE)

    # Categories
    excluded_categories: list[TicketCategory] = Field(
        default_factory=lambda: [TicketCategory.SECURITY]
    )
    require_review_categories: list[TicketCategory] = Field(
        default_factory=lambda: [TicketCategory.INFRASTRUCTURE]
    )

    # Model settings
    model: str = Field(default="claude-haiku-3-5-latest")
    temperature: float = Field(default=0.1, ge=0.0, le=1.0)
    max_tokens: int = Field(default=4096, ge=256, le=16384)
