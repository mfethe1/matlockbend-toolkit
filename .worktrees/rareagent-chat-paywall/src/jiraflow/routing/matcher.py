"""
Skill matching and developer profiling for smart routing.
"""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class Skill(BaseModel):
    """A developer skill."""

    name: str
    level: float = 0.5  # 0-1 proficiency
    last_used: datetime | None = None
    ticket_count: int = 0  # Tickets completed with this skill


class DeveloperProfile(BaseModel):
    """Developer profile for skill-based routing."""

    id: UUID
    name: str
    email: str
    team_id: str | None = None

    # Skills
    skills: list[Skill] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    frameworks: list[str] = Field(default_factory=list)
    domains: list[str] = Field(default_factory=list)  # e.g., frontend, backend, ml

    # Performance metrics
    avg_resolution_time_hours: float = 24.0
    success_rate: float = 0.9
    current_workload: int = 0  # Active tickets
    max_workload: int = 5

    # Preferences
    preferred_ticket_types: list[str] = Field(default_factory=list)
    excluded_labels: list[str] = Field(default_factory=list)

    # Availability
    is_available: bool = True
    timezone: str = "UTC"
    working_hours: dict[str, Any] = Field(default_factory=dict)

    @property
    def availability_score(self) -> float:
        """Calculate availability score (0-1)."""
        if not self.is_available:
            return 0.0

        # Reduce score based on current workload
        workload_factor = 1 - (self.current_workload / self.max_workload)
        return max(0, min(1, workload_factor))

    def get_skill_level(self, skill_name: str) -> float:
        """Get proficiency level for a skill."""
        for skill in self.skills:
            if skill.name.lower() == skill_name.lower():
                return skill.level
        return 0.0


class TicketRequirements(BaseModel):
    """Requirements extracted from a ticket for routing."""

    skills_required: list[str] = Field(default_factory=list)
    languages_required: list[str] = Field(default_factory=list)
    frameworks_required: list[str] = Field(default_factory=list)
    domain: str | None = None
    complexity: str = "medium"
    priority: str = "medium"
    estimated_hours: float = 4.0


class RoutingMatch(BaseModel):
    """A potential assignment match."""

    developer: DeveloperProfile
    score: float  # 0-1 overall match score
    skill_match: float  # 0-1 skill alignment
    availability_match: float  # 0-1 availability
    workload_match: float  # 0-1 workload capacity
    reasons: list[str] = Field(default_factory=list)


