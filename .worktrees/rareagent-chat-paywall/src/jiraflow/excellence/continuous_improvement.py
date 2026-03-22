"""
Continuous Improvement System.

Supports continuous improvement processes:
- Retrospective facilitation
- Action item tracking
- Experiment management
- Learning loops
- Improvement metrics
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any
from uuid import uuid4


class RetroCategory(str, Enum):
    """Categories for retrospective items."""

    WENT_WELL = "went_well"
    TO_IMPROVE = "to_improve"
    ACTION_ITEM = "action_item"
    KUDOS = "kudos"
    QUESTION = "question"


class ActionStatus(str, Enum):
    """Status of action items."""

    OPEN = "open"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    BLOCKED = "blocked"


class ExperimentStatus(str, Enum):
    """Status of improvement experiments."""

    PROPOSED = "proposed"
    APPROVED = "approved"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ImpactLevel(str, Enum):
    """Impact level of improvements."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class RetroItem:
    """A retrospective item."""

    item_id: str = field(default_factory=lambda: uuid4().hex[:12])
    category: RetroCategory = RetroCategory.TO_IMPROVE
    content: str = ""
    author_id: str = ""
    votes: int = 0
    voters: list[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    tags: list[str] = field(default_factory=list)

    def add_vote(self, voter_id: str) -> bool:
        """Add a vote from a user."""
        if voter_id in self.voters:
            return False
        self.voters.append(voter_id)
        self.votes += 1
        return True

    def remove_vote(self, voter_id: str) -> bool:
        """Remove a vote from a user."""
        if voter_id not in self.voters:
            return False
        self.voters.remove(voter_id)
        self.votes -= 1
        return True


@dataclass
class ActionItem:
    """An action item from a retrospective."""

    action_id: str = field(default_factory=lambda: uuid4().hex[:12])
    title: str = ""
    description: str = ""
    owner_id: str = ""
    status: ActionStatus = ActionStatus.OPEN
    priority: ImpactLevel = ImpactLevel.MEDIUM
    due_date: datetime | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None
    retro_id: str | None = None
    tags: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def complete(self) -> None:
        """Mark action as completed."""
        self.status = ActionStatus.COMPLETED
        self.completed_at = datetime.now(UTC)

    @property
    def is_overdue(self) -> bool:
        """Check if action is overdue."""
        if not self.due_date or self.status == ActionStatus.COMPLETED:
            return False
        return datetime.now(UTC) > self.due_date

    @property
    def days_until_due(self) -> int | None:
        """Days until due date."""
        if not self.due_date:
            return None
        delta = self.due_date - datetime.now(UTC)
        return delta.days


@dataclass
class Retrospective:
    """A team retrospective session."""

    retro_id: str = field(default_factory=lambda: uuid4().hex[:12])
    team_id: str = ""
    sprint_id: str | None = None
    title: str = ""
    facilitator_id: str = ""
    participants: list[str] = field(default_factory=list)
    items: list[RetroItem] = field(default_factory=list)
    action_items: list[ActionItem] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None
    summary: str = ""

    def add_item(self, item: RetroItem) -> None:
        """Add an item to the retrospective."""
        self.items.append(item)

    def add_action_item(self, action: ActionItem) -> None:
        """Add an action item."""
        action.retro_id = self.retro_id
        self.action_items.append(action)

    def complete(self, summary: str = "") -> None:
        """Complete the retrospective."""
        self.completed_at = datetime.now(UTC)
        self.summary = summary

    def get_items_by_category(self, category: RetroCategory) -> list[RetroItem]:
        """Get items by category."""
        return [i for i in self.items if i.category == category]

    def get_top_voted(self, count: int = 5) -> list[RetroItem]:
        """Get top voted items."""
        return sorted(self.items, key=lambda i: i.votes, reverse=True)[:count]

    @property
    def participation_rate(self) -> float:
        """Calculate participation rate."""
        if not self.participants:
            return 0
        authors = {i.author_id for i in self.items}
        return len(authors) / len(self.participants) * 100


@dataclass
class Experiment:
    """An improvement experiment."""

    experiment_id: str = field(default_factory=lambda: uuid4().hex[:12])
    title: str = ""
    hypothesis: str = ""
    success_criteria: str = ""
    owner_id: str = ""
    team_id: str = ""
    status: ExperimentStatus = ExperimentStatus.PROPOSED
    expected_impact: ImpactLevel = ImpactLevel.MEDIUM
    duration_days: int = 14
    started_at: datetime | None = None
    ended_at: datetime | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    metrics_before: dict[str, float] = field(default_factory=dict)
    metrics_after: dict[str, float] = field(default_factory=dict)
    outcome: str = ""
    learnings: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)

    def start(self, baseline_metrics: dict[str, float] | None = None) -> None:
        """Start the experiment."""
        self.status = ExperimentStatus.RUNNING
        self.started_at = datetime.now(UTC)
        if baseline_metrics:
            self.metrics_before = baseline_metrics

    def complete(
        self,
        success: bool,
        final_metrics: dict[str, float] | None = None,
        outcome: str = "",
        learnings: list[str] | None = None,
    ) -> None:
        """Complete the experiment."""
        self.status = ExperimentStatus.COMPLETED if success else ExperimentStatus.FAILED
        self.ended_at = datetime.now(UTC)
        if final_metrics:
            self.metrics_after = final_metrics
        self.outcome = outcome
        if learnings:
            self.learnings = learnings

    @property
    def days_remaining(self) -> int | None:
        """Days remaining in experiment."""
        if not self.started_at or self.status != ExperimentStatus.RUNNING:
            return None
        expected_end = self.started_at + timedelta(days=self.duration_days)
        delta = expected_end - datetime.now(UTC)
        return max(0, delta.days)

    @property
    def metric_improvements(self) -> dict[str, float]:
        """Calculate metric improvements."""
        improvements = {}
        for metric, before in self.metrics_before.items():
            if metric in self.metrics_after and before != 0:
                after = self.metrics_after[metric]
                improvement = ((after - before) / abs(before)) * 100
                improvements[metric] = improvement
        return improvements


