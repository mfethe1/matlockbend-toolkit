"""
Input validation and sanitization to prevent injection attacks.
"""

import html
import re
from typing import Any
from urllib.parse import urlparse

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


# Dangerous patterns for SQL injection
SQL_INJECTION_PATTERNS = [
    r"(\b(SELECT|INSERT|UPDATE|DELETE|DROP|UNION|ALTER|CREATE|TRUNCATE)\b)",
    r"(--|#|/\*|\*/)",  # SQL comments
    r"(\bOR\b\s+\d+\s*=\s*\d+)",  # OR 1=1 patterns
    r"(\bAND\b\s+\d+\s*=\s*\d+)",  # AND 1=1 patterns
    r"(;.*--)",  # Statement termination
    r"(\'\s*OR\s*\')",  # String-based injection
]

# Dangerous patterns for XSS
XSS_PATTERNS = [
    r"<script[^>]*>",
    r"javascript:",
    r"on\w+\s*=",  # Event handlers
    r"<iframe[^>]*>",
    r"<object[^>]*>",
    r"<embed[^>]*>",
    r"<link[^>]*>",
    r"expression\s*\(",  # CSS expression
    r"url\s*\(",  # CSS url()
]

# Dangerous patterns for command injection
COMMAND_INJECTION_PATTERNS = [
    r"[;&|`$]",  # Shell metacharacters
    r"\$\(",  # Command substitution
    r"`[^`]+`",  # Backtick execution
    r"\|\|",  # OR operator
    r"&&",  # AND operator
]

# Allowed HTML tags for sanitized content
ALLOWED_HTML_TAGS = {
    "p",
    "br",
    "b",
    "i",
    "u",
    "strong",
    "em",
    "a",
    "ul",
    "ol",
    "li",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "blockquote",
    "code",
    "pre",
}

ALLOWED_HTML_ATTRS = {
    "a": {"href", "title"},
    "img": {"src", "alt", "title"},
}


class ValidationResult(BaseModel):
    """Result of input validation."""

    is_valid: bool
    sanitized_value: Any = None
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class InputValidator:
    """
    Comprehensive input validation and sanitization.

    Features:
    - SQL injection detection
    - XSS prevention
    - Command injection detection
    - Path traversal prevention
    - URL validation
    - Email validation
    """

    def __init__(self):
        self._sql_patterns = [re.compile(p, re.IGNORECASE) for p in SQL_INJECTION_PATTERNS]
        self._xss_patterns = [re.compile(p, re.IGNORECASE) for p in XSS_PATTERNS]
        self._cmd_patterns = [re.compile(p) for p in COMMAND_INJECTION_PATTERNS]

    def validate_string(
        self,
        value: str,
        max_length: int = 10000,
        allow_html: bool = False,
        check_sql: bool = True,
        check_xss: bool = True,
        check_cmd: bool = False,
    ) -> ValidationResult:
        """
        Validate and sanitize a string input.

        Args:
            value: String to validate
            max_length: Maximum allowed length
            allow_html: Whether to allow safe HTML
            check_sql: Check for SQL injection
            check_xss: Check for XSS
            check_cmd: Check for command injection

        Returns:
            ValidationResult with sanitized value
        """
        errors = []
        warnings = []

        if not isinstance(value, str):
            return ValidationResult(
                is_valid=False,
                errors=["Value must be a string"],
            )

        # Length check
        if len(value) > max_length:
            errors.append(f"Value exceeds maximum length of {max_length}")
            value = value[:max_length]

        # SQL injection check
        if check_sql:
            for pattern in self._sql_patterns:
                if pattern.search(value):
                    warnings.append("Potential SQL injection pattern detected")
                    logger.warning(
                        "sql_injection_attempt",
                        pattern=pattern.pattern,
                        value_preview=value[:100],
                    )
                    break

        # XSS check
        if check_xss:
            for pattern in self._xss_patterns:
                if pattern.search(value):
                    warnings.append("Potential XSS pattern detected")
                    logger.warning(
                        "xss_attempt",
                        pattern=pattern.pattern,
                        value_preview=value[:100],
                    )
                    break

        # Command injection check
        if check_cmd:
            for pattern in self._cmd_patterns:
                if pattern.search(value):
                    errors.append("Dangerous characters detected")
                    logger.warning(
                        "command_injection_attempt",
                        pattern=pattern.pattern,
                        value_preview=value[:100],
                    )
                    break

        # Sanitize
        if allow_html:
            sanitized = sanitize_html(value)
        else:
            sanitized = html.escape(value)

        return ValidationResult(
            is_valid=len(errors) == 0,
            sanitized_value=sanitized,
            errors=errors,
            warnings=warnings,
        )

    def validate_path(self, path: str) -> ValidationResult:
        """
        Validate a file path to prevent traversal attacks.

        Args:
            path: Path to validate

        Returns:
            ValidationResult
        """
        errors = []

        # Check for path traversal
        if ".." in path:
            errors.append("Path traversal attempt detected")
            logger.warning("path_traversal_attempt", path=path)

        # Check for absolute paths (usually not allowed for user input)
        if path.startswith("/") or (len(path) > 1 and path[1] == ":"):
            errors.append("Absolute paths not allowed")

        # Check for null bytes
        if "\x00" in path:
            errors.append("Null byte in path")

        # Normalize and sanitize
        sanitized = path.replace("..", "").replace("\x00", "")

        return ValidationResult(
            is_valid=len(errors) == 0,
            sanitized_value=sanitized,
            errors=errors,
        )

    def validate_json(
        self,
        data: dict[str, Any],
        max_depth: int = 10,
        max_keys: int = 100,
    ) -> ValidationResult:
        """
        Validate JSON data structure.

        Args:
            data: JSON data to validate
            max_depth: Maximum nesting depth
            max_keys: Maximum total keys

        Returns:
            ValidationResult
        """
        errors = []

        def check_depth(obj: Any, depth: int = 0) -> int:
            if depth > max_depth:
                return depth

            if isinstance(obj, dict):
                max_child_depth = depth
                for value in obj.values():
                    child_depth = check_depth(value, depth + 1)
                    max_child_depth = max(max_child_depth, child_depth)
                return max_child_depth
            elif isinstance(obj, list):
                max_child_depth = depth
                for item in obj:
                    child_depth = check_depth(item, depth + 1)
                    max_child_depth = max(max_child_depth, child_depth)
                return max_child_depth

            return depth

        def count_keys(obj: Any) -> int:
            if isinstance(obj, dict):
                count = len(obj)
                for value in obj.values():
                    count += count_keys(value)
                return count
            elif isinstance(obj, list):
                count = 0
                for item in obj:
                    count += count_keys(item)
                return count
            return 0

        depth = check_depth(data)
        if depth > max_depth:
            errors.append(f"JSON depth exceeds maximum of {max_depth}")

        keys = count_keys(data)
        if keys > max_keys:
            errors.append(f"JSON key count exceeds maximum of {max_keys}")

        return ValidationResult(
            is_valid=len(errors) == 0,
            sanitized_value=data,
            errors=errors,
        )


