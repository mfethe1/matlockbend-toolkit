"""
JiraFlow Security Module.

Deep security infrastructure including:
- Threat detection and anomaly monitoring
- Penetration testing framework
- Compliance frameworks (SOC2, HIPAA, GDPR, PCI-DSS)
- End-to-end encryption and key management
- Fine-grained access control (ABAC/RBAC)
- Incident response and forensics
- SIEM and security event management
- Vulnerability management
- Data Loss Prevention (DLP)
- Network security controls
- Identity verification and device trust
- Security automation (SOAR)
"""

from jiraflow.security.access_control import (
    AccessContext,
    AccessControlList,
    AccessDecision,
    AttributeBasedAccessControl,
    Condition,
    Effect,
    Permission,
    PermissionBoundary,
    Policy,
    PolicyEngine,
    PolicyStatement,
    Principal,
    Resource,
    ResourcePolicy,
    Role,
    policy_engine,
)

# API Security
from jiraflow.security.api_security import (
    AbuseDetector,
    AbuseIndicator,
    AbuseType,
    APIEndpointPolicy,
    APIRequest,
    APISecurityGateway,
    RateLimiter,
    RateLimitState,
    RateLimitStrategy,
    SecurityContext,
    TokenClaims,
    TokenType,
    TokenValidationConfig,
    TokenValidator,
    api_security_gateway,
)
from jiraflow.security.api_security import (
    RequestSigner as APIRequestSigner,
)
from jiraflow.security.api_security import (
    ValidationResult as APIValidationResult,
)
from jiraflow.security.audit import (
    AuditAction,
    AuditEvent,
    AuditLogger,
    AuditSeverity,
    audit_logger,
)
from jiraflow.security.compliance import (
    ComplianceAssessment,
    ComplianceControl,
    ComplianceEvidence,
    ComplianceFramework,
    ComplianceManager,
    ControlStatus,
    DataProcessingRecord,
    DataSubjectRequest,
    EvidenceType,
    compliance_manager,
)
from jiraflow.security.container_security import (
    ContainerSecret,
    ContainerSecurityManager,
    ImageLayer,
    ImageScanner,
    ImageScanResult,
    ImageScanStatus,
    NetworkPolicy,
    NetworkPolicyManager,
    PodSecurityContext,
    PolicyEnforcer,
    PolicyViolation,
    PolicyViolationType,
    RuntimeEvent,
    RuntimeEventType,
    RuntimeMonitor,
    container_security_manager,
)
from jiraflow.security.container_security import (
    SecretsManager as ContainerSecretsManager,
)
from jiraflow.security.container_security import (
    SecretType as ContainerSecretType,
)
from jiraflow.security.container_security import (
    Vulnerability as ContainerVulnerability,
)

# Container Security
from jiraflow.security.container_security import (
    VulnerabilitySeverity as ContainerVulnerabilitySeverity,
)

# CSRF Protection
from jiraflow.security.csrf import (
    CSRFMiddleware,
    CSRFProtection,
    CSRFToken,
    csrf_protection,
    request_signer,
)
from jiraflow.security.csrf import (
    RequestSigner as CSRFRequestSigner,
)
from jiraflow.security.dlp import (
    ActionType as DLPActionType,
)
from jiraflow.security.dlp import (
    ChannelType,
    DataCategory,
    DataClassification,
    DataPattern,
    Detection,
    DLPEngine,
    DLPPolicy,
    SensitivityLevel,
    Violation,
    dlp_engine,
)
from jiraflow.security.encryption import (
    EncryptedData,
    EncryptionAlgorithm,
    EncryptionService,
    KeyManager,
    KeyMetadata,
    KeyPurpose,
    KeyRotationPolicy,
    KeyStatus,
    KeyType,
    SigningService,
    encryption_service,
    key_manager,
    signing_service,
)

