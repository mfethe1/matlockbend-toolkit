"""
Compliance frameworks for SOC2, HIPAA, GDPR, and PCI-DSS.
"""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any
from uuid import uuid4

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class ComplianceFramework(str, Enum):
    """Supported compliance frameworks."""

    SOC2 = "soc2"
    HIPAA = "hipaa"
    GDPR = "gdpr"
    PCI_DSS = "pci_dss"
    ISO27001 = "iso27001"
    NIST = "nist"


class ControlStatus(str, Enum):
    """Status of a compliance control."""

    NOT_IMPLEMENTED = "not_implemented"
    PARTIAL = "partial"
    IMPLEMENTED = "implemented"
    NOT_APPLICABLE = "not_applicable"


class EvidenceType(str, Enum):
    """Types of compliance evidence."""

    POLICY = "policy"
    PROCEDURE = "procedure"
    LOG = "log"
    SCREENSHOT = "screenshot"
    CONFIGURATION = "configuration"
    AUDIT_REPORT = "audit_report"
    ATTESTATION = "attestation"


class ComplianceControl(BaseModel):
    """A compliance control requirement."""

    id: str
    framework: ComplianceFramework
    category: str
    title: str
    description: str
    requirement: str
    status: ControlStatus = ControlStatus.NOT_IMPLEMENTED
    implementation_notes: str = ""
    responsible_party: str = ""
    due_date: datetime | None = None
    last_assessed: datetime | None = None
    evidence_ids: list[str] = Field(default_factory=list)
    related_controls: list[str] = Field(default_factory=list)


class ComplianceEvidence(BaseModel):
    """Evidence for compliance controls."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    control_id: str
    type: EvidenceType
    title: str
    description: str = ""
    content: str | None = None
    file_path: str | None = None
    url: str | None = None
    collected_at: datetime = Field(default_factory=datetime.utcnow)
    collected_by: str = ""
    valid_until: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ComplianceAssessment(BaseModel):
    """A compliance assessment/audit."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    framework: ComplianceFramework
    name: str
    description: str = ""
    assessor: str = ""
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None
    findings: list[dict[str, Any]] = Field(default_factory=list)
    score: float | None = None
    status: str = "in_progress"