def sanitize_html(value: str) -> str:
    """
    Sanitize HTML content, keeping only safe tags.

    Args:
        value: HTML string to sanitize

    Returns:
        Sanitized HTML string
    """
    import re

    # Remove script tags and their content
    value = re.sub(r"<script[^>]*>.*?</script>", "", value, flags=re.DOTALL | re.IGNORECASE)

    # Remove style tags and their content
    value = re.sub(r"<style[^>]*>.*?</style>", "", value, flags=re.DOTALL | re.IGNORECASE)

    # Remove event handlers
    value = re.sub(r"\s+on\w+\s*=\s*[\"'][^\"']*[\"']", "", value, flags=re.IGNORECASE)

    # Remove javascript: URLs
    value = re.sub(r"javascript:", "", value, flags=re.IGNORECASE)

    # Remove all tags except allowed ones
    def replace_tag(match):
        tag = match.group(1).lower()
        if tag.lstrip("/") in ALLOWED_HTML_TAGS:
            return match.group(0)
        return ""

    value = re.sub(r"<(/?\w+)[^>]*>", replace_tag, value)

    return value


def sanitize_sql_identifier(identifier: str) -> str:
    """
    Sanitize a SQL identifier (table name, column name).

    Only allows alphanumeric characters and underscores.

    Args:
        identifier: SQL identifier to sanitize

    Returns:
        Sanitized identifier
    """
    # Remove everything except alphanumeric and underscore
    sanitized = re.sub(r"[^\w]", "", identifier)

    # Ensure it doesn't start with a number
    if sanitized and sanitized[0].isdigit():
        sanitized = "_" + sanitized

    return sanitized


def validate_email(email: str) -> bool:
    """
    Validate an email address.

    Args:
        email: Email to validate

    Returns:
        True if valid
    """
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return bool(re.match(pattern, email))


def validate_url(url: str, allowed_schemes: set[str] | None = None) -> bool:
    """
    Validate a URL.

    Args:
        url: URL to validate
        allowed_schemes: Allowed URL schemes (default: https, http)

    Returns:
        True if valid
    """
    if allowed_schemes is None:
        allowed_schemes = {"https", "http"}

    try:
        parsed = urlparse(url)
        return (
            parsed.scheme in allowed_schemes
            and bool(parsed.netloc)
            and not parsed.netloc.startswith(".")
        )
    except Exception:
        return False


# Global validator instance
input_validator = InputValidator()
