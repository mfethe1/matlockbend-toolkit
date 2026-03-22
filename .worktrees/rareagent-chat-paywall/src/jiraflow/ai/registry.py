"""
AI Model Registry for versioning and deployment management.
"""

from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import uuid4

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class ModelStatus(str, Enum):
    """Model deployment status."""

    DRAFT = "draft"
    STAGING = "staging"
    PRODUCTION = "production"
    DEPRECATED = "deprecated"
    ARCHIVED = "archived"


class ModelType(str, Enum):
    """Types of AI models."""

    TRIAGE = "triage"
    CLASSIFICATION = "classification"
    SCORING = "scoring"
    EMBEDDING = "embedding"
    GENERATION = "generation"
    CUSTOM = "custom"


class ModelMetrics(BaseModel):
    """Performance metrics for a model."""

    accuracy: float | None = None
    precision: float | None = None
    recall: float | None = None
    f1_score: float | None = None
    latency_p50_ms: float | None = None
    latency_p99_ms: float | None = None
    throughput_rps: float | None = None
    error_rate: float | None = None
    custom_metrics: dict[str, float] = Field(default_factory=dict)


class ModelVersion(BaseModel):
    """A specific version of a model."""

    version_id: str = Field(default_factory=lambda: uuid4().hex[:8])
    version: str  # Semantic version: 1.0.0
    status: ModelStatus = ModelStatus.DRAFT

    # Model details
    description: str = ""
    model_path: str | None = None  # Path to model artifacts
    config: dict[str, Any] = Field(default_factory=dict)

    # Performance
    metrics: ModelMetrics = Field(default_factory=ModelMetrics)
    benchmark_results: dict[str, Any] = Field(default_factory=dict)

    # Traffic allocation for A/B testing
    traffic_percentage: int = 0  # 0-100

    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    deployed_at: datetime | None = None
    deprecated_at: datetime | None = None

    # Metadata
    created_by: str | None = None
    tags: list[str] = Field(default_factory=list)
    changelog: str = ""


class ModelDefinition(BaseModel):
    """
    Definition of an AI model with multiple versions.

    Supports:
    - Multiple versions
    - A/B testing between versions
    - Gradual rollout
    - Automatic rollback
    """

    model_id: str = Field(default_factory=lambda: uuid4().hex)
    name: str
    model_type: ModelType
    description: str = ""

    # Versions
    versions: list[ModelVersion] = Field(default_factory=list)
    active_version_id: str | None = None
    canary_version_id: str | None = None

    # Configuration
    default_config: dict[str, Any] = Field(default_factory=dict)
    input_schema: dict[str, Any] = Field(default_factory=dict)
    output_schema: dict[str, Any] = Field(default_factory=dict)

    # Ownership
    owner: str | None = None
    team: str | None = None

    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    def get_version(self, version_id: str) -> ModelVersion | None:
        """Get a specific version."""
        return next((v for v in self.versions if v.version_id == version_id), None)

    def get_active_version(self) -> ModelVersion | None:
        """Get the active production version."""
        if self.active_version_id:
            return self.get_version(self.active_version_id)
        return None