# Security Headers
from jiraflow.security.headers import (
    CORSSecurityMiddleware,
    SecurityHeadersMiddleware,
)
from jiraflow.security.identity import (
    ContinuousAuthManager,
    ContinuousAuthSession,
    DeviceFingerprint,
    DeviceInfo,
    DeviceTrustLevel,
    DeviceTrustManager,
    IdentityVerification,
    IdentityVerifier,
    RiskAssessment,
    RiskAssessor,
    RiskLevel,
    SessionState,
    VerificationChallenge,
    VerificationMethod,
    VerificationStatus,
    continuous_auth_manager,
    device_trust_manager,
    identity_verifier,
    risk_assessor,
)
from jiraflow.security.incident_response import (
    ContainmentAction,
    Evidence,
    Incident,
    IncidentCategory,
    IncidentManager,
    IncidentReport,
    IncidentSeverity,
    IncidentStatus,
    Indicator,
    TimelineEntry,
    incident_manager,
)
from jiraflow.security.incident_response import (
    EvidenceType as ForensicEvidenceType,
)
from jiraflow.security.incident_response import (
    Playbook as IncidentPlaybook,
)
from jiraflow.security.incident_response import (
    PlaybookStep as IncidentPlaybookStep,
)
from jiraflow.security.network import (
    Direction,
    FirewallRule,
    GeoBlock,
    IDSAlert,
    IDSSignature,
    IPReputation,
    NetworkConnection,
    NetworkSecurityManager,
    NetworkZone,
    Protocol,
    RuleAction,
    ZoneType,
    network_security,
)
from jiraflow.security.pentest import (
    PenTestFramework,
    ScanResult,
    SecurityFinding,
    SecurityTest,
    TestCategory,
    TestResult,
    TestSeverity,
    TestStatus,
    TestSuite,
    pentest_framework,
)
from jiraflow.security.scanner import (
    ScanResult as ScannerScanResult,
)

# Security Scanner
from jiraflow.security.scanner import (
    SecurityScanner,
    VulnerabilityType,
    security_scanner,
)
from jiraflow.security.scanner import (
    Vulnerability as ScannerVulnerability,
)
from jiraflow.security.scanner import (
    VulnerabilitySeverity as ScannerVulnerabilitySeverity,
)
from jiraflow.security.secrets import (
    EncryptedSecret,
    SecretsManager,
    secrets_manager,
)
from jiraflow.security.siem import (
    Alert,
    CorrelationRule,
    Dashboard,
    EventCategory,
    EventSeverity,
    EventSource,
    LogParser,
    SavedSearch,
    SecurityEvent,
    SIEMEngine,
    siem_engine,
)
from jiraflow.security.soar import (
    ActionStatus,
    ActionType,
    AutomatedAction,
    CaseManager,
    CasePriority,
    CaseStatus,
    EnrichmentResult,
    Playbook,
    PlaybookEngine,
    PlaybookExecution,
    PlaybookStatus,
    PlaybookStep,
    SecurityCase,
    SOAROrchestrator,
    ThreatIntelIndicator,
    ThreatIntelManager,
    ThreatIntelType,
    case_manager,
    playbook_engine,
    soar_orchestrator,
    threat_intel_manager,
)
from jiraflow.security.sso import (
    JITProvisioningRule,
    OIDCConfig,
    ProvisioningAction,
    ProvisioningEvent,
    SAMLBinding,
    SAMLConfig,
    SCIMConfig,
    SCIMGroup,
    SCIMOperation,
    SCIMPatchOperation,
    SCIMProvider,
    SCIMUser,
    SSOAuthRequest,
    SSOAuthResponse,
    SSOConnection,
    SSOManager,
    SSOProtocol,
    SSOStatus,
    scim_provider,
    sso_manager,
)
from jiraflow.security.threats import (
    AnomalyScore,
    BehaviorBaseline,
    ThreatCategory,
    ThreatDetector,
    ThreatEvent,
    ThreatIndicator,
    ThreatRule,
    ThreatSeverity,
    threat_detector,
)
from jiraflow.security.validation import (
    InputValidator,
    input_validator,
    sanitize_html,
    sanitize_sql_identifier,
    validate_email,
    validate_url,
)

