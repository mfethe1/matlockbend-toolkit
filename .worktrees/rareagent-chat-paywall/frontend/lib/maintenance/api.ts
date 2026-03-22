/**
 * @fileoverview Maintenance Module API Client
 *
 * API client for JiraFlow Maintenance features.
 * Provides methods for deployment management, monitoring,
 * alert handling, and database health.
 *
 * @module lib/maintenance/api
 *
 * @example
 * import { maintenanceApi } from '@/lib/maintenance/api';
 *
 * // Get deployments
 * const deployments = await maintenanceApi.getDeployments();
 *
 * // Create deployment
 * const deployment = await maintenanceApi.createDeployment({
 *   environment: 'staging',
 *   artifact_id: 'artifact-123',
 * });
 */

import { apiClient } from '@/lib/api';
import type {
  Deployment,
  DeploymentConfig,
  DeploymentMetrics,
  Environment,
  Artifact,
  RollbackPlan,
  Metric,
  MetricPoint,
  Alert,
  AlertRule,
  AlertGroup,
  SilenceRule,
  OnCallSchedule,
  Incident,
  Dashboard,
  DatabaseHealth,
  QueryStats,
  IndexRecommendation,
  DeploymentsResponse,
  MonitoringResponse,
  AlertsResponse,
  DatabaseHealthResponse,
  EnvironmentType,
  AlertSeverity,
  AlertStatus,
} from './types';

/**
 * Maintenance API client
 */
