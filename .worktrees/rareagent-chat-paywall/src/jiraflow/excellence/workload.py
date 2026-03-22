"""
Intelligent Workload Optimizer.

AI-powered workload balancing, capacity planning, resource allocation,
and team optimization for maximum efficiency.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

# =============================================================================
# Enums
# =============================================================================


class ResourceType(str, Enum):
    """Resource types."""

    DEVELOPER = "developer"
    QA_ENGINEER = "qa_engineer"
    DESIGNER = "designer"
    DEVOPS = "devops"
    PRODUCT_MANAGER = "product_manager"
    TECH_LEAD = "tech_lead"
    ARCHITECT = "architect"


class SkillLevel(str, Enum):
    """Skill proficiency levels."""

    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


class WorkItemPriority(str, Enum):
    """Work item priorities."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class WorkItemStatus(str, Enum):
    """Work item status."""

    BACKLOG = "backlog"
    READY = "ready"
    IN_PROGRESS = "in_progress"
    IN_REVIEW = "in_review"
    DONE = "done"
    BLOCKED = "blocked"


class AllocationStrategy(str, Enum):
    """Allocation strategies."""

    BALANCED = "balanced"
    SKILL_BASED = "skill_based"
    PRIORITY_BASED = "priority_based"
    DEADLINE_DRIVEN = "deadline_driven"
    COST_OPTIMIZED = "cost_optimized"


# =============================================================================
# Models
# =============================================================================


class Skill(BaseModel):
    """Team member skill."""

    name: str
    level: SkillLevel = SkillLevel.INTERMEDIATE
    years_experience: float = 0.0
    certifications: list[str] = Field(default_factory=list)
    last_used: datetime | None = None


class TeamMember(BaseModel):
    """Team member resource."""

    member_id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    email: str = ""
    resource_type: ResourceType = ResourceType.DEVELOPER
    skills: list[Skill] = Field(default_factory=list)
    capacity_hours_per_day: float = 8.0
    availability_percent: float = 100.0
    timezone: str = "UTC"
    cost_per_hour: float = 0.0
    current_workload_hours: float = 0.0
    assigned_items: list[str] = Field(default_factory=list)
    preferences: dict[str, Any] = Field(default_factory=dict)
    performance_score: float = 100.0  # 0-100
    is_active: bool = True

    def available_hours(self) -> float:
        """Calculate available hours."""
        max_hours = self.capacity_hours_per_day * (self.availability_percent / 100)
        return max(0, max_hours - self.current_workload_hours)

    def utilization_percent(self) -> float:
        """Calculate utilization percentage."""
        max_hours = self.capacity_hours_per_day * (self.availability_percent / 100)
        if max_hours == 0:
            return 100.0
        return min(100, (self.current_workload_hours / max_hours) * 100)

    def has_skill(self, skill_name: str, min_level: SkillLevel = SkillLevel.BEGINNER) -> bool:
        """Check if member has skill at minimum level."""
        level_order = [
            SkillLevel.BEGINNER,
            SkillLevel.INTERMEDIATE,
            SkillLevel.ADVANCED,
            SkillLevel.EXPERT,
        ]
        min_idx = level_order.index(min_level)

        for skill in self.skills:
            if skill.name.lower() == skill_name.lower():
                skill_idx = level_order.index(skill.level)
                return skill_idx >= min_idx
        return False


