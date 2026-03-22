"""
Centralized Configuration for Worker Tasks.
"""

import os
import re
import warnings

import structlog

logger = structlog.get_logger()

# Constants
ALLOWED_ACTIONS: set[str] = {"analyze", "fix", "both"}
# Security Patterns
TICKET_ID_PATTERN = re.compile(r"^[A-Z][A-Z0-9_]+-\d+$")
REPOSITORY_URL_PATTERN = re.compile(
    r"^https://github\.com/[a-zA-Z0-9\._-]+/[a-zA-Z0-9\._-]+(?:\.git)?$"
)


class RetryableError(Exception):
    """Exception that triggers a task retry."""

    def __init__(self, message: str, original_error: Exception | None = None):
        super().__init__(message)
        self.original_error = original_error


class SecurityError(Exception):
    """Exception raised for security validation failures."""

    def __init__(self, field: str, reason: str):
        self.field = field
        self.reason = reason
        super().__init__(f"Invalid {field}: {reason}")


class ValidationError(Exception):
    """Exception raised for input validation failures."""

    pass


class TimeoutError(Exception):
    """Exception raised when an operation times out."""

    def __init__(self, operation: str, timeout: float):
        self.operation = operation
        self.timeout = timeout
        super().__init__(f"Operation '{operation}' timed out after {timeout}s")


