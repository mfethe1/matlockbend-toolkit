/**
 * @fileoverview Maintenance Module React Hooks
 *
 * React hooks for consuming JiraFlow Maintenance features.
 * Built with React Query for caching and real-time updates.
 *
 * @module lib/maintenance/hooks
 *
 * @example
 * import { useDeployments, useAlerts, useDatabaseHealth } from '@/lib/maintenance/hooks';
 *
 * function MaintenanceDashboard() {
 *   const { deployments, isLoading } = useDeployments();
 *   const { alerts, acknowledgeAlert } = useAlerts();
 *   const { health } = useDatabaseHealth();
 *
 *   return (
 *     <div>
 *       <DeploymentList deployments={deployments} />
 *       <AlertList alerts={alerts} onAcknowledge={acknowledgeAlert} />
 *       <DatabaseHealthCard health={health} />
 *     </div>
 *   );
 * }
 */

'use client';

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { maintenanceApi } from './api';
import type {
  DeploymentConfig,
  EnvironmentType,
  AlertSeverity,
  AlertStatus,
  AlertRule,
  SilenceRule,
  Incident,
} from './types';

// ============================================================================
// Query Keys
// ============================================================================

export const maintenanceKeys = {
  all: ['maintenance'] as const,
  // Deployments
  deployments: () => [...maintenanceKeys.all, 'deployments'] as const,
  deployment: (id: string) => [...maintenanceKeys.deployments(), id] as const,
  deploymentMetrics: () => [...maintenanceKeys.all, 'deployment-metrics'] as const,
  environments: () => [...maintenanceKeys.all, 'environments'] as const,
  artifacts: () => [...maintenanceKeys.all, 'artifacts'] as const,
  // Monitoring
  monitoring: () => [...maintenanceKeys.all, 'monitoring'] as const,
  metrics: () => [...maintenanceKeys.all, 'metrics'] as const,
  metricHistory: (name: string) => [...maintenanceKeys.metrics(), name, 'history'] as const,
  dashboards: () => [...maintenanceKeys.all, 'dashboards'] as const,
  dashboard: (id: string) => [...maintenanceKeys.dashboards(), id] as const,
  // Alerts
  alerts: () => [...maintenanceKeys.all, 'alerts'] as const,
  alertRules: () => [...maintenanceKeys.all, 'alert-rules'] as const,
  onCall: () => [...maintenanceKeys.all, 'on-call'] as const,
  // Incidents
  incidents: () => [...maintenanceKeys.all, 'incidents'] as const,
  incident: (id: string) => [...maintenanceKeys.incidents(), id] as const,
  // Database
  databaseHealth: () => [...maintenanceKeys.all, 'database-health'] as const,
  slowQueries: () => [...maintenanceKeys.all, 'slow-queries'] as const,
  indexRecommendations: () => [...maintenanceKeys.all, 'index-recommendations'] as const,
};

// ============================================================================
// Deployment Hooks
// ============================================================================

/**
 * Hook for fetching deployments
 */
export function useDeployments(options?: {
  environment?: EnvironmentType;
  status?: string;
  limit?: number;
  enabled?: boolean;
}) {
  const { enabled = true, ...apiOptions } = options ?? {};

  return useQuery({
    queryKey: maintenanceKeys.deployments(),
    queryFn: () => maintenanceApi.getDeployments(apiOptions),
    enabled,
    staleTime: 30 * 1000, // 30 seconds
    refetchInterval: 60 * 1000, // Refetch every minute
  });
}

/**
 * Hook for fetching single deployment
 */
export function useDeployment(deploymentId: string, options?: { enabled?: boolean }) {
  const { enabled = true } = options ?? {};

  return useQuery({
    queryKey: maintenanceKeys.deployment(deploymentId),
    queryFn: () => maintenanceApi.getDeployment(deploymentId),
    enabled: enabled && !!deploymentId,
    staleTime: 10 * 1000, // 10 seconds
    refetchInterval: 15 * 1000, // Refetch every 15 seconds for active deployments
  });
}

/**
 * Hook for deployment actions
 */
