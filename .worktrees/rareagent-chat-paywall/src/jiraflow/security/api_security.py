"""
API Security Module.

Provides comprehensive API security features:
- API gateway security patterns
- OAuth/OIDC token validation
- API abuse detection and prevention
- Request/response validation
- API versioning security
- Rate limiting and throttling
"""

import base64
import hashlib
import hmac
import re
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any


class TokenType(Enum):
    """Types of API tokens."""

    JWT = "jwt"
    OPAQUE = "opaque"
    API_KEY = "api_key"
    OAUTH2 = "oauth2"
    OIDC = "oidc"


class AbuseType(Enum):
    """Types of API abuse."""

    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"
    CREDENTIAL_STUFFING = "credential_stuffing"
    SCRAPING = "scraping"
    ENUMERATION = "enumeration"
    INJECTION_ATTEMPT = "injection_attempt"
    REPLAY_ATTACK = "replay_attack"
    PARAMETER_TAMPERING = "parameter_tampering"
    BROKEN_AUTHENTICATION = "broken_authentication"


class ValidationResult(Enum):
    """Token validation results."""

    VALID = "valid"
    EXPIRED = "expired"
    INVALID_SIGNATURE = "invalid_signature"
    INVALID_ISSUER = "invalid_issuer"
    INVALID_AUDIENCE = "invalid_audience"
    REVOKED = "revoked"
    MALFORMED = "malformed"


class RateLimitStrategy(Enum):
    """Rate limiting strategies."""

    FIXED_WINDOW = "fixed_window"
    SLIDING_WINDOW = "sliding_window"
    TOKEN_BUCKET = "token_bucket"
    LEAKY_BUCKET = "leaky_bucket"


@dataclass
class TokenClaims:
    """Claims extracted from a token."""

    subject: str
    issuer: str
    audience: list[str]
    issued_at: datetime
    expires_at: datetime
    scopes: list[str] = field(default_factory=list)
    roles: list[str] = field(default_factory=list)
    custom_claims: dict[str, Any] = field(default_factory=dict)


@dataclass
class TokenValidationConfig:
    """Configuration for token validation."""

    allowed_issuers: list[str] = field(default_factory=list)
    allowed_audiences: list[str] = field(default_factory=list)
    required_scopes: list[str] = field(default_factory=list)
    clock_skew_seconds: int = 60
    verify_signature: bool = True
    check_revocation: bool = True


@dataclass
class APIEndpointPolicy:
    """Security policy for an API endpoint."""

    path_pattern: str
    methods: list[str]
    authentication_required: bool = True
    required_scopes: list[str] = field(default_factory=list)
    required_roles: list[str] = field(default_factory=list)
    rate_limit: int = 100  # requests per minute
    input_validation: dict[str, Any] = field(default_factory=dict)
    allowed_origins: list[str] = field(default_factory=list)


@dataclass
class AbuseIndicator:
    """Indicator of potential API abuse."""

    indicator_id: str
    abuse_type: AbuseType
    client_id: str
    ip_address: str
    endpoint: str
    confidence: float
    details: dict[str, Any] = field(default_factory=dict)
    detected_at: datetime = field(default_factory=datetime.now)


@dataclass
class RateLimitState:
    """State for rate limiting."""

    client_id: str
    endpoint: str
    window_start: datetime
    request_count: int = 0
    tokens: float = 0.0
    last_request: datetime = field(default_factory=datetime.now)


@dataclass
class APIRequest:
    """Representation of an API request for security analysis."""

    request_id: str
    method: str
    path: str
    headers: dict[str, str]
    query_params: dict[str, str]
    body: Any
    client_ip: str
    timestamp: datetime = field(default_factory=datetime.now)
    client_id: str | None = None
    user_id: str | None = None


@dataclass
class SecurityContext:
    """Security context for an API request."""

    authenticated: bool = False
    user_id: str | None = None
    client_id: str | None = None
    scopes: list[str] = field(default_factory=list)
    roles: list[str] = field(default_factory=list)
    token_claims: TokenClaims | None = None
    rate_limit_remaining: int = 0
    abuse_score: float = 0.0