class WorkItem(BaseModel):
    """Work item to be assigned."""

    item_id: str = Field(default_factory=lambda: str(uuid4()))
    title: str
    description: str = ""
    priority: WorkItemPriority = WorkItemPriority.MEDIUM
    status: WorkItemStatus = WorkItemStatus.BACKLOG
    estimated_hours: float = 0.0
    actual_hours: float = 0.0
    required_skills: list[str] = Field(default_factory=list)
    min_skill_level: SkillLevel = SkillLevel.INTERMEDIATE
    assigned_to: str = ""
    deadline: datetime | None = None
    dependencies: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    complexity_score: float = 0.0  # 0-100
    business_value: float = 0.0  # 0-100
    created_at: datetime = Field(default_factory=datetime.utcnow)

    def priority_score(self) -> float:
        """Calculate priority score."""
        priority_weights = {
            WorkItemPriority.CRITICAL: 100,
            WorkItemPriority.HIGH: 75,
            WorkItemPriority.MEDIUM: 50,
            WorkItemPriority.LOW: 25,
        }
        base_score = priority_weights.get(self.priority, 50)

        # Adjust for deadline urgency
        if self.deadline:
            days_until = (self.deadline - datetime.now(UTC)).days
            if days_until < 0:
                base_score += 30  # Overdue
            elif days_until < 3:
                base_score += 20
            elif days_until < 7:
                base_score += 10

        # Adjust for business value
        base_score += self.business_value * 0.2

        return min(100, base_score)


class Assignment(BaseModel):
    """Work item assignment."""

    assignment_id: str = Field(default_factory=lambda: str(uuid4()))
    item_id: str
    member_id: str
    assigned_at: datetime = Field(default_factory=datetime.utcnow)
    estimated_hours: float = 0.0
    skill_match_score: float = 0.0  # 0-100
    load_balance_score: float = 0.0  # 0-100
    overall_score: float = 0.0  # 0-100
    reasoning: str = ""


class CapacityPlan(BaseModel):
    """Team capacity plan."""

    plan_id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    start_date: datetime
    end_date: datetime
    team_members: list[str] = Field(default_factory=list)
    total_capacity_hours: float = 0.0
    allocated_hours: float = 0.0
    buffer_percent: float = 20.0
    utilization_target: float = 80.0
    created_at: datetime = Field(default_factory=datetime.utcnow)

    def available_capacity(self) -> float:
        """Calculate available capacity."""
        usable = self.total_capacity_hours * (1 - self.buffer_percent / 100)
        return max(0, usable - self.allocated_hours)

    def utilization_percent(self) -> float:
        """Calculate utilization percentage."""
        if self.total_capacity_hours == 0:
            return 0
        return (self.allocated_hours / self.total_capacity_hours) * 100


class WorkloadMetrics(BaseModel):
    """Workload distribution metrics."""

    metrics_id: str = Field(default_factory=lambda: str(uuid4()))
    calculated_at: datetime = Field(default_factory=datetime.utcnow)
    total_team_members: int = 0
    total_capacity_hours: float = 0.0
    total_allocated_hours: float = 0.0
    average_utilization: float = 0.0
    utilization_std_dev: float = 0.0
    overloaded_members: int = 0
    underutilized_members: int = 0
    skill_coverage: dict[str, int] = Field(default_factory=dict)
    bottleneck_skills: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


class OptimizationResult(BaseModel):
    """Workload optimization result."""

    result_id: str = Field(default_factory=lambda: str(uuid4()))
    strategy: AllocationStrategy
    assignments: list[Assignment] = Field(default_factory=list)
    unassigned_items: list[str] = Field(default_factory=list)
    metrics_before: WorkloadMetrics | None = None
    metrics_after: WorkloadMetrics | None = None
    improvement_percent: float = 0.0
    warnings: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)


# =============================================================================
# Workload Calculator
# =============================================================================


