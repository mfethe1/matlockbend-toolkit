"""Tests for triage models."""


from jiraflow.triage.models import (
    ComplexityLevel,
    RiskLevel,
    TicketCategory,
    TriageConfig,
    TriageRecommendation,
    TriageScore,
)


class TestTriageConfig:
    """Tests for triage configuration."""

    def test_default_config_weights_sum_to_one(self):
        """Default weights should sum to 1.0."""
        config = TriageConfig()

        total = (
            config.weight_description_quality
            + config.weight_acceptance_criteria
            + config.weight_code_localization
            + config.weight_complexity
            + config.weight_historical
        )

        assert abs(total - 1.0) < 0.001

    def test_default_thresholds_ordered(self):
        """Thresholds should be in ascending order."""
        config = TriageConfig()

        assert config.assist_threshold < config.review_threshold
        assert config.review_threshold < config.auto_threshold

    def test_default_risk_levels(self):
        """Default risk levels should be reasonable."""
        config = TriageConfig()

        assert config.max_auto_risk == RiskLevel.LOW
        assert config.max_review_risk == RiskLevel.MEDIUM

    def test_default_complexity_levels(self):
        """Default complexity levels should be reasonable."""
        config = TriageConfig()

        assert config.max_auto_complexity == ComplexityLevel.SIMPLE
        assert config.max_review_complexity == ComplexityLevel.MODERATE

    def test_excluded_categories_default_security(self):
        """Security tickets should be excluded from auto-triage by default."""
        config = TriageConfig()

        assert TicketCategory.SECURITY in config.excluded_categories

    def test_require_review_categories_includes_infrastructure(self):
        """Infrastructure tickets should require review by default."""
        config = TriageConfig()

        assert TicketCategory.INFRASTRUCTURE in config.require_review_categories


class TestTriageScore:
    """Tests for triage score model."""

    def test_triage_score_creation(self):
        """Triage score should be created with all factors."""
        score = TriageScore(
            factor="description_quality",
            score=85,
            weight=0.25,
            weighted_score=21.25,
            reasoning="Clear description with examples",
        )

        assert score.factor == "description_quality"
        assert score.score == 85
        assert score.weight == 0.25
        assert score.weighted_score == 21.25
        assert "Clear" in score.reasoning

    def test_triage_score_weighted_contribution(self):
        """Weighted score should be calculated correctly."""
        score = TriageScore(
            factor="complexity",
            score=80,
            weight=0.20,
            weighted_score=16.0,
            reasoning="Moderate complexity",
        )

        assert score.weighted_score == score.score * score.weight


class TestTriageRecommendation:
    """Tests for triage recommendation enum."""

    def test_all_recommendations_defined(self):
        """All expected recommendations should be defined."""
        recommendations = [r.value for r in TriageRecommendation]

        assert "auto" in recommendations
        assert "review" in recommendations
        assert "assist" in recommendations
        assert "manual" in recommendations

    def test_additional_recommendations_defined(self):
        """Additional recommendations should be defined."""
        recommendations = [r.value for r in TriageRecommendation]

        assert "escalate" in recommendations
        assert "clarify" in recommendations

    def test_recommendation_count(self):
        """Should have 6 total recommendations."""
        assert len(TriageRecommendation) == 6


class TestTicketCategory:
    """Tests for ticket category enum."""

    def test_common_categories_defined(self):
        """Common categories should be defined."""
        categories = [c.value for c in TicketCategory]

        assert "bug_fix" in categories
        assert "feature" in categories
        assert "enhancement" in categories
        assert "refactor" in categories  # Note: it's "refactor", not "refactoring"
        assert "security" in categories
        assert "documentation" in categories


class TestComplexityLevel:
    """Tests for complexity level enum."""

    def test_complexity_levels_defined(self):
        """All complexity levels should be defined."""
        levels = [l.value for l in ComplexityLevel]

        assert "trivial" in levels
        assert "simple" in levels
        assert "moderate" in levels
        assert "complex" in levels
        assert "very_complex" in levels


class TestRiskLevel:
    """Tests for risk level enum."""

    def test_risk_levels_defined(self):
        """All risk levels should be defined."""
        levels = [l.value for l in RiskLevel]

        assert "low" in levels
        assert "medium" in levels
        assert "high" in levels
        assert "critical" in levels

    def test_risk_level_count(self):
        """Should have 4 risk levels (no 'none' level)."""
        assert len(RiskLevel) == 4