class TokenValidator:
    """Validates API tokens."""

    def __init__(self) -> None:
        self._revoked_tokens: set[str] = set()
        self._public_keys: dict[str, str] = {}
        self._token_cache: dict[str, tuple[TokenClaims, datetime]] = {}

    def register_public_key(self, issuer: str, key: str) -> None:
        """Register a public key for an issuer."""
        self._public_keys[issuer] = key

    def revoke_token(self, token_id: str) -> None:
        """Revoke a token."""
        self._revoked_tokens.add(token_id)

    def validate_jwt(
        self, token: str, config: TokenValidationConfig
    ) -> tuple[ValidationResult, TokenClaims | None]:
        """Validate a JWT token."""
        # Check cache first
        cache_key = hashlib.sha256(token.encode()).hexdigest()
        if cache_key in self._token_cache:
            claims, cached_at = self._token_cache[cache_key]
            if datetime.now() - cached_at < timedelta(minutes=5):
                if claims.expires_at > datetime.now():
                    return ValidationResult.VALID, claims

        # Parse token (simplified - in production use proper JWT library)
        try:
            parts = token.split(".")
            if len(parts) != 3:
                return ValidationResult.MALFORMED, None

            # Decode header and payload (base64url)
            header_b64, payload_b64, signature = parts

            # Simulated parsing - in production use jose/jwt library
            claims = self._parse_claims(payload_b64)

            if not claims:
                return ValidationResult.MALFORMED, None

            # Check expiration
            if claims.expires_at < datetime.now() - timedelta(seconds=config.clock_skew_seconds):
                return ValidationResult.EXPIRED, claims

            # Check issuer
            if config.allowed_issuers and claims.issuer not in config.allowed_issuers:
                return ValidationResult.INVALID_ISSUER, claims

            # Check audience
            if config.allowed_audiences:
                if not any(aud in config.allowed_audiences for aud in claims.audience):
                    return ValidationResult.INVALID_AUDIENCE, claims

            # Check revocation
            if config.check_revocation:
                token_id = claims.custom_claims.get("jti", cache_key)
                if token_id in self._revoked_tokens:
                    return ValidationResult.REVOKED, claims

            # Cache successful validation
            self._token_cache[cache_key] = (claims, datetime.now())

            return ValidationResult.VALID, claims

        except Exception:
            return ValidationResult.MALFORMED, None

    def _parse_claims(self, payload_b64: str) -> TokenClaims | None:
        """Parse claims from base64 encoded payload."""
        try:
            # Add padding if needed
            padding = 4 - len(payload_b64) % 4
            if padding != 4:
                payload_b64 += "=" * padding

            # This is simplified - in production decode and parse JSON
            # Simulated claims for demonstration
            return TokenClaims(
                subject="user123",
                issuer="https://auth.example.com",
                audience=["api.example.com"],
                issued_at=datetime.now() - timedelta(hours=1),
                expires_at=datetime.now() + timedelta(hours=1),
                scopes=["read", "write"],
                roles=["user"],
            )
        except Exception:
            return None

    def validate_api_key(
        self, api_key: str, valid_keys: dict[str, dict[str, Any]]
    ) -> tuple[ValidationResult, dict[str, Any] | None]:
        """Validate an API key."""
        key_hash = hashlib.sha256(api_key.encode()).hexdigest()

        if key_hash in valid_keys:
            key_info = valid_keys[key_hash]

            # Check expiration
            expires_at = key_info.get("expires_at")
            if expires_at and datetime.fromisoformat(expires_at) < datetime.now():
                return ValidationResult.EXPIRED, key_info

            # Check if revoked
            if key_info.get("revoked", False):
                return ValidationResult.REVOKED, key_info

            return ValidationResult.VALID, key_info

        return ValidationResult.INVALID_SIGNATURE, None