class TaskConfig:
    """Centralized configuration for worker tasks."""

    # Circuit breaker: Jira API
    JIRA_CB_FAILURE_THRESHOLD: int = 5
    JIRA_CB_SUCCESS_THRESHOLD: int = 3
    JIRA_CB_TIMEOUT: float = 30.0

    # Circuit breaker: Claude/AI API
    CLAUDE_CB_FAILURE_THRESHOLD: int = 3
    CLAUDE_CB_SUCCESS_THRESHOLD: int = 2
    CLAUDE_CB_TIMEOUT: float = 60.0

    # Cache TTLs (seconds)
    CACHE_TICKET_ANALYSIS_TTL: int = 300  # 5 minutes
    CACHE_TRIAGE_RESULT_TTL: int = 3600  # 1 hour

    # Documentation
    ERROR_DOCS_BASE_URL: str = "https://docs.jiraflow.ai/errors"

    # RELIABILITY: Retry configuration
    RETRY_MAX_ATTEMPTS: int = 3
    RETRY_BASE_DELAY: float = 1.0  # seconds
    RETRY_MAX_DELAY: float = 30.0  # seconds
    RETRY_EXPONENTIAL_BASE: float = 2.0

    # RELIABILITY: Timeout configuration
    JIRA_API_TIMEOUT: float = 30.0  # seconds
    CLAUDE_API_TIMEOUT: float = 120.0  # seconds (AI can be slow)
    DB_QUERY_TIMEOUT: float = 10.0  # seconds

    # RELIABILITY: Graceful degradation
    ENABLE_PARTIAL_RESULTS: bool = True  # Return partial results on non-critical failures
    ENABLE_FALLBACK_TRIAGE: bool = True  # Use simplified triage if AI fails

    # OBSERVABILITY: Tracing and metrics configuration
    ENABLE_TRACING: bool = True  # Enable distributed tracing
    TRACE_SAMPLE_RATE: float = 1.0  # 1.0 = 100% sampling, 0.1 = 10%
    METRIC_PREFIX: str = "jiraflow"  # Prefix for all metrics
    LOG_LEVEL: str = "INFO"  # Minimum log level
    ENABLE_PERFORMANCE_LOGGING: bool = True  # Log detailed performance timings
    SLOW_OPERATION_THRESHOLD_MS: float = 1000.0  # Log warning for slow operations

    @classmethod
    def _load_from_env(cls) -> None:
        """Load configuration overrides from environment variables."""
        env_mappings = {
            "JIRAFLOW_JIRA_CB_FAILURE_THRESHOLD": ("JIRA_CB_FAILURE_THRESHOLD", int),
            "JIRAFLOW_JIRA_CB_SUCCESS_THRESHOLD": ("JIRA_CB_SUCCESS_THRESHOLD", int),
            "JIRAFLOW_JIRA_CB_TIMEOUT": ("JIRA_CB_TIMEOUT", float),
            "JIRAFLOW_CLAUDE_CB_FAILURE_THRESHOLD": (
                "CLAUDE_CB_FAILURE_THRESHOLD",
                int,
            ),
            "JIRAFLOW_CLAUDE_CB_SUCCESS_THRESHOLD": (
                "CLAUDE_CB_SUCCESS_THRESHOLD",
                int,
            ),
            "JIRAFLOW_CLAUDE_CB_TIMEOUT": ("CLAUDE_CB_TIMEOUT", float),
            "JIRAFLOW_CACHE_TICKET_TTL": ("CACHE_TICKET_ANALYSIS_TTL", int),
            "JIRAFLOW_CACHE_TRIAGE_TTL": ("CACHE_TRIAGE_RESULT_TTL", int),
            "JIRAFLOW_ERROR_DOCS_URL": ("ERROR_DOCS_BASE_URL", str),
            "JIRAFLOW_RETRY_MAX_ATTEMPTS": ("RETRY_MAX_ATTEMPTS", int),
            "JIRAFLOW_RETRY_BASE_DELAY": ("RETRY_BASE_DELAY", float),
            "JIRAFLOW_RETRY_MAX_DELAY": ("RETRY_MAX_DELAY", float),
            "JIRAFLOW_JIRA_API_TIMEOUT": ("JIRA_API_TIMEOUT", float),
            "JIRAFLOW_CLAUDE_API_TIMEOUT": ("CLAUDE_API_TIMEOUT", float),
            "JIRAFLOW_DB_QUERY_TIMEOUT": ("DB_QUERY_TIMEOUT", float),
            "JIRAFLOW_ENABLE_PARTIAL_RESULTS": (
                "ENABLE_PARTIAL_RESULTS",
                lambda x: x.lower() in ("true", "1", "yes"),
            ),
            "JIRAFLOW_ENABLE_FALLBACK_TRIAGE": (
                "ENABLE_FALLBACK_TRIAGE",
                lambda x: x.lower() in ("true", "1", "yes"),
            ),
            "JIRAFLOW_ENABLE_TRACING": (
                "ENABLE_TRACING",
                lambda x: x.lower() in ("true", "1", "yes"),
            ),
            "JIRAFLOW_TRACE_SAMPLE_RATE": ("TRACE_SAMPLE_RATE", float),
            "JIRAFLOW_METRIC_PREFIX": ("METRIC_PREFIX", str),
            "JIRAFLOW_LOG_LEVEL": ("LOG_LEVEL", str),
            "JIRAFLOW_ENABLE_PERFORMANCE_LOGGING": (
                "ENABLE_PERFORMANCE_LOGGING",
                lambda x: x.lower() in ("true", "1", "yes"),
            ),
            "JIRAFLOW_SLOW_OPERATION_THRESHOLD_MS": ("SLOW_OPERATION_THRESHOLD_MS", float),
        }

        for env_var, (attr_name, type_fn) in env_mappings.items():
            value = os.environ.get(env_var)
            if value is not None:
                try:
                    setattr(cls, attr_name, type_fn(value))
                except (ValueError, TypeError) as e:
                    logger.warning(
                        "config_override_invalid",
                        env_var=env_var,
                        value=value,
                        error=str(e),
                    )


# Load environment overrides on module import
TaskConfig._load_from_env()


class ErrorCodes:
    """Standardized error codes for task responses."""

    JIRA_NO_INTEGRATION = "JIRA_001"
    JIRA_FETCH_FAILED = "JIRA_002"
    JIRA_AUTH_INVALID = "JIRA_003"
    DB_UNAVAILABLE = "DB_001"
    DB_QUERY_FAILED = "DB_002"
    TRIAGE_INVALID_INPUT = "TRIAGE_001"
    TRIAGE_ANALYSIS_FAILED = "TRIAGE_002"
    SYNC_RUNTIME_ERROR = "SYNC_001"
    SYNC_FAILED = "SYNC_002"
    NOTIF_INVALID_TYPE = "NOTIF_001"
    NOTIF_SEND_FAILED = "NOTIF_002"
    WEBHOOK_INVALID_PAYLOAD = "WEBHOOK_001"
    WEBHOOK_PROCESSING_FAILED = "WEBHOOK_002"
    CIRCUIT_OPEN_JIRA = "CIRCUIT_001"
    CIRCUIT_OPEN_CLAUDE = "CIRCUIT_002"
    SECURITY_INVALID_TICKET_ID = "SEC_001"
    SECURITY_INVALID_ACTION = "SEC_002"
    SECURITY_INVALID_REPOSITORY_URL = "SEC_003"
    SECURITY_INPUT_VALIDATION_FAILED = "SEC_999"
    TIMEOUT_JIRA = "TIMEOUT_001"
    TIMEOUT_CLAUDE = "TIMEOUT_002"
    TIMEOUT_DB = "TIMEOUT_003"
    RETRY_EXHAUSTED = "RETRY_001"
    FALLBACK_USED = "FALLBACK_001"
    TRACE_CONTEXT_MISSING = "OBS_001"
    METRIC_EMISSION_FAILED = "OBS_002"
    SPAN_CONTEXT_ERROR = "OBS_003"
    VALIDATION_ERROR = "VAL_001"
    RUNTIME_ERROR = "SYS_001"
    UNEXPECTED_ERROR = "SYS_999"


