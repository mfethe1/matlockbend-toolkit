/**
 * @fileoverview Deep Security Module API Client
 *
 * API client for JiraFlow Deep Security features.
 * Provides methods for threat detection, compliance management,
 * vulnerability management, and incident response.
 *
 * @module lib/security/deep/api
 *
 * @example
 * import { securityApi } from '@/lib/security/deep/api';
 *
 * // Get threat summary
 * const threats = await securityApi.getThreatSummary();
 *
 * // Get compliance score
 * const score = await securityApi.getComplianceScore('soc2');
 */

import { apiClient } from '@/lib/api';
import type {
  // Threat Detection
  ThreatSeverity,
  ThreatCategory,
  ThreatIndicator,
  ThreatEvent,
  ThreatRule,
  ThreatSummary,
  AnomalyScore,
  // Compliance
  ComplianceFramework,
  ControlStatus,
  ComplianceControl,
  ComplianceEvidence,
  ComplianceAssessment,
  DataSubjectRequest,
  DataProcessingRecord,
  ComplianceScore,
  // Vulnerability
  VulnerabilitySeverity,
  VulnerabilityStatus,
  AssetType,
  Asset,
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
  SecurityIncident,
  IncidentEvidence,
  TimelineEntry,
  IncidentIndicator,
  ContainmentAction,
  IncidentPlaybook,
  IncidentReport,
  IncidentMetrics,
  // Responses
  ThreatResponse,
  ComplianceResponse,
  VulnerabilityResponse,
  IncidentResponse,
  SecurityDashboardResponse,
} from './types';

/**
 * Deep Security API client
 */
