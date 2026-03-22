"""
Data Loss Prevention (DLP) system.
"""

import hashlib
import re
from collections.abc import Callable
from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import uuid4

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class SensitivityLevel(str, Enum):
    """Data sensitivity levels."""

    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"
    TOP_SECRET = "top_secret"


class DataCategory(str, Enum):
    """Categories of sensitive data."""

    PII = "pii"  # Personally Identifiable Information
    PHI = "phi"  # Protected Health Information
    PCI = "pci"  # Payment Card Industry data
    CREDENTIALS = "credentials"
    FINANCIAL = "financial"
    INTELLECTUAL_PROPERTY = "intellectual_property"
    LEGAL = "legal"
    CUSTOM = "custom"


class ActionType(str, Enum):
    """Actions to take on policy violations."""

    LOG = "log"
    ALERT = "alert"
    BLOCK = "block"
    QUARANTINE = "quarantine"
    ENCRYPT = "encrypt"
    REDACT = "redact"
    NOTIFY = "notify"


class ChannelType(str, Enum):
    """Data channels to monitor."""

    EMAIL = "email"
    API = "api"
    FILE_UPLOAD = "file_upload"
    FILE_DOWNLOAD = "file_download"
    CLIPBOARD = "clipboard"
    PRINT = "print"
    CLOUD_STORAGE = "cloud_storage"
    DATABASE = "database"
    ENDPOINT = "endpoint"


class DataPattern(BaseModel):
    """A pattern for detecting sensitive data."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    description: str = ""
    category: DataCategory
    sensitivity: SensitivityLevel
    pattern: str  # Regex pattern
    keywords: list[str] = Field(default_factory=list)
    validators: list[str] = Field(default_factory=list)  # Additional validation functions
    false_positive_hints: list[str] = Field(default_factory=list)
    enabled: bool = True


class DLPPolicy(BaseModel):
    """A DLP policy definition."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    description: str = ""
    enabled: bool = True
    priority: int = 50  # Higher = higher priority

    # What to detect
    patterns: list[str] = Field(default_factory=list)  # Pattern IDs
    categories: list[DataCategory] = Field(default_factory=list)
    sensitivity_min: SensitivityLevel = SensitivityLevel.CONFIDENTIAL

    # Where to monitor
    channels: list[ChannelType] = Field(default_factory=list)

    # Who it applies to
    include_users: list[str] = Field(default_factory=list)  # Empty = all
    exclude_users: list[str] = Field(default_factory=list)
    include_groups: list[str] = Field(default_factory=list)
    exclude_groups: list[str] = Field(default_factory=list)

    # Actions
    actions: list[ActionType] = Field(default_factory=lambda: [ActionType.LOG])
    notify_users: list[str] = Field(default_factory=list)

    # Context
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    created_by: str = ""


