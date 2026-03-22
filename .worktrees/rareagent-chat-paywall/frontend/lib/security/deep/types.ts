/**
 * @fileoverview Deep Security Module Types
 *
 * TypeScript types for JiraFlow Deep Security features:
 * - Threat Detection & Monitoring
 * - Compliance Frameworks (SOC2, HIPAA, GDPR, PCI-DSS)
 * - Vulnerability Management
 * - Incident Response
 *
 * @module lib/security/deep/types
 */

// ============================================================================
// Threat Detection Types
// ============================================================================

/**
 * Threat severity levels
 */
export type ThreatSeverity = 'low' | 'medium' | 'high' | 'critical';

/**
 * Categories of threats
 */
export type ThreatCategory =
  | 'authentication'
  | 'authorization'
  | 'injection'
  | 'xss'
  | 'csrf'
  | 'rate_limit'
  | 'brute_force'
  | 'data_exfiltration'
  | 'anomaly'
  | 'malware'
  | 'bot'
  | 'ddos';

/**
 * Indicator of compromise
 */
export interface ThreatIndicator {
  id: string;
  type: 'ip' | 'domain' | 'hash' | 'pattern' | 'user_agent';
  value: string;
  category: ThreatCategory;
  severity: ThreatSeverity;
  description: string;
  source: string;
  created_at: string;
  expires_at?: string;
  metadata?: Record<string, unknown>;
}

/**
 * Detected threat event
 */
export interface ThreatEvent {
  id: string;
  category: ThreatCategory;
  severity: ThreatSeverity;
  title: string;
  description: string;
  source_ip?: string;
  user_id?: string;
  session_id?: string;
  request_id?: string;
  endpoint?: string;
  method?: string;
  user_agent?: string;
  indicators: string[];
  evidence: Record<string, unknown>;
  mitigated: boolean;
  mitigation_action?: string;
  detected_at: string;
  resolved_at?: string;
}

/**
 * Anomaly detection score
 */
export interface AnomalyScore {
  entity_id: string;
  entity_type: 'user' | 'ip' | 'session';
  score: number;
  baseline_deviation: number;
  factors: Array<{
    metric: string;
    expected: number;
    actual: number;
    deviation: number;
  }>;
  timestamp: string;
}

/**
 * Threat detection rule
 */
export interface ThreatRule {
  id: string;
  name: string;
  description: string;
  category: ThreatCategory;
  severity: ThreatSeverity;
  enabled: boolean;
  conditions: Record<string, unknown>;
  actions: string[];
  cooldown_seconds: number;
  last_triggered?: string;
}

/**
 * Threat summary
 */
export interface ThreatSummary {
  total_events_24h: number;
  by_severity: Record<ThreatSeverity, number>;
  by_category: Record<ThreatCategory, number>;
  blocked_ips: number;
  active_indicators: number;
  active_rules: number;
}

// ============================================================================
// Compliance Types
// ============================================================================

/**
 * Supported compliance frameworks
 */
export type ComplianceFramework =
  | 'soc2'
  | 'hipaa'
  | 'gdpr'
  | 'pci_dss'
  | 'iso27001'
  | 'nist';

/**
 * Control implementation status
 */
export type ControlStatus =
  | 'not_implemented'
  | 'partial'
  | 'implemented'
  | 'not_applicable';

/**
 * Evidence types
 */
export type ComplianceEvidenceType =
  | 'policy'
  | 'procedure'
  | 'log'
  | 'screenshot'
  | 'configuration'
  | 'audit_report'
  | 'attestation';

/**
 * Compliance control
 */
export interface ComplianceControl {
  id: string;
  framework: ComplianceFramework;
  category: string;
  title: string;
  description: string;
  requirement: string;
  status: ControlStatus;
  implementation_notes: string;
  responsible_party: string;
  due_date?: string;
  last_assessed?: string;
  evidence_ids: string[];
  related_controls: string[];
}

/**
 * Compliance evidence
 */