class RateLimiter:
    """API rate limiting."""

    def __init__(self, strategy: RateLimitStrategy = RateLimitStrategy.SLIDING_WINDOW) -> None:
        self._strategy = strategy
        self._states: dict[str, RateLimitState] = {}
        self._default_limit = 100  # per minute
        self._default_burst = 20

    def _get_state_key(self, client_id: str, endpoint: str) -> str:
        """Generate state key."""
        return f"{client_id}:{endpoint}"

    def check_limit(
        self, client_id: str, endpoint: str, limit: int | None = None
    ) -> tuple[bool, int]:
        """Check if request is within rate limit. Returns (allowed, remaining)."""
        limit = limit or self._default_limit
        key = self._get_state_key(client_id, endpoint)

        if self._strategy == RateLimitStrategy.FIXED_WINDOW:
            return self._check_fixed_window(key, limit)
        elif self._strategy == RateLimitStrategy.SLIDING_WINDOW:
            return self._check_sliding_window(key, limit)
        elif self._strategy == RateLimitStrategy.TOKEN_BUCKET:
            return self._check_token_bucket(key, limit)

        return True, limit

    def _check_fixed_window(self, key: str, limit: int) -> tuple[bool, int]:
        """Fixed window rate limiting."""
        now = datetime.now()
        window_start = now.replace(second=0, microsecond=0)

        if key not in self._states:
            self._states[key] = RateLimitState(
                client_id=key.split(":")[0],
                endpoint=key.split(":")[1],
                window_start=window_start,
                request_count=0,
            )

        state = self._states[key]

        # Reset window if needed
        if state.window_start < window_start:
            state.window_start = window_start
            state.request_count = 0

        state.request_count += 1
        remaining = max(0, limit - state.request_count)

        return state.request_count <= limit, remaining

    def _check_sliding_window(self, key: str, limit: int) -> tuple[bool, int]:
        """Sliding window rate limiting."""
        now = datetime.now()
        window_duration = timedelta(minutes=1)

        if key not in self._states:
            self._states[key] = RateLimitState(
                client_id=key.split(":")[0],
                endpoint=key.split(":")[1],
                window_start=now,
                request_count=0,
            )

        state = self._states[key]

        # Calculate weighted count based on window position
        elapsed = now - state.window_start
        if elapsed >= window_duration:
            state.window_start = now
            state.request_count = 1
            return True, limit - 1

        # Weight previous window's count
        weight = 1 - (elapsed.total_seconds() / window_duration.total_seconds())
        effective_count = int(state.request_count * weight) + 1
        state.request_count += 1
        state.last_request = now

        remaining = max(0, limit - effective_count)
        return effective_count <= limit, remaining

    def _check_token_bucket(self, key: str, limit: int) -> tuple[bool, int]:
        """Token bucket rate limiting."""
        now = datetime.now()
        refill_rate = limit / 60.0  # tokens per second

        if key not in self._states:
            self._states[key] = RateLimitState(
                client_id=key.split(":")[0],
                endpoint=key.split(":")[1],
                window_start=now,
                tokens=float(self._default_burst),
            )

        state = self._states[key]

        # Refill tokens
        elapsed = (now - state.last_request).total_seconds()
        state.tokens = min(float(self._default_burst), state.tokens + elapsed * refill_rate)
        state.last_request = now

        if state.tokens >= 1:
            state.tokens -= 1
            return True, int(state.tokens)

        return False, 0


