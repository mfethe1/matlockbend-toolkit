/**
 * @fileoverview Deep Security Module React Hooks
 *
 * React Query hooks for JiraFlow Deep Security features.
 * Provides data fetching, caching, and mutations for:
 * - Threat Detection & Monitoring
 * - Compliance Management
 * - Vulnerability Management
 * - Incident Response
 *
 * @module lib/security/deep/hooks
 *
 * @example
 * import {
 *   useThreatSummary,
 *   useComplianceScore,
 *   useVulnerabilities,
 *   useIncidents,
 * } from '@/lib/security/deep/hooks';
 *
 * function SecurityDashboard() {
 *   const { data: threats } = useThreatSummary();
 *   const { data: compliance } = useComplianceScore('soc2');
 *   return <div>...</div>;
 * }
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { securityApi } from './api';
import type {
  ThreatSeverity,
  ThreatCategory,
  ThreatIndicator,
  ThreatRule,
  ComplianceFramework,
  ControlStatus,
  ComplianceEvidence,
  VulnerabilitySeverity,
  VulnerabilityStatus,
  AssetType,
  Asset,
  IncidentSeverity,
  IncidentStatus,
  IncidentCategory,
  SecurityIncident,
  TimelineEntry,
  IncidentEvidence,
  IncidentIndicator,
  ContainmentAction,
} from './types';

// ============================================================================
// Query Keys
// ============================================================================

export const securityKeys = {
  all: ['security'] as const,

  // Threats
  threats: () => [...securityKeys.all, 'threats'] as const,
  threatSummary: () => [...securityKeys.threats(), 'summary'] as const,
  threatEvents: (filters?: Record<string, unknown>) =>
    [...securityKeys.threats(), 'events', filters] as const,
  threatIndicators: (filters?: Record<string, unknown>) =>
    [...securityKeys.threats(), 'indicators', filters] as const,
  threatRules: () => [...securityKeys.threats(), 'rules'] as const,
  anomalyScore: (entityType: string, entityId: string) =>
    [...securityKeys.threats(), 'anomaly', entityType, entityId] as const,

  // Compliance
  compliance: () => [...securityKeys.all, 'compliance'] as const,
  complianceControls: (filters?: Record<string, unknown>) =>
    [...securityKeys.compliance(), 'controls', filters] as const,
  complianceEvidence: (controlId: string) =>
    [...securityKeys.compliance(), 'evidence', controlId] as const,
  complianceScore: (framework: ComplianceFramework) =>
    [...securityKeys.compliance(), 'score', framework] as const,
  complianceScores: () =>
    [...securityKeys.compliance(), 'scores'] as const,
  complianceAssessments: (framework?: ComplianceFramework) =>
    [...securityKeys.compliance(), 'assessments', framework] as const,
  dataSubjectRequests: (filters?: Record<string, unknown>) =>
    [...securityKeys.compliance(), 'dsr', filters] as const,
  processingRecords: () =>
    [...securityKeys.compliance(), 'processing-records'] as const,

  // Vulnerabilities
  vulnerabilities: () => [...securityKeys.all, 'vulnerabilities'] as const,
  vulnerabilityMetrics: () =>
    [...securityKeys.vulnerabilities(), 'metrics'] as const,
  vulnerabilityList: (filters?: Record<string, unknown>) =>
    [...securityKeys.vulnerabilities(), 'list', filters] as const,
  vulnerability: (id: string) =>
    [...securityKeys.vulnerabilities(), 'detail', id] as const,
  assets: (filters?: Record<string, unknown>) =>
    [...securityKeys.vulnerabilities(), 'assets', filters] as const,
  scanProfiles: () =>
    [...securityKeys.vulnerabilities(), 'scan-profiles'] as const,
  scanJobs: (filters?: Record<string, unknown>) =>
    [...securityKeys.vulnerabilities(), 'scan-jobs', filters] as const,
  scanJob: (id: string) =>
    [...securityKeys.vulnerabilities(), 'scan-job', id] as const,
  remediationTasks: (filters?: Record<string, unknown>) =>
    [...securityKeys.vulnerabilities(), 'remediation', filters] as const,

  // Incidents
  incidents: () => [...securityKeys.all, 'incidents'] as const,
  incidentMetrics: (days?: number) =>
    [...securityKeys.incidents(), 'metrics', days] as const,
  incidentList: (filters?: Record<string, unknown>) =>
    [...securityKeys.incidents(), 'list', filters] as const,
  incident: (id: string) =>
    [...securityKeys.incidents(), 'detail', id] as const,
  incidentTimeline: (id: string) =>
    [...securityKeys.incidents(), 'timeline', id] as const,
  incidentEvidence: (id: string) =>
    [...securityKeys.incidents(), 'evidence', id] as const,
  incidentIndicators: (id: string) =>
    [...securityKeys.incidents(), 'indicators', id] as const,
  incidentContainment: (id: string) =>
    [...securityKeys.incidents(), 'containment', id] as const,
  incidentPlaybooks: (category?: IncidentCategory) =>
    [...securityKeys.incidents(), 'playbooks', category] as const,

  // Dashboard
  dashboard: () => [...securityKeys.all, 'dashboard'] as const,
};

// ============================================================================
// Threat Detection Hooks
// ============================================================================

/**
 * Get threat summary
 */