@dataclass
class LearningItem:
    """A learning or insight captured."""

    learning_id: str = field(default_factory=lambda: uuid4().hex[:12])
    title: str = ""
    description: str = ""
    category: str = ""  # process, technical, team, etc.
    source_type: str = ""  # retro, experiment, incident, etc.
    source_id: str = ""
    author_id: str = ""
    team_id: str = ""
    impact: ImpactLevel = ImpactLevel.MEDIUM
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    tags: list[str] = field(default_factory=list)
    applied: bool = False
    applied_at: datetime | None = None

    def mark_applied(self) -> None:
        """Mark learning as applied."""
        self.applied = True
        self.applied_at = datetime.now(UTC)


class RetroManager:
    """Manage retrospectives."""

    def __init__(self) -> None:
        self._retros: dict[str, Retrospective] = {}

    def create_retro(
        self,
        team_id: str,
        facilitator_id: str,
        title: str = "",
        sprint_id: str | None = None,
    ) -> Retrospective:
        """Create a new retrospective."""
        retro = Retrospective(
            team_id=team_id,
            facilitator_id=facilitator_id,
            title=title or f"Retrospective {datetime.now(UTC).strftime('%Y-%m-%d')}",
            sprint_id=sprint_id,
        )
        self._retros[retro.retro_id] = retro
        return retro

    def get_retro(self, retro_id: str) -> Retrospective | None:
        """Get retrospective by ID."""
        return self._retros.get(retro_id)

    def get_team_retros(self, team_id: str, limit: int = 10) -> list[Retrospective]:
        """Get retrospectives for a team."""
        team_retros = [r for r in self._retros.values() if r.team_id == team_id]
        return sorted(team_retros, key=lambda r: r.created_at, reverse=True)[:limit]

    def get_open_actions(self, team_id: str | None = None) -> list[ActionItem]:
        """Get all open action items."""
        actions = []
        for retro in self._retros.values():
            if team_id and retro.team_id != team_id:
                continue
            for action in retro.action_items:
                if action.status in (ActionStatus.OPEN, ActionStatus.IN_PROGRESS):
                    actions.append(action)
        return sorted(actions, key=lambda a: a.due_date or datetime.max.replace(tzinfo=UTC))

    def get_action_completion_rate(self, team_id: str, days: int = 90) -> float:
        """Calculate action item completion rate."""
        cutoff = datetime.now(UTC) - timedelta(days=days)
        total = 0
        completed = 0

        for retro in self._retros.values():
            if retro.team_id != team_id:
                continue
            if retro.created_at < cutoff:
                continue
            for action in retro.action_items:
                total += 1
                if action.status == ActionStatus.COMPLETED:
                    completed += 1

        return (completed / total * 100) if total > 0 else 0


class ExperimentManager:
    """Manage improvement experiments."""

    def __init__(self) -> None:
        self._experiments: dict[str, Experiment] = {}

    def create_experiment(
        self,
        title: str,
        hypothesis: str,
        success_criteria: str,
        owner_id: str,
        team_id: str,
        duration_days: int = 14,
        expected_impact: ImpactLevel = ImpactLevel.MEDIUM,
    ) -> Experiment:
        """Create a new experiment."""
        experiment = Experiment(
            title=title,
            hypothesis=hypothesis,
            success_criteria=success_criteria,
            owner_id=owner_id,
            team_id=team_id,
            duration_days=duration_days,
            expected_impact=expected_impact,
        )
        self._experiments[experiment.experiment_id] = experiment
        return experiment

    def get_experiment(self, experiment_id: str) -> Experiment | None:
        """Get experiment by ID."""
        return self._experiments.get(experiment_id)

    def get_running_experiments(self, team_id: str | None = None) -> list[Experiment]:
        """Get currently running experiments."""
        running = [e for e in self._experiments.values() if e.status == ExperimentStatus.RUNNING]
        if team_id:
            running = [e for e in running if e.team_id == team_id]
        return running

    def get_experiment_success_rate(self, team_id: str, days: int = 180) -> float:
        """Calculate experiment success rate."""
        cutoff = datetime.now(UTC) - timedelta(days=days)
        completed = [
            e
            for e in self._experiments.values()
            if e.team_id == team_id
            and e.ended_at
            and e.ended_at > cutoff
            and e.status in (ExperimentStatus.COMPLETED, ExperimentStatus.FAILED)
        ]

        if not completed:
            return 0

        successful = sum(1 for e in completed if e.status == ExperimentStatus.COMPLETED)
        return (successful / len(completed)) * 100


