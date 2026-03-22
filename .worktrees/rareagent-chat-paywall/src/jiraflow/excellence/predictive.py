"""
Predictive Analytics Engine.

ML-powered forecasting, trend analysis, anomaly prediction,
and intelligent recommendations for proactive decision making.
"""

from __future__ import annotations

import math
import statistics
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

# =============================================================================
# Enums
# =============================================================================


class PredictionType(str, Enum):
    """Types of predictions."""

    TICKET_VOLUME = "ticket_volume"
    COMPLETION_TIME = "completion_time"
    RESOURCE_DEMAND = "resource_demand"
    QUALITY_SCORE = "quality_score"
    SPRINT_VELOCITY = "sprint_velocity"
    BURNDOWN = "burndown"
    RISK_SCORE = "risk_score"
    CUSTOMER_SATISFACTION = "customer_satisfaction"
    CHURN_PROBABILITY = "churn_probability"
    ESCALATION_LIKELIHOOD = "escalation_likelihood"


class TrendDirection(str, Enum):
    """Trend directions."""

    INCREASING = "increasing"
    DECREASING = "decreasing"
    STABLE = "stable"
    VOLATILE = "volatile"


class AnomalyType(str, Enum):
    """Anomaly types."""

    SPIKE = "spike"
    DROP = "drop"
    SHIFT = "shift"
    TREND_CHANGE = "trend_change"
    SEASONALITY_BREAK = "seasonality_break"
    OUTLIER = "outlier"


class ConfidenceLevel(str, Enum):
    """Prediction confidence levels."""

    VERY_LOW = "very_low"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"


class ModelType(str, Enum):
    """Forecasting model types."""

    MOVING_AVERAGE = "moving_average"
    EXPONENTIAL_SMOOTHING = "exponential_smoothing"
    LINEAR_REGRESSION = "linear_regression"
    ARIMA = "arima"
    PROPHET = "prophet"
    LSTM = "lstm"
    ENSEMBLE = "ensemble"


# =============================================================================
# Models
# =============================================================================


class TimeSeriesPoint(BaseModel):
    """Single point in a time series."""

    timestamp: datetime
    value: float
    metadata: dict[str, Any] = Field(default_factory=dict)


class TimeSeries(BaseModel):
    """Time series data."""

    series_id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    points: list[TimeSeriesPoint] = Field(default_factory=list)
    frequency: str = "daily"  # hourly, daily, weekly, monthly
    created_at: datetime = Field(default_factory=datetime.utcnow)

    def get_values(self) -> list[float]:
        """Get values as list."""
        return [p.value for p in sorted(self.points, key=lambda x: x.timestamp)]

    def get_latest(self, n: int = 1) -> list[TimeSeriesPoint]:
        """Get latest n points."""
        sorted_points = sorted(self.points, key=lambda x: x.timestamp, reverse=True)
        return sorted_points[:n]


class Prediction(BaseModel):
    """A single prediction."""

    prediction_id: str = Field(default_factory=lambda: str(uuid4()))
    prediction_type: PredictionType
    target_date: datetime
    predicted_value: float
    confidence_interval_lower: float = 0.0
    confidence_interval_upper: float = 0.0
    confidence_level: ConfidenceLevel = ConfidenceLevel.MEDIUM
    confidence_score: float = 0.0  # 0-100
    model_used: ModelType = ModelType.ENSEMBLE
    features_used: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: dict[str, Any] = Field(default_factory=dict)


class Forecast(BaseModel):
    """Multi-period forecast."""

    forecast_id: str = Field(default_factory=lambda: str(uuid4()))
    prediction_type: PredictionType
    predictions: list[Prediction] = Field(default_factory=list)
    horizon_days: int = 30
    model_used: ModelType = ModelType.ENSEMBLE
    accuracy_metrics: dict[str, float] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class TrendAnalysis(BaseModel):
    """Trend analysis result."""

    analysis_id: str = Field(default_factory=lambda: str(uuid4()))
    series_name: str
    direction: TrendDirection
    slope: float = 0.0
    strength: float = 0.0  # 0-100
    change_percent: float = 0.0
    period_start: datetime = Field(default_factory=datetime.utcnow)
    period_end: datetime = Field(default_factory=datetime.utcnow)
    seasonality_detected: bool = False
    seasonality_period: str = ""
    insights: list[str] = Field(default_factory=list)