export const securityApi = {
  // ============================================================================
  // Threat Detection
  // ============================================================================

  /**
   * Get threat summary
   */
  async getThreatSummary(): Promise<ThreatSummary> {
    return apiClient.get<ThreatSummary>('/api/v1/security/threats/summary');
  },

  /**
   * Get threat events
   */
  async getThreatEvents(options?: {
    category?: ThreatCategory;
    severity?: ThreatSeverity;
    since?: string;
    limit?: number;
  }): Promise<ThreatEvent[]> {
    const params = new URLSearchParams();
    if (options?.category) params.append('category', options.category);
    if (options?.severity) params.append('severity', options.severity);
    if (options?.since) params.append('since', options.since);
    if (options?.limit) params.append('limit', options.limit.toString());

    const queryString = params.toString();
    const url = `/api/v1/security/threats/events${queryString ? `?${queryString}` : ''}`;
    return apiClient.get<ThreatEvent[]>(url);
  },

  /**
   * Get threat indicators
   */
  async getThreatIndicators(options?: {
    type?: string;
    category?: ThreatCategory;
  }): Promise<ThreatIndicator[]> {
    const params = new URLSearchParams();
    if (options?.type) params.append('type', options.type);
    if (options?.category) params.append('category', options.category);

    const queryString = params.toString();
    const url = `/api/v1/security/threats/indicators${queryString ? `?${queryString}` : ''}`;
    return apiClient.get<ThreatIndicator[]>(url);
  },

  /**
   * Add threat indicator
   */
  async addThreatIndicator(
    indicator: Omit<ThreatIndicator, 'id' | 'created_at'>
  ): Promise<ThreatIndicator> {
    return apiClient.post<ThreatIndicator>(
      '/api/v1/security/threats/indicators',
      indicator
    );
  },

  /**
   * Delete threat indicator
   */
  async deleteThreatIndicator(indicatorId: string): Promise<void> {
    return apiClient.delete<void>(
      `/api/v1/security/threats/indicators/${indicatorId}`
    );
  },

  /**
   * Get threat rules
   */
  async getThreatRules(): Promise<ThreatRule[]> {
    return apiClient.get<ThreatRule[]>('/api/v1/security/threats/rules');
  },

  /**
   * Update threat rule
   */
  async updateThreatRule(
    ruleId: string,
    updates: Partial<ThreatRule>
  ): Promise<ThreatRule> {
    return apiClient.patch<ThreatRule>(
      `/api/v1/security/threats/rules/${ruleId}`,
      updates
    );
  },

  /**
   * Block IP address
   */
  async blockIp(
    ip: string,
    durationHours: number = 24
  ): Promise<{ success: boolean }> {
    return apiClient.post<{ success: boolean }>(
      '/api/v1/security/threats/block-ip',
      { ip, duration_hours: durationHours }
    );
  },

  /**
   * Unblock IP address
   */
  async unblockIp(ip: string): Promise<{ success: boolean }> {
    return apiClient.post<{ success: boolean }>(
      '/api/v1/security/threats/unblock-ip',
      { ip }
    );
  },

  /**
   * Get anomaly score for entity
   */
  async getAnomalyScore(
    entityId: string,
    entityType: 'user' | 'ip' | 'session'
  ): Promise<AnomalyScore> {
    return apiClient.get<AnomalyScore>(
      `/api/v1/security/threats/anomaly/${entityType}/${entityId}`
    );
  },

  // ============================================================================
  // Compliance
  // ============================================================================

  /**
   * Get compliance controls
   */
  async getComplianceControls(options?: {
    framework?: ComplianceFramework;
    category?: string;
    status?: ControlStatus;
  }): Promise<ComplianceControl[]> {
    const params = new URLSearchParams();
    if (options?.framework) params.append('framework', options.framework);
    if (options?.category) params.append('category', options.category);
    if (options?.status) params.append('status', options.status);

    const queryString = params.toString();
    const url = `/api/v1/security/compliance/controls${queryString ? `?${queryString}` : ''}`;
    return apiClient.get<ComplianceControl[]>(url);
  },

  /**
   * Update control status
   */
  async updateControlStatus(
    controlId: string,
    status: ControlStatus,
    notes?: string
  ): Promise<ComplianceControl> {
    return apiClient.patch<ComplianceControl>(
      `/api/v1/security/compliance/controls/${controlId}`,
      { status, implementation_notes: notes }
    );
  },

  /**
   * Get compliance evidence
   */
  async getComplianceEvidence(controlId: string): Promise<ComplianceEvidence[]> {
    return apiClient.get<ComplianceEvidence[]>(
      `/api/v1/security/compliance/controls/${controlId}/evidence`
    );
  },

  /**
   * Add compliance evidence
   */
  async addComplianceEvidence(
    evidence: Omit<ComplianceEvidence, 'id' | 'collected_at'>
  ): Promise<ComplianceEvidence> {
    return apiClient.post<ComplianceEvidence>(
      '/api/v1/security/compliance/evidence',
      evidence
    );
  },

  /**
   * Get compliance score
   */
  async getComplianceScore(framework: ComplianceFramework): Promise<ComplianceScore> {
    return apiClient.get<ComplianceScore>(
      `/api/v1/security/compliance/score/${framework}`
    );
  },

  /**
   * Get all compliance scores
   */
  async getAllComplianceScores(): Promise<Record<ComplianceFramework, ComplianceScore>> {
    return apiClient.get<Record<ComplianceFramework, ComplianceScore>>(
      '/api/v1/security/compliance/scores'
    );
  },

  /**
   * Generate compliance report
   */
  async generateComplianceReport(
    framework: ComplianceFramework
  ): Promise<{ report_url: string }> {
    return apiClient.post<{ report_url: string }>(
      `/api/v1/security/compliance/report/${framework}`,
      {}
    );
  },

  /**
   * Get compliance assessments
   */
  async getComplianceAssessments(
    framework?: ComplianceFramework
  ): Promise<ComplianceAssessment[]> {
    const url = framework
      ? `/api/v1/security/compliance/assessments?framework=${framework}`
      : '/api/v1/security/compliance/assessments';
    return apiClient.get<ComplianceAssessment[]>(url);
  },

  /**
   * Start compliance assessment
   */
  async startComplianceAssessment(
    framework: ComplianceFramework,
    name: string,
    assessor?: string
  ): Promise<ComplianceAssessment> {
    return apiClient.post<ComplianceAssessment>(
      '/api/v1/security/compliance/assessments',
      { framework, name, assessor }
    );
  },

  /**
   * Get data subject requests (GDPR)
   */
  async getDataSubjectRequests(options?: {
    status?: string;
    type?: string;
  }): Promise<DataSubjectRequest[]> {
    const params = new URLSearchParams();
    if (options?.status) params.append('status', options.status);
    if (options?.type) params.append('type', options.type);

    const queryString = params.toString();
    const url = `/api/v1/security/compliance/dsr${queryString ? `?${queryString}` : ''}`;
    return apiClient.get<DataSubjectRequest[]>(url);
  },

  /**
   * Create data subject request
   */
  async createDataSubjectRequest(
    request: Omit<DataSubjectRequest, 'id' | 'requested_at' | 'due_date' | 'status'>
  ): Promise<DataSubjectRequest> {
    return apiClient.post<DataSubjectRequest>(
      '/api/v1/security/compliance/dsr',
      request
    );
  },

  /**
   * Process data subject request
   */
  async processDataSubjectRequest(
    requestId: string,
    response: string,
    status: 'completed' | 'denied'
  ): Promise<DataSubjectRequest> {
    return apiClient.patch<DataSubjectRequest>(
      `/api/v1/security/compliance/dsr/${requestId}`,
      { response, status }
    );
  },

  /**
   * Get processing records (GDPR Article 30)
   */
  async getProcessingRecords(): Promise<DataProcessingRecord[]> {
    return apiClient.get<DataProcessingRecord[]>(
      '/api/v1/security/compliance/processing-records'
    );
  },

  // ============================================================================
  // Vulnerability Management
  // ============================================================================

  /**
   * Get vulnerability metrics
   */
  async getVulnerabilityMetrics(): Promise<VulnerabilityMetrics> {
    return apiClient.get<VulnerabilityMetrics>(
      '/api/v1/security/vulnerabilities/metrics'
    );
  },

  /**
   * Get vulnerabilities
   */
  async getVulnerabilities(options?: {
    severity?: VulnerabilitySeverity;
    status?: VulnerabilityStatus;
    asset_id?: string;
    overdue_only?: boolean;
    limit?: number;
  }): Promise<Vulnerability[]> {
    const params = new URLSearchParams();
    if (options?.severity) params.append('severity', options.severity);
    if (options?.status) params.append('status', options.status);
    if (options?.asset_id) params.append('asset_id', options.asset_id);
    if (options?.overdue_only) params.append('overdue_only', 'true');
    if (options?.limit) params.append('limit', options.limit.toString());

    const queryString = params.toString();
    const url = `/api/v1/security/vulnerabilities${queryString ? `?${queryString}` : ''}`;
    return apiClient.get<Vulnerability[]>(url);
  },

  /**
   * Get single vulnerability
   */
  async getVulnerability(vulnId: string): Promise<Vulnerability> {
    return apiClient.get<Vulnerability>(
      `/api/v1/security/vulnerabilities/${vulnId}`
    );
  },

  /**
   * Update vulnerability status
   */
  async updateVulnerabilityStatus(
    vulnId: string,
    status: VulnerabilityStatus,
    notes?: string
  ): Promise<Vulnerability> {
    return apiClient.patch<Vulnerability>(
      `/api/v1/security/vulnerabilities/${vulnId}`,
      { status, notes }
    );
  },

  /**
   * Get assets
   */
  async getAssets(options?: {
    type?: AssetType;
    environment?: string;
    criticality?: string;
  }): Promise<Asset[]> {
    const params = new URLSearchParams();
    if (options?.type) params.append('type', options.type);
    if (options?.environment) params.append('environment', options.environment);
    if (options?.criticality) params.append('criticality', options.criticality);

    const queryString = params.toString();
    const url = `/api/v1/security/assets${queryString ? `?${queryString}` : ''}`;
    return apiClient.get<Asset[]>(url);
  },

  /**
   * Register asset
   */
  async registerAsset(asset: Omit<Asset, 'id' | 'created_at'>): Promise<Asset> {
    return apiClient.post<Asset>('/api/v1/security/assets', asset);
  },

  /**
   * Update asset
   */
  async updateAsset(assetId: string, updates: Partial<Asset>): Promise<Asset> {
    return apiClient.patch<Asset>(`/api/v1/security/assets/${assetId}`, updates);
  },

  /**
   * Get scan profiles
   */
  async getScanProfiles(): Promise<ScanProfile[]> {
    return apiClient.get<ScanProfile[]>('/api/v1/security/scans/profiles');
  },

  /**
   * Start vulnerability scan
   */
  async startScan(
    profileId: string,
    targetAssets: string[]
  ): Promise<ScanJob> {
    return apiClient.post<ScanJob>('/api/v1/security/scans', {
      profile_id: profileId,
      target_assets: targetAssets,
    });
  },

  /**
   * Get scan status
   */
  async getScanStatus(jobId: string): Promise<ScanJob> {
    return apiClient.get<ScanJob>(`/api/v1/security/scans/${jobId}`);
  },

  /**
   * Get scan jobs
   */
  async getScanJobs(options?: { status?: string }): Promise<ScanJob[]> {
    const url = options?.status
      ? `/api/v1/security/scans?status=${options.status}`
      : '/api/v1/security/scans';
    return apiClient.get<ScanJob[]>(url);
  },

  /**
   * Get remediation tasks
   */
  async getRemediationTasks(options?: {
    status?: string;
    priority?: string;
  }): Promise<RemediationTask[]> {
    const params = new URLSearchParams();
    if (options?.status) params.append('status', options.status);
    if (options?.priority) params.append('priority', options.priority);

    const queryString = params.toString();
    const url = `/api/v1/security/remediation${queryString ? `?${queryString}` : ''}`;
    return apiClient.get<RemediationTask[]>(url);
  },

  /**
   * Create remediation task
   */
  async createRemediationTask(
    task: Omit<RemediationTask, 'id' | 'created_at' | 'status' | 'priority'>
  ): Promise<RemediationTask> {
    return apiClient.post<RemediationTask>(
      '/api/v1/security/remediation',
      task
    );
  },

  /**
   * Complete remediation task
   */
  async completeRemediationTask(
    taskId: string,
    notes?: string
  ): Promise<RemediationTask> {
    return apiClient.patch<RemediationTask>(
      `/api/v1/security/remediation/${taskId}`,
      { status: 'completed', notes }
    );
  },

  /**
   * Create vulnerability exception
   */
  async createVulnerabilityException(
    exception: Omit<VulnerabilityException, 'id' | 'approved_at'>
  ): Promise<VulnerabilityException> {
    return apiClient.post<VulnerabilityException>(
      '/api/v1/security/vulnerabilities/exceptions',
      exception
    );
  },

  // ============================================================================
  // Incident Response
  // ============================================================================

  /**
   * Get incident metrics
   */
  async getIncidentMetrics(days: number = 30): Promise<IncidentMetrics> {
    return apiClient.get<IncidentMetrics>(
      `/api/v1/security/incidents/metrics?days=${days}`
    );
  },

  /**
   * Get incidents
   */
  async getIncidents(options?: {
    severity?: IncidentSeverity;
    status?: IncidentStatus;
    category?: IncidentCategory;
    limit?: number;
  }): Promise<SecurityIncident[]> {
    const params = new URLSearchParams();
    if (options?.severity) params.append('severity', options.severity);
    if (options?.status) params.append('status', options.status);
    if (options?.category) params.append('category', options.category);
    if (options?.limit) params.append('limit', options.limit.toString());

    const queryString = params.toString();
    const url = `/api/v1/security/incidents${queryString ? `?${queryString}` : ''}`;
    return apiClient.get<SecurityIncident[]>(url);
  },

  /**
   * Get single incident
   */
  async getIncident(incidentId: string): Promise<SecurityIncident> {
    return apiClient.get<SecurityIncident>(
      `/api/v1/security/incidents/${incidentId}`
    );
  },

  /**
   * Create incident
   */
  async createIncident(
    incident: Pick<
      SecurityIncident,
      'title' | 'description' | 'severity' | 'category' | 'source'
    >
  ): Promise<SecurityIncident> {
    return apiClient.post<SecurityIncident>(
      '/api/v1/security/incidents',
      incident
    );
  },

  /**
   * Update incident status
   */
  async updateIncidentStatus(
    incidentId: string,
    status: IncidentStatus
  ): Promise<SecurityIncident> {
    return apiClient.patch<SecurityIncident>(
      `/api/v1/security/incidents/${incidentId}`,
      { status }
    );
  },

  /**
   * Assign incident
   */
  async assignIncident(
    incidentId: string,
    assignee: string,
    team?: string
  ): Promise<SecurityIncident> {
    return apiClient.patch<SecurityIncident>(
      `/api/v1/security/incidents/${incidentId}`,
      { assigned_to: assignee, team }
    );
  },

  /**
   * Get incident timeline
   */
  async getIncidentTimeline(incidentId: string): Promise<TimelineEntry[]> {
    return apiClient.get<TimelineEntry[]>(
      `/api/v1/security/incidents/${incidentId}/timeline`
    );
  },

  /**
   * Add timeline entry
   */
  async addTimelineEntry(
    incidentId: string,
    entry: Omit<TimelineEntry, 'id' | 'incident_id'>
  ): Promise<TimelineEntry> {
    return apiClient.post<TimelineEntry>(
      `/api/v1/security/incidents/${incidentId}/timeline`,
      entry
    );
  },

  /**
   * Get incident evidence
   */
  async getIncidentEvidence(incidentId: string): Promise<IncidentEvidence[]> {
    return apiClient.get<IncidentEvidence[]>(
      `/api/v1/security/incidents/${incidentId}/evidence`
    );
  },

  /**
   * Add incident evidence
   */
  async addIncidentEvidence(
    evidence: Omit<IncidentEvidence, 'id' | 'collected_at' | 'chain_of_custody'>
  ): Promise<IncidentEvidence> {
    return apiClient.post<IncidentEvidence>(
      '/api/v1/security/incidents/evidence',
      evidence
    );
  },

  /**
   * Get incident indicators
   */
  async getIncidentIndicators(incidentId: string): Promise<IncidentIndicator[]> {
    return apiClient.get<IncidentIndicator[]>(
      `/api/v1/security/incidents/${incidentId}/indicators`
    );
  },

  /**
   * Add incident indicator
   */
  async addIncidentIndicator(
    indicator: Omit<IncidentIndicator, 'id' | 'first_seen' | 'last_seen'>
  ): Promise<IncidentIndicator> {
    return apiClient.post<IncidentIndicator>(
      '/api/v1/security/incidents/indicators',
      indicator
    );
  },

  /**
   * Get containment actions
   */
  async getContainmentActions(incidentId: string): Promise<ContainmentAction[]> {
    return apiClient.get<ContainmentAction[]>(
      `/api/v1/security/incidents/${incidentId}/containment`
    );
  },

  /**
   * Add containment action
   */
  async addContainmentAction(
    action: Omit<ContainmentAction, 'id' | 'status' | 'result'>
  ): Promise<ContainmentAction> {
    return apiClient.post<ContainmentAction>(
      '/api/v1/security/incidents/containment',
      action
    );
  },

  /**
   * Execute containment action
   */
  async executeContainmentAction(
    incidentId: string,
    actionId: string
  ): Promise<ContainmentAction> {
    return apiClient.post<ContainmentAction>(
      `/api/v1/security/incidents/${incidentId}/containment/${actionId}/execute`,
      {}
    );
  },

  /**
   * Get incident playbooks
   */
  async getIncidentPlaybooks(
    category?: IncidentCategory
  ): Promise<IncidentPlaybook[]> {
    const url = category
      ? `/api/v1/security/incidents/playbooks?category=${category}`
      : '/api/v1/security/incidents/playbooks';
    return apiClient.get<IncidentPlaybook[]>(url);
  },

  /**
   * Generate incident report
   */
  async generateIncidentReport(incidentId: string): Promise<IncidentReport> {
    return apiClient.post<IncidentReport>(
      `/api/v1/security/incidents/${incidentId}/report`,
      {}
    );
  },

  // ============================================================================
  // Security Dashboard
  // ============================================================================

  /**
   * Get security dashboard overview
   */
  async getSecurityDashboard(): Promise<SecurityDashboardResponse> {
    return apiClient.get<SecurityDashboardResponse>(
      '/api/v1/security/dashboard'
    );
  },
};

export default securityApi;