@dataclass
class WorkloadCalculator:
    """Calculates workload metrics."""

    def calculate_metrics(
        self,
        members: list[TeamMember],
        items: list[WorkItem],
    ) -> WorkloadMetrics:
        """Calculate workload distribution metrics."""
        if not members:
            return WorkloadMetrics()

        total_capacity = sum(
            m.capacity_hours_per_day * (m.availability_percent / 100)
            for m in members
            if m.is_active
        )

        total_allocated = sum(m.current_workload_hours for m in members if m.is_active)

        utilizations = [m.utilization_percent() for m in members if m.is_active]
        avg_utilization = statistics.mean(utilizations) if utilizations else 0
        std_dev = statistics.stdev(utilizations) if len(utilizations) > 1 else 0

        overloaded = sum(1 for m in members if m.utilization_percent() > 100)
        underutilized = sum(1 for m in members if m.utilization_percent() < 50)

        # Skill coverage analysis
        skill_coverage: dict[str, int] = {}
        required_skills: set[str] = set()
        for item in items:
            required_skills.update(item.required_skills)

        for skill in required_skills:
            count = sum(1 for m in members if m.has_skill(skill))
            skill_coverage[skill] = count

        # Identify bottleneck skills (required but few have)
        bottlenecks = [skill for skill, count in skill_coverage.items() if count < 2]

        # Generate recommendations
        recommendations = []
        if overloaded > 0:
            recommendations.append(
                f"{overloaded} team members are overloaded - consider redistributing work"
            )
        if underutilized > len(members) * 0.3:
            recommendations.append("Many team members are underutilized - review capacity planning")
        if std_dev > 25:
            recommendations.append("High workload imbalance detected - optimize distribution")
        if bottlenecks:
            recommendations.append(f"Skill bottlenecks identified: {', '.join(bottlenecks)}")

        return WorkloadMetrics(
            total_team_members=len([m for m in members if m.is_active]),
            total_capacity_hours=total_capacity,
            total_allocated_hours=total_allocated,
            average_utilization=avg_utilization,
            utilization_std_dev=std_dev,
            overloaded_members=overloaded,
            underutilized_members=underutilized,
            skill_coverage=skill_coverage,
            bottleneck_skills=bottlenecks,
            recommendations=recommendations,
        )


# =============================================================================
# Assignment Optimizer
# =============================================================================


@dataclass
class AssignmentOptimizer:
    """Optimizes work item assignments."""

    def optimize(
        self,
        members: list[TeamMember],
        items: list[WorkItem],
        strategy: AllocationStrategy = AllocationStrategy.BALANCED,
    ) -> OptimizationResult:
        """Optimize work item assignments."""
        calculator = WorkloadCalculator()
        metrics_before = calculator.calculate_metrics(members, items)

        # Filter unassigned items
        unassigned = [
            i
            for i in items
            if not i.assigned_to and i.status in (WorkItemStatus.BACKLOG, WorkItemStatus.READY)
        ]

        # Sort items by priority
        sorted_items = sorted(unassigned, key=lambda x: x.priority_score(), reverse=True)

        assignments = []
        unassigned_ids = []

        for item in sorted_items:
            best_assignment = self._find_best_assignment(item, members, strategy)

            if best_assignment:
                assignments.append(best_assignment)
                # Update member workload
                for m in members:
                    if m.member_id == best_assignment.member_id:
                        m.current_workload_hours += item.estimated_hours
                        m.assigned_items.append(item.item_id)
                        break
            else:
                unassigned_ids.append(item.item_id)

        metrics_after = calculator.calculate_metrics(members, items)

        # Calculate improvement
        improvement = 0.0
        if metrics_before.utilization_std_dev > 0:
            improvement = (
                (metrics_before.utilization_std_dev - metrics_after.utilization_std_dev)
                / metrics_before.utilization_std_dev
            ) * 100

        # Generate warnings
        warnings = []
        if unassigned_ids:
            warnings.append(f"{len(unassigned_ids)} items could not be assigned")
        if metrics_after.overloaded_members > 0:
            warnings.append(f"{metrics_after.overloaded_members} members are still overloaded")

        return OptimizationResult(
            strategy=strategy,
            assignments=assignments,
            unassigned_items=unassigned_ids,
            metrics_before=metrics_before,
            metrics_after=metrics_after,
            improvement_percent=improvement,
            warnings=warnings,
        )

    def _find_best_assignment(
        self,
        item: WorkItem,
        members: list[TeamMember],
        strategy: AllocationStrategy,
    ) -> Assignment | None:
        """Find best member for work item."""
        candidates = []

        for member in members:
            if not member.is_active:
                continue

            if member.available_hours() < item.estimated_hours:
                continue

            # Calculate skill match score
            skill_score = self._calculate_skill_score(item, member)

            # Calculate load balance score (prefer less loaded members)
            load_score = 100 - member.utilization_percent()

            # Calculate overall score based on strategy
            if strategy == AllocationStrategy.SKILL_BASED:
                overall = skill_score * 0.7 + load_score * 0.3
            elif strategy == AllocationStrategy.PRIORITY_BASED:
                overall = skill_score * 0.4 + load_score * 0.2 + member.performance_score * 0.4
            elif strategy == AllocationStrategy.DEADLINE_DRIVEN:
                deadline_bonus = (
                    20
                    if item.deadline and (item.deadline - datetime.now(UTC)).days < 7
                    else 0
                )
                overall = (
                    skill_score * 0.4
                    + load_score * 0.3
                    + deadline_bonus
                    + member.performance_score * 0.2
                )
            elif strategy == AllocationStrategy.COST_OPTIMIZED:
                cost_score = 100 - (member.cost_per_hour / 200 * 100)  # Normalize to 0-100
                overall = skill_score * 0.3 + load_score * 0.2 + cost_score * 0.5
            else:  # BALANCED
                overall = skill_score * 0.4 + load_score * 0.4 + member.performance_score * 0.2

            if skill_score >= 30:  # Minimum skill threshold
                candidates.append((member, skill_score, load_score, overall))

        if not candidates:
            return None

        # Sort by overall score
        candidates.sort(key=lambda x: x[3], reverse=True)
        best = candidates[0]

        return Assignment(
            item_id=item.item_id,
            member_id=best[0].member_id,
            estimated_hours=item.estimated_hours,
            skill_match_score=best[1],
            load_balance_score=best[2],
            overall_score=best[3],
            reasoning=f"Best match based on {strategy.value} strategy",
        )

    def _calculate_skill_score(self, item: WorkItem, member: TeamMember) -> float:
        """Calculate skill match score."""
        if not item.required_skills:
            return 70.0  # Default score if no skills required

        level_scores = {
            SkillLevel.BEGINNER: 40,
            SkillLevel.INTERMEDIATE: 60,
            SkillLevel.ADVANCED: 80,
            SkillLevel.EXPERT: 100,
        }

        scores = []
        for required_skill in item.required_skills:
            for member_skill in member.skills:
                if member_skill.name.lower() == required_skill.lower():
                    scores.append(level_scores.get(member_skill.level, 50))
                    break
            else:
                scores.append(0)  # Skill not found

        return statistics.mean(scores) if scores else 0


