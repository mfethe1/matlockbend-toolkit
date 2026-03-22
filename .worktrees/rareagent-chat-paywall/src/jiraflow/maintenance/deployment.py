"""
Deployment Automation System.

Provides tools for automated deployments:
- Deployment pipelines and stages
- Environment management
- Rollback capabilities
- Blue-green and canary deployments
- Health checks and validation
- Deployment notifications
"""

import asyncio
import hashlib
from collections import defaultdict
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any


class DeploymentStrategy(Enum):
    """Deployment strategies."""

    ROLLING = "rolling"
    BLUE_GREEN = "blue_green"
    CANARY = "canary"
    RECREATE = "recreate"
    A_B_TESTING = "a_b_testing"


class DeploymentStatus(Enum):
    """Deployment status."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"
    CANCELLED = "cancelled"


class StageStatus(Enum):
    """Pipeline stage status."""

    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    SKIPPED = "skipped"


class EnvironmentType(Enum):
    """Environment types."""

    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    PREVIEW = "preview"


class HealthCheckType(Enum):
    """Health check types."""

    HTTP = "http"
    TCP = "tcp"
    COMMAND = "command"
    GRPC = "grpc"


class NotificationType(Enum):
    """Notification types for deployments."""

    STARTED = "started"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"
    APPROVAL_REQUIRED = "approval_required"


@dataclass
class HealthCheck:
    """Health check configuration."""

    check_type: HealthCheckType
    endpoint: str
    interval_seconds: int = 30
    timeout_seconds: int = 10
    success_threshold: int = 1
    failure_threshold: int = 3
    expected_status: int = 200
    expected_body: str | None = None


@dataclass
class HealthCheckResult:
    """Result of a health check."""

    healthy: bool
    latency_ms: float
    status_code: int | None = None
    message: str = ""
    checked_at: datetime = field(default_factory=datetime.now)


@dataclass
class Environment:
    """Deployment environment configuration."""

    name: str
    env_type: EnvironmentType
    url: str
    variables: dict[str, str] = field(default_factory=dict)
    secrets: list[str] = field(default_factory=list)
    health_checks: list[HealthCheck] = field(default_factory=list)
    requires_approval: bool = False
    approvers: list[str] = field(default_factory=list)
    protected: bool = False
    auto_deploy_branch: str | None = None


@dataclass
class Artifact:
    """Deployment artifact."""

    artifact_id: str
    name: str
    version: str
    artifact_type: str  # docker, binary, archive, etc.
    location: str  # URL or path
    checksum: str
    size_bytes: int
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class StageStep:
    """A step within a pipeline stage."""

    step_id: str
    name: str
    command: str
    timeout_seconds: int = 600
    continue_on_error: bool = False
    environment_vars: dict[str, str] = field(default_factory=dict)
    condition: str | None = None  # Expression to evaluate


@dataclass
class PipelineStage:
    """A stage in the deployment pipeline."""

    stage_id: str
    name: str
    steps: list[StageStep] = field(default_factory=list)
    status: StageStatus = StageStatus.PENDING
    depends_on: list[str] = field(default_factory=list)
    parallel: bool = False
    timeout_seconds: int = 1800
    retry_count: int = 0
    max_retries: int = 0
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error_message: str | None = None
    outputs: dict[str, Any] = field(default_factory=dict)


@dataclass
class DeploymentConfig:
    """Configuration for a deployment."""

    strategy: DeploymentStrategy
    target_environment: str
    replicas: int = 1
    max_surge: int = 1  # For rolling updates
    max_unavailable: int = 0
    canary_percentage: int = 10  # For canary deployments
    canary_steps: list[int] = field(default_factory=lambda: [10, 25, 50, 100])
    health_check_timeout_seconds: int = 300
    rollback_on_failure: bool = True
    notification_channels: list[str] = field(default_factory=list)


@dataclass
class Deployment:
    """A deployment instance."""

    deployment_id: str
    name: str
    artifact: Artifact
    config: DeploymentConfig
    environment: Environment
    status: DeploymentStatus = DeploymentStatus.PENDING
    stages: list[PipelineStage] = field(default_factory=list)
    current_stage_index: int = 0
    started_at: datetime | None = None
    completed_at: datetime | None = None
    deployed_by: str = ""
    commit_sha: str = ""
    release_notes: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)
    rollback_deployment_id: str | None = None

    @property
    def duration(self) -> timedelta | None:
        """Get deployment duration."""
        if self.started_at and self.completed_at:
            return self.completed_at - self.started_at
        elif self.started_at:
            return datetime.now() - self.started_at
        return None


@dataclass
class RollbackPlan:
    """Plan for rolling back a deployment."""

    rollback_id: str
    deployment_id: str
    target_version: str
    target_artifact: Artifact
    reason: str
    automatic: bool = False
    steps: list[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class DeploymentMetrics:
    """Metrics for deployment performance."""

    total_deployments: int = 0
    successful_deployments: int = 0
    failed_deployments: int = 0
    rolled_back_deployments: int = 0
    average_duration_seconds: float = 0.0
    deployment_frequency_per_day: float = 0.0
    change_failure_rate: float = 0.0
    mean_time_to_recovery_seconds: float = 0.0


class ArtifactRegistry:
    """Manages deployment artifacts."""

    def __init__(self) -> None:
        self._artifacts: dict[str, Artifact] = {}
        self._versions: dict[str, list[str]] = defaultdict(list)

    def register_artifact(self, artifact: Artifact) -> None:
        """Register a new artifact."""
        self._artifacts[artifact.artifact_id] = artifact
        self._versions[artifact.name].append(artifact.version)

    def get_artifact(self, artifact_id: str) -> Artifact | None:
        """Get artifact by ID."""
        return self._artifacts.get(artifact_id)

    def get_latest_version(self, name: str) -> Artifact | None:
        """Get the latest version of an artifact."""
        versions = self._versions.get(name, [])
        if not versions:
            return None

        latest_version = versions[-1]
        for artifact in self._artifacts.values():
            if artifact.name == name and artifact.version == latest_version:
                return artifact
        return None

    def get_versions(self, name: str) -> list[str]:
        """Get all versions of an artifact."""
        return self._versions.get(name, [])

    def get_artifact_by_version(self, name: str, version: str) -> Artifact | None:
        """Get artifact by name and version."""
        for artifact in self._artifacts.values():
            if artifact.name == name and artifact.version == version:
                return artifact
        return None

    def validate_checksum(self, artifact: Artifact, data: bytes) -> bool:
        """Validate artifact checksum."""
        calculated = hashlib.sha256(data).hexdigest()
        return calculated == artifact.checksum


class EnvironmentManager:
    """Manages deployment environments."""

    def __init__(self) -> None:
        self._environments: dict[str, Environment] = {}
        self._current_deployments: dict[str, str] = {}  # env -> deployment_id

    def register_environment(self, environment: Environment) -> None:
        """Register an environment."""
        self._environments[environment.name] = environment

    def get_environment(self, name: str) -> Environment | None:
        """Get environment by name."""
        return self._environments.get(name)

    def list_environments(self, env_type: EnvironmentType | None = None) -> list[Environment]:
        """List all environments, optionally filtered by type."""
        envs = list(self._environments.values())
        if env_type:
            envs = [e for e in envs if e.env_type == env_type]
        return envs

    def set_current_deployment(self, environment: str, deployment_id: str) -> None:
        """Set the current deployment for an environment."""
        self._current_deployments[environment] = deployment_id

    def get_current_deployment(self, environment: str) -> str | None:
        """Get current deployment ID for an environment."""
        return self._current_deployments.get(environment)

    def check_approval_required(self, environment: str, user: str) -> bool:
        """Check if approval is required for deployment."""
        env = self._environments.get(environment)
        if not env or not env.requires_approval:
            return False
        return user not in env.approvers

    def resolve_variables(self, environment: str, template: str) -> str:
        """Resolve environment variables in a template."""
        env = self._environments.get(environment)
        if not env:
            return template

        result = template
        for key, value in env.variables.items():
            result = result.replace(f"${{{key}}}", value)
            result = result.replace(f"${key}", value)

        return result


class HealthChecker:
    """Performs health checks on deployments."""

    def __init__(self) -> None:
        self._check_history: dict[str, list[HealthCheckResult]] = defaultdict(list)

    async def check_http(
        self, endpoint: str, timeout: int = 10, expected_status: int = 200
    ) -> HealthCheckResult:
        """Perform HTTP health check."""
        start_time = datetime.now()

        # Simulate HTTP check (in real implementation, use aiohttp)
        await asyncio.sleep(0.1)  # Simulated network latency

        latency = (datetime.now() - start_time).total_seconds() * 1000

        # Simulated success
        return HealthCheckResult(
            healthy=True, latency_ms=latency, status_code=expected_status, message="OK"
        )

    async def check_tcp(self, host: str, port: int, timeout: int = 10) -> HealthCheckResult:
        """Perform TCP health check."""
        start_time = datetime.now()

        # Simulate TCP check
        await asyncio.sleep(0.05)

        latency = (datetime.now() - start_time).total_seconds() * 1000

        return HealthCheckResult(healthy=True, latency_ms=latency, message="Connection successful")

    async def run_health_check(self, health_check: HealthCheck) -> HealthCheckResult:
        """Run a health check based on its configuration."""
        if health_check.check_type == HealthCheckType.HTTP:
            return await self.check_http(
                health_check.endpoint, health_check.timeout_seconds, health_check.expected_status
            )
        elif health_check.check_type == HealthCheckType.TCP:
            parts = health_check.endpoint.split(":")
            host = parts[0]
            port = int(parts[1]) if len(parts) > 1 else 80
            return await self.check_tcp(host, port, health_check.timeout_seconds)
        else:
            return HealthCheckResult(
                healthy=False,
                latency_ms=0,
                message=f"Unsupported check type: {health_check.check_type}",
            )

    async def wait_for_healthy(
        self, health_checks: list[HealthCheck], timeout_seconds: int = 300, check_id: str = ""
    ) -> bool:
        """Wait for all health checks to pass."""
        start_time = datetime.now()
        check_results: dict[int, list[bool]] = defaultdict(list)

        while (datetime.now() - start_time).total_seconds() < timeout_seconds:
            all_healthy = True

            for i, check in enumerate(health_checks):
                result = await self.run_health_check(check)

                if check_id:
                    self._check_history[check_id].append(result)

                check_results[i].append(result.healthy)

                # Check success threshold
                recent_results = check_results[i][-check.success_threshold :]
                if not all(recent_results) or len(recent_results) < check.success_threshold:
                    all_healthy = False

            if all_healthy:
                return True

            await asyncio.sleep(min(5, timeout_seconds / 10))

        return False


class PipelineExecutor:
    """Executes deployment pipeline stages."""

    def __init__(self) -> None:
        self._step_handlers: dict[str, Callable[..., Awaitable[dict[str, Any]]]] = {}

    def register_step_handler(
        self, step_type: str, handler: Callable[..., Awaitable[dict[str, Any]]]
    ) -> None:
        """Register a handler for a step type."""
        self._step_handlers[step_type] = handler

    async def execute_step(
        self, step: StageStep, context: dict[str, Any]
    ) -> tuple[bool, dict[str, Any]]:
        """Execute a single pipeline step."""
        # Check condition if present
        if step.condition:
            # Simplified condition evaluation
            if not self._evaluate_condition(step.condition, context):
                return True, {"skipped": True}

        # Merge environment variables
        {**context.get("environment", {}), **step.environment_vars}

        # Execute the step (simulated)
        try:
            await asyncio.sleep(0.5)  # Simulated execution time
            outputs = {"result": "success", "command": step.command}
            return True, outputs
        except Exception as e:
            if step.continue_on_error:
                return True, {"error": str(e), "continued": True}
            return False, {"error": str(e)}

    def _evaluate_condition(self, condition: str, context: dict[str, Any]) -> bool:
        """Evaluate a step condition."""
        # Simplified condition evaluation
        if condition == "always":
            return True
        if condition == "never":
            return False
        if condition.startswith("env."):
            env_var = condition[4:]
            return env_var in context.get("environment", {})
        return True

    async def execute_stage(self, stage: PipelineStage, context: dict[str, Any]) -> bool:
        """Execute a pipeline stage."""
        stage.status = StageStatus.RUNNING
        stage.started_at = datetime.now()

        try:
            if stage.parallel:
                # Execute steps in parallel
                tasks = [self.execute_step(step, context) for step in stage.steps]
                results = await asyncio.gather(*tasks)

                for i, (success, outputs) in enumerate(results):
                    if not success:
                        stage.status = StageStatus.FAILED
                        stage.error_message = outputs.get("error", "Unknown error")
                        return False
                    stage.outputs[stage.steps[i].step_id] = outputs
            else:
                # Execute steps sequentially
                for step in stage.steps:
                    success, outputs = await self.execute_step(step, context)
                    stage.outputs[step.step_id] = outputs

                    if not success:
                        stage.status = StageStatus.FAILED
                        stage.error_message = outputs.get("error", "Unknown error")
                        return False

            stage.status = StageStatus.SUCCEEDED
            return True

        except Exception as e:
            stage.status = StageStatus.FAILED
            stage.error_message = str(e)
            return False

        finally:
            stage.completed_at = datetime.now()


class NotificationManager:
    """Manages deployment notifications."""

    def __init__(self) -> None:
        self._channels: dict[str, Callable[[str, dict[str, Any]], Awaitable[None]]] = {}
        self._templates: dict[NotificationType, str] = {
            NotificationType.STARTED: "Deployment {deployment_id} started for {environment}",
            NotificationType.SUCCEEDED: "Deployment {deployment_id} succeeded for {environment}",
            NotificationType.FAILED: "Deployment {deployment_id} failed for {environment}: {error}",
            NotificationType.ROLLED_BACK: "Deployment {deployment_id} rolled back for {environment}",
            NotificationType.APPROVAL_REQUIRED: "Deployment {deployment_id} requires approval for {environment}",
        }

    def register_channel(
        self, name: str, handler: Callable[[str, dict[str, Any]], Awaitable[None]]
    ) -> None:
        """Register a notification channel."""
        self._channels[name] = handler

    async def notify(
        self,
        notification_type: NotificationType,
        deployment: Deployment,
        channels: list[str],
        extra_data: dict[str, Any] | None = None,
    ) -> None:
        """Send deployment notification."""
        template = self._templates.get(notification_type, "Deployment update")

        data = {
            "deployment_id": deployment.deployment_id,
            "environment": deployment.environment.name,
            "status": deployment.status.value,
            "artifact": deployment.artifact.name,
            "version": deployment.artifact.version,
            **(extra_data or {}),
        }

        message = template.format(**data)

        for channel_name in channels:
            if channel_name in self._channels:
                try:
                    await self._channels[channel_name](message, data)
                except Exception:
                    pass  # Log but don't fail deployment


class RollbackManager:
    """Manages deployment rollbacks."""

    def __init__(self) -> None:
        self._rollback_plans: dict[str, RollbackPlan] = {}
        self._deployment_history: dict[str, list[str]] = defaultdict(list)  # env -> deployment_ids

    def record_deployment(self, environment: str, deployment_id: str) -> None:
        """Record a deployment for potential rollback."""
        self._deployment_history[environment].append(deployment_id)
        # Keep last 10 deployments
        if len(self._deployment_history[environment]) > 10:
            self._deployment_history[environment] = self._deployment_history[environment][-10:]

    def create_rollback_plan(
        self,
        deployment: Deployment,
        target_artifact: Artifact,
        reason: str,
        automatic: bool = False,
    ) -> RollbackPlan:
        """Create a rollback plan."""
        plan = RollbackPlan(
            rollback_id=f"rollback_{deployment.deployment_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            deployment_id=deployment.deployment_id,
            target_version=target_artifact.version,
            target_artifact=target_artifact,
            reason=reason,
            automatic=automatic,
            steps=[
                f"Stop current deployment {deployment.deployment_id}",
                f"Deploy artifact {target_artifact.name}:{target_artifact.version}",
                "Run health checks",
                "Update traffic routing",
                "Verify rollback success",
            ],
        )

        self._rollback_plans[plan.rollback_id] = plan
        return plan

    def get_previous_deployment(self, environment: str, current_deployment_id: str) -> str | None:
        """Get the previous deployment ID for an environment."""
        history = self._deployment_history.get(environment, [])

        try:
            current_index = history.index(current_deployment_id)
            if current_index > 0:
                return history[current_index - 1]
        except ValueError:
            pass

        return None


class DeploymentOrchestrator:
    """Main orchestrator for deployments."""

    def __init__(self) -> None:
        self.artifact_registry = ArtifactRegistry()
        self.environment_manager = EnvironmentManager()
        self.health_checker = HealthChecker()
        self.pipeline_executor = PipelineExecutor()
        self.notification_manager = NotificationManager()
        self.rollback_manager = RollbackManager()

        self._deployments: dict[str, Deployment] = {}
        self._metrics = DeploymentMetrics()
        self._deployment_durations: list[float] = []

    async def create_deployment(
        self,
        name: str,
        artifact_id: str,
        environment_name: str,
        config: DeploymentConfig,
        deployed_by: str,
        commit_sha: str = "",
        release_notes: str = "",
    ) -> Deployment | None:
        """Create a new deployment."""
        artifact = self.artifact_registry.get_artifact(artifact_id)
        if not artifact:
            return None

        environment = self.environment_manager.get_environment(environment_name)
        if not environment:
            return None

        deployment_id = f"deploy_{datetime.now().strftime('%Y%m%d%H%M%S')}_{hashlib.md5(name.encode()).hexdigest()[:8]}"

        deployment = Deployment(
            deployment_id=deployment_id,
            name=name,
            artifact=artifact,
            config=config,
            environment=environment,
            deployed_by=deployed_by,
            commit_sha=commit_sha,
            release_notes=release_notes,
        )

        # Create default pipeline stages
        deployment.stages = self._create_default_stages(deployment)

        self._deployments[deployment_id] = deployment

        return deployment

    def _create_default_stages(self, deployment: Deployment) -> list[PipelineStage]:
        """Create default pipeline stages for a deployment."""
        stages = [
            PipelineStage(
                stage_id="prepare",
                name="Prepare",
                steps=[
                    StageStep(
                        step_id="validate_artifact",
                        name="Validate Artifact",
                        command="validate-artifact",
                    ),
                    StageStep(
                        step_id="pull_artifact", name="Pull Artifact", command="pull-artifact"
                    ),
                ],
            ),
            PipelineStage(
                stage_id="deploy",
                name="Deploy",
                depends_on=["prepare"],
                steps=[
                    StageStep(
                        step_id="apply_deployment",
                        name="Apply Deployment",
                        command="apply-deployment",
                    )
                ],
            ),
            PipelineStage(
                stage_id="verify",
                name="Verify",
                depends_on=["deploy"],
                steps=[
                    StageStep(step_id="health_check", name="Health Check", command="health-check"),
                    StageStep(step_id="smoke_test", name="Smoke Test", command="smoke-test"),
                ],
            ),
            PipelineStage(
                stage_id="finalize",
                name="Finalize",
                depends_on=["verify"],
                steps=[
                    StageStep(
                        step_id="update_routing", name="Update Routing", command="update-routing"
                    ),
                    StageStep(
                        step_id="notify",
                        name="Send Notifications",
                        command="notify",
                        continue_on_error=True,
                    ),
                ],
            ),
        ]

        return stages

    async def execute_deployment(self, deployment_id: str) -> bool:
        """Execute a deployment."""
        deployment = self._deployments.get(deployment_id)
        if not deployment:
            return False

        deployment.status = DeploymentStatus.IN_PROGRESS
        deployment.started_at = datetime.now()

        # Send start notification
        await self.notification_manager.notify(
            NotificationType.STARTED, deployment, deployment.config.notification_channels
        )

        context = {
            "deployment": deployment,
            "artifact": deployment.artifact,
            "environment": deployment.environment.variables,
        }

        try:
            # Execute stages in order
            for i, stage in enumerate(deployment.stages):
                deployment.current_stage_index = i

                # Check dependencies
                for dep_id in stage.depends_on:
                    dep_stage = next((s for s in deployment.stages if s.stage_id == dep_id), None)
                    if dep_stage and dep_stage.status != StageStatus.SUCCEEDED:
                        stage.status = StageStatus.SKIPPED
                        continue

                success = await self.pipeline_executor.execute_stage(stage, context)

                if not success:
                    deployment.status = DeploymentStatus.FAILED
                    deployment.completed_at = datetime.now()

                    # Notify failure
                    await self.notification_manager.notify(
                        NotificationType.FAILED,
                        deployment,
                        deployment.config.notification_channels,
                        {"error": stage.error_message or "Unknown error"},
                    )

                    # Auto rollback if configured
                    if deployment.config.rollback_on_failure:
                        await self._auto_rollback(deployment)

                    self._update_metrics(deployment, success=False)
                    return False

            deployment.status = DeploymentStatus.SUCCEEDED
            deployment.completed_at = datetime.now()

            # Record for rollback
            self.rollback_manager.record_deployment(
                deployment.environment.name, deployment.deployment_id
            )

            # Update environment
            self.environment_manager.set_current_deployment(
                deployment.environment.name, deployment.deployment_id
            )

            # Notify success
            await self.notification_manager.notify(
                NotificationType.SUCCEEDED, deployment, deployment.config.notification_channels
            )

            self._update_metrics(deployment, success=True)
            return True

        except Exception:
            deployment.status = DeploymentStatus.FAILED
            deployment.completed_at = datetime.now()
            self._update_metrics(deployment, success=False)
            return False

    async def _auto_rollback(self, deployment: Deployment) -> bool:
        """Automatically rollback a failed deployment."""
        prev_deployment_id = self.rollback_manager.get_previous_deployment(
            deployment.environment.name, deployment.deployment_id
        )

        if not prev_deployment_id:
            return False

        prev_deployment = self._deployments.get(prev_deployment_id)
        if not prev_deployment:
            return False

        # Create rollback plan
        self.rollback_manager.create_rollback_plan(
            deployment,
            prev_deployment.artifact,
            "Auto-rollback due to deployment failure",
            automatic=True,
        )

        # Execute rollback by creating new deployment
        rollback_deployment = await self.create_deployment(
            name=f"Rollback: {deployment.name}",
            artifact_id=prev_deployment.artifact.artifact_id,
            environment_name=deployment.environment.name,
            config=deployment.config,
            deployed_by="system",
            release_notes=f"Automatic rollback from {deployment.deployment_id}",
        )

        if rollback_deployment:
            rollback_deployment.rollback_deployment_id = deployment.deployment_id
            success = await self.execute_deployment(rollback_deployment.deployment_id)

            if success:
                deployment.status = DeploymentStatus.ROLLED_BACK

                await self.notification_manager.notify(
                    NotificationType.ROLLED_BACK,
                    deployment,
                    deployment.config.notification_channels,
                )

            return success

        return False

    async def rollback(
        self, deployment_id: str, target_version: str | None = None, reason: str = "Manual rollback"
    ) -> Deployment | None:
        """Manually rollback a deployment."""
        deployment = self._deployments.get(deployment_id)
        if not deployment:
            return None

        if target_version:
            target_artifact = self.artifact_registry.get_artifact_by_version(
                deployment.artifact.name, target_version
            )
        else:
            # Get previous version
            prev_id = self.rollback_manager.get_previous_deployment(
                deployment.environment.name, deployment_id
            )
            if prev_id:
                prev = self._deployments.get(prev_id)
                target_artifact = prev.artifact if prev else None
            else:
                target_artifact = None

        if not target_artifact:
            return None

        # Create and execute rollback deployment
        rollback_deployment = await self.create_deployment(
            name=f"Rollback: {deployment.name}",
            artifact_id=target_artifact.artifact_id,
            environment_name=deployment.environment.name,
            config=deployment.config,
            deployed_by=deployment.deployed_by,
            release_notes=reason,
        )

        if rollback_deployment:
            rollback_deployment.rollback_deployment_id = deployment_id
            await self.execute_deployment(rollback_deployment.deployment_id)

        return rollback_deployment

    def _update_metrics(self, deployment: Deployment, success: bool) -> None:
        """Update deployment metrics."""
        self._metrics.total_deployments += 1

        if success:
            self._metrics.successful_deployments += 1
        else:
            self._metrics.failed_deployments += 1

        if deployment.duration:
            duration_seconds = deployment.duration.total_seconds()
            self._deployment_durations.append(duration_seconds)
            self._metrics.average_duration_seconds = sum(self._deployment_durations) / len(
                self._deployment_durations
            )

        total = self._metrics.total_deployments
        if total > 0:
            self._metrics.change_failure_rate = self._metrics.failed_deployments / total

    def get_deployment(self, deployment_id: str) -> Deployment | None:
        """Get deployment by ID."""
        return self._deployments.get(deployment_id)

    def list_deployments(
        self,
        environment: str | None = None,
        status: DeploymentStatus | None = None,
        limit: int = 50,
    ) -> list[Deployment]:
        """List deployments with optional filters."""
        deployments = list(self._deployments.values())

        if environment:
            deployments = [d for d in deployments if d.environment.name == environment]

        if status:
            deployments = [d for d in deployments if d.status == status]

        # Sort by start time, most recent first
        deployments.sort(key=lambda d: d.started_at or datetime.min, reverse=True)

        return deployments[:limit]

    def get_metrics(self) -> DeploymentMetrics:
        """Get deployment metrics."""
        return self._metrics


# Module-level instance
deployment_orchestrator = DeploymentOrchestrator()