class UserMessages:
    """User-friendly messages for task responses."""

    PROGRESS_STAGES = {
        "validating": "Validating your request...",
        "fetching": "Fetching ticket details from Jira...",
        "analyzing": "Running AI analysis on the ticket...",
        "dispatching": "Setting up automated fix...",
        "caching": "Saving results...",
        "complete": "Processing complete!",
    }

    STATUS_DESCRIPTIONS = {
        "analyzed": "Your ticket has been analyzed successfully.",
        "dispatched": "An automated fix has been started for this ticket.",
        "cached": "Results retrieved from recent analysis.",
        "error": "Something went wrong. See details below.",
    }

    HELP_RESOURCES = {
        "documentation": "https://docs.jiraflow.ai/guide",
        "api_reference": "https://docs.jiraflow.ai/api",
        "support": "https://support.jiraflow.ai",
        "status_page": "https://status.jiraflow.ai",
        "faq": "https://docs.jiraflow.ai/faq",
    }

    @staticmethod
    def get_next_steps(result: dict) -> list[str]:
        steps = []
        if result.get("status") == "error":
            if result.get("retryable"):
                steps.append("Wait a moment and try again.")
            steps.append(
                f"If the problem persists, contact support with code: {result.get('error_code', 'UNKNOWN')}"
            )
            return steps

        automation_ready = result.get("automation_ready", False)
        dispatched = result.get("dispatched", False)
        triage_score = result.get("triage_score", 0)
        risk_level = result.get("risk_level", "unknown")

        if dispatched:
            steps.append(
                "An automated fix is in progress. You'll be notified when it's ready for review."
            )
            steps.append("Check your pull requests for the proposed changes.")
        elif automation_ready and not dispatched:
            steps.append(
                "This ticket is ready for automation! Use action='fix' to start an automated fix."
            )
        elif triage_score >= 70:
            steps.append(
                "This ticket has a high automation score. Consider enabling auto-dispatch for similar tickets."
            )
        else:
            steps.append("Review the analysis results below to understand the ticket complexity.")

        if risk_level in ["high", "critical"]:
            steps.append(
                f"⚠️ This ticket has {risk_level} risk. Extra review is recommended before deployment."
            )

        return steps

    @staticmethod
    def get_recovery_actions(error_code: str) -> list[str]:
        # Simplified for brevity, copied core mapping
        recovery_map = {
            "JIRA_001": [
                "Go to Settings > Integrations > Jira",
                "Click 'Reconnect' to refresh your Jira connection",
            ],
            "JIRA_002": ["Check that the ticket ID is correct", "Verify permission"],
            "SEC_001": ["Check ticket ID format: PROJECT-123"],
            "TIMEOUT_001": ["Wait a moment and try again"],
        }
        return recovery_map.get(error_code, ["Contact support if this error persists"])


class CacheKeys:
    """Centralized cache key patterns."""

    @staticmethod
    def ticket_analysis(ticket_id: str) -> str:
        return f"ticket:{ticket_id}:analysis"

    @staticmethod
    def triage_result(ticket_id: str) -> str:
        return f"triage:{ticket_id}:result"

    @property
    def TICKET_ANALYSIS_TTL(self) -> int:
        warnings.warn("Use TaskConfig.CACHE_TICKET_ANALYSIS_TTL", DeprecationWarning, stacklevel=2)
        return TaskConfig.CACHE_TICKET_ANALYSIS_TTL
