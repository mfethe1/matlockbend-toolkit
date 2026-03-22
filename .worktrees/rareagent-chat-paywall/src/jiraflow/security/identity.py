"""
Identity Verification and Device Trust System.

Provides multi-factor identity verification, device fingerprinting,
trust scoring, and continuous authentication capabilities.
"""

from __future__ import annotations

import hashlib
import secrets
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

# =============================================================================
# Enums
# =============================================================================


class VerificationMethod(str, Enum):
    """Identity verification methods."""

    PASSWORD = "password"
    TOTP = "totp"
    SMS_OTP = "sms_otp"
    EMAIL_OTP = "email_otp"
    WEBAUTHN = "webauthn"
    BIOMETRIC = "biometric"
    SECURITY_KEY = "security_key"
    PUSH_NOTIFICATION = "push_notification"
    KNOWLEDGE_BASED = "knowledge_based"
    DOCUMENT = "document"
    FACE_RECOGNITION = "face_recognition"
    VOICE_RECOGNITION = "voice_recognition"


class VerificationStatus(str, Enum):
    """Verification status."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    VERIFIED = "verified"
    FAILED = "failed"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class DeviceTrustLevel(str, Enum):
    """Device trust levels."""

    UNTRUSTED = "untrusted"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    TRUSTED = "trusted"


class RiskLevel(str, Enum):
    """Authentication risk levels."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class SessionState(str, Enum):
    """Session states."""

    ACTIVE = "active"
    IDLE = "idle"
    LOCKED = "locked"
    EXPIRED = "expired"
    REVOKED = "revoked"


# =============================================================================
# Models
# =============================================================================


class DeviceFingerprint(BaseModel):
    """Device fingerprint for identification."""

    fingerprint_id: str = Field(default_factory=lambda: str(uuid4()))
    user_agent: str = ""
    screen_resolution: str = ""
    timezone: str = ""
    language: str = ""
    platform: str = ""
    cpu_cores: int = 0
    memory_gb: float = 0.0
    gpu_vendor: str = ""
    gpu_renderer: str = ""
    webgl_hash: str = ""
    canvas_hash: str = ""
    audio_hash: str = ""
    fonts_hash: str = ""
    plugins_hash: str = ""
    storage_quota: int = 0
    do_not_track: bool = False
    cookies_enabled: bool = True
    local_storage_enabled: bool = True
    session_storage_enabled: bool = True
    indexed_db_enabled: bool = True
    touch_support: bool = False
    hardware_concurrency: int = 0
    device_memory: float = 0.0
    color_depth: int = 0
    pixel_ratio: float = 1.0
    created_at: datetime = Field(default_factory=datetime.utcnow)

    def compute_hash(self) -> str:
        """Compute stable fingerprint hash."""
        components = [
            self.user_agent,
            self.screen_resolution,
            self.timezone,
            self.language,
            self.platform,
            str(self.cpu_cores),
            self.webgl_hash,
            self.canvas_hash,
            self.fonts_hash,
        ]
        combined = "|".join(components)
        return hashlib.sha256(combined.encode()).hexdigest()[:32]


class DeviceInfo(BaseModel):
    """Registered device information."""

    device_id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str
    name: str = ""
    device_type: str = ""  # desktop, mobile, tablet
    os_name: str = ""
    os_version: str = ""
    browser_name: str = ""
    browser_version: str = ""
    fingerprint: DeviceFingerprint | None = None
    fingerprint_hash: str = ""
    trust_level: DeviceTrustLevel = DeviceTrustLevel.UNTRUSTED
    trust_score: float = 0.0
    is_registered: bool = False
    is_verified: bool = False
    last_seen_at: datetime | None = None
    last_seen_ip: str = ""
    last_seen_location: str = ""
    first_seen_at: datetime = Field(default_factory=datetime.utcnow)
    verification_count: int = 0
    failed_attempts: int = 0
    successful_logins: int = 0
    metadata: dict[str, Any] = Field(default_factory=dict)


class VerificationChallenge(BaseModel):
    """Verification challenge for identity proof."""

    challenge_id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str
    method: VerificationMethod
    status: VerificationStatus = VerificationStatus.PENDING
    challenge_data: dict[str, Any] = Field(default_factory=dict)
    response_data: dict[str, Any] = Field(default_factory=dict)
    attempts: int = 0
    max_attempts: int = 3
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC) + timedelta(minutes=5)
    )
    completed_at: datetime | None = None
    ip_address: str = ""
    device_id: str = ""

    def is_expired(self) -> bool:
        """Check if challenge is expired."""
        return datetime.now(UTC) > self.expires_at

    def can_retry(self) -> bool:
        """Check if retry is allowed."""
        return self.attempts < self.max_attempts and not self.is_expired()


