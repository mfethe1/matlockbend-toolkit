"""
Security scanning and vulnerability detection.
"""

import re
from datetime import datetime
from enum import Enum
from typing import Any

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class VulnerabilityType(str, Enum):
    """Types of security vulnerabilities."""

    SQL_INJECTION = "sql_injection"
    XSS = "xss"
    COMMAND_INJECTION = "command_injection"
    PATH_TRAVERSAL = "path_traversal"
    SSRF = "ssrf"
    IDOR = "idor"
    SENSITIVE_DATA_EXPOSURE = "sensitive_data_exposure"
    WEAK_CRYPTO = "weak_crypto"
    INSECURE_DESERIALIZATION = "insecure_deserialization"
    BROKEN_AUTH = "broken_auth"
    MISCONFIGURATION = "misconfiguration"


class VulnerabilitySeverity(str, Enum):
    """Vulnerability severity levels (CVSS-like)."""

    CRITICAL = "critical"  # 9.0-10.0
    HIGH = "high"  # 7.0-8.9
    MEDIUM = "medium"  # 4.0-6.9
    LOW = "low"  # 0.1-3.9
    INFO = "info"  # Informational


class Vulnerability(BaseModel):
    """A detected security vulnerability."""

    id: str
    type: VulnerabilityType
    severity: VulnerabilitySeverity
    title: str
    description: str
    location: str  # File path, endpoint, etc.
    line_number: int | None = None
    evidence: str | None = None  # Sample of vulnerable code/data
    remediation: str
    cwe_id: str | None = None  # Common Weakness Enumeration ID
    references: list[str] = Field(default_factory=list)
    detected_at: datetime = Field(default_factory=datetime.utcnow)


class ScanResult(BaseModel):
    """Result of a security scan."""

    scan_id: str
    scan_type: str
    target: str
    started_at: datetime
    completed_at: datetime | None = None
    status: str = "running"  # running, completed, failed
    vulnerabilities: list[Vulnerability] = Field(default_factory=list)
    summary: dict[str, int] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)