export function useDeploymentActions() {
  const queryClient = useQueryClient();

  const createMutation = useMutation({
    mutationFn: (config: Partial<DeploymentConfig> & {
      environment: EnvironmentType;
      artifact_id: string;
    }) => maintenanceApi.createDeployment(config),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: maintenanceKeys.deployments() });
    },
  });

  const cancelMutation = useMutation({
    mutationFn: (deploymentId: string) => maintenanceApi.cancelDeployment(deploymentId),
    onSuccess: (_, deploymentId) => {
      queryClient.invalidateQueries({ queryKey: maintenanceKeys.deployment(deploymentId) });
      queryClient.invalidateQueries({ queryKey: maintenanceKeys.deployments() });
    },
  });

  const rollbackMutation = useMutation({
    mutationFn: ({
      deploymentId,
      targetVersion,
    }: {
      deploymentId: string;
      targetVersion?: string;
    }) => maintenanceApi.rollbackDeployment(deploymentId, { target_version: targetVersion }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: maintenanceKeys.deployments() });
    },
  });

  return {
    createDeployment: createMutation.mutate,
    createDeploymentAsync: createMutation.mutateAsync,
    isCreating: createMutation.isPending,
    createError: createMutation.error,

    cancelDeployment: cancelMutation.mutate,
    cancelDeploymentAsync: cancelMutation.mutateAsync,
    isCancelling: cancelMutation.isPending,

    rollbackDeployment: rollbackMutation.mutate,
    rollbackDeploymentAsync: rollbackMutation.mutateAsync,
    isRollingBack: rollbackMutation.isPending,
  };
}

/**
 * Hook for deployment metrics
 */
export function useDeploymentMetrics(options?: {
  days?: number;
  environment?: EnvironmentType;
  enabled?: boolean;
}) {
  const { enabled = true, ...apiOptions } = options ?? {};

  return useQuery({
    queryKey: maintenanceKeys.deploymentMetrics(),
    queryFn: () => maintenanceApi.getDeploymentMetrics(apiOptions),
    enabled,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

/**
 * Hook for environments
 */
export function useEnvironments(options?: { enabled?: boolean }) {
  const { enabled = true } = options ?? {};

  return useQuery({
    queryKey: maintenanceKeys.environments(),
    queryFn: () => maintenanceApi.getEnvironments(),
    enabled,
    staleTime: 60 * 1000, // 1 minute
  });
}

/**
 * Hook for artifacts
 */
export function useArtifacts(options?: { limit?: number; enabled?: boolean }) {
  const { enabled = true, ...apiOptions } = options ?? {};

  return useQuery({
    queryKey: maintenanceKeys.artifacts(),
    queryFn: () => maintenanceApi.getArtifacts(apiOptions),
    enabled,
    staleTime: 30 * 1000, // 30 seconds
  });
}

// ============================================================================
// Monitoring Hooks
// ============================================================================

/**
 * Hook for monitoring overview
 */
export function useMonitoringOverview(options?: { enabled?: boolean }) {
  const { enabled = true } = options ?? {};

  return useQuery({
    queryKey: maintenanceKeys.monitoring(),
    queryFn: () => maintenanceApi.getMonitoringOverview(),
    enabled,
    staleTime: 30 * 1000, // 30 seconds
    refetchInterval: 60 * 1000, // Refetch every minute
  });
}

/**
 * Hook for metrics
 */
export function useMetrics(options?: {
  names?: string[];
  labels?: Record<string, string>;
  enabled?: boolean;
}) {
  const { enabled = true, ...apiOptions } = options ?? {};

  return useQuery({
    queryKey: maintenanceKeys.metrics(),
    queryFn: () => maintenanceApi.getMetrics(apiOptions),
    enabled,
    staleTime: 15 * 1000, // 15 seconds
    refetchInterval: 30 * 1000, // Refetch every 30 seconds
  });
}

/**
 * Hook for dashboards
 */
export function useDashboards(options?: { enabled?: boolean }) {
  const { enabled = true } = options ?? {};

  return useQuery({
    queryKey: maintenanceKeys.dashboards(),
    queryFn: () => maintenanceApi.getDashboards(),
    enabled,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

/**
 * Hook for single dashboard
 */
export function useDashboard(dashboardId: string, options?: { enabled?: boolean }) {
  const { enabled = true } = options ?? {};

  return useQuery({
    queryKey: maintenanceKeys.dashboard(dashboardId),
    queryFn: () => maintenanceApi.getDashboard(dashboardId),
    enabled: enabled && !!dashboardId,
    staleTime: 60 * 1000, // 1 minute
  });
}

// ============================================================================
// Alert Hooks
// ============================================================================

/**
 * Hook for fetching alerts
 */
export function useAlerts(options?: {
  status?: AlertStatus;
  severity?: AlertSeverity;
  limit?: number;
  enabled?: boolean;
}) {
  const { enabled = true, ...apiOptions } = options ?? {};

  return useQuery({
    queryKey: maintenanceKeys.alerts(),
    queryFn: () => maintenanceApi.getAlerts(apiOptions),
    enabled,
    staleTime: 15 * 1000, // 15 seconds
    refetchInterval: 30 * 1000, // Refetch every 30 seconds
  });
}

/**
 * Hook for alert actions
 */
export function useAlertActions() {
  const queryClient = useQueryClient();

  const acknowledgeMutation = useMutation({
    mutationFn: (alertId: string) => maintenanceApi.acknowledgeAlert(alertId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: maintenanceKeys.alerts() });
    },
  });

  const resolveMutation = useMutation({
    mutationFn: (alertId: string) => maintenanceApi.resolveAlert(alertId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: maintenanceKeys.alerts() });
    },
  });

  const createSilenceMutation = useMutation({
    mutationFn: (silence: Omit<SilenceRule, 'id' | 'created_by'>) =>
      maintenanceApi.createSilence(silence),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: maintenanceKeys.alerts() });
    },
  });

  return {
    acknowledgeAlert: acknowledgeMutation.mutate,
    acknowledgeAlertAsync: acknowledgeMutation.mutateAsync,
    isAcknowledging: acknowledgeMutation.isPending,

    resolveAlert: resolveMutation.mutate,
    resolveAlertAsync: resolveMutation.mutateAsync,
    isResolving: resolveMutation.isPending,

    createSilence: createSilenceMutation.mutate,
    createSilenceAsync: createSilenceMutation.mutateAsync,
    isCreatingSilence: createSilenceMutation.isPending,
  };
}