class AbuseDetector:
    """Detects API abuse patterns."""

    def __init__(self) -> None:
        self._request_history: dict[str, list[APIRequest]] = defaultdict(list)
        self._abuse_indicators: list[AbuseIndicator] = []
        self._blocked_clients: dict[str, datetime] = {}
        self._history_window = timedelta(hours=1)

    def analyze_request(self, request: APIRequest) -> list[AbuseIndicator]:
        """Analyze a request for abuse patterns."""
        indicators: list[AbuseIndicator] = []
        client_key = request.client_id or request.client_ip

        # Store request
        self._request_history[client_key].append(request)
        self._cleanup_history(client_key)

        history = self._request_history[client_key]

        # Check for credential stuffing
        if self._detect_credential_stuffing(request, history):
            indicators.append(
                AbuseIndicator(
                    indicator_id=f"abuse_{datetime.now().timestamp()}",
                    abuse_type=AbuseType.CREDENTIAL_STUFFING,
                    client_id=client_key,
                    ip_address=request.client_ip,
                    endpoint=request.path,
                    confidence=0.8,
                    details={"pattern": "multiple_failed_logins"},
                )
            )

        # Check for enumeration
        if self._detect_enumeration(request, history):
            indicators.append(
                AbuseIndicator(
                    indicator_id=f"abuse_{datetime.now().timestamp()}_enum",
                    abuse_type=AbuseType.ENUMERATION,
                    client_id=client_key,
                    ip_address=request.client_ip,
                    endpoint=request.path,
                    confidence=0.7,
                    details={"pattern": "sequential_id_access"},
                )
            )

        # Check for scraping
        if self._detect_scraping(request, history):
            indicators.append(
                AbuseIndicator(
                    indicator_id=f"abuse_{datetime.now().timestamp()}_scrape",
                    abuse_type=AbuseType.SCRAPING,
                    client_id=client_key,
                    ip_address=request.client_ip,
                    endpoint=request.path,
                    confidence=0.6,
                    details={"pattern": "high_volume_reads"},
                )
            )

        # Check for injection attempts
        injection_type = self._detect_injection(request)
        if injection_type:
            indicators.append(
                AbuseIndicator(
                    indicator_id=f"abuse_{datetime.now().timestamp()}_inj",
                    abuse_type=AbuseType.INJECTION_ATTEMPT,
                    client_id=client_key,
                    ip_address=request.client_ip,
                    endpoint=request.path,
                    confidence=0.9,
                    details={"injection_type": injection_type},
                )
            )

        # Check for replay attacks
        if self._detect_replay(request, history):
            indicators.append(
                AbuseIndicator(
                    indicator_id=f"abuse_{datetime.now().timestamp()}_replay",
                    abuse_type=AbuseType.REPLAY_ATTACK,
                    client_id=client_key,
                    ip_address=request.client_ip,
                    endpoint=request.path,
                    confidence=0.85,
                    details={"pattern": "duplicate_request"},
                )
            )

        self._abuse_indicators.extend(indicators)
        return indicators

    def _cleanup_history(self, client_key: str) -> None:
        """Remove old requests from history."""
        cutoff = datetime.now() - self._history_window
        self._request_history[client_key] = [
            r for r in self._request_history[client_key] if r.timestamp > cutoff
        ]

    def _detect_credential_stuffing(self, request: APIRequest, history: list[APIRequest]) -> bool:
        """Detect credential stuffing patterns."""
        if "login" not in request.path.lower() and "auth" not in request.path.lower():
            return False

        # Count login attempts in last 5 minutes
        cutoff = datetime.now() - timedelta(minutes=5)
        login_attempts = sum(
            1
            for r in history
            if r.timestamp > cutoff and ("login" in r.path.lower() or "auth" in r.path.lower())
        )

        return login_attempts > 10

    def _detect_enumeration(self, request: APIRequest, history: list[APIRequest]) -> bool:
        """Detect ID enumeration patterns."""
        # Look for sequential numeric IDs in path
        id_pattern = re.compile(r"/(\d+)(?:/|$)")

        recent_ids: list[int] = []
        cutoff = datetime.now() - timedelta(minutes=5)

        for r in history:
            if r.timestamp > cutoff:
                match = id_pattern.search(r.path)
                if match:
                    recent_ids.append(int(match.group(1)))

        if len(recent_ids) < 5:
            return False

        # Check for sequential pattern
        sorted_ids = sorted(recent_ids)
        sequential_count = sum(
            1 for i in range(1, len(sorted_ids)) if sorted_ids[i] - sorted_ids[i - 1] == 1
        )

        return sequential_count > len(sorted_ids) * 0.6

    def _detect_scraping(self, request: APIRequest, history: list[APIRequest]) -> bool:
        """Detect scraping patterns."""
        cutoff = datetime.now() - timedelta(minutes=5)
        recent_gets = [r for r in history if r.timestamp > cutoff and r.method == "GET"]

        # High volume of GET requests
        if len(recent_gets) > 100:
            return True

        # Many unique endpoints accessed
        unique_paths = {r.path for r in recent_gets}
        if len(unique_paths) > 50:
            return True

        return False

    def _detect_injection(self, request: APIRequest) -> str | None:
        """Detect injection attempts in request."""
        # Check all string values
        values_to_check: list[str] = []

        values_to_check.extend(request.query_params.values())

        if isinstance(request.body, dict):
            values_to_check.extend(str(v) for v in request.body.values())
        elif isinstance(request.body, str):
            values_to_check.append(request.body)

        # SQL injection patterns
        sql_patterns = [
            r"('|\")?\s*(OR|AND)\s+\d+\s*=\s*\d+",
            r";\s*(DROP|DELETE|UPDATE|INSERT)",
            r"UNION\s+(ALL\s+)?SELECT",
            r"--\s*$",
        ]

        # XSS patterns
        xss_patterns = [r"<script[^>]*>", r"javascript:", r"on\w+\s*=", r"<iframe"]

        # Command injection patterns
        cmd_patterns = [
            r";\s*(ls|cat|rm|wget|curl)",
            r"\|\s*(ls|cat|rm)",
            r"\$\([^)]+\)",
            r"`[^`]+`",
        ]

        for value in values_to_check:
            for pattern in sql_patterns:
                if re.search(pattern, value, re.IGNORECASE):
                    return "sql_injection"

            for pattern in xss_patterns:
                if re.search(pattern, value, re.IGNORECASE):
                    return "xss"

            for pattern in cmd_patterns:
                if re.search(pattern, value, re.IGNORECASE):
                    return "command_injection"

        return None

    def _detect_replay(self, request: APIRequest, history: list[APIRequest]) -> bool:
        """Detect replay attacks."""
        # Check for duplicate request IDs or signatures
        request_signature = hashlib.sha256(
            f"{request.method}{request.path}{request.body}".encode()
        ).hexdigest()

        cutoff = datetime.now() - timedelta(minutes=5)
        for r in history[:-1]:  # Exclude current request
            if r.timestamp > cutoff:
                sig = hashlib.sha256(f"{r.method}{r.path}{r.body}".encode()).hexdigest()
                if sig == request_signature:
                    return True

        return False

    def block_client(self, client_id: str, duration_minutes: int = 60) -> None:
        """Block a client."""
        self._blocked_clients[client_id] = datetime.now() + timedelta(minutes=duration_minutes)

    def is_blocked(self, client_id: str) -> bool:
        """Check if client is blocked."""
        if client_id in self._blocked_clients:
            if datetime.now() < self._blocked_clients[client_id]:
                return True
            del self._blocked_clients[client_id]
        return False


