/**
 * @fileoverview 10X Excellence API Client
 *
 * API client for JiraFlow 10X Excellence features.
 * Provides methods for predictive analytics, workload optimization,
 * smart notifications, and performance insights.
 *
 * @module lib/excellence/api
 *
 * @example
 * import { excellenceApi } from '@/lib/excellence/api';
 *
 * // Get predictions
 * const predictions = await excellenceApi.getPredictions('project-123');
 *
 * // Optimize workload
 * const result = await excellenceApi.optimizeWorkload('team-123');
 */

import { apiClient } from '@/lib/api';
import type {
  Prediction,
  Forecast,
  TrendAnalysis,
  Anomaly,
  Recommendation,
  PredictionType,
  TeamMember,
  WorkItem,
  WorkloadMetrics,
  OptimizationResult,
  AllocationStrategy,
  Notification,
  NotificationPreferences,
  PerformanceReport,
  PredictionsResponse,
  WorkloadResponse,
  NotificationsResponse,
  PerformanceResponse,
} from './types';

/**
 * Excellence API client
 */
export const excellenceApi = {
  // ============================================================================
  // Predictive Analytics
  // ============================================================================

  /**
   * Get predictions for a project
   */
  async getPredictions(
    projectId: string,
    options?: {
      types?: PredictionType[];
      include_forecast?: boolean;
      include_anomalies?: boolean;
    }
  ): Promise<PredictionsResponse> {
    const params = new URLSearchParams();
    if (options?.types) {
      params.append('types', options.types.join(','));
    }
    if (options?.include_forecast) {
      params.append('include_forecast', 'true');
    }
    if (options?.include_anomalies) {
      params.append('include_anomalies', 'true');
    }

    const queryString = params.toString();
    const url = `/api/v1/excellence/predictions/${projectId}${queryString ? `?${queryString}` : ''}`;
    return apiClient.get<PredictionsResponse>(url);
  },

  /**
   * Get forecast for a specific metric
   */
  async getForecast(
    projectId: string,
    metricType: PredictionType,
    options?: {
      horizon_days?: number;
    }
  ): Promise<Forecast> {
    const params = new URLSearchParams();
    params.append('metric_type', metricType);
    if (options?.horizon_days) {
      params.append('horizon_days', options.horizon_days.toString());
    }

    return apiClient.get<Forecast>(
      `/api/v1/excellence/forecast/${projectId}?${params.toString()}`
    );
  },

  /**
   * Get trend analysis
   */
  async getTrendAnalysis(
    projectId: string,
    metricType: PredictionType,
    options?: {
      period_days?: number;
    }
  ): Promise<TrendAnalysis> {
    const params = new URLSearchParams();
    params.append('metric_type', metricType);
    if (options?.period_days) {
      params.append('period_days', options.period_days.toString());
    }

    return apiClient.get<TrendAnalysis>(
      `/api/v1/excellence/trends/${projectId}?${params.toString()}`
    );
  },

  /**
   * Get detected anomalies
   */
  async getAnomalies(
    projectId: string,
    options?: {
      severity?: 'critical' | 'warning' | 'info';
      since?: string;
    }
  ): Promise<Anomaly[]> {
    const params = new URLSearchParams();
    if (options?.severity) {
      params.append('severity', options.severity);
    }
    if (options?.since) {
      params.append('since', options.since);
    }

    const queryString = params.toString();
    const url = `/api/v1/excellence/anomalies/${projectId}${queryString ? `?${queryString}` : ''}`;
    return apiClient.get<Anomaly[]>(url);
  },

  /**
   * Get recommendations
   */
  async getRecommendations(
    projectId: string,
    options?: {
      category?: string;
      priority?: 'high' | 'medium' | 'low';
      limit?: number;
    }
  ): Promise<Recommendation[]> {
    const params = new URLSearchParams();
    if (options?.category) {
      params.append('category', options.category);
    }
    if (options?.priority) {
      params.append('priority', options.priority);
    }
    if (options?.limit) {
      params.append('limit', options.limit.toString());
    }

    const queryString = params.toString();
    const url = `/api/v1/excellence/recommendations/${projectId}${queryString ? `?${queryString}` : ''}`;
    return apiClient.get<Recommendation[]>(url);
  },

  // ============================================================================
  // Workload Optimization
  // ============================================================================

  /**
   * Get workload data for a team
   */
  async getWorkload(teamId: string): Promise<WorkloadResponse> {
    return apiClient.get<WorkloadResponse>(`/api/v1/excellence/workload/${teamId}`);
  },

  /**
   * Get team members with their capacity
   */
  async getTeamMembers(teamId: string): Promise<TeamMember[]> {
    return apiClient.get<TeamMember[]>(`/api/v1/excellence/workload/${teamId}/members`);
  },

  /**
   * Get work items for optimization
   */
  async getWorkItems(
    teamId: string,
    options?: {
      status?: string[];
      unassigned_only?: boolean;
    }
  ): Promise<WorkItem[]> {
    const params = new URLSearchParams();
    if (options?.status) {
      params.append('status', options.status.join(','));
    }
    if (options?.unassigned_only) {
      params.append('unassigned_only', 'true');
    }

    const queryString = params.toString();
    const url = `/api/v1/excellence/workload/${teamId}/items${queryString ? `?${queryString}` : ''}`;
    return apiClient.get<WorkItem[]>(url);
  },

  /**
   * Get workload metrics
   */
  async getWorkloadMetrics(teamId: string): Promise<WorkloadMetrics> {
    return apiClient.get<WorkloadMetrics>(`/api/v1/excellence/workload/${teamId}/metrics`);
  },

  /**
   * Optimize workload assignments
   */
  async optimizeWorkload(
    teamId: string,
    options?: {
      strategy?: AllocationStrategy;
      work_item_ids?: string[];
      dry_run?: boolean;
    }
  ): Promise<OptimizationResult> {
    return apiClient.post<OptimizationResult>(
      `/api/v1/excellence/workload/${teamId}/optimize`,
      options
    );
  },

  /**
   * Apply optimization result
   */
  async applyOptimization(
    teamId: string,
    optimizationId: string
  ): Promise<{ success: boolean; applied_count: number }> {
    return apiClient.post<{ success: boolean; applied_count: number }>(
      `/api/v1/excellence/workload/${teamId}/apply`,
      { optimization_id: optimizationId }
    );
  },

  // ============================================================================
  // Smart Notifications
  // ============================================================================

  /**
   * Get notifications
   */
  async getNotifications(
    options?: {
      unread_only?: boolean;
      category?: string;
      limit?: number;
      offset?: number;
    }
  ): Promise<NotificationsResponse> {
    const params = new URLSearchParams();
    if (options?.unread_only) {
      params.append('unread_only', 'true');
    }
    if (options?.category) {
      params.append('category', options.category);
    }
    if (options?.limit) {
      params.append('limit', options.limit.toString());
    }
    if (options?.offset) {
      params.append('offset', options.offset.toString());
    }

    const queryString = params.toString();
    const url = `/api/v1/excellence/notifications${queryString ? `?${queryString}` : ''}`;
    return apiClient.get<NotificationsResponse>(url);
  },

  /**
   * Mark notification as read
   */
  async markNotificationRead(notificationId: string): Promise<void> {
    return apiClient.post<void>(`/api/v1/excellence/notifications/${notificationId}/read`, {});
  },

  /**
   * Mark all notifications as read
   */
  async markAllNotificationsRead(): Promise<{ marked_count: number }> {
    return apiClient.post<{ marked_count: number }>(
      '/api/v1/excellence/notifications/read-all',
      {}
    );
  },

  /**
   * Get notification preferences
   */
  async getNotificationPreferences(): Promise<NotificationPreferences> {
    return apiClient.get<NotificationPreferences>('/api/v1/excellence/notifications/preferences');
  },

  /**
   * Update notification preferences
   */
  async updateNotificationPreferences(
    preferences: Partial<NotificationPreferences>
  ): Promise<NotificationPreferences> {
    return apiClient.patch<NotificationPreferences>(
      '/api/v1/excellence/notifications/preferences',
      preferences
    );
  },

  // ============================================================================
  // Performance Insights
  // ============================================================================

  /**
   * Get performance report
   */
  async getPerformanceReport(
    projectId: string,
    options?: {
      period_days?: number;
      include_history?: boolean;
    }
  ): Promise<PerformanceResponse> {
    const params = new URLSearchParams();
    if (options?.period_days) {
      params.append('period_days', options.period_days.toString());
    }
    if (options?.include_history) {
      params.append('include_history', 'true');
    }

    const queryString = params.toString();
    const url = `/api/v1/excellence/performance/${projectId}${queryString ? `?${queryString}` : ''}`;
    return apiClient.get<PerformanceResponse>(url);
  },

  /**
   * Get bottleneck analysis
   */
  async getBottlenecks(
    projectId: string,
    options?: {
      severity?: 'critical' | 'high' | 'medium' | 'low';
    }
  ): Promise<import('./types').Bottleneck[]> {
    const params = new URLSearchParams();
    if (options?.severity) {
      params.append('severity', options.severity);
    }

    const queryString = params.toString();
    const url = `/api/v1/excellence/performance/${projectId}/bottlenecks${queryString ? `?${queryString}` : ''}`;
    return apiClient.get<import('./types').Bottleneck[]>(url);
  },

  /**
   * Get performance metrics
   */
  async getPerformanceMetrics(
    projectId: string,
    metricTypes?: import('./types').MetricType[]
  ): Promise<import('./types').PerformanceMetric[]> {
    const params = new URLSearchParams();
    if (metricTypes) {
      params.append('types', metricTypes.join(','));
    }

    const queryString = params.toString();
    const url = `/api/v1/excellence/performance/${projectId}/metrics${queryString ? `?${queryString}` : ''}`;
    return apiClient.get<import('./types').PerformanceMetric[]>(url);
  },
};

export default excellenceApi;