/**
 * Hook for alert rules
 */
export function useAlertRules(options?: { enabled?: boolean }) {
  const { enabled = true } = options ?? {};
  const queryClient = useQueryClient();

  const rulesQuery = useQuery({
    queryKey: maintenanceKeys.alertRules(),
    queryFn: () => maintenanceApi.getAlertRules(),
    enabled,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });

  const createMutation = useMutation({
    mutationFn: (rule: Omit<AlertRule, 'id'>) => maintenanceApi.createAlertRule(rule),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: maintenanceKeys.alertRules() });
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ ruleId, updates }: { ruleId: string; updates: Partial<AlertRule> }) =>
      maintenanceApi.updateAlertRule(ruleId, updates),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: maintenanceKeys.alertRules() });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (ruleId: string) => maintenanceApi.deleteAlertRule(ruleId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: maintenanceKeys.alertRules() });
    },
  });

  return {
    rules: rulesQuery.data,
    isLoading: rulesQuery.isLoading,
    error: rulesQuery.error,

    createRule: createMutation.mutate,
    isCreating: createMutation.isPending,

    updateRule: updateMutation.mutate,
    isUpdating: updateMutation.isPending,

    deleteRule: deleteMutation.mutate,
    isDeleting: deleteMutation.isPending,
  };
}

/**
 * Hook for on-call schedule
 */