export function useThreatSummary() {
  return useQuery({
    queryKey: securityKeys.threatSummary(),
    queryFn: () => securityApi.getThreatSummary(),
    refetchInterval: 30000, // Refresh every 30 seconds
  });
}

/**
 * Get threat events
 */
export function useThreatEvents(options?: {
  category?: ThreatCategory;
  severity?: ThreatSeverity;
  since?: string;
  limit?: number;
}) {
  return useQuery({
    queryKey: securityKeys.threatEvents(options),
    queryFn: () => securityApi.getThreatEvents(options),
    refetchInterval: 15000, // Refresh every 15 seconds
  });
}

/**
 * Get threat indicators
 */
export function useThreatIndicators(options?: {
  type?: string;
  category?: ThreatCategory;
}) {
  return useQuery({
    queryKey: securityKeys.threatIndicators(options),
    queryFn: () => securityApi.getThreatIndicators(options),
  });
}

/**
 * Threat indicator mutations
 */
export function useThreatIndicatorActions() {
  const queryClient = useQueryClient();

  const addIndicator = useMutation({
    mutationFn: (indicator: Omit<ThreatIndicator, 'id' | 'created_at'>) =>
      securityApi.addThreatIndicator(indicator),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: securityKeys.threats() });
    },
  });

  const deleteIndicator = useMutation({
    mutationFn: (indicatorId: string) =>
      securityApi.deleteThreatIndicator(indicatorId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: securityKeys.threats() });
    },
  });

  return { addIndicator, deleteIndicator };
}

/**
 * Get threat rules
 */
export function useThreatRules() {
  return useQuery({
    queryKey: securityKeys.threatRules(),
    queryFn: () => securityApi.getThreatRules(),
  });
}

/**
 * Update threat rule
 */
export function useUpdateThreatRule() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({
      ruleId,
      updates,
    }: {
      ruleId: string;
      updates: Partial<ThreatRule>;
    }) => securityApi.updateThreatRule(ruleId, updates),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: securityKeys.threatRules() });
    },
  });
}

/**
 * IP blocking actions
 */
export function useIpBlockActions() {
  const queryClient = useQueryClient();

  const blockIp = useMutation({
    mutationFn: ({ ip, durationHours }: { ip: string; durationHours?: number }) =>
      securityApi.blockIp(ip, durationHours),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: securityKeys.threatSummary() });
    },
  });

  const unblockIp = useMutation({
    mutationFn: (ip: string) => securityApi.unblockIp(ip),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: securityKeys.threatSummary() });
    },
  });

  return { blockIp, unblockIp };
}

/**
 * Get anomaly score
 */
