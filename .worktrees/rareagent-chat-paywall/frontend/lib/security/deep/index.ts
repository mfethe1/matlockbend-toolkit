/**
 * @fileoverview Deep Security Module
 *
 * Frontend module for JiraFlow Deep Security features:
 * - Threat Detection: Real-time threat monitoring and anomaly detection
 * - Compliance: SOC2, HIPAA, GDPR, PCI-DSS framework management
 * - Vulnerability Management: Asset inventory, scanning, remediation
 * - Incident Response: Incident lifecycle, evidence, playbooks
 *
 * @module lib/security/deep
 *
 * @example
 * // Import types
 * import type {
 *   ThreatEvent,
 *   ComplianceControl,
 *   Vulnerability,
 *   SecurityIncident,
 * } from '@/lib/security/deep';
 *
 * // Import API client
 * import { securityApi } from '@/lib/security/deep';
 *
 * // Import hooks
 * import {
 *   useThreatSummary,
 *   useComplianceScore,
 *   useVulnerabilities,
 *   useIncidents,
 *   useSecurityDashboard,
 * } from '@/lib/security/deep';
 */

// Types
export type {
  // Threat Detection
  ThreatSeverity,
  ThreatCategory,
  ThreatIndicator,
  ThreatEvent,
  AnomalyScore,
  ThreatRule,
  ThreatSummary,
  // Compliance
  ComplianceFramework,
  ControlStatus,
  ComplianceEvidenceType,
  ComplianceControl,
  ComplianceEvidence,
  ComplianceAssessment,
  DataSubjectRequest,
  DataProcessingRecord,
  ComplianceScore,
  // Vulnerability Management
  VulnerabilitySeverity,
  VulnerabilityStatus,
  AssetType,
  Asset,
  CVSSScore,
  Vulnerability,
  ScanProfile,
  ScanJob,
  RemediationTask,
  VulnerabilityException,
  VulnerabilityMetrics,
  // Incident Response
  IncidentSeverity,
  IncidentStatus,
  IncidentCategory,
  IncidentEvidenceType,
  IncidentEvidence,
  TimelineEntry,
  IncidentIndicator,
  ContainmentAction,
  SecurityIncident,
  PlaybookStep,
  IncidentPlaybook,
  IncidentReport,
  IncidentMetrics,
  // API Responses
  ThreatResponse,
  ComplianceResponse,
  VulnerabilityResponse,
  IncidentResponse,
  SecurityDashboardResponse,
} from './types';

// API Client
export { securityApi, default as securityApiClient } from './api';

// React Hooks
export {
  // Query Keys
  securityKeys,
  // Threat Detection
  useThreatSummary,
  useThreatEvents,
  useThreatIndicators,
  useThreatIndicatorActions,
  useThreatRules,
  useUpdateThreatRule,
  useIpBlockActions,
  useAnomalyScore,
  // Compliance
  useComplianceControls,
  useUpdateControlStatus,
  useComplianceEvidence,
  useAddComplianceEvidence,
  useComplianceScore,
  useAllComplianceScores,
  useComplianceAssessments,
  useStartComplianceAssessment,
  useDataSubjectRequests,
  useDataSubjectRequestActions,
  useProcessingRecords,
  // Vulnerability Management
  useVulnerabilityMetrics,
  useVulnerabilities,
  useVulnerability,
  useUpdateVulnerabilityStatus,
  useAssets,
  useAssetActions,
  useScanProfiles,
  useScanJobs,
  useScanStatus,
  useStartScan,
  useRemediationTasks,
  useRemediationTaskActions,
  useCreateVulnerabilityException,
  // Incident Response
  useIncidentMetrics,
  useIncidents,
  useIncident,
  useIncidentActions,
  useIncidentTimeline,
  useAddTimelineEntry,
  useIncidentEvidence,
  useAddIncidentEvidence,
  useIncidentIndicators,
  useAddIncidentIndicator,
  useContainmentActions,
  useContainmentActionMutations,
  useIncidentPlaybooks,
  useGenerateIncidentReport,
  // Dashboard
  useSecurityDashboard,
  useSecurityOverview,
} from './hooks';
