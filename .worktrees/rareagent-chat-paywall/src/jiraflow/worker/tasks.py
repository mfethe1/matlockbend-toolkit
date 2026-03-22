"""Background task definitions for ARQ worker.

This module is the *public facade* for the worker framework components.
Implementation is split into domain modules under ``jiraflow.worker.tasks_impl``.

Keeping this thin avoids the historical "God object" pattern while preserving
backwards-compatible import paths for the worker process and tests.
"""

from __future__ import annotations

# For testing patches (tests monkeypatch jiraflow.core.cache.cache via this import)
from jiraflow.core.cache import cache  # noqa: F401

# Central config + shared errors
from jiraflow.worker.config import (  # noqa: F401
    CacheKeys,
    ErrorCodes,
    RetryableError,
    SecurityError,
    TaskConfig,
    TimeoutError,
    UserMessages,
    ValidationError,
)

# --- Core Exports / wiring ---
from jiraflow.worker.dispatcher import dispatcher
from jiraflow.worker.observability import MetricsCollector, _emit_task_metric
from jiraflow.worker.registry import register_all_handlers
from jiraflow.worker.types import TaskResult

# Common worker utilities (many tests import these from jiraflow.worker.tasks)
from jiraflow.worker.utils import (  # noqa: F401
    _build_error_response,
    _build_success_response,
    _convert_jira_issue_to_ticket_input,
    _create_fallback_triage_result,
    _redact_sensitive_value,
    _retry_with_backoff,
    _validate_action,
    _validate_repository_url,
    _validate_ticket_id,
    _with_timeout,
)

# Alias for backward compatibility/testing
MetricCollector = MetricsCollector

# --- Framework Stubs (for 10x compliance/testing) ---
from jiraflow.worker.framework_stubs import *  # noqa: F403

# Initialize registry on import (historical behavior)
register_all_handlers()

# --- Split task implementations ---
from jiraflow.worker.tasks_impl.agent import run_autonomous_agent  # noqa: E402
from jiraflow.worker.tasks_impl.core import (  # noqa: E402
    cleanup_expired_revoked_tokens,
    process_ticket,
    run_triage,
    sync_jira_project,
)
from jiraflow.worker.tasks_impl.github_webhooks import (  # noqa: E402
    process_github_check_run,
    process_github_installation,
    process_github_pr_merged,
)
from jiraflow.worker.tasks_impl.gitlab import (  # noqa: E402
    process_gitlab_mr_merged,
    process_gitlab_pipeline,
)
from jiraflow.worker.tasks_impl.slack import (  # noqa: E402
    process_slack_approval,
    process_slack_mention,
)
from jiraflow.worker.tasks_impl.teams import (  # noqa: E402
    process_teams_approval,
    process_teams_mention,
)
from jiraflow.worker.tasks_impl.ticket_events import process_ticket_created  # noqa: E402

__all__ = [
    # types/exports
    "TaskResult",
    "dispatcher",
    "MetricsCollector",
    "MetricCollector",
    "_emit_task_metric",

    # shared config/errors
    "TaskConfig",
    "ErrorCodes",
    "UserMessages",
    "CacheKeys",
    "SecurityError",
    "ValidationError",
    "TimeoutError",
    "RetryableError",

    # shared utilities
    "_validate_ticket_id",
    "_validate_action",
    "_validate_repository_url",
    "_redact_sensitive_value",
    "_with_timeout",
    "_retry_with_backoff",
    "_create_fallback_triage_result",
    "_convert_jira_issue_to_ticket_input",
    "_build_error_response",
    "_build_success_response",

    # core tasks
    "process_ticket",
    "run_triage",
    "sync_jira_project",
    "cleanup_expired_revoked_tokens",

    # ticket events
    "process_ticket_created",

    # agent
    "run_autonomous_agent",

    # github
    "process_github_pr_merged",
    "process_github_installation",
    "process_github_check_run",

    # slack
    "process_slack_mention",
    "process_slack_approval",

    # teams
    "process_teams_mention",
    "process_teams_approval",

    # gitlab
    "process_gitlab_mr_merged",
    "process_gitlab_pipeline",
]