export interface ComplianceEvidence {
  id: string;
  control_id: string;
  type: ComplianceEvidenceType;
  title: string;
  description: string;
  content?: string;
  file_path?: string;
  url?: string;
  collected_at: string;
  collected_by: string;
  valid_until?: string;
  metadata?: Record<string, unknown>;
}

/**
 * Compliance assessment
 */
export interface ComplianceAssessment {
  id: string;
  framework: ComplianceFramework;
  name: string;
  description: string;
  assessor: string;
  started_at: string;
  completed_at?: string;
  findings: Array<{
    control_id: string;
    finding: string;
    severity: string;
  }>;
  score?: number;
  status: 'in_progress' | 'completed' | 'cancelled';
}

/**
 * GDPR data subject request
 */
export interface DataSubjectRequest {
  id: string;
  type: 'access' | 'rectification' | 'erasure' | 'portability' | 'restriction';
  subject_id: string;
  subject_email: string;
  description: string;
  status: 'pending' | 'processing' | 'completed' | 'denied';
  requested_at: string;
  due_date: string;
  completed_at?: string;
  response: string;
  metadata?: Record<string, unknown>;
}

/**
 * GDPR processing record
 */
export interface DataProcessingRecord {
  id: string;
  name: string;
  purpose: string;
  legal_basis: string;
  data_categories: string[];
  data_subjects: string[];
  recipients: string[];
  retention_period: string;
  security_measures: string[];
  international_transfers: string[];
  dpia_required: boolean;
  dpia_completed: boolean;
  created_at: string;
  updated_at: string;
}

/**
 * Compliance score summary
 */
export interface ComplianceScore {
  framework: ComplianceFramework;
  total_controls: number;
  implemented: number;
  partial: number;
  not_implemented: number;
  not_applicable: number;
  score: number;
  last_assessed?: string;
}

// ============================================================================
// Vulnerability Management Types
// ============================================================================

/**
 * Vulnerability severity levels
 */
export type VulnerabilitySeverity =
  | 'none'
  | 'low'
  | 'medium'
  | 'high'
  | 'critical';

/**
 * Vulnerability status
 */
export type VulnerabilityStatus =
  | 'open'
  | 'in_progress'
  | 'remediated'
  | 'mitigated'
  | 'accepted'
  | 'false_positive';

/**
 * Asset types
 */
export type AssetType =
  | 'server'
  | 'container'
  | 'application'
  | 'database'
  | 'network_device'
  | 'cloud_resource'
  | 'endpoint'
  | 'api';

/**
 * Asset inventory item
 */
export interface Asset {
  id: string;
  name: string;
  type: AssetType;
  hostname?: string;
  ip_address?: string;
  os?: string;
  version?: string;
  environment: 'production' | 'staging' | 'development';
  owner?: string;
  criticality: 'low' | 'medium' | 'high' | 'critical';
  tags: string[];
  last_scanned?: string;
  created_at: string;
  metadata?: Record<string, unknown>;
}

/**
 * CVSS score
 */
export interface CVSSScore {
  version: string;
  base_score: number;
  temporal_score?: number;
  environmental_score?: number;
  vector_string?: string;
  attack_vector?: string;
  attack_complexity?: string;
  privileges_required?: string;
  user_interaction?: string;
  scope?: string;
  confidentiality_impact?: string;
  integrity_impact?: string;
  availability_impact?: string;
}

/**
 * Vulnerability
 */
export interface Vulnerability {
  id: string;
  cve_id?: string;
  cwe_id?: string;
  title: string;
  description: string;
  severity: VulnerabilitySeverity;
  status: VulnerabilityStatus;
  cvss?: CVSSScore;
  asset_id?: string;
  affected_component?: string;
  affected_version?: string;
  fixed_version?: string;
  discovered_at: string;
  discovered_by: string;
  scanner?: string;
  scan_id?: string;
  remediation_steps: string;
  remediation_deadline?: string;
  remediated_at?: string;
  remediated_by?: string;
  exploit_available: boolean;
  exploit_url?: string;
  patch_available: boolean;
  patch_url?: string;
  references: string[];
  tags: string[];
  metadata?: Record<string, unknown>;
}