class RequestSigner:
    """Signs and verifies API requests."""

    def __init__(self, secret_key: str) -> None:
        self._secret_key = secret_key.encode()

    def sign_request(
        self, method: str, path: str, body: str | None = None, timestamp: datetime | None = None
    ) -> str:
        """Generate request signature."""
        ts = timestamp or datetime.now()
        ts_str = ts.isoformat()

        message = f"{method.upper()}:{path}:{ts_str}"
        if body:
            body_hash = hashlib.sha256(body.encode()).hexdigest()
            message += f":{body_hash}"

        signature = hmac.new(self._secret_key, message.encode(), hashlib.sha256).digest()

        return base64.b64encode(signature).decode()

    def verify_signature(
        self,
        method: str,
        path: str,
        signature: str,
        timestamp: str,
        body: str | None = None,
        max_age_seconds: int = 300,
    ) -> bool:
        """Verify request signature."""
        try:
            ts = datetime.fromisoformat(timestamp)

            # Check timestamp age
            if abs((datetime.now() - ts).total_seconds()) > max_age_seconds:
                return False

            expected = self.sign_request(method, path, body, ts)
            return hmac.compare_digest(signature, expected)

        except Exception:
            return False


class APISecurityGateway:
    """Main API security gateway."""

    def __init__(self) -> None:
        self.token_validator = TokenValidator()
        self.rate_limiter = RateLimiter()
        self.abuse_detector = AbuseDetector()
        self._endpoint_policies: dict[str, APIEndpointPolicy] = {}
        self._pre_handlers: list[Callable[[APIRequest], bool]] = []
        self._post_handlers: list[Callable[[APIRequest, SecurityContext], None]] = []

    def register_policy(self, policy: APIEndpointPolicy) -> None:
        """Register an endpoint security policy."""
        self._endpoint_policies[policy.path_pattern] = policy

    def add_pre_handler(self, handler: Callable[[APIRequest], bool]) -> None:
        """Add pre-request handler."""
        self._pre_handlers.append(handler)

    def add_post_handler(self, handler: Callable[[APIRequest, SecurityContext], None]) -> None:
        """Add post-request handler."""
        self._post_handlers.append(handler)

    def process_request(
        self, request: APIRequest, token: str | None = None
    ) -> tuple[bool, SecurityContext, str | None]:
        """
        Process an API request through security checks.
        Returns (allowed, context, error_message).
        """
        context = SecurityContext()
        client_key = request.client_id or request.client_ip

        # Check if client is blocked
        if self.abuse_detector.is_blocked(client_key):
            return False, context, "Client is blocked"

        # Run pre-handlers
        for handler in self._pre_handlers:
            if not handler(request):
                return False, context, "Pre-handler rejected request"

        # Find matching policy
        policy = self._find_policy(request.path, request.method)

        # Check authentication if required
        if policy and policy.authentication_required:
            if not token:
                return False, context, "Authentication required"

            result, claims = self.token_validator.validate_jwt(
                token, TokenValidationConfig(required_scopes=policy.required_scopes)
            )

            if result != ValidationResult.VALID:
                return False, context, f"Token validation failed: {result.value}"

            if claims:
                context.authenticated = True
                context.user_id = claims.subject
                context.scopes = claims.scopes
                context.roles = claims.roles
                context.token_claims = claims

                # Check required scopes
                if policy.required_scopes:
                    if not all(s in claims.scopes for s in policy.required_scopes):
                        return False, context, "Insufficient scopes"

                # Check required roles
                if policy.required_roles:
                    if not any(r in claims.roles for r in policy.required_roles):
                        return False, context, "Insufficient roles"

        # Check rate limit
        limit = policy.rate_limit if policy else 100
        allowed, remaining = self.rate_limiter.check_limit(client_key, request.path, limit)
        context.rate_limit_remaining = remaining

        if not allowed:
            return False, context, "Rate limit exceeded"

        # Check for abuse
        indicators = self.abuse_detector.analyze_request(request)
        if indicators:
            high_confidence = [i for i in indicators if i.confidence >= 0.8]
            if high_confidence:
                context.abuse_score = max(i.confidence for i in high_confidence)

                # Block on critical abuse
                critical_types = {AbuseType.INJECTION_ATTEMPT, AbuseType.REPLAY_ATTACK}
                if any(i.abuse_type in critical_types for i in high_confidence):
                    self.abuse_detector.block_client(client_key, 60)
                    return False, context, "Abuse detected"

        # Run post-handlers
        for handler in self._post_handlers:
            handler(request, context)

        return True, context, None

    def _find_policy(self, path: str, method: str) -> APIEndpointPolicy | None:
        """Find matching policy for path and method."""
        for pattern, policy in self._endpoint_policies.items():
            if re.match(pattern, path):
                if method in policy.methods or "*" in policy.methods:
                    return policy
        return None


# Module-level instance
api_security_gateway = APISecurityGateway()