class IdentityVerification(BaseModel):
    """Identity verification session."""

    verification_id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str
    purpose: str = ""  # login, transaction, settings_change
    required_methods: list[VerificationMethod] = Field(default_factory=list)
    completed_methods: list[VerificationMethod] = Field(default_factory=list)
    challenges: list[VerificationChallenge] = Field(default_factory=list)
    status: VerificationStatus = VerificationStatus.PENDING
    risk_level: RiskLevel = RiskLevel.LOW
    risk_factors: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC) + timedelta(minutes=15)
    )
    completed_at: datetime | None = None
    ip_address: str = ""
    device_id: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)

    def is_complete(self) -> bool:
        """Check if all required verifications are complete."""
        return all(m in self.completed_methods for m in self.required_methods)


class RiskAssessment(BaseModel):
    """Risk assessment for authentication attempt."""

    assessment_id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str
    risk_level: RiskLevel = RiskLevel.LOW
    risk_score: float = 0.0  # 0-100
    factors: list[dict[str, Any]] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    required_verifications: list[VerificationMethod] = Field(default_factory=list)
    context: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ContinuousAuthSession(BaseModel):
    """Continuous authentication session."""

    session_id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str
    device_id: str
    state: SessionState = SessionState.ACTIVE
    trust_score: float = 100.0
    last_activity_at: datetime = Field(default_factory=datetime.utcnow)
    last_verification_at: datetime = Field(default_factory=datetime.utcnow)
    behavioral_baseline: dict[str, Any] = Field(default_factory=dict)
    anomaly_count: int = 0
    re_auth_required: bool = False
    re_auth_reason: str = ""
    idle_timeout: int = 900  # seconds
    absolute_timeout: int = 28800  # 8 hours
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC) + timedelta(hours=8)
    )


# =============================================================================
# Device Trust Manager
# =============================================================================


@dataclass
class DeviceTrustManager:
    """Manages device trust and fingerprinting."""

    devices: dict[str, DeviceInfo] = field(default_factory=dict)
    fingerprint_index: dict[str, str] = field(default_factory=dict)  # hash -> device_id
    trust_thresholds: dict[DeviceTrustLevel, float] = field(
        default_factory=lambda: {
            DeviceTrustLevel.UNTRUSTED: 0.0,
            DeviceTrustLevel.LOW: 25.0,
            DeviceTrustLevel.MEDIUM: 50.0,
            DeviceTrustLevel.HIGH: 75.0,
            DeviceTrustLevel.TRUSTED: 90.0,
        }
    )

    def register_device(
        self,
        user_id: str,
        fingerprint: DeviceFingerprint,
        **kwargs: Any,
    ) -> DeviceInfo:
        """Register a new device."""
        fingerprint_hash = fingerprint.compute_hash()

        # Check if device already exists
        if fingerprint_hash in self.fingerprint_index:
            device_id = self.fingerprint_index[fingerprint_hash]
            if device_id in self.devices:
                device = self.devices[device_id]
                device.last_seen_at = datetime.now(UTC)
                return device

        device = DeviceInfo(
            user_id=user_id,
            fingerprint=fingerprint,
            fingerprint_hash=fingerprint_hash,
            is_registered=True,
            **kwargs,
        )

        self.devices[device.device_id] = device
        self.fingerprint_index[fingerprint_hash] = device.device_id

        return device

    def identify_device(self, fingerprint: DeviceFingerprint) -> DeviceInfo | None:
        """Identify device from fingerprint."""
        fingerprint_hash = fingerprint.compute_hash()

        if fingerprint_hash in self.fingerprint_index:
            device_id = self.fingerprint_index[fingerprint_hash]
            return self.devices.get(device_id)

        return None

    def update_trust_score(self, device_id: str, delta: float) -> None:
        """Update device trust score."""
        if device_id not in self.devices:
            return

        device = self.devices[device_id]
        device.trust_score = max(0.0, min(100.0, device.trust_score + delta))

        # Update trust level
        for level in reversed(list(DeviceTrustLevel)):
            if device.trust_score >= self.trust_thresholds[level]:
                device.trust_level = level
                break

    def verify_device(self, device_id: str) -> bool:
        """Mark device as verified."""
        if device_id not in self.devices:
            return False

        device = self.devices[device_id]
        device.is_verified = True
        device.verification_count += 1
        self.update_trust_score(device_id, 10.0)

        return True

    def record_login_success(self, device_id: str, ip_address: str = "") -> None:
        """Record successful login from device."""
        if device_id not in self.devices:
            return

        device = self.devices[device_id]
        device.successful_logins += 1
        device.last_seen_at = datetime.now(UTC)
        device.last_seen_ip = ip_address
        device.failed_attempts = 0  # Reset on success

        # Increase trust for consistent use
        if device.successful_logins > 5:
            self.update_trust_score(device_id, 2.0)

    def record_login_failure(self, device_id: str) -> None:
        """Record failed login attempt from device."""
        if device_id not in self.devices:
            return

        device = self.devices[device_id]
        device.failed_attempts += 1

        # Decrease trust on failures
        penalty = min(device.failed_attempts * 5.0, 25.0)
        self.update_trust_score(device_id, -penalty)

    def revoke_device(self, device_id: str) -> bool:
        """Revoke device registration."""
        if device_id not in self.devices:
            return False

        device = self.devices[device_id]
        device.is_registered = False
        device.is_verified = False
        device.trust_level = DeviceTrustLevel.UNTRUSTED
        device.trust_score = 0.0

        # Remove from fingerprint index
        if device.fingerprint_hash in self.fingerprint_index:
            del self.fingerprint_index[device.fingerprint_hash]

        return True

    def get_user_devices(self, user_id: str) -> list[DeviceInfo]:
        """Get all devices for a user."""
        return [d for d in self.devices.values() if d.user_id == user_id]