class ModelRegistry:
    """
    AI Model Registry for managing model lifecycle.

    Features:
    - Model versioning
    - A/B testing
    - Gradual rollout
    - Performance monitoring
    - Automatic rollback
    """

    def __init__(self):
        self._models: dict[str, ModelDefinition] = {}
        self._model_instances: dict[str, Any] = {}  # Loaded model instances
        self._metrics_history: dict[str, list[ModelMetrics]] = {}
        self._rollback_thresholds: dict[str, dict[str, float]] = {}

    async def register_model(
        self,
        name: str,
        model_type: ModelType,
        description: str = "",
        **kwargs,
    ) -> ModelDefinition:
        """Register a new model."""
        model = ModelDefinition(
            name=name,
            model_type=model_type,
            description=description,
            **kwargs,
        )
        self._models[model.model_id] = model

        logger.info(
            "model_registered",
            model_id=model.model_id,
            name=name,
            model_type=model_type.value,
        )

        return model

    async def add_version(
        self,
        model_id: str,
        version: str,
        description: str = "",
        config: dict[str, Any] | None = None,
        **kwargs,
    ) -> ModelVersion:
        """Add a new version to a model."""
        model = self._models.get(model_id)
        if not model:
            raise ValueError(f"Model not found: {model_id}")

        # Check version doesn't exist
        existing = [v for v in model.versions if v.version == version]
        if existing:
            raise ValueError(f"Version {version} already exists")

        model_version = ModelVersion(
            version=version,
            description=description,
            config=config or {},
            **kwargs,
        )
        model.versions.append(model_version)
        model.updated_at = datetime.now(UTC)

        logger.info(
            "model_version_added",
            model_id=model_id,
            version=version,
            version_id=model_version.version_id,
        )

        return model_version

    async def promote_version(
        self,
        model_id: str,
        version_id: str,
        target_status: ModelStatus,
    ) -> ModelVersion:
        """Promote a version to a new status."""
        model = self._models.get(model_id)
        if not model:
            raise ValueError(f"Model not found: {model_id}")

        version = model.get_version(version_id)
        if not version:
            raise ValueError(f"Version not found: {version_id}")

        old_status = version.status
        version.status = target_status

        if target_status == ModelStatus.PRODUCTION:
            # Demote current production version
            if model.active_version_id and model.active_version_id != version_id:
                old_version = model.get_version(model.active_version_id)
                if old_version:
                    old_version.status = ModelStatus.DEPRECATED
                    old_version.deprecated_at = datetime.now(UTC)

            model.active_version_id = version_id
            version.deployed_at = datetime.now(UTC)
            version.traffic_percentage = 100

        logger.info(
            "model_version_promoted",
            model_id=model_id,
            version_id=version_id,
            from_status=old_status.value,
            to_status=target_status.value,
        )

        return version

    async def set_canary(
        self,
        model_id: str,
        version_id: str,
        traffic_percentage: int = 10,
    ) -> None:
        """Set a canary version for gradual rollout."""
        model = self._models.get(model_id)
        if not model:
            raise ValueError(f"Model not found: {model_id}")

        version = model.get_version(version_id)
        if not version:
            raise ValueError(f"Version not found: {version_id}")

        version.status = ModelStatus.STAGING
        version.traffic_percentage = traffic_percentage
        model.canary_version_id = version_id

        # Adjust active version traffic
        if model.active_version_id:
            active = model.get_version(model.active_version_id)
            if active:
                active.traffic_percentage = 100 - traffic_percentage

        logger.info(
            "canary_deployed",
            model_id=model_id,
            version_id=version_id,
            traffic_percentage=traffic_percentage,
        )

    async def rollback(
        self,
        model_id: str,
        reason: str = "",
    ) -> ModelVersion | None:
        """Rollback to the previous production version."""
        model = self._models.get(model_id)
        if not model:
            raise ValueError(f"Model not found: {model_id}")

        # Find previous production version
        production_versions = [
            v
            for v in model.versions
            if v.status in [ModelStatus.PRODUCTION, ModelStatus.DEPRECATED]
            and v.version_id != model.active_version_id
        ]

        if not production_versions:
            logger.warning("no_rollback_version", model_id=model_id)
            return None

        # Sort by deployed_at descending
        production_versions.sort(
            key=lambda v: v.deployed_at or datetime.min,
            reverse=True,
        )
        rollback_version = production_versions[0]

        # Perform rollback
        if model.active_version_id:
            current = model.get_version(model.active_version_id)
            if current:
                current.status = ModelStatus.DEPRECATED
                current.traffic_percentage = 0

        rollback_version.status = ModelStatus.PRODUCTION
        rollback_version.traffic_percentage = 100
        model.active_version_id = rollback_version.version_id
        model.canary_version_id = None

        logger.warning(
            "model_rollback",
            model_id=model_id,
            rolled_back_to=rollback_version.version_id,
            reason=reason,
        )

        return rollback_version

    async def get_model_for_inference(
        self,
        model_id: str,
        context: dict[str, Any] | None = None,
    ) -> tuple[ModelVersion, dict[str, Any]]:
        """
        Get the appropriate model version for inference.

        Handles A/B testing and canary routing.
        """
        import random

        model = self._models.get(model_id)
        if not model:
            raise ValueError(f"Model not found: {model_id}")

        # Check for canary
        if model.canary_version_id:
            canary = model.get_version(model.canary_version_id)
            active = model.get_active_version()

            if canary and active:
                # Route based on traffic percentage
                if random.randint(1, 100) <= canary.traffic_percentage:
                    return canary, canary.config
                return active, active.config

        # Return active version
        active = model.get_active_version()
        if not active:
            raise ValueError(f"No active version for model: {model_id}")

        return active, active.config

    async def record_metrics(
        self,
        model_id: str,
        version_id: str,
        metrics: ModelMetrics,
    ) -> None:
        """Record performance metrics for a version."""
        model = self._models.get(model_id)
        if not model:
            return

        version = model.get_version(version_id)
        if not version:
            return

        version.metrics = metrics

        # Store history
        key = f"{model_id}:{version_id}"
        if key not in self._metrics_history:
            self._metrics_history[key] = []
        self._metrics_history[key].append(metrics)

        # Check rollback thresholds
        await self._check_rollback_thresholds(model_id, version_id, metrics)

    async def _check_rollback_thresholds(
        self,
        model_id: str,
        version_id: str,
        metrics: ModelMetrics,
    ) -> None:
        """Check if metrics exceed rollback thresholds."""
        thresholds = self._rollback_thresholds.get(model_id, {})

        if not thresholds:
            return

        should_rollback = False
        reasons = []

        if "error_rate" in thresholds and metrics.error_rate:
            if metrics.error_rate > thresholds["error_rate"]:
                should_rollback = True
                reasons.append(f"error_rate {metrics.error_rate} > {thresholds['error_rate']}")

        if "latency_p99_ms" in thresholds and metrics.latency_p99_ms:
            if metrics.latency_p99_ms > thresholds["latency_p99_ms"]:
                should_rollback = True
                reasons.append(
                    f"latency_p99 {metrics.latency_p99_ms}ms > {thresholds['latency_p99_ms']}ms"
                )

        if should_rollback:
            model = self._models.get(model_id)
            if model and model.active_version_id == version_id:
                await self.rollback(model_id, reason="; ".join(reasons))

    async def set_rollback_thresholds(
        self,
        model_id: str,
        thresholds: dict[str, float],
    ) -> None:
        """Set automatic rollback thresholds for a model."""
        self._rollback_thresholds[model_id] = thresholds

        logger.info(
            "rollback_thresholds_set",
            model_id=model_id,
            thresholds=thresholds,
        )

    async def list_models(
        self,
        model_type: ModelType | None = None,
    ) -> list[ModelDefinition]:
        """List all registered models."""
        models = list(self._models.values())

        if model_type:
            models = [m for m in models if m.model_type == model_type]

        return models

    async def get_model(self, model_id: str) -> ModelDefinition | None:
        """Get a model by ID."""
        return self._models.get(model_id)

    async def compare_versions(
        self,
        model_id: str,
        version_ids: list[str],
    ) -> dict[str, Any]:
        """Compare metrics across versions."""
        model = self._models.get(model_id)
        if not model:
            raise ValueError(f"Model not found: {model_id}")

        comparison = {}
        for version_id in version_ids:
            version = model.get_version(version_id)
            if version:
                comparison[version_id] = {
                    "version": version.version,
                    "status": version.status.value,
                    "metrics": version.metrics.model_dump() if version.metrics else {},
                }

        return comparison


# Global model registry
model_registry = ModelRegistry()