class LearningRepository:
    """Repository for team learnings."""

    def __init__(self) -> None:
        self._learnings: dict[str, LearningItem] = {}

    def add_learning(self, learning: LearningItem) -> None:
        """Add a learning item."""
        self._learnings[learning.learning_id] = learning

    def get_learning(self, learning_id: str) -> LearningItem | None:
        """Get learning by ID."""
        return self._learnings.get(learning_id)

    def search_learnings(
        self,
        team_id: str | None = None,
        category: str | None = None,
        tags: list[str] | None = None,
        limit: int = 20,
    ) -> list[LearningItem]:
        """Search learnings with filters."""
        results = list(self._learnings.values())

        if team_id:
            results = [l for l in results if l.team_id == team_id]
        if category:
            results = [l for l in results if l.category == category]
        if tags:
            results = [l for l in results if any(t in l.tags for t in tags)]

        return sorted(results, key=lambda l: l.created_at, reverse=True)[:limit]

    def get_learning_stats(self, team_id: str) -> dict[str, Any]:
        """Get learning statistics for a team."""
        team_learnings = [l for l in self._learnings.values() if l.team_id == team_id]

        by_category: dict[str, int] = {}
        for learning in team_learnings:
            by_category[learning.category] = by_category.get(learning.category, 0) + 1

        applied = sum(1 for l in team_learnings if l.applied)

        return {
            "total_learnings": len(team_learnings),
            "applied_learnings": applied,
            "application_rate": (applied / len(team_learnings) * 100) if team_learnings else 0,
            "by_category": by_category,
            "high_impact": sum(1 for l in team_learnings if l.impact == ImpactLevel.HIGH),
        }


class ImprovementMetrics:
    """Calculate improvement metrics."""

    def __init__(
        self,
        retro_manager: RetroManager,
        experiment_manager: ExperimentManager,
        learning_repo: LearningRepository,
    ) -> None:
        self._retros = retro_manager
        self._experiments = experiment_manager
        self._learnings = learning_repo

    def calculate_improvement_score(self, team_id: str) -> dict[str, Any]:
        """Calculate overall improvement score for a team."""
        # Action completion rate (0-25 points)
        action_rate = self._retros.get_action_completion_rate(team_id)
        action_score = min(25, action_rate / 4)

        # Experiment success rate (0-25 points)
        experiment_rate = self._experiments.get_experiment_success_rate(team_id)
        experiment_score = min(25, experiment_rate / 4)

        # Learning application rate (0-25 points)
        learning_stats = self._learnings.get_learning_stats(team_id)
        learning_score = min(25, learning_stats.get("application_rate", 0) / 4)

        # Retro participation (0-25 points)
        retros = self._retros.get_team_retros(team_id, limit=5)
        if retros:
            avg_participation = sum(r.participation_rate for r in retros) / len(retros)
            participation_score = min(25, avg_participation / 4)
        else:
            participation_score = 0

        total_score = action_score + experiment_score + learning_score + participation_score

        return {
            "total_score": round(total_score, 1),
            "breakdown": {
                "action_completion": round(action_score, 1),
                "experiment_success": round(experiment_score, 1),
                "learning_application": round(learning_score, 1),
                "retro_participation": round(participation_score, 1),
            },
            "metrics": {
                "action_completion_rate": round(action_rate, 1),
                "experiment_success_rate": round(experiment_rate, 1),
                "learning_application_rate": round(learning_stats.get("application_rate", 0), 1),
            },
        }


# Global instances
_retro_manager: RetroManager | None = None
_experiment_manager: ExperimentManager | None = None
_learning_repo: LearningRepository | None = None


def get_retro_manager() -> RetroManager:
    """Get global retro manager."""
    global _retro_manager
    if _retro_manager is None:
        _retro_manager = RetroManager()
    return _retro_manager


def get_experiment_manager() -> ExperimentManager:
    """Get global experiment manager."""
    global _experiment_manager
    if _experiment_manager is None:
        _experiment_manager = ExperimentManager()
    return _experiment_manager


def get_learning_repository() -> LearningRepository:
    """Get global learning repository."""
    global _learning_repo
    if _learning_repo is None:
        _learning_repo = LearningRepository()
    return _learning_repo


def get_improvement_metrics() -> ImprovementMetrics:
    """Get improvement metrics calculator."""
    return ImprovementMetrics(
        get_retro_manager(),
        get_experiment_manager(),
        get_learning_repository(),
    )