# =============================================================================
# Capacity Planner
# =============================================================================


@dataclass
class CapacityPlanner:
    """Plans team capacity."""

    def create_plan(
        self,
        members: list[TeamMember],
        start_date: datetime,
        end_date: datetime,
        buffer_percent: float = 20.0,
    ) -> CapacityPlan:
        """Create capacity plan."""
        working_days = self._count_working_days(start_date, end_date)

        total_capacity = sum(
            m.capacity_hours_per_day * (m.availability_percent / 100) * working_days
            for m in members
            if m.is_active
        )

        allocated = sum(m.current_workload_hours for m in members if m.is_active)

        return CapacityPlan(
            name=f"Sprint {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}",
            start_date=start_date,
            end_date=end_date,
            team_members=[m.member_id for m in members if m.is_active],
            total_capacity_hours=total_capacity,
            allocated_hours=allocated,
            buffer_percent=buffer_percent,
        )

    def forecast_capacity(
        self,
        members: list[TeamMember],
        weeks_ahead: int = 4,
    ) -> list[CapacityPlan]:
        """Forecast capacity for upcoming periods."""
        plans = []
        current_date = datetime.now(UTC)

        for week in range(weeks_ahead):
            start = current_date + timedelta(weeks=week)
            end = start + timedelta(days=6)

            plan = self.create_plan(members, start, end)
            plans.append(plan)

        return plans

    def identify_bottlenecks(
        self,
        members: list[TeamMember],
        items: list[WorkItem],
    ) -> dict[str, Any]:
        """Identify capacity bottlenecks."""
        skill_demand: dict[str, float] = {}
        skill_supply: dict[str, float] = {}

        # Calculate demand
        for item in items:
            if item.status in (WorkItemStatus.BACKLOG, WorkItemStatus.READY):
                for skill in item.required_skills:
                    skill_demand[skill] = skill_demand.get(skill, 0) + item.estimated_hours

        # Calculate supply
        for member in members:
            if member.is_active:
                for skill in member.skills:
                    available = member.available_hours()
                    skill_supply[skill.name] = skill_supply.get(skill.name, 0) + available

        # Identify gaps
        bottlenecks = []
        for skill, demand in skill_demand.items():
            supply = skill_supply.get(skill, 0)
            if demand > supply:
                bottlenecks.append(
                    {
                        "skill": skill,
                        "demand_hours": demand,
                        "supply_hours": supply,
                        "gap_hours": demand - supply,
                        "gap_percent": ((demand - supply) / demand) * 100 if demand > 0 else 0,
                    }
                )

        return {
            "bottlenecks": sorted(bottlenecks, key=lambda x: x["gap_hours"], reverse=True),
            "total_demand": sum(skill_demand.values()),
            "total_supply": sum(skill_supply.values()),
            "skill_demand": skill_demand,
            "skill_supply": skill_supply,
        }

    def _count_working_days(self, start: datetime, end: datetime) -> int:
        """Count working days between dates (excluding weekends)."""
        days = 0
        current = start
        while current <= end:
            if current.weekday() < 5:  # Monday = 0, Friday = 4
                days += 1
            current += timedelta(days=1)
        return days


