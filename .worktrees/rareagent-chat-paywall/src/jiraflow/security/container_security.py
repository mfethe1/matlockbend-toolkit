"""
Container Security Module.

Provides container and runtime security features:
- Container image scanning
- Runtime security monitoring
- Secrets injection and management
- Network policy enforcement
- Pod security policies
- Container isolation verification
"""

import hashlib
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any


class VulnerabilitySeverity(Enum):
    """Severity levels for vulnerabilities."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    NEGLIGIBLE = "negligible"
    UNKNOWN = "unknown"


class ImageScanStatus(Enum):
    """Status of image scan."""

    PENDING = "pending"
    SCANNING = "scanning"
    COMPLETED = "completed"
    FAILED = "failed"


class RuntimeEventType(Enum):
    """Types of runtime security events."""

    PROCESS_STARTED = "process_started"
    FILE_ACCESS = "file_access"
    NETWORK_CONNECTION = "network_connection"
    PRIVILEGE_ESCALATION = "privilege_escalation"
    CONTAINER_ESCAPE = "container_escape"
    CRYPTO_MINING = "crypto_mining"
    SHELL_SPAWN = "shell_spawn"
    SENSITIVE_FILE_ACCESS = "sensitive_file_access"


class PolicyViolationType(Enum):
    """Types of policy violations."""

    PRIVILEGED_CONTAINER = "privileged_container"
    ROOT_USER = "root_user"
    HOST_NETWORK = "host_network"
    HOST_PID = "host_pid"
    HOST_PATH_MOUNT = "host_path_mount"
    CAPABILITY_ADDED = "capability_added"
    WRITABLE_ROOT_FS = "writable_root_fs"
    NO_RESOURCE_LIMITS = "no_resource_limits"
    UNTRUSTED_IMAGE = "untrusted_image"


class SecretType(Enum):
    """Types of secrets."""

    API_KEY = "api_key"
    DATABASE_PASSWORD = "database_password"
    TLS_CERTIFICATE = "tls_certificate"
    SSH_KEY = "ssh_key"
    OAUTH_TOKEN = "oauth_token"
    ENCRYPTION_KEY = "encryption_key"
    GENERIC = "generic"


@dataclass
class Vulnerability:
    """A security vulnerability in a container image."""

    vuln_id: str
    severity: VulnerabilitySeverity
    package_name: str
    package_version: str
    fixed_version: str | None
    description: str
    cvss_score: float = 0.0
    cve_id: str | None = None
    cwe_id: str | None = None
    published_at: datetime | None = None
    exploitable: bool = False
    fix_available: bool = False


@dataclass
class ImageLayer:
    """A layer in a container image."""

    layer_id: str
    digest: str
    size_bytes: int
    command: str
    created_at: datetime
    vulnerabilities: list[Vulnerability] = field(default_factory=list)


@dataclass
class ImageScanResult:
    """Result of scanning a container image."""

    image_ref: str
    digest: str
    status: ImageScanStatus
    started_at: datetime
    completed_at: datetime | None = None
    layers: list[ImageLayer] = field(default_factory=list)
    vulnerabilities: list[Vulnerability] = field(default_factory=list)
    os_info: dict[str, str] = field(default_factory=dict)
    packages: list[dict[str, str]] = field(default_factory=list)
    config_issues: list[dict[str, Any]] = field(default_factory=list)

    @property
    def vulnerability_counts(self) -> dict[str, int]:
        """Count vulnerabilities by severity."""
        counts: dict[str, int] = defaultdict(int)
        for vuln in self.vulnerabilities:
            counts[vuln.severity.value] += 1
        return dict(counts)

    @property
    def is_compliant(self) -> bool:
        """Check if image passes compliance checks."""
        counts = self.vulnerability_counts
        return counts.get("critical", 0) == 0 and counts.get("high", 0) == 0


@dataclass
class RuntimeEvent:
    """A runtime security event."""

    event_id: str
    event_type: RuntimeEventType
    container_id: str
    container_name: str
    pod_name: str | None
    namespace: str | None
    process_name: str
    process_pid: int
    user: str
    details: dict[str, Any] = field(default_factory=dict)
    severity: VulnerabilitySeverity = VulnerabilitySeverity.MEDIUM
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class PolicyViolation:
    """A container security policy violation."""

    violation_id: str
    violation_type: PolicyViolationType
    container_id: str
    container_name: str
    image: str
    namespace: str | None
    description: str
    severity: VulnerabilitySeverity
    remediation: str
    detected_at: datetime = field(default_factory=datetime.now)


@dataclass
class ContainerSecret:
    """A secret for container injection."""

    secret_id: str
    name: str
    secret_type: SecretType
    namespace: str
    created_at: datetime
    expires_at: datetime | None = None
    version: int = 1
    labels: dict[str, str] = field(default_factory=dict)
    rotated_at: datetime | None = None


@dataclass
class NetworkPolicy:
    """Network policy for container communication."""

    policy_id: str
    name: str
    namespace: str
    pod_selector: dict[str, str]
    ingress_rules: list[dict[str, Any]] = field(default_factory=list)
    egress_rules: list[dict[str, Any]] = field(default_factory=list)
    policy_types: list[str] = field(default_factory=lambda: ["Ingress", "Egress"])


@dataclass
class PodSecurityContext:
    """Security context for a pod."""

    run_as_user: int | None = None
    run_as_group: int | None = None
    run_as_non_root: bool = True
    read_only_root_filesystem: bool = True
    allow_privilege_escalation: bool = False
    privileged: bool = False
    capabilities_add: list[str] = field(default_factory=list)
    capabilities_drop: list[str] = field(default_factory=lambda: ["ALL"])
    seccomp_profile: str = "RuntimeDefault"


class ImageScanner:
    """Scans container images for vulnerabilities."""

    def __init__(self) -> None:
        self._scan_results: dict[str, ImageScanResult] = {}
        self._vulnerability_db: dict[str, Vulnerability] = {}
        self._trusted_registries: set[str] = set()

    def add_trusted_registry(self, registry: str) -> None:
        """Add a trusted registry."""
        self._trusted_registries.add(registry)

    def is_trusted_registry(self, image_ref: str) -> bool:
        """Check if image is from a trusted registry."""
        for registry in self._trusted_registries:
            if image_ref.startswith(registry):
                return True
        return False

    def scan_image(self, image_ref: str) -> ImageScanResult:
        """Scan a container image for vulnerabilities."""
        scan_id = hashlib.sha256(image_ref.encode()).hexdigest()[:16]

        result = ImageScanResult(
            image_ref=image_ref,
            digest=f"sha256:{hashlib.sha256(image_ref.encode()).hexdigest()}",
            status=ImageScanStatus.SCANNING,
            started_at=datetime.now(),
        )

        # Simulated scan results
        result.os_info = {"name": "debian", "version": "11", "architecture": "amd64"}

        # Check for common vulnerabilities (simulated)
        result.vulnerabilities = self._check_vulnerabilities(image_ref)

        # Check configuration issues
        result.config_issues = self._check_config_issues(image_ref)

        result.status = ImageScanStatus.COMPLETED
        result.completed_at = datetime.now()

        self._scan_results[scan_id] = result
        return result

    def _check_vulnerabilities(self, image_ref: str) -> list[Vulnerability]:
        """Check for vulnerabilities in image packages."""
        vulnerabilities: list[Vulnerability] = []

        # Simulated vulnerability detection
        # In production, this would query a vulnerability database

        if "alpine" in image_ref.lower():
            vulnerabilities.append(
                Vulnerability(
                    vuln_id="VULN-001",
                    severity=VulnerabilitySeverity.MEDIUM,
                    package_name="musl",
                    package_version="1.2.2",
                    fixed_version="1.2.3",
                    description="Buffer overflow in musl libc",
                    cvss_score=6.5,
                    cve_id="CVE-2021-XXXXX",
                    fix_available=True,
                )
            )

        return vulnerabilities

    def _check_config_issues(self, image_ref: str) -> list[dict[str, Any]]:
        """Check for configuration issues in image."""
        issues: list[dict[str, Any]] = []

        # Common configuration checks
        issues.append(
            {
                "check": "user_check",
                "passed": False,
                "message": "Container runs as root user",
                "severity": "high",
                "remediation": "Add USER instruction to Dockerfile",
            }
        )

        return issues

    def get_scan_result(self, image_ref: str) -> ImageScanResult | None:
        """Get scan result for an image."""
        scan_id = hashlib.sha256(image_ref.encode()).hexdigest()[:16]
        return self._scan_results.get(scan_id)


class RuntimeMonitor:
    """Monitors container runtime for security events."""

    def __init__(self) -> None:
        self._events: list[RuntimeEvent] = []
        self._baseline_processes: dict[str, set[str]] = {}
        self._baseline_network: dict[str, set[str]] = {}
        self._alert_handlers: list[Any] = []

    def set_process_baseline(self, container_id: str, allowed_processes: set[str]) -> None:
        """Set baseline of allowed processes for a container."""
        self._baseline_processes[container_id] = allowed_processes

    def set_network_baseline(self, container_id: str, allowed_connections: set[str]) -> None:
        """Set baseline of allowed network connections."""
        self._baseline_network[container_id] = allowed_connections

    def analyze_event(self, event: RuntimeEvent) -> bool:
        """Analyze a runtime event for anomalies. Returns True if suspicious."""
        suspicious = False

        # Check against process baseline
        if event.event_type == RuntimeEventType.PROCESS_STARTED:
            baseline = self._baseline_processes.get(event.container_id, set())
            if baseline and event.process_name not in baseline:
                event.severity = VulnerabilitySeverity.HIGH
                suspicious = True

        # Check for shell spawning
        if event.event_type == RuntimeEventType.SHELL_SPAWN:
            shell_patterns = ["sh", "bash", "zsh", "ksh", "csh"]
            if any(shell in event.process_name for shell in shell_patterns):
                event.severity = VulnerabilitySeverity.HIGH
                suspicious = True

        # Check for privilege escalation
        if event.event_type == RuntimeEventType.PRIVILEGE_ESCALATION:
            event.severity = VulnerabilitySeverity.CRITICAL
            suspicious = True

        # Check for container escape attempts
        if event.event_type == RuntimeEventType.CONTAINER_ESCAPE:
            event.severity = VulnerabilitySeverity.CRITICAL
            suspicious = True

        # Check for sensitive file access
        if event.event_type == RuntimeEventType.SENSITIVE_FILE_ACCESS:
            sensitive_paths = [
                "/etc/shadow",
                "/etc/passwd",
                "/root/.ssh",
                "/var/run/secrets",
                "/proc/1/environ",
            ]
            file_path = event.details.get("path", "")
            if any(s in file_path for s in sensitive_paths):
                event.severity = VulnerabilitySeverity.HIGH
                suspicious = True

        # Check for crypto mining indicators
        if event.event_type == RuntimeEventType.CRYPTO_MINING:
            mining_indicators = ["xmrig", "minerd", "cpuminer", "cryptonight"]
            if any(m in event.process_name.lower() for m in mining_indicators):
                event.severity = VulnerabilitySeverity.CRITICAL
                suspicious = True

        self._events.append(event)
        return suspicious

    def get_events(
        self,
        container_id: str | None = None,
        event_type: RuntimeEventType | None = None,
        since: datetime | None = None,
    ) -> list[RuntimeEvent]:
        """Get runtime events with optional filters."""
        events = self._events

        if container_id:
            events = [e for e in events if e.container_id == container_id]

        if event_type:
            events = [e for e in events if e.event_type == event_type]

        if since:
            events = [e for e in events if e.timestamp >= since]

        return events


class PolicyEnforcer:
    """Enforces container security policies."""

    def __init__(self) -> None:
        self._policies: dict[str, dict[str, Any]] = {}
        self._violations: list[PolicyViolation] = []
        self._exemptions: dict[str, list[str]] = defaultdict(list)

    def add_policy(self, name: str, policy: dict[str, Any]) -> None:
        """Add a security policy."""
        self._policies[name] = policy

    def add_exemption(self, namespace: str, violation_type: str) -> None:
        """Add an exemption for a namespace."""
        self._exemptions[namespace].append(violation_type)

    def validate_container(
        self,
        container_id: str,
        container_name: str,
        image: str,
        namespace: str | None,
        spec: dict[str, Any],
    ) -> list[PolicyViolation]:
        """Validate a container against security policies."""
        violations: list[PolicyViolation] = []
        exemptions = self._exemptions.get(namespace or "", [])

        security_context = spec.get("securityContext", {})

        # Check for privileged container
        if security_context.get("privileged", False):
            if "privileged_container" not in exemptions:
                violations.append(
                    PolicyViolation(
                        violation_id=f"viol_{datetime.now().timestamp()}_priv",
                        violation_type=PolicyViolationType.PRIVILEGED_CONTAINER,
                        container_id=container_id,
                        container_name=container_name,
                        image=image,
                        namespace=namespace,
                        description="Container runs in privileged mode",
                        severity=VulnerabilitySeverity.CRITICAL,
                        remediation="Remove 'privileged: true' from security context",
                    )
                )

        # Check for root user
        run_as_user = security_context.get("runAsUser", 0)
        run_as_non_root = security_context.get("runAsNonRoot", False)
        if run_as_user == 0 and not run_as_non_root:
            if "root_user" not in exemptions:
                violations.append(
                    PolicyViolation(
                        violation_id=f"viol_{datetime.now().timestamp()}_root",
                        violation_type=PolicyViolationType.ROOT_USER,
                        container_id=container_id,
                        container_name=container_name,
                        image=image,
                        namespace=namespace,
                        description="Container runs as root user",
                        severity=VulnerabilitySeverity.HIGH,
                        remediation="Set 'runAsNonRoot: true' or specify non-root runAsUser",
                    )
                )

        # Check for host network
        if spec.get("hostNetwork", False):
            if "host_network" not in exemptions:
                violations.append(
                    PolicyViolation(
                        violation_id=f"viol_{datetime.now().timestamp()}_hostnet",
                        violation_type=PolicyViolationType.HOST_NETWORK,
                        container_id=container_id,
                        container_name=container_name,
                        image=image,
                        namespace=namespace,
                        description="Container uses host network namespace",
                        severity=VulnerabilitySeverity.HIGH,
                        remediation="Remove 'hostNetwork: true'",
                    )
                )

        # Check for host PID
        if spec.get("hostPID", False):
            if "host_pid" not in exemptions:
                violations.append(
                    PolicyViolation(
                        violation_id=f"viol_{datetime.now().timestamp()}_hostpid",
                        violation_type=PolicyViolationType.HOST_PID,
                        container_id=container_id,
                        container_name=container_name,
                        image=image,
                        namespace=namespace,
                        description="Container uses host PID namespace",
                        severity=VulnerabilitySeverity.HIGH,
                        remediation="Remove 'hostPID: true'",
                    )
                )

        # Check for writable root filesystem
        if not security_context.get("readOnlyRootFilesystem", False):
            if "writable_root_fs" not in exemptions:
                violations.append(
                    PolicyViolation(
                        violation_id=f"viol_{datetime.now().timestamp()}_rwroot",
                        violation_type=PolicyViolationType.WRITABLE_ROOT_FS,
                        container_id=container_id,
                        container_name=container_name,
                        image=image,
                        namespace=namespace,
                        description="Container has writable root filesystem",
                        severity=VulnerabilitySeverity.MEDIUM,
                        remediation="Set 'readOnlyRootFilesystem: true'",
                    )
                )

        # Check for added capabilities
        caps_add = security_context.get("capabilities", {}).get("add", [])
        dangerous_caps = ["SYS_ADMIN", "NET_ADMIN", "SYS_PTRACE", "ALL"]
        dangerous_added = [c for c in caps_add if c in dangerous_caps]
        if dangerous_added:
            if "capability_added" not in exemptions:
                violations.append(
                    PolicyViolation(
                        violation_id=f"viol_{datetime.now().timestamp()}_caps",
                        violation_type=PolicyViolationType.CAPABILITY_ADDED,
                        container_id=container_id,
                        container_name=container_name,
                        image=image,
                        namespace=namespace,
                        description=f"Dangerous capabilities added: {dangerous_added}",
                        severity=VulnerabilitySeverity.HIGH,
                        remediation="Remove dangerous capabilities from 'capabilities.add'",
                    )
                )

        # Check for resource limits
        resources = spec.get("resources", {})
        if not resources.get("limits"):
            if "no_resource_limits" not in exemptions:
                violations.append(
                    PolicyViolation(
                        violation_id=f"viol_{datetime.now().timestamp()}_nolimits",
                        violation_type=PolicyViolationType.NO_RESOURCE_LIMITS,
                        container_id=container_id,
                        container_name=container_name,
                        image=image,
                        namespace=namespace,
                        description="Container has no resource limits defined",
                        severity=VulnerabilitySeverity.LOW,
                        remediation="Define 'resources.limits' for CPU and memory",
                    )
                )

        self._violations.extend(violations)
        return violations

    def get_violations(
        self, namespace: str | None = None, severity: VulnerabilitySeverity | None = None
    ) -> list[PolicyViolation]:
        """Get policy violations with optional filters."""
        violations = self._violations

        if namespace:
            violations = [v for v in violations if v.namespace == namespace]

        if severity:
            violations = [v for v in violations if v.severity == severity]

        return violations


class SecretsManager:
    """Manages secrets for container injection."""

    def __init__(self) -> None:
        self._secrets: dict[str, ContainerSecret] = {}
        self._secret_data: dict[str, bytes] = {}
        self._encryption_key: bytes = b""
        self._rotation_policies: dict[str, timedelta] = {}

    def create_secret(
        self,
        name: str,
        secret_type: SecretType,
        data: bytes,
        namespace: str = "default",
        labels: dict[str, str] | None = None,
    ) -> ContainerSecret:
        """Create a new secret."""
        secret_id = hashlib.sha256(f"{namespace}/{name}".encode()).hexdigest()[:16]

        secret = ContainerSecret(
            secret_id=secret_id,
            name=name,
            secret_type=secret_type,
            namespace=namespace,
            created_at=datetime.now(),
            labels=labels or {},
        )

        self._secrets[secret_id] = secret
        self._secret_data[secret_id] = self._encrypt(data)

        return secret

    def _encrypt(self, data: bytes) -> bytes:
        """Encrypt secret data."""
        # Simplified - in production use proper encryption
        return data

    def _decrypt(self, data: bytes) -> bytes:
        """Decrypt secret data."""
        # Simplified - in production use proper encryption
        return data

    def get_secret(
        self, name: str, namespace: str = "default"
    ) -> tuple[ContainerSecret | None, bytes | None]:
        """Get a secret by name."""
        secret_id = hashlib.sha256(f"{namespace}/{name}".encode()).hexdigest()[:16]

        secret = self._secrets.get(secret_id)
        if not secret:
            return None, None

        data = self._secret_data.get(secret_id)
        if data:
            data = self._decrypt(data)

        return secret, data

    def rotate_secret(
        self, name: str, new_data: bytes, namespace: str = "default"
    ) -> ContainerSecret | None:
        """Rotate a secret with new data."""
        secret, _ = self.get_secret(name, namespace)
        if not secret:
            return None

        secret.version += 1
        secret.rotated_at = datetime.now()

        secret_id = secret.secret_id
        self._secret_data[secret_id] = self._encrypt(new_data)

        return secret

    def set_rotation_policy(self, name: str, namespace: str, rotation_interval: timedelta) -> None:
        """Set rotation policy for a secret."""
        key = f"{namespace}/{name}"
        self._rotation_policies[key] = rotation_interval

    def check_rotation_needed(self) -> list[ContainerSecret]:
        """Check which secrets need rotation."""
        needs_rotation: list[ContainerSecret] = []

        for secret in self._secrets.values():
            key = f"{secret.namespace}/{secret.name}"
            policy = self._rotation_policies.get(key)

            if policy:
                last_rotation = secret.rotated_at or secret.created_at
                if datetime.now() - last_rotation > policy:
                    needs_rotation.append(secret)

        return needs_rotation

    def delete_secret(self, name: str, namespace: str = "default") -> bool:
        """Delete a secret."""
        secret_id = hashlib.sha256(f"{namespace}/{name}".encode()).hexdigest()[:16]

        if secret_id in self._secrets:
            del self._secrets[secret_id]
            del self._secret_data[secret_id]
            return True

        return False


class NetworkPolicyManager:
    """Manages container network policies."""

    def __init__(self) -> None:
        self._policies: dict[str, NetworkPolicy] = {}

    def create_policy(
        self,
        name: str,
        namespace: str,
        pod_selector: dict[str, str],
        ingress_rules: list[dict[str, Any]] | None = None,
        egress_rules: list[dict[str, Any]] | None = None,
    ) -> NetworkPolicy:
        """Create a network policy."""
        policy_id = hashlib.sha256(f"{namespace}/{name}".encode()).hexdigest()[:16]

        policy = NetworkPolicy(
            policy_id=policy_id,
            name=name,
            namespace=namespace,
            pod_selector=pod_selector,
            ingress_rules=ingress_rules or [],
            egress_rules=egress_rules or [],
        )

        self._policies[policy_id] = policy
        return policy

    def create_deny_all_policy(self, namespace: str) -> NetworkPolicy:
        """Create a default deny-all policy."""
        return self.create_policy(
            name="deny-all", namespace=namespace, pod_selector={}, ingress_rules=[], egress_rules=[]
        )

    def validate_connection(
        self,
        source_namespace: str,
        source_labels: dict[str, str],
        dest_namespace: str,
        dest_labels: dict[str, str],
        dest_port: int,
    ) -> bool:
        """Validate if a connection is allowed by policies."""
        # Check destination namespace policies
        for policy in self._policies.values():
            if policy.namespace != dest_namespace:
                continue

            # Check if policy selects destination pods
            if not self._matches_selector(dest_labels, policy.pod_selector):
                continue

            # Check ingress rules
            for rule in policy.ingress_rules:
                if self._matches_ingress_rule(rule, source_namespace, source_labels, dest_port):
                    return True

            # If policy matches but no rule allows, deny
            if not policy.ingress_rules:
                return False

        # Default allow if no policy applies
        return True

    def _matches_selector(self, labels: dict[str, str], selector: dict[str, str]) -> bool:
        """Check if labels match a selector."""
        if not selector:
            return True
        return all(labels.get(k) == v for k, v in selector.items())

    def _matches_ingress_rule(
        self, rule: dict[str, Any], source_namespace: str, source_labels: dict[str, str], port: int
    ) -> bool:
        """Check if connection matches an ingress rule."""
        # Check port
        ports = rule.get("ports", [])
        if ports:
            if not any(p.get("port") == port for p in ports):
                return False

        # Check source
        from_rules = rule.get("from", [])
        if not from_rules:
            return True

        for from_rule in from_rules:
            ns_selector = from_rule.get("namespaceSelector", {})
            pod_selector = from_rule.get("podSelector", {})

            # Check namespace selector (simplified)
            if ns_selector and source_namespace not in ns_selector.get("matchLabels", {}).values():
                continue

            # Check pod selector
            if pod_selector and not self._matches_selector(source_labels, pod_selector):
                continue

            return True

        return False


class ContainerSecurityManager:
    """Main container security orchestrator."""

    def __init__(self) -> None:
        self.image_scanner = ImageScanner()
        self.runtime_monitor = RuntimeMonitor()
        self.policy_enforcer = PolicyEnforcer()
        self.secrets_manager = SecretsManager()
        self.network_policy_manager = NetworkPolicyManager()

    def scan_and_validate(
        self, image: str, container_spec: dict[str, Any], namespace: str = "default"
    ) -> dict[str, Any]:
        """Scan image and validate container against policies."""
        # Scan image
        scan_result = self.image_scanner.scan_image(image)

        # Validate container
        container_id = hashlib.sha256(image.encode()).hexdigest()[:12]
        container_name = container_spec.get("name", "unnamed")

        violations = self.policy_enforcer.validate_container(
            container_id=container_id,
            container_name=container_name,
            image=image,
            namespace=namespace,
            spec=container_spec,
        )

        # Check if image is from trusted registry
        trusted = self.image_scanner.is_trusted_registry(image)

        return {
            "image": image,
            "scan_status": scan_result.status.value,
            "vulnerability_counts": scan_result.vulnerability_counts,
            "compliant": scan_result.is_compliant,
            "policy_violations": len(violations),
            "trusted_registry": trusted,
            "allow_deployment": scan_result.is_compliant and len(violations) == 0,
        }

    def get_security_posture(self, namespace: str | None = None) -> dict[str, Any]:
        """Get overall container security posture."""
        violations = self.policy_enforcer.get_violations(namespace)
        events = self.runtime_monitor.get_events(since=datetime.now() - timedelta(hours=24))

        critical_events = [e for e in events if e.severity == VulnerabilitySeverity.CRITICAL]

        return {
            "total_violations": len(violations),
            "critical_violations": sum(
                1 for v in violations if v.severity == VulnerabilitySeverity.CRITICAL
            ),
            "runtime_events_24h": len(events),
            "critical_events_24h": len(critical_events),
            "secrets_needing_rotation": len(self.secrets_manager.check_rotation_needed()),
        }


# Module-level instance
container_security_manager = ContainerSecurityManager()
