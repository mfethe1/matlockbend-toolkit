"""
Smart ticket routing and auto-assignment module.
"""

from jiraflow.routing.engine import (
    RoutingDecision,
    RoutingEngine,
    RoutingRule,
    routing_engine,
)
from jiraflow.routing.matcher import (
    DeveloperProfile,
    RoutingMatch,
    Skill,
    SkillMatcher,
    TicketRequirements,
)

__all__ = [
    # Engine
    "RoutingDecision",
    "RoutingEngine",
    "RoutingRule",
    "routing_engine",
    # Matcher
    "DeveloperProfile",
    "RoutingMatch",
    "Skill",
    "SkillMatcher",
    "TicketRequirements",
]
