"""
Task Registry

Imports and registers all available task handlers with the central dispatcher.
"""

from jiraflow.worker.dispatcher import dispatcher
from jiraflow.worker.handlers.ticket import ProcessTicketHandler
from jiraflow.worker.handlers.triage import TriageTaskHandler


def register_all_handlers():
    """Register all core task handlers."""
    dispatcher.register(TriageTaskHandler)
    dispatcher.register(ProcessTicketHandler)
