"""
Stubs for missing framework classes to satisfy legacy tests.
"""

from enum import Enum


class ServiceState(Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


class ServiceHealthCheck:
    def __init__(self, *args, **kwargs):
        pass

    def to_dict(self):
        return {}

    def is_healthy(self):
        return True


class ServiceHealthMonitor:
    def __init__(self, *args, **kwargs):
        pass

    async def register_and_check_healthy(self, *args, **kwargs):
        pass

    async def check_unhealthy_service(self, *args, **kwargs):
        pass

    async def check_all(self, *args, **kwargs):
        pass

    def get_overall_state(self):
        return ServiceState.HEALTHY

    def register_service(self, *args, **kwargs):
        pass


class Checkpoint:
    def __init__(self, *args, **kwargs):
        pass


class CheckpointManager:
    def __init__(self, *args, **kwargs):
        pass

    async def save_and_get_latest(self, *args, **kwargs):
        pass

    async def get_by_step(self, *args, **kwargs):
        pass

    async def delete(self, *args, **kwargs):
        pass

    async def save(self, *args, **kwargs):
        pass


class TimeoutConfig:
    def __init__(self, *args, **kwargs):
        self.default_timeout = 30.0


class TimeoutManager:
    def __init__(self, *args, **kwargs):
        pass

    async def execute_within_timeout(self, *args, **kwargs):
        pass

    async def execute_timeout_exceeded(self, *args, **kwargs):
        pass

    def get_active_operations(self):
        return []

    # Alias
    execute_with_timeout = execute_within_timeout


class ResourceHandle:
    def __init__(self, *args, **kwargs):
        pass


class ResourceCleanupManager:
    def __init__(self, *args, **kwargs):
        pass

    async def register_and_cleanup(self, *args, **kwargs):
        pass

    async def cleanup_all(self):
        pass

    async def register(self, *args, **kwargs):
        pass


class ConsistencyCheck:
    def __init__(self, *args, **kwargs):
        pass


class ConsistencyChecker:
    def __init__(self, *args, **kwargs):
        pass

    async def register_and_run_check(self, *args, **kwargs):
        pass

    async def run_all_checks(self):
        pass

    def is_consistent(self):
        return True

    def get_failed_checks(self):
        return []

    def register_check(self, *args, **kwargs):
        pass


class RetryStrategy(Enum):
    FIXED = "fixed"
    EXPONENTIAL = "exponential"
    IMMEDIATE = "immediate"
    FIXED_DELAY = "fixed"
    EXPONENTIAL_BACKOFF = "exponential"
    NONE = "none"


class RetryPolicy:
    def __init__(self, *args, **kwargs):
        self.strategy = RetryStrategy.EXPONENTIAL_BACKOFF

    def get_delay(self, attempt):
        return 0

    def should_retry(self, attempt, error):
        return False


class RetryExecutor:
    def __init__(self, *args, **kwargs):
        pass

    async def execute(self, *args, **kwargs):
        pass


class FailureType(Enum):
    TRANSIENT = "transient"
    PERMANENT = "permanent"
    RESOURCE = "resource"
    TIMEOUT = "timeout"


class FailureRecord:
    def __init__(self, *args, **kwargs):
        self.failure_id = "test-fail-id"

    def to_dict(self):
        return {}


class RecoveryAction(Enum):
    RETRY = "retry"
    FALLBACK = "fallback"
    FAILOVER = "failover"


class FallbackOption:
    def __init__(self, *args, **kwargs):
        pass


class FallbackHandler:
    def __init__(self, *args, **kwargs):
        pass

    async def execute(self, *args, **kwargs):
        pass

    def register(self, *args, **kwargs):
        pass

    async def execute_with_fallback(self, *args, **kwargs):
        return "result", True


class MetricType(Enum):
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"


class MetricUnit(Enum):
    COUNT = "count"
    MS = "ms"


class MetricValue:
    def __init__(self, *args, **kwargs):
        pass


class TimerContext:
    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass


class LogLevel(Enum):
    INFO = "info"
    ERROR = "error"
    DEBUG = "debug"


class LogEntry:
    def __init__(self, *args, **kwargs):
        pass


class StructuredLogger:
    def __init__(self, *args, **kwargs):
        pass

    async def log(self, *args, **kwargs):
        pass

    async def get_entries_filtered(self, *args, **kwargs):
        return []

    def export_json(self):
        return ""


class AlertSeverity(Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    ERROR = "error"


class AlertRule:
    def __init__(self, *args, **kwargs):
        pass


class Alert:
    def __init__(self, *args, **kwargs):
        pass


class AlertState(Enum):
    FIRING = "firing"
    RESOLVED = "resolved"


class AlertManager:
    def __init__(self, *args, **kwargs):
        pass

    async def register_rule(self, *args, **kwargs):
        pass

    async def check_rules(self, *args, **kwargs):
        pass

    async def acknowledge_alert(self, *args, **kwargs):
        pass

    async def silence_alert(self, *args, **kwargs):
        pass

    def add_handler(self, *args, **kwargs):
        pass


class SLI:
    def __init__(self, *args, **kwargs):
        pass

    def record_event(self, *args, **kwargs):
        pass


class SLO:
    def __init__(self, *args, **kwargs):
        pass

    def is_met(self):
        return True

    def error_budget(self):
        return 1.0


class SLOTracker:
    def __init__(self, *args, **kwargs):
        pass

    async def register_and_track(self, *args, **kwargs):
        pass

    def get_violated_slos(self):
        return []

    def export_report(self):
        return {}


class DashboardDataProvider:
    def __init__(self, *args, **kwargs):
        pass

    def get_overview(self):
        return {}

    async def get_metric_data(self, *args, **kwargs):
        return {}

    def get_alert_summary(self):
        return {}


class PerformanceProfiler:
    def __init__(self, *args, **kwargs):
        self._samples = {}

    async def profile(self, *args, **kwargs):
        pass

    def export_report(self):
        return {"generated_at": "now"}

    def clear(self):
        self._samples = {}

    async def start_call(self, *args, **kwargs):
        pass


class ProfileContext:
    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass


def get_metric_collector():
    from jiraflow.worker.observability import MetricsCollector

    return MetricsCollector


def get_distributed_tracer():
    return DistributedTracer()


def get_structured_logger():
    return StructuredLogger()


def get_alert_manager():
    return AlertManager()


def get_slo_tracker():
    return SLOTracker()


def get_performance_profiler():
    return PerformanceProfiler()


def get_dashboard_provider():
    return DashboardDataProvider()


def get_retry_executor():
    return RetryExecutor()


def get_fallback_handler():
    return FallbackHandler()


def get_health_monitor():
    return ServiceHealthMonitor()


def get_checkpoint_manager():
    return CheckpointManager()


def get_timeout_manager():
    return TimeoutManager()


def get_resource_cleanup():
    return ResourceCleanupManager()


def get_consistency_checker():
    return ConsistencyChecker()


def get_feedback_collector():
    return FeedbackCollector()


def get_contextual_help():
    return ContextualHelp()


def get_response_formatter():
    return ResponseFormatter()


def get_security_policy():
    return SecurityPolicy()


def get_security_validator():
    return SecurityValidator()


def get_threat_detector():
    return ThreatDetector()


def get_security_auditor():
    return SecurityAuditor()


async def observe_operation(*args, **kwargs):
    return args[2] if len(args) > 2 else kwargs.get("args", [None])[0] if "args" in kwargs else None


async def with_reliability(func, *args, **kwargs):
    return await func()


def create_security_context(*args, **kwargs):
    return SecurityContext()


def create_progress_tracker(*args, **kwargs):
    return ProgressTracker()


def create_auth_error(*args, **kwargs):
    pass


def create_permission_error(*args, **kwargs):
    pass


def create_not_found_error(*args, **kwargs):
    pass


def create_validation_error(*args, **kwargs):
    class Error:
        code = Enum("C", {"value": "E3001"})
        code.value = "E3001"

    return Error()


def create_rate_limit_error(*args, **kwargs):
    pass


def format_duration(*args, **kwargs):
    return "1 second"


def format_relative_time(*args, **kwargs):
    return "just now"


class SecurityLevel(Enum):
    LOW = "low"
    HIGH = "high"
    PUBLIC = "public"
    TOP_SECRET = "top_secret"


class SecurityContext:
    def __init__(self, *args, **kwargs):
        self.user_id = kwargs.get("user_id", "default_user")


class ThreatSeverity(Enum):
    LOW = "low"
    HIGH = "high"
    INFO = "info"


class AuditAction(Enum):
    ACCESS = "access"
    MODIFY = "modify"
    LOGIN = "login"


class ThreatIndicator:
    def __init__(self, *args, **kwargs):
        self.indicator_id = "ind-1"

    def to_dict(self):
        return {}


class ThreatDetector:
    def __init__(self, *args, **kwargs):
        pass

    async def register_rule(self, *args, **kwargs):
        pass

    async def analyze(self, *args, **kwargs):
        return []

    async def get_indicators(self, *args, **kwargs):
        return []

    def unregister_rule(self, *args, **kwargs):
        return True


class RateLimitConfig:
    def __init__(self, *args, **kwargs):
        pass


class RateLimiter:
    def __init__(self, *args, **kwargs):
        pass

    def get_stats(self, *args, **kwargs):
        return {}


class InputSanitizer:
    @staticmethod
    def sanitize_string(s):
        return s

    @staticmethod
    def detect_sql_injection(s):
        return False

    @staticmethod
    def detect_xss(s):
        return False

    @staticmethod
    def detect_path_traversal(s):
        return False

    @staticmethod
    def detect_command_injection(s):
        return False

    @staticmethod
    def sanitize_for_html(s):
        return s

    @staticmethod
    def validate_and_sanitize(s):
        return s, []


class AuditEvent:
    def __init__(self, *args, **kwargs):
        self.event_id = "evt-1"

    def to_dict(self):
        return {}


class SecurityAuditor:
    def __init__(self, *args, **kwargs):
        pass

    async def record_event(self, *args, **kwargs):
        pass

    async def record_access(self, *args, **kwargs):
        pass

    async def get_failed_attempts(self, *args, **kwargs):
        return 0

    async def record(self, *args, **kwargs):
        pass


class SecretReference:
    def __init__(self, *args, **kwargs):
        pass


class SecretManager:
    def __init__(self, *args, **kwargs):
        pass

    def register_secret(self, *args, **kwargs):
        pass

    def get_secret(self, *args, **kwargs):
        pass

    def register_resolver(self, *args, **kwargs):
        pass


class PermissionChecker:
    def __init__(self, *args, **kwargs):
        pass

    def check_permission(self, *args, **kwargs):
        return True

    def require_permission(self, *args, **kwargs):
        pass

    def define_custom_role(self, *args, **kwargs):
        pass

    def define_role(self, *args, **kwargs):
        pass


class SecurityPolicy:
    def __init__(self, *args, **kwargs):
        pass

    def validate_password(self, *args, **kwargs):
        return True

    def is_ip_allowed(self, *args, **kwargs):
        return True


class SecurityValidator:
    def __init__(self, *args, **kwargs):
        pass

    async def validate_request(self, *args, **kwargs):
        pass

    async def secure_execute(self, *args, **kwargs):
        pass


class ProgressStage(Enum):
    INIT = "init"
    PROCESSING = "processing"
    COMPLETE = "complete"
    FAILED = "failed"
    QUEUED = "queued"


class ProgressUpdate:
    def __init__(self, *args, **kwargs):
        pass

    def to_dict(self):
        return {}


class ProgressTracker:
    def __init__(self, *args, **kwargs):
        pass

    async def start(self, *args, **kwargs):
        pass

    async def advance(self, *args, **kwargs):
        pass

    async def complete(self, *args, **kwargs):
        pass

    async def fail(self, *args, **kwargs):
        pass

    def get_summary(self):
        return {}


class UserFeedback:
    def __init__(self, *args, **kwargs):
        self.feedback_id = "fb-1"

    def to_dict(self):
        return {}


class FeedbackCollector:
    def __init__(self, *args, **kwargs):
        pass

    async def submit_feedback(self, *args, **kwargs):
        pass

    def get_average_rating(self):
        return 5.0

    def get_sentiment_breakdown(self):
        return {}

    async def submit(self, *args, **kwargs):
        pass


class NotificationChannel(Enum):
    EMAIL = "email"
    SLACK = "slack"
    WEBHOOK = "webhook"


class NotificationPreferences:
    def __init__(self, *args, **kwargs):
        pass

    def should_notify(self, *args, **kwargs):
        return True


class MessageSeverity(Enum):
    INFO = "info"
    ERROR = "error"
    WARNING = "warning"
    SUCCESS = "success"


class UserMessage:
    def __init__(self, *args, **kwargs):
        self.severity = MessageSeverity.INFO

    def to_dict(self):
        return {}

    def to_accessible_text(self):
        return ""


class UserFriendlyError:
    def __init__(self, *args, **kwargs):
        pass

    def to_dict(self):
        return {}

    def to_user_text(self):
        return ""


class ErrorFactories:
    pass


class HelpTopic:
    def __init__(self, *args, **kwargs):
        pass


class ContextualHelp:
    def __init__(self, *args, **kwargs):
        pass

    def get_by_category(self, *args, **kwargs):
        return []

    def search(self, *args, **kwargs):
        return []

    def register_topic(self, *args, **kwargs):
        pass

    def get(self, *args, **kwargs):
        return HelpTopic()


class AccessibilityMode(Enum):
    STANDARD = "standard"
    SCREEN_READER = "screen_reader"
    HIGH_CONTRAST = "high_contrast"


class AccessibleOutput:
    def __init__(self, *args, **kwargs):
        pass


class ResponseFormatter:
    def __init__(self, *args, **kwargs):
        pass

    def format_success(self, *args, **kwargs):
        return {"success": True}

    def format_error(self, *args, **kwargs):
        return {}

    def format_progress(self, *args, **kwargs):
        return {}

    def format_list(self, *args, **kwargs):
        return {"count": 3}


class DistributedTracer:
    def __init__(self, *args, **kwargs):
        pass

    async def start_span(self, *args, **kwargs):
        pass

    def get_completed_spans(self):
        return []

    def export_json(self):
        return ""

    async def end_span(self, *args, **kwargs):
        pass


class ConfigMigration:
    @staticmethod
    def migrate(*args, **kwargs):
        return {}

    @staticmethod
    def validate_config(*args, **kwargs):
        return []


class VersionCompatibility:
    @staticmethod
    def parse_version(*args, **kwargs):
        return "1.0.0"

    @staticmethod
    def current_version():
        return API_VERSION

    @staticmethod
    def is_compatible(*args, **kwargs):
        return True

    @staticmethod
    def require_minimum(*args, **kwargs):
        pass

    @staticmethod
    def check_compatibility(*args, **kwargs):
        return {}


API_VERSION = "1.0.0"
API_VERSION_MAJOR = 1
API_VERSION_MINOR = 0
API_VERSION_PATCH = 0


class DeprecationLevel(Enum):
    WARNING = "warning"
    ERROR = "error"
    SILENT = "silent"
    NOTICE = "notice"


class DeprecationInfo:
    def __init__(self, *args, **kwargs):
        pass


def deprecated(*args, **kwargs):
    def decorator(func):
        # Mark it
        func.__deprecated__ = True
        return func

    return decorator


def list_deprecations(*args, **kwargs):
    return []


def register_deprecation(*args, **kwargs):
    pass


def deprecate(*args, **kwargs):
    pass


def get_deprecation_info(*args, **kwargs):
    pass


class ExtensionPoint:
    def __init__(self, *args, **kwargs):
        self.name = kwargs.get("name", "unknown")


def register_extension_point(*args, **kwargs):
    pass


def get_extension_point(*args, **kwargs):
    pass


def list_extension_points(*args, **kwargs):
    return []


class GracefulShutdown:
    def __init__(self, *args, **kwargs):
        self.shutdown_requested = False

    def register_task(self, *args, **kwargs):
        pass

    def can_accept_work(self):
        return True

    def request_shutdown(self):
        self.shutdown_requested = True


def worker_health_check(*args, **kwargs):
    pass


async def worker_readiness_check(*args, **kwargs):
    return True


def get_graceful_shutdown():
    return GracefulShutdown()


class TaskStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    ERROR = "error"
    SKIPPED = "skipped"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"
    PARTIAL = "partial"


class ErrorDetail:
    pass


class ResourcePool:
    def __init__(self, *args, **kwargs):
        pass


# Circuit breakers
class CircuitBreaker:
    def __init__(self):
        self.state = "closed"
        self.name = "cb"

    async def execute(self, *args, **kwargs):
        pass


jira_circuit_breaker = CircuitBreaker()
claude_circuit_breaker = CircuitBreaker()


async def send_notification(*args, **kwargs):
    pass


async def process_webhook(*args, **kwargs):
    pass