# =============================================================================
# Identity Verifier
# =============================================================================


@dataclass
class IdentityVerifier:
    """Handles identity verification challenges."""

    verifications: dict[str, IdentityVerification] = field(default_factory=dict)
    challenges: dict[str, VerificationChallenge] = field(default_factory=dict)
    otp_store: dict[str, str] = field(default_factory=dict)  # challenge_id -> otp

    def create_verification(
        self,
        user_id: str,
        purpose: str,
        required_methods: list[VerificationMethod],
        risk_level: RiskLevel = RiskLevel.LOW,
        **kwargs: Any,
    ) -> IdentityVerification:
        """Create new identity verification session."""
        verification = IdentityVerification(
            user_id=user_id,
            purpose=purpose,
            required_methods=required_methods,
            risk_level=risk_level,
            **kwargs,
        )

        self.verifications[verification.verification_id] = verification
        return verification

    def create_challenge(
        self,
        verification_id: str,
        method: VerificationMethod,
        **kwargs: Any,
    ) -> VerificationChallenge | None:
        """Create verification challenge."""
        if verification_id not in self.verifications:
            return None

        verification = self.verifications[verification_id]

        challenge = VerificationChallenge(
            user_id=verification.user_id,
            method=method,
            device_id=verification.device_id,
            ip_address=verification.ip_address,
            **kwargs,
        )

        # Generate challenge data based on method
        challenge.challenge_data = self._generate_challenge_data(method, challenge.challenge_id)

        self.challenges[challenge.challenge_id] = challenge
        verification.challenges.append(challenge)

        return challenge

    def _generate_challenge_data(
        self,
        method: VerificationMethod,
        challenge_id: str,
    ) -> dict[str, Any]:
        """Generate challenge data for verification method."""
        if method in (
            VerificationMethod.TOTP,
            VerificationMethod.SMS_OTP,
            VerificationMethod.EMAIL_OTP,
        ):
            otp = "".join(secrets.choice("0123456789") for _ in range(6))
            self.otp_store[challenge_id] = otp
            return {"otp_sent": True, "length": 6}

        elif method == VerificationMethod.WEBAUTHN:
            challenge_bytes = secrets.token_bytes(32)
            return {
                "challenge": challenge_bytes.hex(),
                "rp_id": "jiraflow.example.com",
                "user_verification": "preferred",
            }

        elif method == VerificationMethod.PUSH_NOTIFICATION:
            return {
                "notification_sent": True,
                "expires_in": 60,
            }

        elif method == VerificationMethod.KNOWLEDGE_BASED:
            return {
                "questions": [
                    {"id": "q1", "text": "What is the name of your first pet?"},
                    {"id": "q2", "text": "In what city were you born?"},
                ],
            }

        return {}

    def verify_challenge(
        self,
        challenge_id: str,
        response: dict[str, Any],
    ) -> tuple[bool, str]:
        """Verify challenge response."""
        if challenge_id not in self.challenges:
            return False, "Challenge not found"

        challenge = self.challenges[challenge_id]

        if challenge.is_expired():
            challenge.status = VerificationStatus.EXPIRED
            return False, "Challenge expired"

        if not challenge.can_retry():
            challenge.status = VerificationStatus.FAILED
            return False, "Max attempts exceeded"

        challenge.attempts += 1
        challenge.response_data = response

        # Verify based on method
        success, message = self._verify_response(challenge, response)

        if success:
            challenge.status = VerificationStatus.VERIFIED
            challenge.completed_at = datetime.now(UTC)

            # Update verification session
            self._update_verification_session(challenge)
        elif not challenge.can_retry():
            challenge.status = VerificationStatus.FAILED

        return success, message

    def _verify_response(
        self,
        challenge: VerificationChallenge,
        response: dict[str, Any],
    ) -> tuple[bool, str]:
        """Verify challenge response based on method."""
        method = challenge.method

        if method in (
            VerificationMethod.TOTP,
            VerificationMethod.SMS_OTP,
            VerificationMethod.EMAIL_OTP,
        ):
            expected_otp = self.otp_store.get(challenge.challenge_id)
            provided_otp = response.get("otp", "")

            if expected_otp and secrets.compare_digest(expected_otp, provided_otp):
                del self.otp_store[challenge.challenge_id]
                return True, "OTP verified"
            return False, "Invalid OTP"

        elif method == VerificationMethod.WEBAUTHN:
            # Simplified WebAuthn verification
            if response.get("authenticator_data") and response.get("signature"):
                return True, "WebAuthn verified"
            return False, "Invalid WebAuthn response"

        elif method == VerificationMethod.PUSH_NOTIFICATION:
            if response.get("approved"):
                return True, "Push notification approved"
            return False, "Push notification denied"

        elif method == VerificationMethod.PASSWORD:
            # Password verification should be handled by auth system
            if response.get("password_verified"):
                return True, "Password verified"
            return False, "Password verification failed"

        return False, "Unknown verification method"

    def _update_verification_session(self, challenge: VerificationChallenge) -> None:
        """Update verification session after challenge completion."""
        for verification in self.verifications.values():
            if any(c.challenge_id == challenge.challenge_id for c in verification.challenges):
                verification.completed_methods.append(challenge.method)

                if verification.is_complete():
                    verification.status = VerificationStatus.VERIFIED
                    verification.completed_at = datetime.now(UTC)
                break

    def get_verification(self, verification_id: str) -> IdentityVerification | None:
        """Get verification session."""
        return self.verifications.get(verification_id)