export const maintenanceApi = {
  // ============================================================================
  // Deployment Management
  // ============================================================================

  /**
   * Get all deployments
   */
  async getDeployments(options?: {
    environment?: EnvironmentType;
    status?: string;
    limit?: number;
    offset?: number;
  }): Promise<DeploymentsResponse> {
    const params = new URLSearchParams();
    if (options?.environment) params.append('environment', options.environment);
    if (options?.status) params.append('status', options.status);
    if (options?.limit) params.append('limit', options.limit.toString());
    if (options?.offset) params.append('offset', options.offset.toString());

    const queryString = params.toString();
    const url = `/api/v1/maintenance/deployments${queryString ? `?${queryString}` : ''}`;
    return apiClient.get<DeploymentsResponse>(url);
  },

  /**
   * Get single deployment
   */
  async getDeployment(deploymentId: string): Promise<Deployment> {
    return apiClient.get<Deployment>(`/api/v1/maintenance/deployments/${deploymentId}`);
  },

  /**
   * Create deployment
   */
  async createDeployment(config: Partial<DeploymentConfig> & {
    environment: EnvironmentType;
    artifact_id: string;
  }): Promise<Deployment> {
    return apiClient.post<Deployment>('/api/v1/maintenance/deployments', config);
  },

  /**
   * Cancel deployment
   */
  async cancelDeployment(deploymentId: string): Promise<Deployment> {
    return apiClient.post<Deployment>(
      `/api/v1/maintenance/deployments/${deploymentId}/cancel`,
      {}
    );
  },

  /**
   * Rollback deployment
   */
  async rollbackDeployment(
    deploymentId: string,
    options?: { target_version?: string }
  ): Promise<Deployment> {
    return apiClient.post<Deployment>(
      `/api/v1/maintenance/deployments/${deploymentId}/rollback`,
      options
    );
  },

  /**
   * Get rollback plan
   */
  async getRollbackPlan(deploymentId: string): Promise<RollbackPlan> {
    return apiClient.get<RollbackPlan>(
      `/api/v1/maintenance/deployments/${deploymentId}/rollback-plan`
    );
  },

  /**
   * Get deployment metrics
   */
  async getDeploymentMetrics(options?: {
    days?: number;
    environment?: EnvironmentType;
  }): Promise<DeploymentMetrics> {
    const params = new URLSearchParams();
    if (options?.days) params.append('days', options.days.toString());
    if (options?.environment) params.append('environment', options.environment);

    const queryString = params.toString();
    const url = `/api/v1/maintenance/deployments/metrics${queryString ? `?${queryString}` : ''}`;
    return apiClient.get<DeploymentMetrics>(url);
  },

  /**
   * Get environments
   */
  async getEnvironments(): Promise<Environment[]> {
    return apiClient.get<Environment[]>('/api/v1/maintenance/environments');
  },

  /**
   * Get artifacts
   */
  async getArtifacts(options?: {
    limit?: number;
    offset?: number;
  }): Promise<Artifact[]> {
    const params = new URLSearchParams();
    if (options?.limit) params.append('limit', options.limit.toString());
    if (options?.offset) params.append('offset', options.offset.toString());

    const queryString = params.toString();
    const url = `/api/v1/maintenance/artifacts${queryString ? `?${queryString}` : ''}`;
    return apiClient.get<Artifact[]>(url);
  },

  // ============================================================================
  // Monitoring
  // ============================================================================

  /**
   * Get monitoring overview
   */
  async getMonitoringOverview(): Promise<MonitoringResponse> {
    return apiClient.get<MonitoringResponse>('/api/v1/maintenance/monitoring');
  },

  /**
   * Get metrics
   */
  async getMetrics(options?: {
    names?: string[];
    labels?: Record<string, string>;
  }): Promise<Metric[]> {
    const params = new URLSearchParams();
    if (options?.names) params.append('names', options.names.join(','));
    if (options?.labels) {
      Object.entries(options.labels).forEach(([key, value]) => {
        params.append(`label_${key}`, value);
      });
    }

    const queryString = params.toString();
    const url = `/api/v1/maintenance/monitoring/metrics${queryString ? `?${queryString}` : ''}`;
    return apiClient.get<Metric[]>(url);
  },

  /**
   * Get metric history
   */
  async getMetricHistory(
    metricName: string,
    options?: {
      start?: string;
      end?: string;
      step?: string;
      labels?: Record<string, string>;
    }
  ): Promise<MetricPoint[]> {
    const params = new URLSearchParams();
    if (options?.start) params.append('start', options.start);
    if (options?.end) params.append('end', options.end);
    if (options?.step) params.append('step', options.step);

    const queryString = params.toString();
    const url = `/api/v1/maintenance/monitoring/metrics/${metricName}/history${queryString ? `?${queryString}` : ''}`;
    return apiClient.get<MetricPoint[]>(url);
  },

  /**
   * Get dashboards
   */
  async getDashboards(): Promise<Dashboard[]> {
    return apiClient.get<Dashboard[]>('/api/v1/maintenance/monitoring/dashboards');
  },

  /**
   * Get dashboard
   */
  async getDashboard(dashboardId: string): Promise<Dashboard> {
    return apiClient.get<Dashboard>(`/api/v1/maintenance/monitoring/dashboards/${dashboardId}`);
  },

  // ============================================================================
  // Alert Management
  // ============================================================================

  /**
   * Get alerts
   */
  async getAlerts(options?: {
    status?: AlertStatus;
    severity?: AlertSeverity;
    limit?: number;
  }): Promise<AlertsResponse> {
    const params = new URLSearchParams();
    if (options?.status) params.append('status', options.status);
    if (options?.severity) params.append('severity', options.severity);
    if (options?.limit) params.append('limit', options.limit.toString());

    const queryString = params.toString();
    const url = `/api/v1/maintenance/alerts${queryString ? `?${queryString}` : ''}`;
    return apiClient.get<AlertsResponse>(url);
  },

  /**
   * Acknowledge alert
   */
  async acknowledgeAlert(alertId: string): Promise<Alert> {
    return apiClient.post<Alert>(`/api/v1/maintenance/alerts/${alertId}/acknowledge`, {});
  },

  /**
   * Resolve alert
   */
  async resolveAlert(alertId: string): Promise<Alert> {
    return apiClient.post<Alert>(`/api/v1/maintenance/alerts/${alertId}/resolve`, {});
  },

  /**
   * Get alert rules
   */
  async getAlertRules(): Promise<AlertRule[]> {
    return apiClient.get<AlertRule[]>('/api/v1/maintenance/alerts/rules');
  },

  /**
   * Create alert rule
   */
  async createAlertRule(rule: Omit<AlertRule, 'id'>): Promise<AlertRule> {
    return apiClient.post<AlertRule>('/api/v1/maintenance/alerts/rules', rule);
  },

  /**
   * Update alert rule
   */
  async updateAlertRule(ruleId: string, updates: Partial<AlertRule>): Promise<AlertRule> {
    return apiClient.patch<AlertRule>(`/api/v1/maintenance/alerts/rules/${ruleId}`, updates);
  },

  /**
   * Delete alert rule
   */
  async deleteAlertRule(ruleId: string): Promise<void> {
    return apiClient.delete<void>(`/api/v1/maintenance/alerts/rules/${ruleId}`);
  },

  /**
   * Create silence
   */
  async createSilence(silence: Omit<SilenceRule, 'id' | 'created_by'>): Promise<SilenceRule> {
    return apiClient.post<SilenceRule>('/api/v1/maintenance/alerts/silences', silence);
  },

  /**
   * Delete silence
   */
  async deleteSilence(silenceId: string): Promise<void> {
    return apiClient.delete<void>(`/api/v1/maintenance/alerts/silences/${silenceId}`);
  },

  /**
   * Get on-call schedule
   */
  async getOnCallSchedule(): Promise<OnCallSchedule[]> {
    return apiClient.get<OnCallSchedule[]>('/api/v1/maintenance/alerts/on-call');
  },

  // ============================================================================
  // Incident Management
  // ============================================================================

  /**
   * Get incidents
   */
  async getIncidents(options?: {
    status?: string;
    severity?: AlertSeverity;
    limit?: number;
  }): Promise<Incident[]> {
    const params = new URLSearchParams();
    if (options?.status) params.append('status', options.status);
    if (options?.severity) params.append('severity', options.severity);
    if (options?.limit) params.append('limit', options.limit.toString());

    const queryString = params.toString();
    const url = `/api/v1/maintenance/incidents${queryString ? `?${queryString}` : ''}`;
    return apiClient.get<Incident[]>(url);
  },

  /**
   * Get incident
   */
  async getIncident(incidentId: string): Promise<Incident> {
    return apiClient.get<Incident>(`/api/v1/maintenance/incidents/${incidentId}`);
  },

  /**
   * Update incident status
   */
  async updateIncidentStatus(
    incidentId: string,
    status: Incident['status'],
    comment?: string
  ): Promise<Incident> {
    return apiClient.patch<Incident>(`/api/v1/maintenance/incidents/${incidentId}`, {
      status,
      comment,
    });
  },

  // ============================================================================
  // Database Health
  // ============================================================================

  /**
   * Get database health
   */
  async getDatabaseHealth(): Promise<DatabaseHealthResponse> {
    return apiClient.get<DatabaseHealthResponse>('/api/v1/maintenance/database/health');
  },

  /**
   * Get slow queries
   */
  async getSlowQueries(options?: {
    limit?: number;
    min_duration_ms?: number;
  }): Promise<QueryStats[]> {
    const params = new URLSearchParams();
    if (options?.limit) params.append('limit', options.limit.toString());
    if (options?.min_duration_ms) params.append('min_duration_ms', options.min_duration_ms.toString());

    const queryString = params.toString();
    const url = `/api/v1/maintenance/database/slow-queries${queryString ? `?${queryString}` : ''}`;
    return apiClient.get<QueryStats[]>(url);
  },

  /**
   * Get index recommendations
   */
  async getIndexRecommendations(): Promise<IndexRecommendation[]> {
    return apiClient.get<IndexRecommendation[]>('/api/v1/maintenance/database/recommendations');
  },

  /**
   * Apply index recommendation
   */
  async applyIndexRecommendation(
    tableName: string,
    columnNames: string[]
  ): Promise<{ success: boolean; message: string }> {
    return apiClient.post<{ success: boolean; message: string }>(
      '/api/v1/maintenance/database/apply-index',
      { table_name: tableName, column_names: columnNames }
    );
  },
};

export default maintenanceApi;