/**
 * Vulnerability scan profile
 */
export interface ScanProfile {
  id: string;
  name: string;
  description: string;
  scan_type: 'full' | 'quick' | 'compliance' | 'custom';
  target_types: AssetType[];
  enabled_checks: string[];
  excluded_checks: string[];
  credentials_required: boolean;
  max_concurrent_scans: number;
  timeout_seconds: number;
}

/**
 * Scan job
 */
export interface ScanJob {
  id: string;
  profile_id: string;
  target_assets: string[];
  status: 'pending' | 'running' | 'completed' | 'failed' | 'cancelled';
  started_at?: string;
  completed_at?: string;
  progress: number;
  vulnerabilities_found: number;
  error_message?: string;
  created_by: string;
}

/**
 * Remediation task
 */
export interface RemediationTask {
  id: string;
  vulnerability_ids: string[];
  title: string;
  description: string;
  priority: 'low' | 'medium' | 'high' | 'critical';
  status: 'open' | 'in_progress' | 'completed';
  assigned_to?: string;
  due_date?: string;
  created_at: string;
  completed_at?: string;
  notes: string;
}

/**
 * Vulnerability exception/waiver
 */
export interface VulnerabilityException {
  id: string;
  vulnerability_id: string;
  reason: string;
  approved_by: string;
  approved_at: string;
  expires_at?: string;
  compensating_controls: string;
  review_date?: string;
}

/**
 * Vulnerability metrics
 */
export interface VulnerabilityMetrics {
  total_vulnerabilities: number;
  open_vulnerabilities: number;
  overdue_vulnerabilities: number;
  by_severity: Record<VulnerabilitySeverity, number>;
  by_status: Record<VulnerabilityStatus, number>;
  mean_time_to_remediate_days: number;
  total_assets: number;
  active_scans: number;
}

// ============================================================================
// Incident Response Types
// ============================================================================

/**
 * Incident severity levels
 */
export type IncidentSeverity = 'low' | 'medium' | 'high' | 'critical';

/**
 * Incident status
 */
export type IncidentStatus =
  | 'new'
  | 'triaging'
  | 'investigating'
  | 'containing'
  | 'eradicating'
  | 'recovering'
  | 'closed';

/**
 * Incident categories
 */
export type IncidentCategory =
  | 'unauthorized_access'
  | 'data_breach'
  | 'malware'
  | 'denial_of_service'
  | 'insider_threat'
  | 'phishing'
  | 'ransomware'
  | 'policy_violation'
  | 'system_compromise'
  | 'other';

/**
 * Evidence types for incidents
 */
export type IncidentEvidenceType =
  | 'log'
  | 'network_capture'
  | 'memory_dump'
  | 'disk_image'
  | 'screenshot'
  | 'file'
  | 'configuration'
  | 'user_activity'
  | 'api_request';

/**
 * Incident evidence
 */
export interface IncidentEvidence {
  id: string;
  incident_id: string;
  type: IncidentEvidenceType;
  description: string;
  content?: string;
  file_path?: string;
  hash_sha256?: string;
  collected_at: string;
  collected_by: string;
  chain_of_custody: Array<{
    action: string;
    timestamp: string;
    actor: string;
    notes: string;
  }>;
  tags: string[];
  metadata?: Record<string, unknown>;
}

/**
 * Timeline entry
 */
export interface TimelineEntry {
  id: string;
  incident_id: string;
  timestamp: string;
  event_type: string;
  description: string;
  source: string;
  actor?: string;
  affected_assets: string[];
  evidence_ids: string[];
  metadata?: Record<string, unknown>;
}

/**
 * Indicator of compromise
 */