class Anomaly(BaseModel):
    """Detected anomaly."""

    anomaly_id: str = Field(default_factory=lambda: str(uuid4()))
    anomaly_type: AnomalyType
    timestamp: datetime
    actual_value: float
    expected_value: float
    deviation: float = 0.0
    deviation_percent: float = 0.0
    severity: str = "medium"
    context: dict[str, Any] = Field(default_factory=dict)
    is_confirmed: bool = False
    root_cause: str = ""


class Recommendation(BaseModel):
    """Predictive recommendation."""

    recommendation_id: str = Field(default_factory=lambda: str(uuid4()))
    title: str
    description: str
    category: str = ""
    priority: str = "medium"
    impact_score: float = 0.0  # 0-100
    confidence_score: float = 0.0  # 0-100
    action_items: list[str] = Field(default_factory=list)
    supporting_data: dict[str, Any] = Field(default_factory=dict)
    expires_at: datetime | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class PredictionModel(BaseModel):
    """Trained prediction model."""

    model_id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    model_type: ModelType
    prediction_type: PredictionType
    parameters: dict[str, Any] = Field(default_factory=dict)
    accuracy: float = 0.0
    mape: float = 0.0  # Mean Absolute Percentage Error
    rmse: float = 0.0  # Root Mean Square Error
    training_samples: int = 0
    last_trained: datetime = Field(default_factory=datetime.utcnow)
    is_active: bool = True


# =============================================================================
# Statistical Helpers
# =============================================================================


def calculate_moving_average(values: list[float], window: int = 7) -> list[float]:
    """Calculate simple moving average."""
    if len(values) < window:
        return values

    result = []
    for i in range(len(values)):
        if i < window - 1:
            result.append(sum(values[: i + 1]) / (i + 1))
        else:
            result.append(sum(values[i - window + 1 : i + 1]) / window)
    return result


def calculate_exponential_smoothing(
    values: list[float],
    alpha: float = 0.3,
) -> list[float]:
    """Calculate exponential smoothing."""
    if not values:
        return []

    result = [values[0]]
    for i in range(1, len(values)):
        smoothed = alpha * values[i] + (1 - alpha) * result[-1]
        result.append(smoothed)
    return result


def calculate_linear_regression(
    x: list[float],
    y: list[float],
) -> tuple[float, float]:
    """Calculate linear regression coefficients (slope, intercept)."""
    n = len(x)
    if n < 2:
        return 0.0, y[0] if y else 0.0

    sum_x = sum(x)
    sum_y = sum(y)
    sum_xy = sum(xi * yi for xi, yi in zip(x, y, strict=False))
    sum_x2 = sum(xi * xi for xi in x)

    denominator = n * sum_x2 - sum_x * sum_x
    if abs(denominator) < 1e-10:
        return 0.0, sum_y / n

    slope = (n * sum_xy - sum_x * sum_y) / denominator
    intercept = (sum_y - slope * sum_x) / n

    return slope, intercept