class Detection(BaseModel):
    """A sensitive data detection result."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    pattern_id: str
    pattern_name: str
    category: DataCategory
    sensitivity: SensitivityLevel
    matched_text: str  # Redacted version
    match_context: str = ""  # Surrounding text (redacted)
    confidence: float = 1.0
    start_position: int = 0
    end_position: int = 0


class Violation(BaseModel):
    """A DLP policy violation."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    policy_id: str
    policy_name: str
    channel: ChannelType
    user_id: str | None = None
    source: str | None = None
    destination: str | None = None

    # Detections
    detections: list[Detection] = Field(default_factory=list)
    total_matches: int = 0

    # Context
    content_hash: str | None = None
    content_size: int = 0
    filename: str | None = None
    mime_type: str | None = None

    # Actions taken
    actions_taken: list[ActionType] = Field(default_factory=list)
    blocked: bool = False
    quarantined: bool = False

    # Timing
    detected_at: datetime = Field(default_factory=datetime.utcnow)
    reviewed_at: datetime | None = None
    reviewed_by: str | None = None

    # Status
    status: str = "new"  # new, reviewing, resolved, false_positive
    resolution: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class DataClassification(BaseModel):
    """Data classification for a file or content."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    content_hash: str
    sensitivity: SensitivityLevel
    categories: list[DataCategory] = Field(default_factory=list)
    detections: list[Detection] = Field(default_factory=list)
    classified_at: datetime = Field(default_factory=datetime.utcnow)
    classified_by: str = "system"
    manual_override: bool = False


class DLPEngine:
    """
    Data Loss Prevention engine.

    Features:
    - Pattern-based detection (regex, keywords)
    - Pre-built patterns for PII, PHI, PCI
    - Policy-based enforcement
    - Multi-channel monitoring
    - Content classification
    - Violation tracking and reporting
    """

    # Pre-built regex patterns for common sensitive data
    PATTERNS = {
        # PII Patterns
        "ssn": r"\b\d{3}-\d{2}-\d{4}\b",
        "ssn_no_dash": r"\b\d{9}\b",
        "email": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
        "phone_us": r"\b(\+1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b",
        "drivers_license": r"\b[A-Z]{1,2}\d{5,8}\b",
        # PCI Patterns
        "credit_card_visa": r"\b4\d{3}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b",
        "credit_card_mastercard": r"\b5[1-5]\d{2}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b",
        "credit_card_amex": r"\b3[47]\d{2}[-\s]?\d{6}[-\s]?\d{5}\b",
        "cvv": r"\b\d{3,4}\b",
        # Credentials
        "api_key": r"\b[A-Za-z0-9]{32,}\b",
        "aws_access_key": r"\bAKIA[0-9A-Z]{16}\b",
        "aws_secret_key": r"\b[A-Za-z0-9/+=]{40}\b",
        "private_key": r"-----BEGIN\s+(RSA\s+)?PRIVATE\s+KEY-----",
        "password_in_url": r"[?&]password=[^&\s]+",
        "bearer_token": r"\bBearer\s+[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\b",
        # Financial
        "iban": r"\b[A-Z]{2}\d{2}[A-Z0-9]{4}\d{7}([A-Z0-9]?){0,16}\b",
        "swift_code": r"\b[A-Z]{6}[A-Z0-9]{2}([A-Z0-9]{3})?\b",
        "bank_account": r"\b\d{8,17}\b",
        # PHI
        "medical_record": r"\bMRN[-:]?\s*\d{6,10}\b",
        "npi": r"\b\d{10}\b",  # National Provider Identifier
    }

    def __init__(self):
        self._patterns: dict[str, DataPattern] = {}
        self._policies: dict[str, DLPPolicy] = {}
        self._violations: dict[str, Violation] = {}
        self._classifications: dict[str, DataClassification] = {}
        self._validators: dict[str, Callable[[str], bool]] = {}
        self._action_handlers: dict[ActionType, Callable] = {}

        # Initialize built-in patterns
        self._init_builtin_patterns()
        self._init_validators()

    def _init_builtin_patterns(self) -> None:
        """Initialize built-in detection patterns."""
        # SSN
        self.add_pattern(
            DataPattern(
                id="ssn",
                name="Social Security Number",
                category=DataCategory.PII,
                sensitivity=SensitivityLevel.RESTRICTED,
                pattern=self.PATTERNS["ssn"],
                validators=["luhn_ssn"],
            )
        )

        # Email
        self.add_pattern(
            DataPattern(
                id="email",
                name="Email Address",
                category=DataCategory.PII,
                sensitivity=SensitivityLevel.CONFIDENTIAL,
                pattern=self.PATTERNS["email"],
            )
        )

        # Phone
        self.add_pattern(
            DataPattern(
                id="phone_us",
                name="US Phone Number",
                category=DataCategory.PII,
                sensitivity=SensitivityLevel.CONFIDENTIAL,
                pattern=self.PATTERNS["phone_us"],
            )
        )

        # Credit Cards
        self.add_pattern(
            DataPattern(
                id="credit_card",
                name="Credit Card Number",
                category=DataCategory.PCI,
                sensitivity=SensitivityLevel.RESTRICTED,
                pattern=r"\b(?:4\d{3}|5[1-5]\d{2}|3[47]\d{2})[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b",
                validators=["luhn"],
            )
        )

        # API Keys
        self.add_pattern(
            DataPattern(
                id="api_key",
                name="API Key",
                category=DataCategory.CREDENTIALS,
                sensitivity=SensitivityLevel.RESTRICTED,
                pattern=self.PATTERNS["api_key"],
                keywords=["api_key", "apikey", "api-key", "secret_key"],
            )
        )

        # AWS Keys
        self.add_pattern(
            DataPattern(
                id="aws_key",
                name="AWS Access Key",
                category=DataCategory.CREDENTIALS,
                sensitivity=SensitivityLevel.TOP_SECRET,
                pattern=self.PATTERNS["aws_access_key"],
            )
        )

        # Private Keys
        self.add_pattern(
            DataPattern(
                id="private_key",
                name="Private Key",
                category=DataCategory.CREDENTIALS,
                sensitivity=SensitivityLevel.TOP_SECRET,
                pattern=self.PATTERNS["private_key"],
            )
        )

        # Bearer Tokens
        self.add_pattern(
            DataPattern(
                id="bearer_token",
                name="Bearer Token (JWT)",
                category=DataCategory.CREDENTIALS,
                sensitivity=SensitivityLevel.RESTRICTED,
                pattern=self.PATTERNS["bearer_token"],
            )
        )

        # IBAN
        self.add_pattern(
            DataPattern(
                id="iban",
                name="IBAN",
                category=DataCategory.FINANCIAL,
                sensitivity=SensitivityLevel.CONFIDENTIAL,
                pattern=self.PATTERNS["iban"],
            )
        )

    def _init_validators(self) -> None:
        """Initialize validation functions."""
        self._validators["luhn"] = self._validate_luhn
        self._validators["luhn_ssn"] = self._validate_ssn

    def _validate_luhn(self, number: str) -> bool:
        """Validate a number using Luhn algorithm."""
        digits = [int(d) for d in re.sub(r"\D", "", number)]
        if len(digits) < 13:
            return False

        checksum = 0
        for i, digit in enumerate(reversed(digits)):
            if i % 2 == 1:
                digit *= 2
                if digit > 9:
                    digit -= 9
            checksum += digit

        return checksum % 10 == 0

    def _validate_ssn(self, ssn: str) -> bool:
        """Validate SSN format (basic validation)."""
        digits = re.sub(r"\D", "", ssn)
        if len(digits) != 9:
            return False

        # SSN cannot start with 000, 666, or 900-999
        area = int(digits[:3])
        if area == 0 or area == 666 or area >= 900:
            return False

        # Middle and last parts cannot be 0
        if digits[3:5] == "00" or digits[5:] == "0000":
            return False

        return True

    def add_pattern(self, pattern: DataPattern) -> None:
        """Add a detection pattern."""
        self._patterns[pattern.id] = pattern

    def add_policy(self, policy: DLPPolicy) -> None:
        """Add a DLP policy."""
        self._policies[policy.id] = policy
        logger.info("dlp_policy_added", policy_id=policy.id, name=policy.name)

    def register_action_handler(
        self,
        action: ActionType,
        handler: Callable[[Violation], Any],
    ) -> None:
        """Register a handler for an action type."""
        self._action_handlers[action] = handler

    def scan_content(
        self,
        content: str,
        channel: ChannelType = ChannelType.API,
        user_id: str | None = None,
        source: str | None = None,
        destination: str | None = None,
        filename: str | None = None,
    ) -> list[Violation]:
        """Scan content for sensitive data."""
        # Detect sensitive data
        detections = self._detect(content)

        if not detections:
            return []

        # Content hash for deduplication
        content_hash = hashlib.sha256(content.encode()).hexdigest()

        # Store classification
        classification = DataClassification(
            content_hash=content_hash,
            sensitivity=max(d.sensitivity for d in detections),
            categories=list({d.category for d in detections}),
            detections=detections,
        )
        self._classifications[content_hash] = classification

        # Check against policies
        violations = []

        for policy in sorted(
            self._policies.values(),
            key=lambda p: p.priority,
            reverse=True,
        ):
            if not policy.enabled:
                continue

            # Check channel
            if policy.channels and channel not in policy.channels:
                continue

            # Check user
            if policy.exclude_users and user_id in policy.exclude_users:
                continue

            if policy.include_users and user_id not in policy.include_users:
                continue

            # Check if detections match policy
            matching_detections = []
            for detection in detections:
                # Check category
                if policy.categories and detection.category not in policy.categories:
                    continue

                # Check sensitivity
                sensitivity_order = list(SensitivityLevel)
                if sensitivity_order.index(detection.sensitivity) < sensitivity_order.index(
                    policy.sensitivity_min
                ):
                    continue

                # Check pattern
                if policy.patterns and detection.pattern_id not in policy.patterns:
                    continue

                matching_detections.append(detection)

            if not matching_detections:
                continue

            # Create violation
            violation = Violation(
                policy_id=policy.id,
                policy_name=policy.name,
                channel=channel,
                user_id=user_id,
                source=source,
                destination=destination,
                detections=matching_detections,
                total_matches=len(matching_detections),
                content_hash=content_hash,
                content_size=len(content),
                filename=filename,
            )

            # Execute actions
            for action in policy.actions:
                violation.actions_taken.append(action)

                if action == ActionType.BLOCK:
                    violation.blocked = True
                elif action == ActionType.QUARANTINE:
                    violation.quarantined = True

                # Call handler if registered
                handler = self._action_handlers.get(action)
                if handler:
                    try:
                        handler(violation)
                    except Exception as e:
                        logger.error("action_handler_error", action=action.value, error=str(e))

            self._violations[violation.id] = violation
            violations.append(violation)

            logger.warning(
                "dlp_violation",
                violation_id=violation.id,
                policy=policy.name,
                detections=len(matching_detections),
                user_id=user_id,
            )

        return violations

    def _detect(self, content: str) -> list[Detection]:
        """Detect sensitive data in content."""
        detections = []

        for pattern in self._patterns.values():
            if not pattern.enabled:
                continue

            # Keyword check first (fast path)
            if pattern.keywords:
                content_lower = content.lower()
                if not any(kw in content_lower for kw in pattern.keywords):
                    continue

            # Regex matching
            try:
                regex = re.compile(pattern.pattern, re.IGNORECASE)
                for match in regex.finditer(content):
                    matched_text = match.group()

                    # Run validators
                    valid = True
                    for validator_name in pattern.validators:
                        validator = self._validators.get(validator_name)
                        if validator and not validator(matched_text):
                            valid = False
                            break

                    if not valid:
                        continue

                    # Check false positive hints
                    is_false_positive = False
                    for hint in pattern.false_positive_hints:
                        if (
                            hint.lower()
                            in content[max(0, match.start() - 50) : match.end() + 50].lower()
                        ):
                            is_false_positive = True
                            break

                    if is_false_positive:
                        continue

                    # Redact matched text
                    redacted = self._redact(matched_text)

                    # Get context (redacted)
                    start = max(0, match.start() - 20)
                    end = min(len(content), match.end() + 20)
                    context = (
                        content[start : match.start()] + "[REDACTED]" + content[match.end() : end]
                    )

                    detections.append(
                        Detection(
                            pattern_id=pattern.id,
                            pattern_name=pattern.name,
                            category=pattern.category,
                            sensitivity=pattern.sensitivity,
                            matched_text=redacted,
                            match_context=context,
                            start_position=match.start(),
                            end_position=match.end(),
                        )
                    )

            except re.error as e:
                logger.error("pattern_regex_error", pattern_id=pattern.id, error=str(e))

        return detections

    def _redact(self, text: str) -> str:
        """Redact sensitive text."""
        if len(text) <= 4:
            return "*" * len(text)
        return text[:2] + "*" * (len(text) - 4) + text[-2:]

    def redact_content(self, content: str) -> str:
        """Redact all sensitive data in content."""
        result = content

        for pattern in self._patterns.values():
            if not pattern.enabled:
                continue

            try:
                regex = re.compile(pattern.pattern, re.IGNORECASE)

                def replace_match(match):
                    return self._redact(match.group())

                result = regex.sub(replace_match, result)
            except re.error:
                pass

        return result

    def classify_content(
        self,
        content: str,
        classified_by: str = "system",
    ) -> DataClassification:
        """Classify content based on detected data."""
        content_hash = hashlib.sha256(content.encode()).hexdigest()

        # Check cache
        if content_hash in self._classifications:
            return self._classifications[content_hash]

        detections = self._detect(content)

        if detections:
            sensitivity = max(d.sensitivity for d in detections)
            categories = list({d.category for d in detections})
        else:
            sensitivity = SensitivityLevel.PUBLIC
            categories = []

        classification = DataClassification(
            content_hash=content_hash,
            sensitivity=sensitivity,
            categories=categories,
            detections=detections,
            classified_by=classified_by,
        )

        self._classifications[content_hash] = classification
        return classification

    def get_violations(
        self,
        status: str | None = None,
        user_id: str | None = None,
        policy_id: str | None = None,
        channel: ChannelType | None = None,
        limit: int = 100,
    ) -> list[Violation]:
        """Get violations with optional filtering."""
        violations = list(self._violations.values())

        if status:
            violations = [v for v in violations if v.status == status]

        if user_id:
            violations = [v for v in violations if v.user_id == user_id]

        if policy_id:
            violations = [v for v in violations if v.policy_id == policy_id]

        if channel:
            violations = [v for v in violations if v.channel == channel]

        violations.sort(key=lambda v: v.detected_at, reverse=True)
        return violations[:limit]

    def update_violation_status(
        self,
        violation_id: str,
        status: str,
        resolution: str | None = None,
        reviewed_by: str | None = None,
    ) -> Violation | None:
        """Update violation status."""
        violation = self._violations.get(violation_id)
        if not violation:
            return None

        violation.status = status
        violation.resolution = resolution
        violation.reviewed_by = reviewed_by
        violation.reviewed_at = datetime.now(UTC)

        return violation

    def get_metrics(self) -> dict[str, Any]:
        """Get DLP metrics."""
        violations = list(self._violations.values())

        by_category = {}
        by_channel = {}
        by_policy = {}

        for v in violations:
            for d in v.detections:
                by_category[d.category.value] = by_category.get(d.category.value, 0) + 1

            by_channel[v.channel.value] = by_channel.get(v.channel.value, 0) + 1
            by_policy[v.policy_name] = by_policy.get(v.policy_name, 0) + 1

        return {
            "total_violations": len(violations),
            "blocked_count": sum(1 for v in violations if v.blocked),
            "pending_review": sum(1 for v in violations if v.status == "new"),
            "by_category": by_category,
            "by_channel": by_channel,
            "by_policy": by_policy,
            "patterns_active": sum(1 for p in self._patterns.values() if p.enabled),
            "policies_active": sum(1 for p in self._policies.values() if p.enabled),
        }


# Global DLP engine
dlp_engine = DLPEngine()

# Create default policy
dlp_engine.add_policy(
    DLPPolicy(
        id="default_pii",
        name="Default PII Protection",
        description="Block transmission of PII data",
        categories=[DataCategory.PII, DataCategory.PCI, DataCategory.CREDENTIALS],
        sensitivity_min=SensitivityLevel.CONFIDENTIAL,
        channels=[ChannelType.API, ChannelType.EMAIL, ChannelType.FILE_UPLOAD],
        actions=[ActionType.LOG, ActionType.ALERT],
    )
)