class DataSubjectRequest(BaseModel):
    """GDPR data subject request."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    type: str  # access, rectification, erasure, portability, restriction
    subject_id: str
    subject_email: str
    description: str = ""
    status: str = "pending"  # pending, processing, completed, denied
    requested_at: datetime = Field(default_factory=datetime.utcnow)
    due_date: datetime = Field(
        default_factory=lambda: datetime.now(UTC) + timedelta(days=30)
    )
    completed_at: datetime | None = None
    response: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)


class DataProcessingRecord(BaseModel):
    """GDPR Article 30 processing activity record."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    purpose: str
    legal_basis: str
    data_categories: list[str] = Field(default_factory=list)
    data_subjects: list[str] = Field(default_factory=list)
    recipients: list[str] = Field(default_factory=list)
    retention_period: str = ""
    security_measures: list[str] = Field(default_factory=list)
    international_transfers: list[str] = Field(default_factory=list)
    dpia_required: bool = False
    dpia_completed: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class ComplianceManager:
    """
    Compliance management system.

    Features:
    - SOC 2 Type II controls
    - HIPAA safeguards
    - GDPR data subject rights
    - PCI-DSS requirements
    - Control tracking and evidence collection
    - Assessment and reporting
    """

    def __init__(self):
        self._controls: dict[str, ComplianceControl] = {}
        self._evidence: dict[str, ComplianceEvidence] = {}
        self._assessments: dict[str, ComplianceAssessment] = {}
        self._dsr_requests: dict[str, DataSubjectRequest] = {}
        self._processing_records: dict[str, DataProcessingRecord] = {}
        self._automated_checks: dict[str, Callable] = {}

        # Initialize framework controls
        self._init_soc2_controls()
        self._init_hipaa_controls()
        self._init_gdpr_controls()
        self._init_pci_dss_controls()

    def _init_soc2_controls(self) -> None:
        """Initialize SOC 2 Trust Service Criteria controls."""
        soc2_controls = [
            # Security
            ComplianceControl(
                id="soc2-cc1.1",
                framework=ComplianceFramework.SOC2,
                category="Control Environment",
                title="Commitment to Integrity and Ethics",
                description="The entity demonstrates a commitment to integrity and ethical values",
                requirement="Document and communicate integrity and ethical values",
            ),
            ComplianceControl(
                id="soc2-cc2.1",
                framework=ComplianceFramework.SOC2,
                category="Communication and Information",
                title="Security Policy Communication",
                description="Information regarding security objectives is communicated",
                requirement="Establish and maintain security policies",
            ),
            ComplianceControl(
                id="soc2-cc3.1",
                framework=ComplianceFramework.SOC2,
                category="Risk Assessment",
                title="Risk Assessment Process",
                description="The entity specifies objectives with sufficient clarity",
                requirement="Conduct regular risk assessments",
            ),
            ComplianceControl(
                id="soc2-cc5.1",
                framework=ComplianceFramework.SOC2,
                category="Control Activities",
                title="Control Selection",
                description="The entity selects and develops control activities",
                requirement="Implement access controls and security measures",
            ),
            ComplianceControl(
                id="soc2-cc6.1",
                framework=ComplianceFramework.SOC2,
                category="Logical Access",
                title="Logical Access Security",
                description="Logical access security software, infrastructure, and architectures",
                requirement="Implement authentication, authorization, and access controls",
            ),
            ComplianceControl(
                id="soc2-cc6.6",
                framework=ComplianceFramework.SOC2,
                category="Logical Access",
                title="Encryption",
                description="Encryption is used to protect data",
                requirement="Encrypt data at rest and in transit",
            ),
            ComplianceControl(
                id="soc2-cc7.1",
                framework=ComplianceFramework.SOC2,
                category="System Operations",
                title="Security Monitoring",
                description="Detection and monitoring procedures are in place",
                requirement="Implement security monitoring and logging",
            ),
            ComplianceControl(
                id="soc2-cc7.2",
                framework=ComplianceFramework.SOC2,
                category="System Operations",
                title="Incident Response",
                description="Incident response procedures are established",
                requirement="Establish incident response procedures",
            ),
            ComplianceControl(
                id="soc2-cc8.1",
                framework=ComplianceFramework.SOC2,
                category="Change Management",
                title="Change Control",
                description="Changes are authorized, tested, and documented",
                requirement="Implement change management procedures",
            ),
            # Availability
            ComplianceControl(
                id="soc2-a1.1",
                framework=ComplianceFramework.SOC2,
                category="Availability",
                title="Capacity Planning",
                description="Current processing capacity and usage are maintained",
                requirement="Monitor and plan for capacity needs",
            ),
            ComplianceControl(
                id="soc2-a1.2",
                framework=ComplianceFramework.SOC2,
                category="Availability",
                title="Recovery Procedures",
                description="Environmental protections and recovery procedures",
                requirement="Implement backup and disaster recovery",
            ),
        ]

        for control in soc2_controls:
            self._controls[control.id] = control

    def _init_hipaa_controls(self) -> None:
        """Initialize HIPAA safeguard controls."""
        hipaa_controls = [
            # Administrative Safeguards
            ComplianceControl(
                id="hipaa-164.308a1",
                framework=ComplianceFramework.HIPAA,
                category="Administrative Safeguards",
                title="Security Management Process",
                description="Implement policies and procedures to prevent, detect, contain, and correct security violations",
                requirement="Conduct risk analysis and implement risk management",
            ),
            ComplianceControl(
                id="hipaa-164.308a3",
                framework=ComplianceFramework.HIPAA,
                category="Administrative Safeguards",
                title="Workforce Security",
                description="Implement policies and procedures to ensure appropriate access",
                requirement="Authorization and supervision procedures",
            ),
            ComplianceControl(
                id="hipaa-164.308a4",
                framework=ComplianceFramework.HIPAA,
                category="Administrative Safeguards",
                title="Information Access Management",
                description="Implement policies and procedures for authorizing access to ePHI",
                requirement="Access authorization and modification procedures",
            ),
            ComplianceControl(
                id="hipaa-164.308a5",
                framework=ComplianceFramework.HIPAA,
                category="Administrative Safeguards",
                title="Security Awareness Training",
                description="Implement a security awareness and training program",
                requirement="Security reminders, malware protection, login monitoring",
            ),
            ComplianceControl(
                id="hipaa-164.308a6",
                framework=ComplianceFramework.HIPAA,
                category="Administrative Safeguards",
                title="Security Incident Procedures",
                description="Implement policies and procedures to address security incidents",
                requirement="Response and reporting procedures",
            ),
            # Technical Safeguards
            ComplianceControl(
                id="hipaa-164.312a1",
                framework=ComplianceFramework.HIPAA,
                category="Technical Safeguards",
                title="Access Control",
                description="Implement technical policies and procedures for access control",
                requirement="Unique user identification, emergency access, automatic logoff, encryption",
            ),
            ComplianceControl(
                id="hipaa-164.312b",
                framework=ComplianceFramework.HIPAA,
                category="Technical Safeguards",
                title="Audit Controls",
                description="Implement hardware, software, and procedural mechanisms for audit trails",
                requirement="Record and examine access and activity",
            ),
            ComplianceControl(
                id="hipaa-164.312c1",
                framework=ComplianceFramework.HIPAA,
                category="Technical Safeguards",
                title="Integrity",
                description="Implement policies and procedures to protect ePHI from improper alteration",
                requirement="Mechanism to authenticate ePHI",
            ),
            ComplianceControl(
                id="hipaa-164.312d",
                framework=ComplianceFramework.HIPAA,
                category="Technical Safeguards",
                title="Person Authentication",
                description="Implement procedures to verify identity of persons seeking access",
                requirement="Verify identity before granting access",
            ),
            ComplianceControl(
                id="hipaa-164.312e1",
                framework=ComplianceFramework.HIPAA,
                category="Technical Safeguards",
                title="Transmission Security",
                description="Implement technical security measures to guard against unauthorized access during transmission",
                requirement="Integrity controls and encryption",
            ),
            # Physical Safeguards
            ComplianceControl(
                id="hipaa-164.310a1",
                framework=ComplianceFramework.HIPAA,
                category="Physical Safeguards",
                title="Facility Access Controls",
                description="Implement policies and procedures to limit physical access",
                requirement="Contingency operations, facility security plan, access control",
            ),
            ComplianceControl(
                id="hipaa-164.310d1",
                framework=ComplianceFramework.HIPAA,
                category="Physical Safeguards",
                title="Device and Media Controls",
                description="Implement policies for disposal and re-use of electronic media",
                requirement="Disposal, media re-use, accountability, data backup",
            ),
        ]

        for control in hipaa_controls:
            self._controls[control.id] = control

    def _init_gdpr_controls(self) -> None:
        """Initialize GDPR compliance controls."""
        gdpr_controls = [
            ComplianceControl(
                id="gdpr-art5",
                framework=ComplianceFramework.GDPR,
                category="Principles",
                title="Data Processing Principles",
                description="Lawfulness, fairness, transparency, purpose limitation, data minimization",
                requirement="Process data lawfully, fairly, and transparently",
            ),
            ComplianceControl(
                id="gdpr-art6",
                framework=ComplianceFramework.GDPR,
                category="Lawfulness",
                title="Lawful Basis for Processing",
                description="Establish lawful basis for processing personal data",
                requirement="Document legal basis for each processing activity",
            ),
            ComplianceControl(
                id="gdpr-art7",
                framework=ComplianceFramework.GDPR,
                category="Consent",
                title="Consent Management",
                description="Obtain and manage consent for data processing",
                requirement="Demonstrable, freely given, specific, informed consent",
            ),
            ComplianceControl(
                id="gdpr-art12",
                framework=ComplianceFramework.GDPR,
                category="Data Subject Rights",
                title="Transparent Communication",
                description="Provide information in clear and plain language",
                requirement="Concise, transparent, intelligible, easily accessible",
            ),
            ComplianceControl(
                id="gdpr-art15",
                framework=ComplianceFramework.GDPR,
                category="Data Subject Rights",
                title="Right of Access",
                description="Data subjects can obtain confirmation and access to their data",
                requirement="Provide access to personal data within 30 days",
            ),
            ComplianceControl(
                id="gdpr-art16",
                framework=ComplianceFramework.GDPR,
                category="Data Subject Rights",
                title="Right to Rectification",
                description="Data subjects can have inaccurate data corrected",
                requirement="Correct inaccurate data without undue delay",
            ),
            ComplianceControl(
                id="gdpr-art17",
                framework=ComplianceFramework.GDPR,
                category="Data Subject Rights",
                title="Right to Erasure",
                description="Data subjects can have their data deleted",
                requirement="Delete data when requested and criteria met",
            ),
            ComplianceControl(
                id="gdpr-art20",
                framework=ComplianceFramework.GDPR,
                category="Data Subject Rights",
                title="Right to Data Portability",
                description="Data subjects can receive their data in portable format",
                requirement="Provide data in structured, machine-readable format",
            ),
            ComplianceControl(
                id="gdpr-art25",
                framework=ComplianceFramework.GDPR,
                category="Design",
                title="Privacy by Design",
                description="Implement data protection by design and by default",
                requirement="Build privacy into systems from the start",
            ),
            ComplianceControl(
                id="gdpr-art30",
                framework=ComplianceFramework.GDPR,
                category="Records",
                title="Records of Processing",
                description="Maintain records of processing activities",
                requirement="Document all processing activities",
            ),
            ComplianceControl(
                id="gdpr-art32",
                framework=ComplianceFramework.GDPR,
                category="Security",
                title="Security of Processing",
                description="Implement appropriate technical and organizational measures",
                requirement="Encryption, pseudonymization, confidentiality, integrity",
            ),
            ComplianceControl(
                id="gdpr-art33",
                framework=ComplianceFramework.GDPR,
                category="Breach",
                title="Breach Notification",
                description="Notify supervisory authority of breaches within 72 hours",
                requirement="Breach detection, assessment, and notification",
            ),
            ComplianceControl(
                id="gdpr-art35",
                framework=ComplianceFramework.GDPR,
                category="Assessment",
                title="Data Protection Impact Assessment",
                description="Conduct DPIA for high-risk processing",
                requirement="Assess risks and mitigations for high-risk processing",
            ),
        ]

        for control in gdpr_controls:
            self._controls[control.id] = control

    def _init_pci_dss_controls(self) -> None:
        """Initialize PCI-DSS compliance controls."""
        pci_controls = [
            # Build and Maintain Secure Network
            ComplianceControl(
                id="pci-1.1",
                framework=ComplianceFramework.PCI_DSS,
                category="Network Security",
                title="Firewall Configuration",
                description="Install and maintain a firewall configuration",
                requirement="Establish firewall and router standards",
            ),
            ComplianceControl(
                id="pci-2.1",
                framework=ComplianceFramework.PCI_DSS,
                category="Network Security",
                title="Default Passwords",
                description="Do not use vendor-supplied defaults",
                requirement="Change all vendor-supplied defaults",
            ),
            # Protect Cardholder Data
            ComplianceControl(
                id="pci-3.1",
                framework=ComplianceFramework.PCI_DSS,
                category="Data Protection",
                title="Data Retention",
                description="Keep cardholder data storage to a minimum",
                requirement="Implement data retention and disposal policies",
            ),
            ComplianceControl(
                id="pci-3.4",
                framework=ComplianceFramework.PCI_DSS,
                category="Data Protection",
                title="PAN Rendering",
                description="Render PAN unreadable anywhere it is stored",
                requirement="Use encryption, hashing, masking, or tokenization",
            ),
            ComplianceControl(
                id="pci-4.1",
                framework=ComplianceFramework.PCI_DSS,
                category="Transmission",
                title="Encryption in Transit",
                description="Use strong cryptography for transmission",
                requirement="Encrypt cardholder data during transmission",
            ),
            # Maintain Vulnerability Management
            ComplianceControl(
                id="pci-5.1",
                framework=ComplianceFramework.PCI_DSS,
                category="Vulnerability Management",
                title="Anti-Malware",
                description="Deploy anti-virus software on all systems",
                requirement="Protect against malware",
            ),
            ComplianceControl(
                id="pci-6.1",
                framework=ComplianceFramework.PCI_DSS,
                category="Vulnerability Management",
                title="Security Patches",
                description="Install critical security patches within one month",
                requirement="Establish patch management process",
            ),
            ComplianceControl(
                id="pci-6.5",
                framework=ComplianceFramework.PCI_DSS,
                category="Secure Development",
                title="Secure Coding",
                description="Address common coding vulnerabilities",
                requirement="Train developers on secure coding practices",
            ),
            # Implement Strong Access Control
            ComplianceControl(
                id="pci-7.1",
                framework=ComplianceFramework.PCI_DSS,
                category="Access Control",
                title="Need to Know",
                description="Limit access to cardholder data by business need",
                requirement="Implement role-based access control",
            ),
            ComplianceControl(
                id="pci-8.1",
                framework=ComplianceFramework.PCI_DSS,
                category="Access Control",
                title="User Identification",
                description="Identify and authenticate access to system components",
                requirement="Assign unique ID to each person with access",
            ),
            ComplianceControl(
                id="pci-8.3",
                framework=ComplianceFramework.PCI_DSS,
                category="Access Control",
                title="Multi-Factor Authentication",
                description="Secure remote access with MFA",
                requirement="Implement MFA for remote network access",
            ),
            # Monitor and Test Networks
            ComplianceControl(
                id="pci-10.1",
                framework=ComplianceFramework.PCI_DSS,
                category="Monitoring",
                title="Audit Trails",
                description="Track and monitor all access to network resources",
                requirement="Implement audit trails for cardholder data access",
            ),
            ComplianceControl(
                id="pci-11.2",
                framework=ComplianceFramework.PCI_DSS,
                category="Testing",
                title="Vulnerability Scanning",
                description="Run internal and external vulnerability scans",
                requirement="Quarterly vulnerability scans",
            ),
            ComplianceControl(
                id="pci-11.3",
                framework=ComplianceFramework.PCI_DSS,
                category="Testing",
                title="Penetration Testing",
                description="Perform penetration testing at least annually",
                requirement="Annual penetration testing",
            ),
            # Maintain Information Security Policy
            ComplianceControl(
                id="pci-12.1",
                framework=ComplianceFramework.PCI_DSS,
                category="Policy",
                title="Security Policy",
                description="Establish, publish, maintain security policy",
                requirement="Comprehensive information security policy",
            ),
        ]

        for control in pci_controls:
            self._controls[control.id] = control

    def get_controls(
        self,
        framework: ComplianceFramework | None = None,
        category: str | None = None,
        status: ControlStatus | None = None,
    ) -> list[ComplianceControl]:
        """Get controls with optional filtering."""
        controls = list(self._controls.values())

        if framework:
            controls = [c for c in controls if c.framework == framework]

        if category:
            controls = [c for c in controls if c.category == category]

        if status:
            controls = [c for c in controls if c.status == status]

        return controls

    def update_control_status(
        self,
        control_id: str,
        status: ControlStatus,
        notes: str = "",
    ) -> ComplianceControl | None:
        """Update control implementation status."""
        control = self._controls.get(control_id)
        if control:
            control.status = status
            control.implementation_notes = notes
            control.last_assessed = datetime.now(UTC)

            logger.info(
                "control_status_updated",
                control_id=control_id,
                status=status.value,
            )

        return control

    def add_evidence(self, evidence: ComplianceEvidence) -> None:
        """Add evidence for a control."""
        self._evidence[evidence.id] = evidence

        control = self._controls.get(evidence.control_id)
        if control and evidence.id not in control.evidence_ids:
            control.evidence_ids.append(evidence.id)

        logger.info(
            "evidence_added",
            evidence_id=evidence.id,
            control_id=evidence.control_id,
            type=evidence.type.value,
        )

    def get_evidence(self, control_id: str) -> list[ComplianceEvidence]:
        """Get evidence for a control."""
        control = self._controls.get(control_id)
        if not control:
            return []

        return [self._evidence[eid] for eid in control.evidence_ids if eid in self._evidence]

    def create_dsr(self, request: DataSubjectRequest) -> DataSubjectRequest:
        """Create a GDPR data subject request."""
        self._dsr_requests[request.id] = request

        logger.info(
            "dsr_created",
            request_id=request.id,
            type=request.type,
            subject_id=request.subject_id,
        )

        return request

    def process_dsr(
        self,
        request_id: str,
        response: str,
        status: str = "completed",
    ) -> DataSubjectRequest | None:
        """Process a data subject request."""
        request = self._dsr_requests.get(request_id)
        if not request:
            return None

        request.status = status
        request.response = response
        if status == "completed":
            request.completed_at = datetime.now(UTC)

        logger.info(
            "dsr_processed",
            request_id=request_id,
            status=status,
        )

        return request

    def add_processing_record(
        self,
        record: DataProcessingRecord,
    ) -> DataProcessingRecord:
        """Add a GDPR Article 30 processing record."""
        self._processing_records[record.id] = record

        logger.info(
            "processing_record_added",
            record_id=record.id,
            name=record.name,
        )

        return record

    def start_assessment(
        self,
        framework: ComplianceFramework,
        name: str,
        assessor: str = "",
    ) -> ComplianceAssessment:
        """Start a compliance assessment."""
        assessment = ComplianceAssessment(
            framework=framework,
            name=name,
            assessor=assessor,
        )

        self._assessments[assessment.id] = assessment

        logger.info(
            "assessment_started",
            assessment_id=assessment.id,
            framework=framework.value,
        )

        return assessment

    def complete_assessment(
        self,
        assessment_id: str,
        findings: list[dict[str, Any]],
        score: float,
    ) -> ComplianceAssessment | None:
        """Complete a compliance assessment."""
        assessment = self._assessments.get(assessment_id)
        if not assessment:
            return None

        assessment.findings = findings
        assessment.score = score
        assessment.status = "completed"
        assessment.completed_at = datetime.now(UTC)

        logger.info(
            "assessment_completed",
            assessment_id=assessment_id,
            score=score,
            finding_count=len(findings),
        )

        return assessment

    def register_automated_check(
        self,
        control_id: str,
        check: Callable[[], tuple[bool, str]],
    ) -> None:
        """Register an automated compliance check."""
        self._automated_checks[control_id] = check

    async def run_automated_checks(
        self,
        framework: ComplianceFramework | None = None,
    ) -> dict[str, tuple[bool, str]]:
        """Run automated compliance checks."""
        results = {}

        for control_id, check in self._automated_checks.items():
            control = self._controls.get(control_id)

            if framework and control and control.framework != framework:
                continue

            try:
                passed, message = check()
                results[control_id] = (passed, message)

                if control:
                    control.status = ControlStatus.IMPLEMENTED if passed else ControlStatus.PARTIAL
                    control.last_assessed = datetime.now(UTC)

            except Exception as e:
                results[control_id] = (False, str(e))
                logger.error(
                    "automated_check_failed",
                    control_id=control_id,
                    error=str(e),
                )

        return results

    def get_compliance_score(
        self,
        framework: ComplianceFramework,
    ) -> dict[str, Any]:
        """Calculate compliance score for a framework."""
        controls = self.get_controls(framework=framework)

        total = len(controls)
        implemented = sum(1 for c in controls if c.status == ControlStatus.IMPLEMENTED)
        partial = sum(1 for c in controls if c.status == ControlStatus.PARTIAL)
        not_applicable = sum(1 for c in controls if c.status == ControlStatus.NOT_APPLICABLE)

        applicable = total - not_applicable
        score = (implemented + partial * 0.5) / applicable * 100 if applicable > 0 else 0

        return {
            "framework": framework.value,
            "total_controls": total,
            "implemented": implemented,
            "partial": partial,
            "not_implemented": total - implemented - partial - not_applicable,
            "not_applicable": not_applicable,
            "score": round(score, 1),
            "last_assessed": max(
                (c.last_assessed for c in controls if c.last_assessed),
                default=None,
            ),
        }

    def generate_compliance_report(
        self,
        framework: ComplianceFramework,
    ) -> dict[str, Any]:
        """Generate a compliance report for a framework."""
        controls = self.get_controls(framework=framework)
        score = self.get_compliance_score(framework)

        by_category = {}
        for control in controls:
            if control.category not in by_category:
                by_category[control.category] = {
                    "total": 0,
                    "implemented": 0,
                    "controls": [],
                }

            by_category[control.category]["total"] += 1
            if control.status == ControlStatus.IMPLEMENTED:
                by_category[control.category]["implemented"] += 1

            by_category[control.category]["controls"].append(
                {
                    "id": control.id,
                    "title": control.title,
                    "status": control.status.value,
                    "evidence_count": len(control.evidence_ids),
                }
            )

        return {
            "framework": framework.value,
            "generated_at": datetime.now(UTC).isoformat(),
            "score": score,
            "by_category": by_category,
            "pending_controls": [
                {"id": c.id, "title": c.title}
                for c in controls
                if c.status == ControlStatus.NOT_IMPLEMENTED
            ],
        }


# Global compliance manager
compliance_manager = ComplianceManager()