export interface IncidentIndicator {
  id: string;
  incident_id: string;
  type: 'ip' | 'domain' | 'hash' | 'email' | 'url';
  value: string;
  confidence: number;
  first_seen: string;
  last_seen: string;
  related_incidents: string[];
  tags: string[];
}

/**
 * Containment action
 */
export interface ContainmentAction {
  id: string;
  incident_id: string;
  action_type: string;
  description: string;
  target: string;
  status: 'pending' | 'in_progress' | 'completed' | 'failed';
  executed_at?: string;
  executed_by: string;
  result: string;
  rollback_procedure: string;
}

/**
 * Security incident
 */
export interface SecurityIncident {
  id: string;
  title: string;
  description: string;
  severity: IncidentSeverity;
  category: IncidentCategory;
  status: IncidentStatus;
  detected_at: string;
  reported_at?: string;
  acknowledged_at?: string;
  contained_at?: string;
  eradicated_at?: string;
  recovered_at?: string;
  closed_at?: string;
  affected_systems: string[];
  affected_users: string[];
  affected_data: string[];
  assigned_to?: string;
  team?: string;
  data_compromised: boolean;
  service_disruption: boolean;
  financial_impact?: number;
  reputation_impact?: string;
  related_incidents: string[];
  parent_incident?: string;
  source: string;
  tags: string[];
  metadata?: Record<string, unknown>;
}

/**
 * Incident playbook step
 */
export interface PlaybookStep {
  id: string;
  name: string;
  description: string;
  order: number;
  required: boolean;
  automated: boolean;
  automation_handler?: string;
  checklist: string[];
  estimated_duration_minutes: number;
}

/**
 * Incident response playbook
 */
export interface IncidentPlaybook {
  id: string;
  name: string;
  description: string;
  category: IncidentCategory;
  severity_levels: IncidentSeverity[];
  steps: PlaybookStep[];
  escalation_path: string[];
  communication_template: string;
  created_at: string;
  updated_at: string;
}

/**
 * Post-incident report
 */
export interface IncidentReport {
  id: string;
  incident_id: string;
  title: string;
  executive_summary: string;
  timeline_summary: string;
  root_cause: string;
  impact_assessment: string;
  containment_actions: string;
  eradication_actions: string;
  recovery_actions: string;
  lessons_learned: string[];
  recommendations: string[];
  generated_at: string;
  generated_by: string;
}

/**
 * Incident metrics
 */
export interface IncidentMetrics {
  period_days: number;
  total_incidents: number;
  by_severity: Record<IncidentSeverity, number>;
  by_category: Record<IncidentCategory, number>;
  by_status: Record<IncidentStatus, number>;
  mean_time_to_resolve_hours: number;
  open_incidents: number;
}

// ============================================================================
// API Response Types
// ============================================================================

/**
 * Threat detection response
 */
export interface ThreatResponse {
  summary: ThreatSummary;
  events: ThreatEvent[];
  indicators: ThreatIndicator[];
  rules: ThreatRule[];
}

/**
 * Compliance response
 */
export interface ComplianceResponse {
  frameworks: ComplianceFramework[];
  controls: ComplianceControl[];
  scores: Record<ComplianceFramework, ComplianceScore>;
  assessments: ComplianceAssessment[];
  dsr_requests: DataSubjectRequest[];
}

/**
 * Vulnerability response
 */
export interface VulnerabilityResponse {
  metrics: VulnerabilityMetrics;
  vulnerabilities: Vulnerability[];
  assets: Asset[];
  scan_jobs: ScanJob[];
  remediation_tasks: RemediationTask[];
}

/**
 * Incident response
 */
export interface IncidentResponse {
  metrics: IncidentMetrics;
  incidents: SecurityIncident[];
  playbooks: IncidentPlaybook[];
}

/**
 * Security dashboard response
 */
export interface SecurityDashboardResponse {
  threats: ThreatSummary;
  compliance: Record<ComplianceFramework, ComplianceScore>;
  vulnerabilities: VulnerabilityMetrics;
  incidents: IncidentMetrics;
}
