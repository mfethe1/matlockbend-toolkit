"""
Natural language processing for ticket management.
"""

from jiraflow.nlp.interface import (
    ActionResult,
    ConversationContext,
    Entity,
    IntentType,
    NaturalLanguageProcessor,
    ParsedIntent,
    nlp,
)

__all__ = [
    "IntentType",
    "Entity",
    "ParsedIntent",
    "ActionResult",
    "ConversationContext",
    "NaturalLanguageProcessor",
    "nlp",
]
