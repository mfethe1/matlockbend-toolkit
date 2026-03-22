"""
Structured logging infrastructure.
"""

import json
import logging
import sys
import traceback
from collections.abc import Callable
from datetime import datetime
from enum import Enum
from functools import wraps
from typing import Any, TypeVar

import structlog
from pydantic import BaseModel, Field

T = TypeVar("T")


class LogLevel(str, Enum):
    """Log levels."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LogFormat(str, Enum):
    """Log output formats."""

    JSON = "json"
    CONSOLE = "console"
    PLAIN = "plain"


class LogConfig(BaseModel):
    """Logging configuration."""

    level: LogLevel = LogLevel.INFO
    format: LogFormat = LogFormat.JSON
    output: str = "stdout"  # stdout, stderr, or file path
    include_timestamp: bool = True
    include_caller: bool = True
    include_trace_id: bool = True
    redact_patterns: list[str] = Field(
        default_factory=lambda: [
            r"password[\"']?\s*[:=]\s*[\"']?[^\"'\s]+",
            r"api[_-]?key[\"']?\s*[:=]\s*[\"']?[^\"'\s]+",
            r"secret[\"']?\s*[:=]\s*[\"']?[^\"'\s]+",
            r"token[\"']?\s*[:=]\s*[\"']?[^\"'\s]+",
            r"bearer\s+[a-zA-Z0-9\-_]+",
        ]
    )
    max_message_length: int = 10000
    sampling_rate: float = 1.0  # 1.0 = log all, 0.1 = log 10%


class LogEntry(BaseModel):
    """A structured log entry."""

    timestamp: datetime = Field(default_factory=datetime.utcnow)
    level: LogLevel
    message: str
    logger_name: str = "jiraflow"
    trace_id: str | None = None
    span_id: str | None = None
    user_id: str | None = None
    org_id: str | None = None
    request_id: str | None = None
    caller: str | None = None
    exception: str | None = None
    extra: dict[str, Any] = Field(default_factory=dict)


class StructuredLogger:
    """
    Structured logger with context support.

    Features:
    - JSON and console output
    - Automatic redaction of sensitive data
    - Context propagation (trace_id, user_id, etc.)
    - Caller information
    - Exception formatting
    - Log sampling
    """

    def __init__(
        self,
        name: str = "jiraflow",
        config: LogConfig | None = None,
    ):
        self.name = name
        self.config = config or LogConfig()
        self._context: dict[str, Any] = {}
        self._logger = structlog.get_logger(name)

        import re

        self._redact_patterns = [re.compile(p, re.IGNORECASE) for p in self.config.redact_patterns]

    def _redact(self, text: str) -> str:
        """Redact sensitive information from text."""
        for pattern in self._redact_patterns:
            text = pattern.sub("[REDACTED]", text)
        return text

    def _get_caller(self) -> str | None:
        """Get caller information."""
        if not self.config.include_caller:
            return None

        import inspect

        # Skip logging frames
        for frame_info in inspect.stack()[3:]:
            module = frame_info.frame.f_globals.get("__name__", "")
            if not module.startswith("jiraflow.maintenance.logging"):
                return f"{module}:{frame_info.function}:{frame_info.lineno}"

        return None

    def _should_log(self) -> bool:
        """Check if this log should be sampled."""
        if self.config.sampling_rate >= 1.0:
            return True

        import random

        return random.random() < self.config.sampling_rate

    def _format_entry(self, entry: LogEntry) -> str:
        """Format log entry for output."""
        if self.config.format == LogFormat.JSON:
            data = entry.model_dump(exclude_none=True)
            data["timestamp"] = entry.timestamp.isoformat()
            return json.dumps(data)

        elif self.config.format == LogFormat.CONSOLE:
            parts = []
            if self.config.include_timestamp:
                parts.append(entry.timestamp.strftime("%Y-%m-%d %H:%M:%S"))
            parts.append(f"[{entry.level.value}]")
            parts.append(entry.message)

            if entry.extra:
                extras = " ".join(f"{k}={v}" for k, v in entry.extra.items())
                parts.append(f"({extras})")

            if entry.exception:
                parts.append(f"\n{entry.exception}")

            return " ".join(parts)

        else:  # PLAIN
            return f"{entry.level.value}: {entry.message}"

    def _log(
        self,
        level: LogLevel,
        message: str,
        exc_info: BaseException | None = None,
        **kwargs,
    ) -> None:
        """Internal log method."""
        if not self._should_log():
            return

        # Truncate message if needed
        if len(message) > self.config.max_message_length:
            message = message[: self.config.max_message_length] + "... [truncated]"

        # Redact sensitive data
        message = self._redact(message)
        kwargs = {k: self._redact(str(v)) if isinstance(v, str) else v for k, v in kwargs.items()}

        # Build entry
        entry = LogEntry(
            level=level,
            message=message,
            logger_name=self.name,
            trace_id=self._context.get("trace_id"),
            span_id=self._context.get("span_id"),
            user_id=self._context.get("user_id"),
            org_id=self._context.get("org_id"),
            request_id=self._context.get("request_id"),
            caller=self._get_caller(),
            extra=kwargs,
        )

        if exc_info:
            entry.exception = "".join(
                traceback.format_exception(type(exc_info), exc_info, exc_info.__traceback__)
            )

        # Output
        output = self._format_entry(entry)

        if self.config.output == "stdout":
            print(output, file=sys.stdout)
        elif self.config.output == "stderr":
            print(output, file=sys.stderr)
        else:
            with open(self.config.output, "a") as f:
                f.write(output + "\n")

    def bind(self, **kwargs) -> "StructuredLogger":
        """Create a new logger with additional context."""
        new_logger = StructuredLogger(self.name, self.config)
        new_logger._context = {**self._context, **kwargs}
        return new_logger

    def unbind(self, *keys) -> "StructuredLogger":
        """Create a new logger without certain context keys."""
        new_logger = StructuredLogger(self.name, self.config)
        new_logger._context = {k: v for k, v in self._context.items() if k not in keys}
        return new_logger

    def debug(self, message: str, **kwargs) -> None:
        """Log debug message."""
        if LogLevel[self.config.level.value].value <= LogLevel.DEBUG.value:
            self._log(LogLevel.DEBUG, message, **kwargs)

    def info(self, message: str, **kwargs) -> None:
        """Log info message."""
        if LogLevel[self.config.level.value].value <= LogLevel.INFO.value:
            self._log(LogLevel.INFO, message, **kwargs)

    def warning(self, message: str, **kwargs) -> None:
        """Log warning message."""
        if LogLevel[self.config.level.value].value <= LogLevel.WARNING.value:
            self._log(LogLevel.WARNING, message, **kwargs)

    def error(self, message: str, exc_info: BaseException | None = None, **kwargs) -> None:
        """Log error message."""
        self._log(LogLevel.ERROR, message, exc_info=exc_info, **kwargs)

    def critical(self, message: str, exc_info: BaseException | None = None, **kwargs) -> None:
        """Log critical message."""
        self._log(LogLevel.CRITICAL, message, exc_info=exc_info, **kwargs)

    def exception(self, message: str, **kwargs) -> None:
        """Log exception with traceback."""
        self._log(LogLevel.ERROR, message, exc_info=sys.exc_info()[1], **kwargs)


class LogAggregator:
    """
    Aggregates logs from multiple sources.

    Features:
    - Multiple output destinations
    - Log buffering
    - Async shipping
    - Log rotation
    """

    def __init__(self):
        self._handlers: list[Callable[[LogEntry], None]] = []
        self._buffer: list[LogEntry] = []
        self._buffer_size = 100
        self._loggers: dict[str, StructuredLogger] = {}

    def add_handler(self, handler: Callable[[LogEntry], None]) -> None:
        """Add a log handler."""
        self._handlers.append(handler)

    def get_logger(self, name: str, config: LogConfig | None = None) -> StructuredLogger:
        """Get or create a logger."""
        if name not in self._loggers:
            self._loggers[name] = StructuredLogger(name, config)
        return self._loggers[name]

    def flush(self) -> None:
        """Flush buffered logs."""
        for entry in self._buffer:
            for handler in self._handlers:
                try:
                    handler(entry)
                except Exception:
                    pass
        self._buffer.clear()


def configure_logging(
    level: LogLevel = LogLevel.INFO,
    format: LogFormat = LogFormat.JSON,
    output: str = "stdout",
) -> None:
    """Configure global logging settings."""
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer()
            if format == LogFormat.JSON
            else structlog.dev.ConsoleRenderer(),
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Configure stdlib logging
    logging.basicConfig(
        format="%(message)s",
        level=getattr(logging, level.value),
        stream=sys.stdout if output == "stdout" else sys.stderr,
    )


def log_function_call(logger: StructuredLogger | None = None):
    """Decorator to log function calls."""

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        nonlocal logger
        if logger is None:
            logger = StructuredLogger(func.__module__)

        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> T:
            logger.debug(
                f"Calling {func.__name__}",
                args_count=len(args),
                kwargs_keys=list(kwargs.keys()),
            )
            try:
                result = await func(*args, **kwargs)
                logger.debug(f"{func.__name__} completed successfully")
                return result
            except Exception as e:
                logger.error(
                    f"{func.__name__} failed",
                    exc_info=e,
                    error_type=type(e).__name__,
                )
                raise

        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> T:
            logger.debug(
                f"Calling {func.__name__}",
                args_count=len(args),
                kwargs_keys=list(kwargs.keys()),
            )
            try:
                result = func(*args, **kwargs)
                logger.debug(f"{func.__name__} completed successfully")
                return result
            except Exception as e:
                logger.error(
                    f"{func.__name__} failed",
                    exc_info=e,
                    error_type=type(e).__name__,
                )
                raise

        import asyncio

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


# Global logger instance
_default_logger: StructuredLogger | None = None


def get_logger(name: str | None = None) -> StructuredLogger:
    """Get a logger instance."""
    global _default_logger

    if name:
        return StructuredLogger(name)

    if _default_logger is None:
        _default_logger = StructuredLogger("jiraflow")

    return _default_logger