# =============================================================================
# Load Balancer
# =============================================================================


@dataclass
class LoadBalancer:
    """Balances workload across team."""

    def rebalance(
        self,
        members: list[TeamMember],
        items: list[WorkItem],
    ) -> list[dict[str, Any]]:
        """Suggest workload rebalancing moves."""
        moves = []

        # Find overloaded and underloaded members
        overloaded = [
            (m, m.utilization_percent()) for m in members if m.utilization_percent() > 100
        ]
        underloaded = [
            (m, m.utilization_percent()) for m in members if m.utilization_percent() < 60
        ]

        if not overloaded or not underloaded:
            return moves

        # Sort by utilization
        overloaded.sort(key=lambda x: x[1], reverse=True)
        underloaded.sort(key=lambda x: x[1])

        for over_member, over_util in overloaded:
            excess_hours = over_member.current_workload_hours - (
                over_member.capacity_hours_per_day * over_member.availability_percent / 100
            )

            # Find items that can be moved
            movable_items = [
                i
                for i in items
                if i.assigned_to == over_member.member_id and i.status == WorkItemStatus.BACKLOG
            ]

            for item in movable_items:
                if excess_hours <= 0:
                    break

                # Find suitable underloaded member
                for under_member, under_util in underloaded:
                    if under_member.available_hours() >= item.estimated_hours:
                        # Check skill match
                        optimizer = AssignmentOptimizer()
                        skill_score = optimizer._calculate_skill_score(item, under_member)

                        if skill_score >= 50:  # Acceptable skill match
                            moves.append(
                                {
                                    "item_id": item.item_id,
                                    "from_member": over_member.member_id,
                                    "to_member": under_member.member_id,
                                    "hours": item.estimated_hours,
                                    "skill_score": skill_score,
                                    "reason": f"Rebalance: {over_member.name} overloaded ({over_util:.0f}%), {under_member.name} available ({under_util:.0f}%)",
                                }
                            )

                            excess_hours -= item.estimated_hours
                            break

        return moves


# =============================================================================
# Workload Optimizer (Main Interface)
# =============================================================================