export function useAnomalyScore(
  entityId: string,
  entityType: 'user' | 'ip' | 'session'
) {
  return useQuery({
    queryKey: securityKeys.anomalyScore(entityType, entityId),
    queryFn: () => securityApi.getAnomalyScore(entityId, entityType),
    enabled: !!entityId,
  });
}

// ============================================================================
// Compliance Hooks
// ============================================================================

/**
 * Get compliance controls
 */
export function useComplianceControls(options?: {
  framework?: ComplianceFramework;
  category?: string;
  status?: ControlStatus;
}) {
  return useQuery({
    queryKey: securityKeys.complianceControls(options),
    queryFn: () => securityApi.getComplianceControls(options),
  });
}

/**
 * Update control status
 */
export function useUpdateControlStatus() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({
      controlId,
      status,
      notes,
    }: {
      controlId: string;
      status: ControlStatus;
      notes?: string;
    }) => securityApi.updateControlStatus(controlId, status, notes),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: securityKeys.compliance() });
    },
  });
}

/**
 * Get compliance evidence
 */
export function useComplianceEvidence(controlId: string) {
  return useQuery({
    queryKey: securityKeys.complianceEvidence(controlId),
    queryFn: () => securityApi.getComplianceEvidence(controlId),
    enabled: !!controlId,
  });
}

/**
 * Add compliance evidence
 */
export function useAddComplianceEvidence() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (evidence: Omit<ComplianceEvidence, 'id' | 'collected_at'>) =>
      securityApi.addComplianceEvidence(evidence),
    onSuccess: (data) => {
      queryClient.invalidateQueries({
        queryKey: securityKeys.complianceEvidence(data.control_id),
      });
      queryClient.invalidateQueries({ queryKey: securityKeys.compliance() });
    },
  });
}

/**
 * Get compliance score for a framework
 */
export function useComplianceScore(framework: ComplianceFramework) {
  return useQuery({
    queryKey: securityKeys.complianceScore(framework),
    queryFn: () => securityApi.getComplianceScore(framework),
  });
}

/**
 * Get all compliance scores
 */
export function useAllComplianceScores() {
  return useQuery({
    queryKey: securityKeys.complianceScores(),
    queryFn: () => securityApi.getAllComplianceScores(),
  });
}

/**
 * Get compliance assessments
 */
export function useComplianceAssessments(framework?: ComplianceFramework) {
  return useQuery({
    queryKey: securityKeys.complianceAssessments(framework),
    queryFn: () => securityApi.getComplianceAssessments(framework),
  });
}

/**
 * Start compliance assessment
 */
export function useStartComplianceAssessment() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({
      framework,
      name,
      assessor,
    }: {
      framework: ComplianceFramework;
      name: string;
      assessor?: string;
    }) => securityApi.startComplianceAssessment(framework, name, assessor),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: securityKeys.complianceAssessments(),
      });
    },
  });
}

/**
 * Get data subject requests (GDPR)
 */
export function useDataSubjectRequests(options?: {
  status?: string;
  type?: string;
}) {
  return useQuery({
    queryKey: securityKeys.dataSubjectRequests(options),
    queryFn: () => securityApi.getDataSubjectRequests(options),
  });
}

/**
 * Data subject request actions
 */
export function useDataSubjectRequestActions() {
  const queryClient = useQueryClient();

  const createRequest = useMutation({
    mutationFn: securityApi.createDataSubjectRequest,
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: securityKeys.dataSubjectRequests(),
      });
    },
  });

  const processRequest = useMutation({
    mutationFn: ({
      requestId,
      response,
      status,
    }: {
      requestId: string;
      response: string;
      status: 'completed' | 'denied';
    }) => securityApi.processDataSubjectRequest(requestId, response, status),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: securityKeys.dataSubjectRequests(),
      });
    },
  });

  return { createRequest, processRequest };
}

/**
 * Get processing records
 */
export function useProcessingRecords() {
  return useQuery({
    queryKey: securityKeys.processingRecords(),
    queryFn: () => securityApi.getProcessingRecords(),
  });
}