class SkillMatcher:
    """
    Matches tickets to developers based on skills and availability.

    Features:
    - Multi-factor matching algorithm
    - Skill proficiency weighting
    - Workload balancing
    - Team and domain affinity
    """

    def __init__(self):
        self._weights = {
            "skill": 0.4,
            "availability": 0.25,
            "workload": 0.2,
            "performance": 0.15,
        }

    def find_matches(
        self,
        requirements: TicketRequirements,
        developers: list[DeveloperProfile],
        limit: int = 5,
    ) -> list[RoutingMatch]:
        """
        Find the best developer matches for a ticket.

        Args:
            requirements: Ticket requirements
            developers: Available developers
            limit: Maximum matches to return

        Returns:
            Sorted list of matches (best first)
        """
        matches = []

        for dev in developers:
            if not dev.is_available:
                continue

            match = self._calculate_match(dev, requirements)
            if match.score > 0.2:  # Minimum threshold
                matches.append(match)

        # Sort by score descending
        matches.sort(key=lambda m: m.score, reverse=True)

        return matches[:limit]

    def _calculate_match(
        self,
        developer: DeveloperProfile,
        requirements: TicketRequirements,
    ) -> RoutingMatch:
        """Calculate match score for a developer."""
        reasons = []

        # Skill match
        skill_score = self._calculate_skill_match(developer, requirements)
        if skill_score > 0.7:
            reasons.append(f"Strong skill match ({skill_score:.0%})")
        elif skill_score < 0.3:
            reasons.append(f"Limited skill coverage ({skill_score:.0%})")

        # Availability match
        availability_score = developer.availability_score
        if availability_score > 0.8:
            reasons.append("Highly available")
        elif availability_score < 0.3:
            reasons.append("Limited availability")

        # Workload match
        workload_score = self._calculate_workload_match(developer, requirements)
        if workload_score > 0.8:
            reasons.append("Good workload capacity")
        elif workload_score < 0.3:
            reasons.append("Near capacity")

        # Performance match
        performance_score = self._calculate_performance_match(developer, requirements)
        if developer.success_rate > 0.95:
            reasons.append("Excellent track record")

        # Calculate weighted total
        total_score = (
            skill_score * self._weights["skill"]
            + availability_score * self._weights["availability"]
            + workload_score * self._weights["workload"]
            + performance_score * self._weights["performance"]
        )

        return RoutingMatch(
            developer=developer,
            score=total_score,
            skill_match=skill_score,
            availability_match=availability_score,
            workload_match=workload_score,
            reasons=reasons,
        )

    def _calculate_skill_match(
        self,
        developer: DeveloperProfile,
        requirements: TicketRequirements,
    ) -> float:
        """Calculate skill alignment score."""
        if not requirements.skills_required:
            return 0.5  # Neutral if no skills required

        matches = 0
        total_weight = 0

        for skill in requirements.skills_required:
            weight = 1.0
            total_weight += weight

            level = developer.get_skill_level(skill)
            matches += level * weight

        # Check languages
        for lang in requirements.languages_required:
            total_weight += 0.5
            if lang.lower() in [l.lower() for l in developer.languages]:
                matches += 0.5

        # Check frameworks
        for fw in requirements.frameworks_required:
            total_weight += 0.5
            if fw.lower() in [f.lower() for f in developer.frameworks]:
                matches += 0.5

        # Check domain
        if requirements.domain and requirements.domain in developer.domains:
            matches += 0.5
            total_weight += 0.5

        if total_weight == 0:
            return 0.5

        return matches / total_weight

    def _calculate_workload_match(
        self,
        developer: DeveloperProfile,
        requirements: TicketRequirements,
    ) -> float:
        """Calculate workload capacity score."""
        remaining_capacity = developer.max_workload - developer.current_workload

        if remaining_capacity <= 0:
            return 0.0

        # Consider ticket complexity
        complexity_weight = {
            "low": 0.5,
            "medium": 1.0,
            "high": 2.0,
        }.get(requirements.complexity, 1.0)

        effective_capacity = remaining_capacity / complexity_weight

        return min(1.0, effective_capacity / 2)  # Cap at 1.0

    def _calculate_performance_match(
        self,
        developer: DeveloperProfile,
        requirements: TicketRequirements,
    ) -> float:
        """Calculate performance alignment score."""
        # Base on success rate
        score = developer.success_rate

        # Adjust for priority (high priority needs reliable devs)
        if requirements.priority in ["high", "highest"]:
            score = score**0.5  # Amplify differences at high end
        elif requirements.priority in ["low", "lowest"]:
            score = score**2  # Less strict for low priority

        return score

    def extract_requirements(
        self,
        ticket_data: dict[str, Any],
        triage_result: dict[str, Any] | None = None,
    ) -> TicketRequirements:
        """
        Extract routing requirements from ticket data.

        Uses NLP and pattern matching to identify required skills.
        """
        requirements = TicketRequirements()

        # Extract from labels
        labels = ticket_data.get("labels", [])
        label_skills = {
            "frontend": ["javascript", "react", "css"],
            "backend": ["python", "api", "database"],
            "devops": ["docker", "kubernetes", "ci-cd"],
            "ml": ["machine-learning", "python", "data"],
        }

        for label in labels:
            label_lower = label.lower()
            for domain, skills in label_skills.items():
                if domain in label_lower:
                    requirements.domain = domain
                    requirements.skills_required.extend(skills)

        # Extract from components
        components = ticket_data.get("components", [])
        for comp in components:
            requirements.skills_required.append(comp.lower())

        # Use triage code localization for language detection
        if triage_result and "code_localization" in triage_result:
            loc = triage_result["code_localization"]
            for file in loc.get("suggested_files", []):
                ext = file.split(".")[-1] if "." in file else ""
                ext_to_lang = {
                    "py": "python",
                    "js": "javascript",
                    "ts": "typescript",
                    "java": "java",
                    "go": "go",
                    "rs": "rust",
                }
                if ext in ext_to_lang:
                    requirements.languages_required.append(ext_to_lang[ext])

        # Deduplicate
        requirements.skills_required = list(set(requirements.skills_required))
        requirements.languages_required = list(set(requirements.languages_required))

        # Set complexity from triage
        if triage_result and "complexity" in triage_result:
            requirements.complexity = triage_result["complexity"].get("level", "medium")

        # Set priority from ticket
        requirements.priority = ticket_data.get("priority", "medium").lower()

        return requirements
