"""
Background worker module using ARQ for distributed task processing.

Note: Requires 'arq' package for full functionality.
"""

# ARQ is an optional dependency - graceful degradation if not installed
try:
    from jiraflow.worker.queue import get_pool, start_workers, stop_workers
    from jiraflow.worker.settings import WorkerSettings
    from jiraflow.worker.tasks import (
        process_ticket,
        process_ticket_created,
        process_webhook,
        run_triage,
        send_notification,
        sync_jira_project,
    )

    __all__ = [
        # Settings
        "WorkerSettings",
        # Queue Management
        "start_workers",
        "stop_workers",
        "get_pool",
        # Tasks
        "process_ticket",
        "process_ticket_created",
        "run_triage",
        "sync_jira_project",
        "send_notification",
        "process_webhook",
    ]
except ImportError:
    # ARQ not installed - worker module unavailable
    __all__: list[str] = []