// ============================================================================
// Vulnerability Management Hooks
// ============================================================================

/**
 * Get vulnerability metrics
 */
export function useVulnerabilityMetrics() {
  return useQuery({
    queryKey: securityKeys.vulnerabilityMetrics(),
    queryFn: () => securityApi.getVulnerabilityMetrics(),
    refetchInterval: 60000, // Refresh every minute
  });
}

/**
 * Get vulnerabilities
 */
export function useVulnerabilities(options?: {
  severity?: VulnerabilitySeverity;
  status?: VulnerabilityStatus;
  asset_id?: string;
  overdue_only?: boolean;
  limit?: number;
}) {
  return useQuery({
    queryKey: securityKeys.vulnerabilityList(options),
    queryFn: () => securityApi.getVulnerabilities(options),
  });
}

/**
 * Get single vulnerability
 */
export function useVulnerability(vulnId: string) {
  return useQuery({
    queryKey: securityKeys.vulnerability(vulnId),
    queryFn: () => securityApi.getVulnerability(vulnId),
    enabled: !!vulnId,
  });
}

/**
 * Update vulnerability status
 */
export function useUpdateVulnerabilityStatus() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({
      vulnId,
      status,
      notes,
    }: {
      vulnId: string;
      status: VulnerabilityStatus;
      notes?: string;
    }) => securityApi.updateVulnerabilityStatus(vulnId, status, notes),
    onSuccess: (data) => {
      queryClient.invalidateQueries({
        queryKey: securityKeys.vulnerability(data.id),
      });
      queryClient.invalidateQueries({
        queryKey: securityKeys.vulnerabilities(),
      });
    },
  });
}

/**
 * Get assets
 */
export function useAssets(options?: {
  type?: AssetType;
  environment?: string;
  criticality?: string;
}) {
  return useQuery({
    queryKey: securityKeys.assets(options),
    queryFn: () => securityApi.getAssets(options),
  });
}

/**
 * Asset actions
 */
export function useAssetActions() {
  const queryClient = useQueryClient();

  const registerAsset = useMutation({
    mutationFn: (asset: Omit<Asset, 'id' | 'created_at'>) =>
      securityApi.registerAsset(asset),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: securityKeys.assets() });
    },
  });

  const updateAsset = useMutation({
    mutationFn: ({ assetId, updates }: { assetId: string; updates: Partial<Asset> }) =>
      securityApi.updateAsset(assetId, updates),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: securityKeys.assets() });
    },
  });

  return { registerAsset, updateAsset };
}

/**
 * Get scan profiles
 */
export function useScanProfiles() {
  return useQuery({
    queryKey: securityKeys.scanProfiles(),
    queryFn: () => securityApi.getScanProfiles(),
  });
}

/**
 * Get scan jobs
 */
export function useScanJobs(options?: { status?: string }) {
  return useQuery({
    queryKey: securityKeys.scanJobs(options),
    queryFn: () => securityApi.getScanJobs(options),
  });
}

/**
 * Get scan status
 */
export function useScanStatus(jobId: string) {
  return useQuery({
    queryKey: securityKeys.scanJob(jobId),
    queryFn: () => securityApi.getScanStatus(jobId),
    enabled: !!jobId,
    refetchInterval: (query) =>
      query.state.data?.status === 'running' ? 5000 : false, // Poll while running
  });
}

/**
 * Start vulnerability scan
 */
export function useStartScan() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({
      profileId,
      targetAssets,
    }: {
      profileId: string;
      targetAssets: string[];
    }) => securityApi.startScan(profileId, targetAssets),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: securityKeys.scanJobs() });
    },
  });
}

/**
 * Get remediation tasks
 */
export function useRemediationTasks(options?: {
  status?: string;
  priority?: string;
}) {
  return useQuery({
    queryKey: securityKeys.remediationTasks(options),
    queryFn: () => securityApi.getRemediationTasks(options),
  });
}

/**
 * Remediation task actions
 */