# =============================================================================
# Risk Assessor
# =============================================================================


@dataclass
class RiskAssessor:
    """Assesses authentication risk."""

    user_history: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    ip_reputation: dict[str, float] = field(default_factory=dict)
    geo_baselines: dict[str, list[str]] = field(default_factory=dict)  # user_id -> locations

    def assess_risk(
        self,
        user_id: str,
        device: DeviceInfo | None,
        ip_address: str,
        context: dict[str, Any] | None = None,
    ) -> RiskAssessment:
        """Assess risk for authentication attempt."""
        context = context or {}
        factors: list[dict[str, Any]] = []
        risk_score = 0.0

        # Device trust factor
        if device:
            if device.trust_level == DeviceTrustLevel.UNTRUSTED:
                factors.append(
                    {
                        "name": "untrusted_device",
                        "score": 30.0,
                        "description": "Device is not trusted",
                    }
                )
                risk_score += 30.0
            elif device.trust_level == DeviceTrustLevel.LOW:
                factors.append(
                    {
                        "name": "low_trust_device",
                        "score": 15.0,
                        "description": "Device has low trust level",
                    }
                )
                risk_score += 15.0

            if device.failed_attempts > 3:
                factors.append(
                    {
                        "name": "multiple_failures",
                        "score": 20.0,
                        "description": f"{device.failed_attempts} recent failed attempts",
                    }
                )
                risk_score += 20.0
        else:
            factors.append(
                {
                    "name": "unknown_device",
                    "score": 40.0,
                    "description": "Device is unknown",
                }
            )
            risk_score += 40.0

        # IP reputation factor
        ip_score = self.ip_reputation.get(ip_address, 50.0)
        if ip_score < 30.0:
            factors.append(
                {
                    "name": "suspicious_ip",
                    "score": 25.0,
                    "description": "IP address has poor reputation",
                }
            )
            risk_score += 25.0

        # Geographic anomaly
        location = context.get("location", "")
        if location and user_id in self.geo_baselines:
            baseline_locations = self.geo_baselines[user_id]
            if location not in baseline_locations:
                factors.append(
                    {
                        "name": "unusual_location",
                        "score": 20.0,
                        "description": f"Login from unusual location: {location}",
                    }
                )
                risk_score += 20.0

        # Time-based anomaly
        hour = datetime.now(UTC).hour
        if hour < 6 or hour > 22:
            factors.append(
                {
                    "name": "unusual_time",
                    "score": 10.0,
                    "description": "Login at unusual time",
                }
            )
            risk_score += 10.0

        # Velocity check
        if user_id in self.user_history:
            recent = [
                h for h in self.user_history[user_id] if h.get("timestamp", 0) > time.time() - 300
            ]
            if len(recent) > 5:
                factors.append(
                    {
                        "name": "high_velocity",
                        "score": 30.0,
                        "description": "Too many attempts in short time",
                    }
                )
                risk_score += 30.0

        # Determine risk level
        risk_level = RiskLevel.LOW
        if risk_score >= 70:
            risk_level = RiskLevel.CRITICAL
        elif risk_score >= 50:
            risk_level = RiskLevel.HIGH
        elif risk_score >= 25:
            risk_level = RiskLevel.MEDIUM

        # Determine required verifications
        required_verifications = [VerificationMethod.PASSWORD]
        if risk_level in (RiskLevel.HIGH, RiskLevel.CRITICAL):
            required_verifications.append(VerificationMethod.TOTP)
        if risk_level == RiskLevel.CRITICAL:
            required_verifications.append(VerificationMethod.EMAIL_OTP)

        # Generate recommendations
        recommendations = []
        if risk_score > 50:
            recommendations.append("Require additional verification")
        if device and not device.is_verified:
            recommendations.append("Verify device before allowing sensitive operations")
        if risk_level == RiskLevel.CRITICAL:
            recommendations.append("Consider blocking and alerting security team")

        # Record attempt
        if user_id not in self.user_history:
            self.user_history[user_id] = []
        self.user_history[user_id].append(
            {
                "timestamp": time.time(),
                "ip_address": ip_address,
                "risk_score": risk_score,
            }
        )

        return RiskAssessment(
            user_id=user_id,
            risk_level=risk_level,
            risk_score=min(100.0, risk_score),
            factors=factors,
            recommendations=recommendations,
            required_verifications=required_verifications,
            context=context,
        )

    def update_ip_reputation(self, ip_address: str, score: float) -> None:
        """Update IP reputation score."""
        self.ip_reputation[ip_address] = max(0.0, min(100.0, score))

    def add_baseline_location(self, user_id: str, location: str) -> None:
        """Add location to user's geographic baseline."""
        if user_id not in self.geo_baselines:
            self.geo_baselines[user_id] = []
        if location not in self.geo_baselines[user_id]:
            self.geo_baselines[user_id].append(location)