def detect_seasonality(values: list[float], max_period: int = 30) -> tuple[bool, int]:
    """Detect seasonality in time series."""
    if len(values) < max_period * 2:
        return False, 0

    best_correlation = 0.0
    best_period = 0

    for period in range(7, min(max_period, len(values) // 2)):
        # Calculate autocorrelation at this lag
        n = len(values) - period
        if n < period:
            continue

        mean = statistics.mean(values)
        variance = statistics.variance(values) if len(values) > 1 else 1.0

        if variance < 1e-10:
            continue

        correlation = sum((values[i] - mean) * (values[i + period] - mean) for i in range(n)) / (
            n * variance
        )

        if correlation > best_correlation:
            best_correlation = correlation
            best_period = period

    # Threshold for detecting seasonality
    if best_correlation > 0.5:
        return True, best_period

    return False, 0


# =============================================================================
# Forecasting Engine
# =============================================================================


@dataclass
class ForecastingEngine:
    """Core forecasting engine."""

    models: dict[str, PredictionModel] = field(default_factory=dict)
    time_series: dict[str, TimeSeries] = field(default_factory=dict)

    def add_time_series(self, series: TimeSeries) -> None:
        """Add time series data."""
        self.time_series[series.series_id] = series

    def forecast(
        self,
        series_id: str,
        horizon: int = 30,
        model_type: ModelType = ModelType.ENSEMBLE,
    ) -> Forecast:
        """Generate forecast for time series."""
        if series_id not in self.time_series:
            raise ValueError(f"Time series not found: {series_id}")

        series = self.time_series[series_id]
        values = series.get_values()

        if len(values) < 7:
            raise ValueError("Insufficient data for forecasting (need at least 7 points)")

        predictions = []
        base_date = (
            series.get_latest(1)[0].timestamp if series.points else datetime.now(UTC)
        )

        # Generate predictions based on model type
        if model_type == ModelType.MOVING_AVERAGE:
            predictions = self._forecast_moving_average(values, base_date, horizon)
        elif model_type == ModelType.EXPONENTIAL_SMOOTHING:
            predictions = self._forecast_exponential_smoothing(values, base_date, horizon)
        elif model_type == ModelType.LINEAR_REGRESSION:
            predictions = self._forecast_linear_regression(values, base_date, horizon)
        else:  # ENSEMBLE
            predictions = self._forecast_ensemble(values, base_date, horizon)

        # Calculate accuracy metrics
        accuracy_metrics = self._calculate_accuracy_metrics(values)

        return Forecast(
            prediction_type=PredictionType.TICKET_VOLUME,
            predictions=predictions,
            horizon_days=horizon,
            model_used=model_type,
            accuracy_metrics=accuracy_metrics,
        )

    def _forecast_moving_average(
        self,
        values: list[float],
        base_date: datetime,
        horizon: int,
    ) -> list[Prediction]:
        """Forecast using moving average."""
        window = min(7, len(values))
        ma = calculate_moving_average(values, window)
        last_ma = ma[-1] if ma else values[-1]

        std_dev = statistics.stdev(values[-window:]) if len(values) >= window else 0

        predictions = []
        for i in range(horizon):
            target_date = base_date + timedelta(days=i + 1)
            predictions.append(
                Prediction(
                    prediction_type=PredictionType.TICKET_VOLUME,
                    target_date=target_date,
                    predicted_value=last_ma,
                    confidence_interval_lower=last_ma - 1.96 * std_dev,
                    confidence_interval_upper=last_ma + 1.96 * std_dev,
                    confidence_level=ConfidenceLevel.MEDIUM,
                    confidence_score=70.0,
                    model_used=ModelType.MOVING_AVERAGE,
                )
            )

        return predictions

    def _forecast_exponential_smoothing(
        self,
        values: list[float],
        base_date: datetime,
        horizon: int,
    ) -> list[Prediction]:
        """Forecast using exponential smoothing."""
        smoothed = calculate_exponential_smoothing(values, alpha=0.3)
        last_smoothed = smoothed[-1] if smoothed else values[-1]

        # Calculate trend
        if len(smoothed) >= 2:
            trend = smoothed[-1] - smoothed[-2]
        else:
            trend = 0

        std_dev = statistics.stdev(values[-14:]) if len(values) >= 14 else 0

        predictions = []
        for i in range(horizon):
            target_date = base_date + timedelta(days=i + 1)
            predicted = last_smoothed + trend * (i + 1)

            # Confidence decreases with horizon
            confidence = max(50.0, 85.0 - i * 1.5)

            predictions.append(
                Prediction(
                    prediction_type=PredictionType.TICKET_VOLUME,
                    target_date=target_date,
                    predicted_value=predicted,
                    confidence_interval_lower=predicted - 1.96 * std_dev * (1 + i * 0.1),
                    confidence_interval_upper=predicted + 1.96 * std_dev * (1 + i * 0.1),
                    confidence_level=self._score_to_level(confidence),
                    confidence_score=confidence,
                    model_used=ModelType.EXPONENTIAL_SMOOTHING,
                )
            )

        return predictions

    def _forecast_linear_regression(
        self,
        values: list[float],
        base_date: datetime,
        horizon: int,
    ) -> list[Prediction]:
        """Forecast using linear regression."""
        x = list(range(len(values)))
        slope, intercept = calculate_linear_regression(x, values)

        # Calculate residuals for confidence interval
        predicted_historical = [slope * xi + intercept for xi in x]
        residuals = [actual - pred for actual, pred in zip(values, predicted_historical, strict=False)]
        std_residual = statistics.stdev(residuals) if len(residuals) > 1 else 0

        predictions = []
        for i in range(horizon):
            target_date = base_date + timedelta(days=i + 1)
            xi = len(values) + i
            predicted = slope * xi + intercept

            # Confidence decreases with extrapolation distance
            confidence = max(40.0, 80.0 - i * 2.0)

            predictions.append(
                Prediction(
                    prediction_type=PredictionType.TICKET_VOLUME,
                    target_date=target_date,
                    predicted_value=predicted,
                    confidence_interval_lower=predicted - 1.96 * std_residual * (1 + i * 0.05),
                    confidence_interval_upper=predicted + 1.96 * std_residual * (1 + i * 0.05),
                    confidence_level=self._score_to_level(confidence),
                    confidence_score=confidence,
                    model_used=ModelType.LINEAR_REGRESSION,
                )
            )

        return predictions

    def _forecast_ensemble(
        self,
        values: list[float],
        base_date: datetime,
        horizon: int,
    ) -> list[Prediction]:
        """Ensemble forecast combining multiple models."""
        ma_preds = self._forecast_moving_average(values, base_date, horizon)
        es_preds = self._forecast_exponential_smoothing(values, base_date, horizon)
        lr_preds = self._forecast_linear_regression(values, base_date, horizon)

        # Weighted average (exponential smoothing gets higher weight)
        weights = [0.25, 0.45, 0.30]  # MA, ES, LR

        predictions = []
        for i in range(horizon):
            target_date = base_date + timedelta(days=i + 1)

            predicted = (
                weights[0] * ma_preds[i].predicted_value
                + weights[1] * es_preds[i].predicted_value
                + weights[2] * lr_preds[i].predicted_value
            )

            ci_lower = (
                weights[0] * ma_preds[i].confidence_interval_lower
                + weights[1] * es_preds[i].confidence_interval_lower
                + weights[2] * lr_preds[i].confidence_interval_lower
            )

            ci_upper = (
                weights[0] * ma_preds[i].confidence_interval_upper
                + weights[1] * es_preds[i].confidence_interval_upper
                + weights[2] * lr_preds[i].confidence_interval_upper
            )

            confidence = (
                weights[0] * ma_preds[i].confidence_score
                + weights[1] * es_preds[i].confidence_score
                + weights[2] * lr_preds[i].confidence_score
            )

            predictions.append(
                Prediction(
                    prediction_type=PredictionType.TICKET_VOLUME,
                    target_date=target_date,
                    predicted_value=predicted,
                    confidence_interval_lower=ci_lower,
                    confidence_interval_upper=ci_upper,
                    confidence_level=self._score_to_level(confidence),
                    confidence_score=confidence,
                    model_used=ModelType.ENSEMBLE,
                )
            )

        return predictions

    def _score_to_level(self, score: float) -> ConfidenceLevel:
        """Convert confidence score to level."""
        if score >= 85:
            return ConfidenceLevel.VERY_HIGH
        elif score >= 70:
            return ConfidenceLevel.HIGH
        elif score >= 55:
            return ConfidenceLevel.MEDIUM
        elif score >= 40:
            return ConfidenceLevel.LOW
        return ConfidenceLevel.VERY_LOW

    def _calculate_accuracy_metrics(self, values: list[float]) -> dict[str, float]:
        """Calculate model accuracy metrics using holdout validation."""
        if len(values) < 14:
            return {"mape": 0.0, "rmse": 0.0, "mae": 0.0}

        # Use last 7 days as test set
        train = values[:-7]
        test = values[-7:]

        # Simple forecast using exponential smoothing
        smoothed = calculate_exponential_smoothing(train)
        forecast_value = smoothed[-1] if smoothed else train[-1]

        # Calculate errors
        errors = [abs(actual - forecast_value) for actual in test]
        percent_errors = [
            abs((actual - forecast_value) / actual) * 100 for actual in test if actual != 0
        ]

        mae = statistics.mean(errors)
        mape = statistics.mean(percent_errors) if percent_errors else 0
        rmse = math.sqrt(statistics.mean([e * e for e in errors]))

        return {"mape": mape, "rmse": rmse, "mae": mae}


# =============================================================================
# Trend Analyzer
# =============================================================================


@dataclass
class TrendAnalyzer:
    """Analyzes trends in time series data."""

    def analyze(self, series: TimeSeries, period_days: int = 30) -> TrendAnalysis:
        """Analyze trend in time series."""
        values = series.get_values()

        if len(values) < 7:
            return TrendAnalysis(
                series_name=series.name,
                direction=TrendDirection.STABLE,
                insights=["Insufficient data for trend analysis"],
            )

        # Use recent period
        recent_values = values[-min(period_days, len(values)) :]

        # Calculate trend direction and strength
        x = list(range(len(recent_values)))
        slope, _ = calculate_linear_regression(x, recent_values)

        # Normalize slope relative to mean
        mean_value = statistics.mean(recent_values)
        if mean_value != 0:
            normalized_slope = slope / mean_value * 100
        else:
            normalized_slope = 0

        # Determine direction
        if normalized_slope > 2:
            direction = TrendDirection.INCREASING
        elif normalized_slope < -2:
            direction = TrendDirection.DECREASING
        else:
            direction = TrendDirection.STABLE

        # Check for volatility
        std_dev = statistics.stdev(recent_values) if len(recent_values) > 1 else 0
        cv = (std_dev / mean_value * 100) if mean_value != 0 else 0
        if cv > 30:
            direction = TrendDirection.VOLATILE

        # Calculate change percent
        if recent_values[0] != 0:
            change_percent = ((recent_values[-1] - recent_values[0]) / recent_values[0]) * 100
        else:
            change_percent = 0

        # Detect seasonality
        has_seasonality, season_period = detect_seasonality(values)

        # Generate insights
        insights = self._generate_insights(
            direction, change_percent, cv, has_seasonality, season_period
        )

        points = series.get_latest(period_days)
        period_start = points[-1].timestamp if points else datetime.now(UTC)
        period_end = points[0].timestamp if points else datetime.now(UTC)

        return TrendAnalysis(
            series_name=series.name,
            direction=direction,
            slope=slope,
            strength=min(100, abs(normalized_slope) * 5),
            change_percent=change_percent,
            period_start=period_start,
            period_end=period_end,
            seasonality_detected=has_seasonality,
            seasonality_period=f"{season_period} days" if has_seasonality else "",
            insights=insights,
        )

    def _generate_insights(
        self,
        direction: TrendDirection,
        change_percent: float,
        cv: float,
        has_seasonality: bool,
        season_period: int,
    ) -> list[str]:
        """Generate human-readable insights."""
        insights = []

        if direction == TrendDirection.INCREASING:
            insights.append(f"Values are increasing by {abs(change_percent):.1f}% over the period")
            if change_percent > 20:
                insights.append("Consider scaling resources to handle increased demand")
        elif direction == TrendDirection.DECREASING:
            insights.append(f"Values are decreasing by {abs(change_percent):.1f}% over the period")
        elif direction == TrendDirection.VOLATILE:
            insights.append(f"High volatility detected (CV: {cv:.1f}%)")
            insights.append("Consider investigating root causes of instability")
        else:
            insights.append("Values are relatively stable")

        if has_seasonality:
            insights.append(f"Seasonal pattern detected with {season_period}-day cycle")
            insights.append("Use seasonality-aware forecasting for better predictions")

        return insights


# =============================================================================
# Anomaly Detector
# =============================================================================


@dataclass
class AnomalyDetector:
    """Detects anomalies in time series data."""

    sensitivity: float = 2.0  # Standard deviations for threshold

    def detect(self, series: TimeSeries) -> list[Anomaly]:
        """Detect anomalies in time series."""
        values = series.get_values()

        if len(values) < 14:
            return []

        anomalies = []

        # Calculate baseline statistics
        mean = statistics.mean(values)
        std_dev = statistics.stdev(values)

        # Use exponential smoothing for expected values
        smoothed = calculate_exponential_smoothing(values)

        for i, point in enumerate(series.points):
            expected = smoothed[i] if i < len(smoothed) else mean
            actual = point.value
            deviation = abs(actual - expected)
            deviation_percent = (deviation / expected * 100) if expected != 0 else 0

            # Check if anomaly
            threshold = self.sensitivity * std_dev

            if deviation > threshold:
                anomaly_type = AnomalyType.SPIKE if actual > expected else AnomalyType.DROP

                severity = "low"
                if deviation > 3 * std_dev:
                    severity = "critical"
                elif deviation > 2.5 * std_dev:
                    severity = "high"
                elif deviation > 2 * std_dev:
                    severity = "medium"

                anomalies.append(
                    Anomaly(
                        anomaly_type=anomaly_type,
                        timestamp=point.timestamp,
                        actual_value=actual,
                        expected_value=expected,
                        deviation=deviation,
                        deviation_percent=deviation_percent,
                        severity=severity,
                    )
                )

        return anomalies

    def detect_trend_change(self, series: TimeSeries, window: int = 7) -> list[Anomaly]:
        """Detect trend change points."""
        values = series.get_values()

        if len(values) < window * 3:
            return []

        anomalies = []

        for i in range(window, len(values) - window):
            # Calculate slopes before and after
            before_x = list(range(window))
            before_y = values[i - window : i]
            before_slope, _ = calculate_linear_regression(before_x, before_y)

            after_x = list(range(window))
            after_y = values[i : i + window]
            after_slope, _ = calculate_linear_regression(after_x, after_y)

            # Significant trend change
            slope_change = after_slope - before_slope
            mean_value = statistics.mean(values[i - window : i + window])

            if mean_value != 0:
                normalized_change = abs(slope_change / mean_value * 100)

                if normalized_change > 10:  # 10% change threshold
                    point = series.points[i] if i < len(series.points) else None
                    if point:
                        anomalies.append(
                            Anomaly(
                                anomaly_type=AnomalyType.TREND_CHANGE,
                                timestamp=point.timestamp,
                                actual_value=point.value,
                                expected_value=before_slope * window + values[i - 1],
                                deviation=abs(slope_change),
                                severity="medium",
                                context={
                                    "before_slope": before_slope,
                                    "after_slope": after_slope,
                                },
                            )
                        )

        return anomalies


# =============================================================================
# Recommendation Engine
# =============================================================================


@dataclass
class RecommendationEngine:
    """Generates predictive recommendations."""

    rules: list[Callable[[dict[str, Any]], Recommendation | None]] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Register default rules."""
        self.rules = [
            self._rule_high_volume,
            self._rule_declining_velocity,
            self._rule_anomaly_detected,
            self._rule_seasonality,
            self._rule_resource_scaling,
        ]

    def generate(self, context: dict[str, Any]) -> list[Recommendation]:
        """Generate recommendations based on context."""
        recommendations = []

        for rule in self.rules:
            rec = rule(context)
            if rec:
                recommendations.append(rec)

        # Sort by impact score
        return sorted(recommendations, key=lambda r: r.impact_score, reverse=True)

    def _rule_high_volume(self, context: dict[str, Any]) -> Recommendation | None:
        """Rule: High volume predicted."""
        forecast = context.get("forecast")
        if not forecast or not forecast.predictions:
            return None

        avg_predicted = statistics.mean([p.predicted_value for p in forecast.predictions[:7]])
        baseline = context.get("baseline_volume", 100)

        if avg_predicted > baseline * 1.3:  # 30% increase
            return Recommendation(
                title="High Volume Predicted",
                description=f"Ticket volume is predicted to increase by {((avg_predicted / baseline) - 1) * 100:.0f}%",
                category="capacity",
                priority="high",
                impact_score=85,
                confidence_score=75,
                action_items=[
                    "Review team capacity and availability",
                    "Consider postponing non-critical work",
                    "Prepare communication for stakeholders",
                ],
                supporting_data={"predicted_volume": avg_predicted, "baseline": baseline},
            )

        return None

    def _rule_declining_velocity(self, context: dict[str, Any]) -> Recommendation | None:
        """Rule: Declining sprint velocity."""
        trend = context.get("velocity_trend")
        if not trend:
            return None

        if trend.direction == TrendDirection.DECREASING and trend.change_percent < -15:
            return Recommendation(
                title="Sprint Velocity Declining",
                description=f"Team velocity has declined by {abs(trend.change_percent):.0f}%",
                category="productivity",
                priority="medium",
                impact_score=70,
                confidence_score=80,
                action_items=[
                    "Schedule retrospective to identify blockers",
                    "Review work distribution across team",
                    "Check for technical debt accumulation",
                ],
            )

        return None

    def _rule_anomaly_detected(self, context: dict[str, Any]) -> Recommendation | None:
        """Rule: Anomaly requires attention."""
        anomalies = context.get("anomalies", [])
        critical = [a for a in anomalies if a.severity == "critical"]

        if critical:
            return Recommendation(
                title="Critical Anomaly Detected",
                description=f"{len(critical)} critical anomalies detected requiring immediate attention",
                category="monitoring",
                priority="critical",
                impact_score=95,
                confidence_score=90,
                action_items=[
                    "Investigate root cause immediately",
                    "Check system health and logs",
                    "Prepare incident response if needed",
                ],
            )

        return None

    def _rule_seasonality(self, context: dict[str, Any]) -> Recommendation | None:
        """Rule: Leverage seasonality for planning."""
        trend = context.get("trend")
        if not trend or not trend.seasonality_detected:
            return None

        return Recommendation(
            title="Seasonal Pattern Detected",
            description=f"A {trend.seasonality_period} seasonal pattern has been detected",
            category="planning",
            priority="low",
            impact_score=50,
            confidence_score=70,
            action_items=[
                "Align sprint planning with seasonal patterns",
                "Pre-allocate resources for predicted peak periods",
                "Update forecasting models to account for seasonality",
            ],
        )

    def _rule_resource_scaling(self, context: dict[str, Any]) -> Recommendation | None:
        """Rule: Resource scaling needed."""
        utilization = context.get("resource_utilization", 0)

        if utilization > 85:
            return Recommendation(
                title="Resource Scaling Recommended",
                description=f"Resource utilization is at {utilization}%",
                category="infrastructure",
                priority="high",
                impact_score=80,
                confidence_score=85,
                action_items=[
                    "Review current resource allocation",
                    "Plan horizontal scaling if sustained",
                    "Optimize resource-intensive operations",
                ],
            )

        return None


# =============================================================================
# Global Instances
# =============================================================================


forecasting_engine = ForecastingEngine()
trend_analyzer = TrendAnalyzer()
anomaly_detector = AnomalyDetector()
recommendation_engine = RecommendationEngine()


__all__ = [
    # Enums
    "PredictionType",
    "TrendDirection",
    "AnomalyType",
    "ConfidenceLevel",
    "ModelType",
    # Models
    "TimeSeriesPoint",
    "TimeSeries",
    "Prediction",
    "Forecast",
    "TrendAnalysis",
    "Anomaly",
    "Recommendation",
    "PredictionModel",
    # Engines
    "ForecastingEngine",
    "TrendAnalyzer",
    "AnomalyDetector",
    "RecommendationEngine",
    # Helpers
    "calculate_moving_average",
    "calculate_exponential_smoothing",
    "calculate_linear_regression",
    "detect_seasonality",
    # Global instances
    "forecasting_engine",
    "trend_analyzer",
    "anomaly_detector",
    "recommendation_engine",
]