export function useRemediationTaskActions() {
  const queryClient = useQueryClient();

  const createTask = useMutation({
    mutationFn: securityApi.createRemediationTask,
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: securityKeys.remediationTasks(),
      });
    },
  });

  const completeTask = useMutation({
    mutationFn: ({ taskId, notes }: { taskId: string; notes?: string }) =>
      securityApi.completeRemediationTask(taskId, notes),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: securityKeys.remediationTasks(),
      });
      queryClient.invalidateQueries({
        queryKey: securityKeys.vulnerabilities(),
      });
    },
  });

  return { createTask, completeTask };
}

/**
 * Create vulnerability exception
 */
export function useCreateVulnerabilityException() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: securityApi.createVulnerabilityException,
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: securityKeys.vulnerabilities(),
      });
    },
  });
}

// ============================================================================
// Incident Response Hooks
// ============================================================================

/**
 * Get incident metrics
 */
export function useIncidentMetrics(days: number = 30) {
  return useQuery({
    queryKey: securityKeys.incidentMetrics(days),
    queryFn: () => securityApi.getIncidentMetrics(days),
    refetchInterval: 60000, // Refresh every minute
  });
}

/**
 * Get incidents
 */
export function useIncidents(options?: {
  severity?: IncidentSeverity;
  status?: IncidentStatus;
  category?: IncidentCategory;
  limit?: number;
}) {
  return useQuery({
    queryKey: securityKeys.incidentList(options),
    queryFn: () => securityApi.getIncidents(options),
  });
}

/**
 * Get single incident
 */
export function useIncident(incidentId: string) {
  return useQuery({
    queryKey: securityKeys.incident(incidentId),
    queryFn: () => securityApi.getIncident(incidentId),
    enabled: !!incidentId,
  });
}

/**
 * Incident actions
 */
export function useIncidentActions() {
  const queryClient = useQueryClient();

  const createIncident = useMutation({
    mutationFn: (
      incident: Pick<
        SecurityIncident,
        'title' | 'description' | 'severity' | 'category' | 'source'
      >
    ) => securityApi.createIncident(incident),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: securityKeys.incidents() });
    },
  });

  const updateStatus = useMutation({
    mutationFn: ({
      incidentId,
      status,
    }: {
      incidentId: string;
      status: IncidentStatus;
    }) => securityApi.updateIncidentStatus(incidentId, status),
    onSuccess: (data) => {
      queryClient.invalidateQueries({
        queryKey: securityKeys.incident(data.id),
      });
      queryClient.invalidateQueries({ queryKey: securityKeys.incidents() });
    },
  });

  const assignIncident = useMutation({
    mutationFn: ({
      incidentId,
      assignee,
      team,
    }: {
      incidentId: string;
      assignee: string;
      team?: string;
    }) => securityApi.assignIncident(incidentId, assignee, team),
    onSuccess: (data) => {
      queryClient.invalidateQueries({
        queryKey: securityKeys.incident(data.id),
      });
      queryClient.invalidateQueries({ queryKey: securityKeys.incidents() });
    },
  });

  return { createIncident, updateStatus, assignIncident };
}

/**
 * Get incident timeline
 */
export function useIncidentTimeline(incidentId: string) {
  return useQuery({
    queryKey: securityKeys.incidentTimeline(incidentId),
    queryFn: () => securityApi.getIncidentTimeline(incidentId),
    enabled: !!incidentId,
  });
}

/**
 * Add timeline entry
 */
export function useAddTimelineEntry() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({
      incidentId,
      entry,
    }: {
      incidentId: string;
      entry: Omit<TimelineEntry, 'id' | 'incident_id'>;
    }) => securityApi.addTimelineEntry(incidentId, entry),
    onSuccess: (data) => {
      queryClient.invalidateQueries({
        queryKey: securityKeys.incidentTimeline(data.incident_id),
      });
    },
  });
}

/**
 * Get incident evidence
 */
export function useIncidentEvidence(incidentId: string) {
  return useQuery({
    queryKey: securityKeys.incidentEvidence(incidentId),
    queryFn: () => securityApi.getIncidentEvidence(incidentId),
    enabled: !!incidentId,
  });
}