# Input Validation
from jiraflow.security.validation import (
    ValidationResult as InputValidationResult,
)
from jiraflow.security.vulnerability import (
    Asset,
    AssetType,
    CVSSScore,
    RemediationTask,
    ScanJob,
    ScanProfile,
    Vulnerability,
    VulnerabilityException,
    VulnerabilityManager,
    VulnerabilitySeverity,
    VulnerabilityStatus,
    vulnerability_manager,
)

__all__ = [
    # Threat Detection
    "ThreatSeverity",
    "ThreatCategory",
    "ThreatIndicator",
    "ThreatEvent",
    "AnomalyScore",
    "BehaviorBaseline",
    "ThreatRule",
    "ThreatDetector",
    "threat_detector",
    # Penetration Testing
    "TestSeverity",
    "TestCategory",
    "TestStatus",
    "SecurityFinding",
    "SecurityTest",
    "TestResult",
    "TestSuite",
    "ScanResult",
    "PenTestFramework",
    "pentest_framework",
    # Compliance
    "ComplianceFramework",
    "ControlStatus",
    "EvidenceType",
    "ComplianceControl",
    "ComplianceEvidence",
    "ComplianceAssessment",
    "DataSubjectRequest",
    "DataProcessingRecord",
    "ComplianceManager",
    "compliance_manager",
    # Encryption
    "KeyType",
    "KeyPurpose",
    "KeyStatus",
    "EncryptionAlgorithm",
    "KeyMetadata",
    "EncryptedData",
    "KeyRotationPolicy",
    "KeyManager",
    "EncryptionService",
    "SigningService",
    "key_manager",
    "encryption_service",
    "signing_service",
    # Access Control
    "Permission",
    "Effect",
    "Principal",
    "Resource",
    "Condition",
    "PolicyStatement",
    "Policy",
    "Role",
    "AccessDecision",
    "AccessContext",
    "AttributeBasedAccessControl",
    "ResourcePolicy",
    "PermissionBoundary",
    "AccessControlList",
    "PolicyEngine",
    "policy_engine",
    # Incident Response
    "IncidentSeverity",
    "IncidentStatus",
    "IncidentCategory",
    "ForensicEvidenceType",
    "Evidence",
    "TimelineEntry",
    "Indicator",
    "ContainmentAction",
    "Incident",
    "IncidentPlaybookStep",
    "IncidentPlaybook",
    "IncidentReport",
    "IncidentManager",
    "incident_manager",
    # SIEM
    "EventSeverity",
    "EventCategory",
    "EventSource",
    "SecurityEvent",
    "CorrelationRule",
    "Alert",
    "Dashboard",
    "SavedSearch",
    "LogParser",
    "SIEMEngine",
    "siem_engine",
    # Vulnerability Management
    "VulnerabilitySeverity",
    "VulnerabilityStatus",
    "AssetType",
    "Asset",
    "CVSSScore",
    "Vulnerability",
    "ScanProfile",
    "ScanJob",
    "RemediationTask",
    "VulnerabilityException",
    "VulnerabilityManager",
    "vulnerability_manager",
    # Data Loss Prevention
    "SensitivityLevel",
    "DataCategory",
    "DLPActionType",
    "ChannelType",
    "DataPattern",
    "DLPPolicy",
    "Detection",
    "Violation",
    "DataClassification",
    "DLPEngine",
    "dlp_engine",
    # Network Security
    "RuleAction",
    "Protocol",
    "Direction",
    "ZoneType",
    "FirewallRule",
    "NetworkZone",
    "IPReputation",
    "NetworkConnection",
    "IDSAlert",
    "IDSSignature",
    "GeoBlock",
    "NetworkSecurityManager",
    "network_security",
    # Identity Verification
    "VerificationMethod",
    "VerificationStatus",
    "DeviceTrustLevel",
    "RiskLevel",
    "SessionState",
    "DeviceFingerprint",
    "DeviceInfo",
    "VerificationChallenge",
    "IdentityVerification",
    "RiskAssessment",
    "ContinuousAuthSession",
    "DeviceTrustManager",
    "IdentityVerifier",
    "RiskAssessor",
    "ContinuousAuthManager",
    "device_trust_manager",
    "identity_verifier",
    "risk_assessor",
    "continuous_auth_manager",
    # SOAR
    "PlaybookStatus",
    "ActionType",
    "ActionStatus",
    "CasePriority",
    "CaseStatus",
    "ThreatIntelType",
    "AutomatedAction",
    "PlaybookStep",
    "Playbook",
    "PlaybookExecution",
    "ThreatIntelIndicator",
    "SecurityCase",
    "EnrichmentResult",
    "PlaybookEngine",
    "ThreatIntelManager",
    "CaseManager",
    "SOAROrchestrator",
    "playbook_engine",
    "threat_intel_manager",
    "case_manager",
    "soar_orchestrator",
    # SSO & SCIM
    "SSOProtocol",
    "SSOStatus",
    "ProvisioningAction",
    "SCIMOperation",
    "SAMLBinding",
    "SAMLConfig",
    "OIDCConfig",
    "SSOConnection",
    "SCIMConfig",
    "SSOAuthRequest",
    "SSOAuthResponse",
    "JITProvisioningRule",
    "ProvisioningEvent",
    "SCIMUser",
    "SCIMGroup",
    "SCIMPatchOperation",
    "SSOManager",
    "SCIMProvider",
    "sso_manager",
    "scim_provider",
    # Audit Logging
    "AuditAction",
    "AuditSeverity",
    "AuditEvent",
    "AuditLogger",
    "audit_logger",
    # Secrets Management
    "EncryptedSecret",
    "SecretsManager",
    "secrets_manager",
    # API Security
    "TokenType",
    "AbuseType",
    "APIValidationResult",
    "RateLimitStrategy",
    "TokenClaims",
    "TokenValidationConfig",
    "APIEndpointPolicy",
    "AbuseIndicator",
    "RateLimitState",
    "APIRequest",
    "SecurityContext",
    "TokenValidator",
    "RateLimiter",
    "AbuseDetector",
    "APIRequestSigner",
    "APISecurityGateway",
    "api_security_gateway",
    # Container Security
    "ContainerVulnerabilitySeverity",
    "ImageScanStatus",
    "RuntimeEventType",
    "PolicyViolationType",
    "ContainerSecretType",
    "ContainerVulnerability",
    "ImageLayer",
    "ImageScanResult",
    "RuntimeEvent",
    "PolicyViolation",
    "ContainerSecret",
    "NetworkPolicy",
    "PodSecurityContext",
    "ImageScanner",
    "RuntimeMonitor",
    "PolicyEnforcer",
    "ContainerSecretsManager",
    "NetworkPolicyManager",
    "ContainerSecurityManager",
    "container_security_manager",
    # CSRF Protection
    "CSRFToken",
    "CSRFProtection",
    "CSRFMiddleware",
    "CSRFRequestSigner",
    "csrf_protection",
    "request_signer",
    # Security Headers
    "SecurityHeadersMiddleware",
    "CORSSecurityMiddleware",
    # Security Scanner
    "VulnerabilityType",
    "ScannerVulnerabilitySeverity",
    "ScannerVulnerability",
    "ScannerScanResult",
    "SecurityScanner",
    "security_scanner",
    # Input Validation
    "InputValidationResult",
    "InputValidator",
    "input_validator",
    "sanitize_html",
    "sanitize_sql_identifier",
    "validate_email",
    "validate_url",
]