@dataclass
class WorkloadOptimizer:
    """Main workload optimization interface."""

    calculator: WorkloadCalculator = field(default_factory=WorkloadCalculator)
    assignment_optimizer: AssignmentOptimizer = field(default_factory=AssignmentOptimizer)
    capacity_planner: CapacityPlanner = field(default_factory=CapacityPlanner)
    load_balancer: LoadBalancer = field(default_factory=LoadBalancer)

    def analyze(
        self,
        members: list[TeamMember],
        items: list[WorkItem],
    ) -> dict[str, Any]:
        """Comprehensive workload analysis."""
        metrics = self.calculator.calculate_metrics(members, items)
        bottlenecks = self.capacity_planner.identify_bottlenecks(members, items)
        rebalance_suggestions = self.load_balancer.rebalance(members, items)

        return {
            "metrics": metrics,
            "bottlenecks": bottlenecks,
            "rebalance_suggestions": rebalance_suggestions,
            "health_score": self._calculate_health_score(metrics),
        }

    def optimize_assignments(
        self,
        members: list[TeamMember],
        items: list[WorkItem],
        strategy: AllocationStrategy = AllocationStrategy.BALANCED,
    ) -> OptimizationResult:
        """Optimize work assignments."""
        return self.assignment_optimizer.optimize(members, items, strategy)

    def plan_sprint(
        self,
        members: list[TeamMember],
        items: list[WorkItem],
        sprint_days: int = 14,
    ) -> dict[str, Any]:
        """Plan a sprint."""
        start = datetime.now(UTC)
        end = start + timedelta(days=sprint_days)

        capacity_plan = self.capacity_planner.create_plan(members, start, end)
        optimization = self.assignment_optimizer.optimize(members, items)
        metrics = self.calculator.calculate_metrics(members, items)

        # Calculate sprint feasibility
        total_estimated = sum(i.estimated_hours for i in items if i.status == WorkItemStatus.READY)
        feasibility = (
            min(100, (capacity_plan.available_capacity() / total_estimated * 100))
            if total_estimated > 0
            else 100
        )

        return {
            "capacity_plan": capacity_plan,
            "optimization": optimization,
            "metrics": metrics,
            "total_estimated_hours": total_estimated,
            "available_capacity": capacity_plan.available_capacity(),
            "feasibility_percent": feasibility,
            "recommendations": self._generate_sprint_recommendations(feasibility, metrics),
        }

    def _calculate_health_score(self, metrics: WorkloadMetrics) -> float:
        """Calculate overall workload health score."""
        score = 100.0

        # Penalize for imbalance
        if metrics.utilization_std_dev > 20:
            score -= min(30, metrics.utilization_std_dev - 20)

        # Penalize for overload
        if metrics.overloaded_members > 0:
            score -= metrics.overloaded_members * 10

        # Penalize for underutilization
        if metrics.average_utilization < 60:
            score -= (60 - metrics.average_utilization) * 0.5

        # Penalize for bottlenecks
        score -= len(metrics.bottleneck_skills) * 5

        return max(0, min(100, score))

    def _generate_sprint_recommendations(
        self,
        feasibility: float,
        metrics: WorkloadMetrics,
    ) -> list[str]:
        """Generate sprint planning recommendations."""
        recommendations = []

        if feasibility < 80:
            recommendations.append("Sprint may be over-committed - consider reducing scope")
        if feasibility > 120:
            recommendations.append("Team has excess capacity - consider adding more items")

        if metrics.overloaded_members > 0:
            recommendations.append("Redistribute work from overloaded team members")

        if metrics.bottleneck_skills:
            recommendations.append(f"Address skill gaps: {', '.join(metrics.bottleneck_skills)}")

        if metrics.utilization_std_dev > 25:
            recommendations.append("Balance workload more evenly across team")

        return recommendations


# =============================================================================
# Global Instances
# =============================================================================


workload_optimizer = WorkloadOptimizer()


__all__ = [
    # Enums
    "ResourceType",
    "SkillLevel",
    "WorkItemPriority",
    "WorkItemStatus",
    "AllocationStrategy",
    # Models
    "Skill",
    "TeamMember",
    "WorkItem",
    "Assignment",
    "CapacityPlan",
    "WorkloadMetrics",
    "OptimizationResult",
    # Components
    "WorkloadCalculator",
    "AssignmentOptimizer",
    "CapacityPlanner",
    "LoadBalancer",
    "WorkloadOptimizer",
    # Global instances
    "workload_optimizer",
]