class SecurityScanner:
    """
    Security scanning for code and configuration.

    Features:
    - Static code analysis for common vulnerabilities
    - Configuration security checks
    - Dependency vulnerability scanning
    - Secret detection
    - API security assessment
    """

    def __init__(self):
        self._patterns = self._load_patterns()

    def _load_patterns(self) -> dict[VulnerabilityType, list[dict]]:
        """Load vulnerability detection patterns."""
        return {
            VulnerabilityType.SQL_INJECTION: [
                {
                    "pattern": r"execute\s*\(\s*['\"].*%s",
                    "description": "String formatting in SQL query",
                    "severity": VulnerabilitySeverity.HIGH,
                    "remediation": "Use parameterized queries instead of string formatting",
                    "cwe_id": "CWE-89",
                },
                {
                    "pattern": r"f['\"].*SELECT.*\{.*\}",
                    "description": "F-string in SQL query",
                    "severity": VulnerabilitySeverity.HIGH,
                    "remediation": "Use parameterized queries instead of f-strings",
                    "cwe_id": "CWE-89",
                },
            ],
            VulnerabilityType.COMMAND_INJECTION: [
                {
                    "pattern": r"os\.system\s*\(",
                    "description": "Use of os.system()",
                    "severity": VulnerabilitySeverity.HIGH,
                    "remediation": "Use subprocess with shell=False and proper argument handling",
                    "cwe_id": "CWE-78",
                },
                {
                    "pattern": r"subprocess\..*shell\s*=\s*True",
                    "description": "Subprocess with shell=True",
                    "severity": VulnerabilitySeverity.MEDIUM,
                    "remediation": "Use shell=False and pass arguments as a list",
                    "cwe_id": "CWE-78",
                },
            ],
            VulnerabilityType.SENSITIVE_DATA_EXPOSURE: [
                {
                    "pattern": r"(password|secret|api_key|token|credential)\s*=\s*['\"][^'\"]+['\"]",
                    "description": "Hardcoded credential",
                    "severity": VulnerabilitySeverity.HIGH,
                    "remediation": "Use environment variables or secure secret management",
                    "cwe_id": "CWE-798",
                },
                {
                    "pattern": r"(AWS|aws)_(SECRET|ACCESS)_KEY\s*=\s*['\"]",
                    "description": "Hardcoded AWS credential",
                    "severity": VulnerabilitySeverity.CRITICAL,
                    "remediation": "Use IAM roles or AWS Secrets Manager",
                    "cwe_id": "CWE-798",
                },
            ],
            VulnerabilityType.WEAK_CRYPTO: [
                {
                    "pattern": r"hashlib\.md5\s*\(",
                    "description": "Use of MD5 hash",
                    "severity": VulnerabilitySeverity.MEDIUM,
                    "remediation": "Use SHA-256 or stronger hash function",
                    "cwe_id": "CWE-328",
                },
                {
                    "pattern": r"hashlib\.sha1\s*\(",
                    "description": "Use of SHA1 hash",
                    "severity": VulnerabilitySeverity.LOW,
                    "remediation": "Use SHA-256 or stronger hash function",
                    "cwe_id": "CWE-328",
                },
                {
                    "pattern": r"DES|3DES|RC4",
                    "description": "Use of weak encryption algorithm",
                    "severity": VulnerabilitySeverity.HIGH,
                    "remediation": "Use AES-256 or other modern encryption",
                    "cwe_id": "CWE-327",
                },
            ],
            VulnerabilityType.INSECURE_DESERIALIZATION: [
                {
                    "pattern": r"pickle\.loads?\s*\(",
                    "description": "Use of pickle for untrusted data",
                    "severity": VulnerabilitySeverity.HIGH,
                    "remediation": "Use JSON or other safe serialization for untrusted data",
                    "cwe_id": "CWE-502",
                },
                {
                    "pattern": r"yaml\.load\s*\([^,]+\)(?!\s*,\s*Loader)",
                    "description": "Unsafe YAML load",
                    "severity": VulnerabilitySeverity.HIGH,
                    "remediation": "Use yaml.safe_load() or specify Loader=yaml.SafeLoader",
                    "cwe_id": "CWE-502",
                },
            ],
            VulnerabilityType.XSS: [
                {
                    "pattern": r"innerHTML\s*=",
                    "description": "Direct innerHTML assignment",
                    "severity": VulnerabilitySeverity.MEDIUM,
                    "remediation": "Use textContent or sanitize HTML before assignment",
                    "cwe_id": "CWE-79",
                },
            ],
            VulnerabilityType.PATH_TRAVERSAL: [
                {
                    "pattern": r"open\s*\(.*\+.*\)",
                    "description": "Dynamic file path construction",
                    "severity": VulnerabilitySeverity.MEDIUM,
                    "remediation": "Validate and sanitize file paths, use os.path.basename",
                    "cwe_id": "CWE-22",
                },
            ],
        }

    async def scan_code(
        self,
        code: str,
        filename: str = "unknown",
        context: dict[str, Any] | None = None,
    ) -> list[Vulnerability]:
        """
        Scan code for security vulnerabilities.

        Args:
            code: Source code to scan
            filename: Source file name
            context: Additional context

        Returns:
            List of detected vulnerabilities
        """
        vulnerabilities = []
        lines = code.split("\n")

        for vuln_type, patterns in self._patterns.items():
            for pattern_info in patterns:
                pattern = re.compile(pattern_info["pattern"], re.IGNORECASE)

                for line_num, line in enumerate(lines, 1):
                    if pattern.search(line):
                        vuln = Vulnerability(
                            id=f"{filename}:{line_num}:{vuln_type.value}",
                            type=vuln_type,
                            severity=pattern_info["severity"],
                            title=pattern_info["description"],
                            description=f"Potential {vuln_type.value} vulnerability detected",
                            location=filename,
                            line_number=line_num,
                            evidence=line.strip()[:200],
                            remediation=pattern_info["remediation"],
                            cwe_id=pattern_info.get("cwe_id"),
                        )
                        vulnerabilities.append(vuln)

        return vulnerabilities

    async def scan_configuration(
        self,
        config: dict[str, Any],
        config_type: str = "env",
    ) -> list[Vulnerability]:
        """
        Scan configuration for security issues.

        Args:
            config: Configuration dictionary
            config_type: Type of configuration (env, yaml, json)

        Returns:
            List of detected vulnerabilities
        """
        vulnerabilities = []

        # Check for weak secrets
        weak_secret_keys = ["secret_key", "jwt_secret", "api_key", "password"]
        for key in weak_secret_keys:
            if key in config:
                value = str(config[key])
                if len(value) < 32:
                    vulnerabilities.append(
                        Vulnerability(
                            id=f"config:{key}:weak_secret",
                            type=VulnerabilityType.MISCONFIGURATION,
                            severity=VulnerabilitySeverity.HIGH,
                            title=f"Weak {key}",
                            description=f"{key} should be at least 32 characters",
                            location=f"config.{key}",
                            remediation="Generate a strong random secret of at least 32 characters",
                        )
                    )

        # Check for debug mode in production
        if config.get("debug") is True and config.get("environment") == "production":
            vulnerabilities.append(
                Vulnerability(
                    id="config:debug:production",
                    type=VulnerabilityType.MISCONFIGURATION,
                    severity=VulnerabilitySeverity.HIGH,
                    title="Debug mode enabled in production",
                    description="Debug mode should be disabled in production",
                    location="config.debug",
                    remediation="Set debug=False for production deployments",
                )
            )

        # Check for insecure URLs
        url_keys = ["database_url", "redis_url", "api_url"]
        for key in url_keys:
            if key in config:
                url = str(config[key])
                if url.startswith("http://") and "localhost" not in url:
                    vulnerabilities.append(
                        Vulnerability(
                            id=f"config:{key}:insecure_url",
                            type=VulnerabilityType.MISCONFIGURATION,
                            severity=VulnerabilitySeverity.MEDIUM,
                            title=f"Insecure {key}",
                            description=f"{key} uses HTTP instead of HTTPS",
                            location=f"config.{key}",
                            remediation="Use HTTPS for secure communication",
                        )
                    )

        return vulnerabilities

    async def scan_dependencies(
        self,
        requirements: list[str],
    ) -> list[Vulnerability]:
        """
        Scan dependencies for known vulnerabilities.

        Args:
            requirements: List of package requirements

        Returns:
            List of vulnerabilities in dependencies
        """
        vulnerabilities = []

        # Known vulnerable packages (simplified - would use a CVE database)
        known_vulnerabilities = {
            "pyyaml<5.4": {
                "cve": "CVE-2020-14343",
                "severity": VulnerabilitySeverity.CRITICAL,
                "description": "Arbitrary code execution via unsafe YAML load",
            },
            "urllib3<1.26.5": {
                "cve": "CVE-2021-33503",
                "severity": VulnerabilitySeverity.HIGH,
                "description": "ReDoS vulnerability in URL parsing",
            },
            "requests<2.25.0": {
                "cve": "CVE-2018-18074",
                "severity": VulnerabilitySeverity.MEDIUM,
                "description": "Information disclosure via redirect",
            },
        }

        for req in requirements:
            # Parse requirement (simplified)
            for vuln_req, vuln_info in known_vulnerabilities.items():
                vuln_name = vuln_req.split("<")[0].split(">")[0].split("=")[0]
                if req.lower().startswith(vuln_name.lower()):
                    vulnerabilities.append(
                        Vulnerability(
                            id=f"dep:{vuln_name}:{vuln_info['cve']}",
                            type=VulnerabilityType.MISCONFIGURATION,
                            severity=vuln_info["severity"],
                            title=f"Vulnerable dependency: {vuln_name}",
                            description=vuln_info["description"],
                            location=f"requirements:{vuln_name}",
                            remediation=f"Upgrade {vuln_name} to a patched version",
                            cwe_id="CWE-1104",
                            references=[f"https://nvd.nist.gov/vuln/detail/{vuln_info['cve']}"],
                        )
                    )

        return vulnerabilities

    async def generate_report(
        self,
        scan_result: ScanResult,
    ) -> dict[str, Any]:
        """
        Generate a security scan report.

        Args:
            scan_result: Scan result to report on

        Returns:
            Report data
        """
        # Count by severity
        severity_counts = {s.value: 0 for s in VulnerabilitySeverity}
        for vuln in scan_result.vulnerabilities:
            severity_counts[vuln.severity.value] += 1

        # Count by type
        type_counts = {}
        for vuln in scan_result.vulnerabilities:
            type_counts[vuln.type.value] = type_counts.get(vuln.type.value, 0) + 1

        # Calculate risk score (simplified)
        risk_weights = {
            VulnerabilitySeverity.CRITICAL: 10,
            VulnerabilitySeverity.HIGH: 7,
            VulnerabilitySeverity.MEDIUM: 4,
            VulnerabilitySeverity.LOW: 1,
            VulnerabilitySeverity.INFO: 0,
        }
        risk_score = sum(risk_weights[vuln.severity] for vuln in scan_result.vulnerabilities)

        return {
            "scan_id": scan_result.scan_id,
            "target": scan_result.target,
            "scan_type": scan_result.scan_type,
            "timestamp": scan_result.completed_at.isoformat() if scan_result.completed_at else None,
            "summary": {
                "total_vulnerabilities": len(scan_result.vulnerabilities),
                "by_severity": severity_counts,
                "by_type": type_counts,
                "risk_score": risk_score,
            },
            "vulnerabilities": [v.model_dump() for v in scan_result.vulnerabilities],
            "recommendations": self._generate_recommendations(scan_result.vulnerabilities),
        }

    def _generate_recommendations(
        self,
        vulnerabilities: list[Vulnerability],
    ) -> list[str]:
        """Generate prioritized recommendations."""
        recommendations = []

        # Group by severity
        critical = [v for v in vulnerabilities if v.severity == VulnerabilitySeverity.CRITICAL]
        high = [v for v in vulnerabilities if v.severity == VulnerabilitySeverity.HIGH]

        if critical:
            recommendations.append(
                f"URGENT: Address {len(critical)} critical vulnerabilities immediately"
            )

        if high:
            recommendations.append(
                f"HIGH PRIORITY: Review and fix {len(high)} high-severity issues"
            )

        # Specific recommendations
        types_found = {v.type for v in vulnerabilities}

        if VulnerabilityType.SENSITIVE_DATA_EXPOSURE in types_found:
            recommendations.append(
                "Implement secret management solution and remove hardcoded credentials"
            )

        if VulnerabilityType.SQL_INJECTION in types_found:
            recommendations.append("Review all database queries and use parameterized queries")

        if VulnerabilityType.WEAK_CRYPTO in types_found:
            recommendations.append("Upgrade cryptographic implementations to use modern algorithms")

        return recommendations


# Global security scanner
security_scanner = SecurityScanner()
