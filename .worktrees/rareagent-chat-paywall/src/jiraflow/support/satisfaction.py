# SPDX-License-Identifier: MIT
"""
Customer Satisfaction Prediction

ML-powered prediction of customer satisfaction based on interaction patterns,
sentiment analysis, and historical data.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID


@dataclass
class SatisfactionFactors:
    """Factors contributing to satisfaction prediction."""

    # Response quality
    response_time_score: float  # 0-1, based on SLA
    resolution_time_score: float  # 0-1, based on expectations
    first_contact_resolution: bool

    # Interaction quality
    message_sentiment_avg: float  # -1 to 1
    escalation_count: int
    handoff_count: int  # How many times transferred

    # Effort scores
    customer_effort_score: float  # 0-10, lower is better
    messages_to_resolve: int
    self_service_attempted: bool

    # Agent performance
    agent_knowledge_score: float  # 0-1
    agent_empathy_score: float  # 0-1
    agent_professionalism_score: float  # 0-1

    # Historical context
    previous_satisfaction_avg: float | None  # Previous CSAT scores
    ticket_count_30_days: int
    is_repeat_issue: bool

    def to_feature_vector(self) -> list[float]:
        """Convert to ML feature vector."""
        return [
            self.response_time_score,
            self.resolution_time_score,
            1.0 if self.first_contact_resolution else 0.0,
            (self.message_sentiment_avg + 1) / 2,  # Normalize to 0-1
            min(self.escalation_count / 5, 1.0),  # Normalize
            min(self.handoff_count / 3, 1.0),
            1 - (self.customer_effort_score / 10),  # Invert so higher is better
            min(self.messages_to_resolve / 20, 1.0),
            1.0 if self.self_service_attempted else 0.0,
            self.agent_knowledge_score,
            self.agent_empathy_score,
            self.agent_professionalism_score,
            self.previous_satisfaction_avg if self.previous_satisfaction_avg else 0.5,
            min(self.ticket_count_30_days / 10, 1.0),
            1.0 if self.is_repeat_issue else 0.0,
        ]


@dataclass
class SatisfactionScore:
    """Predicted satisfaction score with details."""

    ticket_id: UUID
    predicted_score: float  # 1-5 CSAT scale
    confidence: float  # 0-1 confidence in prediction
    risk_level: str  # "low", "medium", "high" churn risk

    # Contributing factors
    factors: SatisfactionFactors
    positive_factors: list[str]
    negative_factors: list[str]
    improvement_suggestions: list[str]

    # Timing
    predicted_at: datetime

    @property
    def is_at_risk(self) -> bool:
        """Check if customer is at risk based on prediction."""
        return self.predicted_score < 3.0 or self.risk_level == "high"


@dataclass
class SatisfactionTrend:
    """Satisfaction trend over time."""

    customer_id: UUID
    organization_id: UUID | None
    period_start: datetime
    period_end: datetime

    # Metrics
    avg_satisfaction: float
    satisfaction_trend: float  # Positive = improving, negative = declining
    total_interactions: int

    # Breakdowns
    by_category: dict[str, float]
    by_agent: dict[UUID, float]
    by_channel: dict[str, float]


class SatisfactionPredictor:
    """
    Predicts customer satisfaction using ML models.

    Features:
    - Real-time satisfaction prediction
    - Churn risk assessment
    - Factor analysis
    - Trend detection
    - Improvement recommendations
    """

    def __init__(
        self,
        model_version: str = "1.0.0",
        alert_threshold: float = 2.5,  # Alert when prediction below this
    ) -> None:
        self.model_version = model_version
        self.alert_threshold = alert_threshold

        # Historical data (would be database in production)
        self._satisfaction_scores: dict[UUID, list[SatisfactionScore]] = {}
        self._actual_scores: dict[UUID, float] = {}  # Ticket ID -> actual CSAT

        # Model weights (simplified - would be trained ML model)
        self._weights = {
            "response_time": 0.15,
            "resolution_time": 0.15,
            "fcr": 0.12,
            "sentiment": 0.10,
            "escalations": -0.08,
            "handoffs": -0.05,
            "effort": 0.12,
            "messages": -0.03,
            "self_service": 0.02,
            "agent_knowledge": 0.08,
            "agent_empathy": 0.10,
            "agent_professionalism": 0.06,
            "history": 0.04,
            "frequency": -0.02,
            "repeat_issue": -0.05,
        }

    async def predict(
        self,
        ticket_id: UUID,
        factors: SatisfactionFactors,
    ) -> SatisfactionScore:
        """Predict satisfaction score for a ticket."""

        # Calculate base prediction using weighted factors
        feature_vector = factors.to_feature_vector()
        weight_values = list(self._weights.values())

        # Weighted sum
        raw_score = sum(f * w for f, w in zip(feature_vector, weight_values, strict=False))

        # Normalize to 1-5 scale
        # Raw score roughly in range -0.2 to 0.8
        predicted_score = 2.5 + (raw_score * 3.0)
        predicted_score = max(1.0, min(5.0, predicted_score))

        # Calculate confidence based on data completeness
        confidence = self._calculate_confidence(factors)

        # Determine risk level
        risk_level = self._assess_risk(predicted_score, factors)

        # Identify positive and negative factors
        positive, negative = self._identify_factors(factors)

        # Generate improvement suggestions
        suggestions = self._generate_suggestions(factors, negative)

        score = SatisfactionScore(
            ticket_id=ticket_id,
            predicted_score=round(predicted_score, 2),
            confidence=round(confidence, 2),
            risk_level=risk_level,
            factors=factors,
            positive_factors=positive,
            negative_factors=negative,
            improvement_suggestions=suggestions,
            predicted_at=datetime.now(UTC),
        )

        # Store for model improvement
        if ticket_id not in self._satisfaction_scores:
            self._satisfaction_scores[ticket_id] = []
        self._satisfaction_scores[ticket_id].append(score)

        return score

    async def predict_from_interaction(
        self,
        ticket_id: UUID,
        response_time_seconds: float,
        resolution_time_seconds: float | None,
        sla_response_seconds: float,
        sla_resolution_seconds: float,
        message_sentiments: list[float],
        escalation_count: int,
        handoff_count: int,
        message_count: int,
        agent_id: UUID | None = None,
        customer_id: UUID | None = None,
    ) -> SatisfactionScore:
        """Predict satisfaction from raw interaction data."""

        # Calculate scores
        response_time_score = min(1.0, sla_response_seconds / max(response_time_seconds, 1))
        resolution_time_score = 0.5
        if resolution_time_seconds:
            resolution_time_score = min(
                1.0, sla_resolution_seconds / max(resolution_time_seconds, 1)
            )

        # Average sentiment
        sentiment_avg = (
            sum(message_sentiments) / len(message_sentiments) if message_sentiments else 0.0
        )

        # Customer effort (simplified)
        effort_score = min(10, message_count * 0.5 + escalation_count * 2 + handoff_count * 1.5)

        # Build factors
        factors = SatisfactionFactors(
            response_time_score=response_time_score,
            resolution_time_score=resolution_time_score,
            first_contact_resolution=resolution_time_seconds is not None and escalation_count == 0,
            message_sentiment_avg=sentiment_avg,
            escalation_count=escalation_count,
            handoff_count=handoff_count,
            customer_effort_score=effort_score,
            messages_to_resolve=message_count,
            self_service_attempted=False,  # Would check from data
            agent_knowledge_score=0.7,  # Would come from agent metrics
            agent_empathy_score=0.7,
            agent_professionalism_score=0.8,
            previous_satisfaction_avg=None,  # Would lookup
            ticket_count_30_days=0,  # Would lookup
            is_repeat_issue=False,  # Would detect
        )

        return await self.predict(ticket_id, factors)

    def record_actual_score(
        self,
        ticket_id: UUID,
        actual_score: float,
    ) -> dict[str, Any]:
        """Record actual CSAT score for model improvement."""
        self._actual_scores[ticket_id] = actual_score

        # Calculate prediction error if we have a prediction
        predictions = self._satisfaction_scores.get(ticket_id, [])
        if predictions:
            last_prediction = predictions[-1]
            error = abs(last_prediction.predicted_score - actual_score)
            return {
                "ticket_id": str(ticket_id),
                "actual_score": actual_score,
                "predicted_score": last_prediction.predicted_score,
                "prediction_error": round(error, 2),
                "was_accurate": error < 1.0,
            }

        return {
            "ticket_id": str(ticket_id),
            "actual_score": actual_score,
            "predicted_score": None,
            "prediction_error": None,
            "was_accurate": None,
        }

    def get_customer_trend(
        self,
        customer_id: UUID,
        organization_id: UUID | None = None,
        days: int = 30,
    ) -> SatisfactionTrend | None:
        """Get satisfaction trend for a customer."""
        # In production, would query database for historical data
        # Returning placeholder for now
        return SatisfactionTrend(
            customer_id=customer_id,
            organization_id=organization_id,
            period_start=datetime.now(UTC) - timedelta(days=days),
            period_end=datetime.now(UTC),
            avg_satisfaction=4.0,
            satisfaction_trend=0.1,
            total_interactions=5,
            by_category={},
            by_agent={},
            by_channel={},
        )

    def get_model_accuracy(self) -> dict[str, Any]:
        """Get model accuracy metrics."""
        if not self._actual_scores:
            return {
                "total_predictions": sum(len(p) for p in self._satisfaction_scores.values()),
                "total_actuals": 0,
                "accuracy": None,
                "mean_absolute_error": None,
            }

        errors = []
        for ticket_id, actual in self._actual_scores.items():
            predictions = self._satisfaction_scores.get(ticket_id, [])
            if predictions:
                predicted = predictions[-1].predicted_score
                errors.append(abs(predicted - actual))

        if not errors:
            return {
                "total_predictions": sum(len(p) for p in self._satisfaction_scores.values()),
                "total_actuals": len(self._actual_scores),
                "accuracy": None,
                "mean_absolute_error": None,
            }

        mae = sum(errors) / len(errors)
        accuracy = len([e for e in errors if e < 1.0]) / len(errors)

        return {
            "total_predictions": sum(len(p) for p in self._satisfaction_scores.values()),
            "total_actuals": len(self._actual_scores),
            "accuracy": round(accuracy, 3),
            "mean_absolute_error": round(mae, 3),
        }

    # Private methods

    def _calculate_confidence(self, factors: SatisfactionFactors) -> float:
        """Calculate confidence in prediction."""
        confidence = 0.7  # Base confidence

        # More historical data increases confidence
        if factors.previous_satisfaction_avg is not None:
            confidence += 0.1

        # First contact resolution is a strong signal
        if factors.first_contact_resolution:
            confidence += 0.05

        # Many messages gives more signal
        if factors.messages_to_resolve > 5:
            confidence += 0.05

        # Extreme sentiment is clearer
        if abs(factors.message_sentiment_avg) > 0.5:
            confidence += 0.05

        return min(0.95, confidence)

    def _assess_risk(
        self,
        predicted_score: float,
        factors: SatisfactionFactors,
    ) -> str:
        """Assess churn risk level."""
        risk_score = 0

        # Low predicted satisfaction
        if predicted_score < 2.5:
            risk_score += 3
        elif predicted_score < 3.5:
            risk_score += 1

        # High effort
        if factors.customer_effort_score > 7:
            risk_score += 2

        # Multiple escalations
        if factors.escalation_count >= 2:
            risk_score += 2

        # Negative sentiment trend
        if factors.message_sentiment_avg < -0.3:
            risk_score += 2

        # Repeat issue
        if factors.is_repeat_issue:
            risk_score += 1

        # Declining from previous satisfaction
        if (
            factors.previous_satisfaction_avg
            and predicted_score < factors.previous_satisfaction_avg - 1
        ):
            risk_score += 2

        if risk_score >= 5:
            return "high"
        elif risk_score >= 3:
            return "medium"
        return "low"

    def _identify_factors(
        self,
        factors: SatisfactionFactors,
    ) -> tuple[list[str], list[str]]:
        """Identify positive and negative factors."""
        positive = []
        negative = []

        # Response time
        if factors.response_time_score > 0.8:
            positive.append("Fast response time")
        elif factors.response_time_score < 0.5:
            negative.append("Slow response time")

        # Resolution time
        if factors.resolution_time_score > 0.8:
            positive.append("Quick resolution")
        elif factors.resolution_time_score < 0.5:
            negative.append("Slow resolution")

        # First contact resolution
        if factors.first_contact_resolution:
            positive.append("Resolved on first contact")

        # Sentiment
        if factors.message_sentiment_avg > 0.3:
            positive.append("Positive customer sentiment")
        elif factors.message_sentiment_avg < -0.3:
            negative.append("Negative customer sentiment detected")

        # Escalations
        if factors.escalation_count == 0:
            positive.append("No escalations needed")
        elif factors.escalation_count >= 2:
            negative.append("Multiple escalations required")

        # Handoffs
        if factors.handoff_count >= 2:
            negative.append("Multiple handoffs between agents")

        # Effort
        if factors.customer_effort_score <= 3:
            positive.append("Low customer effort")
        elif factors.customer_effort_score >= 7:
            negative.append("High customer effort required")

        # Agent scores
        if factors.agent_empathy_score > 0.8:
            positive.append("High agent empathy")
        if factors.agent_knowledge_score > 0.8:
            positive.append("Knowledgeable agent")

        # Repeat issue
        if factors.is_repeat_issue:
            negative.append("Repeat issue")

        return positive, negative

    def _generate_suggestions(
        self,
        factors: SatisfactionFactors,
        negative_factors: list[str],
    ) -> list[str]:
        """Generate improvement suggestions."""
        suggestions = []

        if "Slow response time" in negative_factors:
            suggestions.append("Improve initial response time - consider auto-acknowledgment")

        if "Slow resolution" in negative_factors:
            suggestions.append("Review resolution process - consider knowledge base improvements")

        if "Multiple escalations required" in negative_factors:
            suggestions.append("Improve first-line support training to reduce escalations")

        if "Multiple handoffs between agents" in negative_factors:
            suggestions.append("Implement skill-based routing to reduce transfers")

        if "High customer effort required" in negative_factors:
            suggestions.append("Simplify support process - consider self-service options")

        if "Negative customer sentiment detected" in negative_factors:
            suggestions.append("Train agents on empathetic communication")

        if "Repeat issue" in negative_factors:
            suggestions.append("Investigate root cause to prevent recurrence")

        if not factors.self_service_attempted:
            suggestions.append("Promote self-service options for common issues")

        return suggestions[:5]  # Limit to top 5 suggestions