# =============================================================================
# Continuous Auth Manager
# =============================================================================


@dataclass
class ContinuousAuthManager:
    """Manages continuous authentication sessions."""

    sessions: dict[str, ContinuousAuthSession] = field(default_factory=dict)
    behavioral_models: dict[str, dict[str, Any]] = field(default_factory=dict)

    def create_session(
        self,
        user_id: str,
        device_id: str,
        **kwargs: Any,
    ) -> ContinuousAuthSession:
        """Create continuous auth session."""
        session = ContinuousAuthSession(
            user_id=user_id,
            device_id=device_id,
            **kwargs,
        )

        self.sessions[session.session_id] = session
        return session

    def record_activity(
        self,
        session_id: str,
        activity_type: str,
        activity_data: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Record user activity and check for anomalies."""
        if session_id not in self.sessions:
            return {"error": "Session not found"}

        session = self.sessions[session_id]
        activity_data = activity_data or {}

        # Update last activity
        session.last_activity_at = datetime.now(UTC)

        # Check for anomalies
        anomalies = self._detect_behavioral_anomalies(session, activity_type, activity_data)

        if anomalies:
            session.anomaly_count += len(anomalies)
            session.trust_score = max(0.0, session.trust_score - (len(anomalies) * 5.0))

            # Require re-auth if trust drops too low
            if session.trust_score < 50.0:
                session.re_auth_required = True
                session.re_auth_reason = "Trust score dropped below threshold"

        return {
            "session_id": session_id,
            "trust_score": session.trust_score,
            "anomalies": anomalies,
            "re_auth_required": session.re_auth_required,
        }

    def _detect_behavioral_anomalies(
        self,
        session: ContinuousAuthSession,
        activity_type: str,
        activity_data: dict[str, Any],
    ) -> list[str]:
        """Detect behavioral anomalies."""
        anomalies = []
        baseline = session.behavioral_baseline

        # Typing speed anomaly
        typing_speed = activity_data.get("typing_speed", 0)
        if typing_speed > 0 and "avg_typing_speed" in baseline:
            if (
                abs(typing_speed - baseline["avg_typing_speed"])
                > baseline.get("typing_speed_std", 50) * 2
            ):
                anomalies.append("typing_speed_anomaly")

        # Mouse movement pattern anomaly
        mouse_pattern = activity_data.get("mouse_pattern_hash", "")
        if mouse_pattern and "mouse_patterns" in baseline:
            if mouse_pattern not in baseline["mouse_patterns"]:
                anomalies.append("mouse_pattern_anomaly")

        # Navigation pattern anomaly
        nav_sequence = activity_data.get("navigation_sequence", [])
        if nav_sequence and "common_sequences" in baseline:
            if tuple(nav_sequence) not in baseline["common_sequences"]:
                anomalies.append("navigation_anomaly")

        return anomalies

    def check_session_state(self, session_id: str) -> SessionState:
        """Check and update session state."""
        if session_id not in self.sessions:
            return SessionState.REVOKED

        session = self.sessions[session_id]
        now = datetime.now(UTC)

        # Check absolute timeout
        if now > session.expires_at:
            session.state = SessionState.EXPIRED
            return SessionState.EXPIRED

        # Check idle timeout
        idle_seconds = (now - session.last_activity_at).total_seconds()
        if idle_seconds > session.idle_timeout:
            session.state = SessionState.IDLE
            return SessionState.IDLE

        # Check if re-auth required
        if session.re_auth_required:
            session.state = SessionState.LOCKED
            return SessionState.LOCKED

        return session.state

    def complete_re_auth(self, session_id: str) -> bool:
        """Complete re-authentication for session."""
        if session_id not in self.sessions:
            return False

        session = self.sessions[session_id]
        session.re_auth_required = False
        session.re_auth_reason = ""
        session.trust_score = min(100.0, session.trust_score + 25.0)
        session.last_verification_at = datetime.now(UTC)
        session.state = SessionState.ACTIVE

        return True

    def revoke_session(self, session_id: str) -> bool:
        """Revoke a session."""
        if session_id not in self.sessions:
            return False

        self.sessions[session_id].state = SessionState.REVOKED
        return True

    def get_active_sessions(self, user_id: str) -> list[ContinuousAuthSession]:
        """Get active sessions for a user."""
        return [
            s
            for s in self.sessions.values()
            if s.user_id == user_id and s.state == SessionState.ACTIVE
        ]


# =============================================================================
# Global Instances
# =============================================================================


device_trust_manager = DeviceTrustManager()
identity_verifier = IdentityVerifier()
risk_assessor = RiskAssessor()
continuous_auth_manager = ContinuousAuthManager()


__all__ = [
    # Enums
    "VerificationMethod",
    "VerificationStatus",
    "DeviceTrustLevel",
    "RiskLevel",
    "SessionState",
    # Models
    "DeviceFingerprint",
    "DeviceInfo",
    "VerificationChallenge",
    "IdentityVerification",
    "RiskAssessment",
    "ContinuousAuthSession",
    # Managers
    "DeviceTrustManager",
    "IdentityVerifier",
    "RiskAssessor",
    "ContinuousAuthManager",
    # Global instances
    "device_trust_manager",
    "identity_verifier",
    "risk_assessor",
    "continuous_auth_manager",
]