/**
 * Add incident evidence
 */
export function useAddIncidentEvidence() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (
      evidence: Omit<IncidentEvidence, 'id' | 'collected_at' | 'chain_of_custody'>
    ) => securityApi.addIncidentEvidence(evidence),
    onSuccess: (data) => {
      queryClient.invalidateQueries({
        queryKey: securityKeys.incidentEvidence(data.incident_id),
      });
    },
  });
}

/**
 * Get incident indicators
 */
export function useIncidentIndicators(incidentId: string) {
  return useQuery({
    queryKey: securityKeys.incidentIndicators(incidentId),
    queryFn: () => securityApi.getIncidentIndicators(incidentId),
    enabled: !!incidentId,
  });
}

/**
 * Add incident indicator
 */
export function useAddIncidentIndicator() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (
      indicator: Omit<IncidentIndicator, 'id' | 'first_seen' | 'last_seen'>
    ) => securityApi.addIncidentIndicator(indicator),
    onSuccess: (data) => {
      queryClient.invalidateQueries({
        queryKey: securityKeys.incidentIndicators(data.incident_id),
      });
    },
  });
}

/**
 * Get containment actions
 */
export function useContainmentActions(incidentId: string) {
  return useQuery({
    queryKey: securityKeys.incidentContainment(incidentId),
    queryFn: () => securityApi.getContainmentActions(incidentId),
    enabled: !!incidentId,
  });
}

/**
 * Containment action mutations
 */
export function useContainmentActionMutations() {
  const queryClient = useQueryClient();

  const addAction = useMutation({
    mutationFn: (action: Omit<ContainmentAction, 'id' | 'status' | 'result'>) =>
      securityApi.addContainmentAction(action),
    onSuccess: (data) => {
      queryClient.invalidateQueries({
        queryKey: securityKeys.incidentContainment(data.incident_id),
      });
    },
  });

  const executeAction = useMutation({
    mutationFn: ({
      incidentId,
      actionId,
    }: {
      incidentId: string;
      actionId: string;
    }) => securityApi.executeContainmentAction(incidentId, actionId),
    onSuccess: (data) => {
      queryClient.invalidateQueries({
        queryKey: securityKeys.incidentContainment(data.incident_id),
      });
    },
  });

  return { addAction, executeAction };
}

/**
 * Get incident playbooks
 */
export function useIncidentPlaybooks(category?: IncidentCategory) {
  return useQuery({
    queryKey: securityKeys.incidentPlaybooks(category),
    queryFn: () => securityApi.getIncidentPlaybooks(category),
  });
}

/**
 * Generate incident report
 */
export function useGenerateIncidentReport() {
  return useMutation({
    mutationFn: (incidentId: string) =>
      securityApi.generateIncidentReport(incidentId),
  });
}

// ============================================================================
// Security Dashboard Hooks
// ============================================================================

/**
 * Get security dashboard overview
 */
export function useSecurityDashboard() {
  return useQuery({
    queryKey: securityKeys.dashboard(),
    queryFn: () => securityApi.getSecurityDashboard(),
    refetchInterval: 30000, // Refresh every 30 seconds
  });
}

/**
 * Composite hook for security overview
 */
export function useSecurityOverview() {
  const threats = useThreatSummary();
  const vulnerabilities = useVulnerabilityMetrics();
  const incidents = useIncidentMetrics();
  const compliance = useAllComplianceScores();

  return {
    threats: threats.data,
    vulnerabilities: vulnerabilities.data,
    incidents: incidents.data,
    compliance: compliance.data,
    isLoading:
      threats.isLoading ||
      vulnerabilities.isLoading ||
      incidents.isLoading ||
      compliance.isLoading,
    isError:
      threats.isError ||
      vulnerabilities.isError ||
      incidents.isError ||
      compliance.isError,
    refetch: () => {
      threats.refetch();
      vulnerabilities.refetch();
      incidents.refetch();
      compliance.refetch();
    },
  };
}