export function useOnCallSchedule(options?: { enabled?: boolean }) {
  const { enabled = true } = options ?? {};

  return useQuery({
    queryKey: maintenanceKeys.onCall(),
    queryFn: () => maintenanceApi.getOnCallSchedule(),
    enabled,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

// ============================================================================
// Incident Hooks
// ============================================================================

/**
 * Hook for fetching incidents
 */
export function useIncidents(options?: {
  status?: string;
  severity?: AlertSeverity;
  limit?: number;
  enabled?: boolean;
}) {
  const { enabled = true, ...apiOptions } = options ?? {};

  return useQuery({
    queryKey: maintenanceKeys.incidents(),
    queryFn: () => maintenanceApi.getIncidents(apiOptions),
    enabled,
    staleTime: 30 * 1000, // 30 seconds
    refetchInterval: 60 * 1000, // Refetch every minute
  });
}

/**
 * Hook for single incident
 */
export function useIncident(incidentId: string, options?: { enabled?: boolean }) {
  const { enabled = true } = options ?? {};

  return useQuery({
    queryKey: maintenanceKeys.incident(incidentId),
    queryFn: () => maintenanceApi.getIncident(incidentId),
    enabled: enabled && !!incidentId,
    staleTime: 15 * 1000, // 15 seconds
    refetchInterval: 30 * 1000, // Refetch every 30 seconds for active incidents
  });
}

/**
 * Hook for incident actions
 */
export function useIncidentActions() {
  const queryClient = useQueryClient();

  const updateStatusMutation = useMutation({
    mutationFn: ({
      incidentId,
      status,
      comment,
    }: {
      incidentId: string;
      status: Incident['status'];
      comment?: string;
    }) => maintenanceApi.updateIncidentStatus(incidentId, status, comment),
    onSuccess: (_, { incidentId }) => {
      queryClient.invalidateQueries({ queryKey: maintenanceKeys.incident(incidentId) });
      queryClient.invalidateQueries({ queryKey: maintenanceKeys.incidents() });
    },
  });

  return {
    updateStatus: updateStatusMutation.mutate,
    updateStatusAsync: updateStatusMutation.mutateAsync,
    isUpdating: updateStatusMutation.isPending,
  };
}

// ============================================================================
// Database Health Hooks
// ============================================================================

/**
 * Hook for database health
 */
export function useDatabaseHealth(options?: { enabled?: boolean }) {
  const { enabled = true } = options ?? {};

  return useQuery({
    queryKey: maintenanceKeys.databaseHealth(),
    queryFn: () => maintenanceApi.getDatabaseHealth(),
    enabled,
    staleTime: 60 * 1000, // 1 minute
    refetchInterval: 2 * 60 * 1000, // Refetch every 2 minutes
  });
}

/**
 * Hook for slow queries
 */
export function useSlowQueries(options?: {
  limit?: number;
  min_duration_ms?: number;
  enabled?: boolean;
}) {
  const { enabled = true, ...apiOptions } = options ?? {};

  return useQuery({
    queryKey: maintenanceKeys.slowQueries(),
    queryFn: () => maintenanceApi.getSlowQueries(apiOptions),
    enabled,
    staleTime: 60 * 1000, // 1 minute
  });
}

/**
 * Hook for index recommendations
 */
export function useIndexRecommendations(options?: { enabled?: boolean }) {
  const { enabled = true } = options ?? {};
  const queryClient = useQueryClient();

  const recommendationsQuery = useQuery({
    queryKey: maintenanceKeys.indexRecommendations(),
    queryFn: () => maintenanceApi.getIndexRecommendations(),
    enabled,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });

  const applyMutation = useMutation({
    mutationFn: ({ tableName, columnNames }: { tableName: string; columnNames: string[] }) =>
      maintenanceApi.applyIndexRecommendation(tableName, columnNames),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: maintenanceKeys.indexRecommendations() });
      queryClient.invalidateQueries({ queryKey: maintenanceKeys.databaseHealth() });
    },
  });

  return {
    recommendations: recommendationsQuery.data,
    isLoading: recommendationsQuery.isLoading,
    error: recommendationsQuery.error,

    applyRecommendation: applyMutation.mutate,
    applyRecommendationAsync: applyMutation.mutateAsync,
    isApplying: applyMutation.isPending,
  };
}

// ============================================================================
// Composite Hooks
// ============================================================================

/**
 * Hook for maintenance dashboard overview
 */
export function useMaintenanceDashboard(options?: { enabled?: boolean }) {
  const { enabled = true } = options ?? {};

  const deployments = useDeployments({ enabled });
  const monitoring = useMonitoringOverview({ enabled });
  const alerts = useAlerts({ enabled });
  const databaseHealth = useDatabaseHealth({ enabled });

  const isLoading =
    deployments.isLoading ||
    monitoring.isLoading ||
    alerts.isLoading ||
    databaseHealth.isLoading;

  const hasError =
    deployments.error || monitoring.error || alerts.error || databaseHealth.error;

  return {
    deployments: deployments.data,
    monitoring: monitoring.data,
    alerts: alerts.data,
    databaseHealth: databaseHealth.data,

    isLoading,
    hasError,

    refetchAll: () => {
      deployments.refetch();
      monitoring.refetch();
      alerts.refetch();
      databaseHealth.refetch();
    },
  };
}
