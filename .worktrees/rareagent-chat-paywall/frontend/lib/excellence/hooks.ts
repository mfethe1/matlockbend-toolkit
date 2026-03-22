/**
 * @fileoverview 10X Excellence React Hooks
 *
 * React hooks for consuming JiraFlow 10X Excellence features.
 * Built with React Query for caching and optimistic updates.
 *
 * @module lib/excellence/hooks
 *
 * @example
 * import { usePredictions, useWorkloadOptimization } from '@/lib/excellence/hooks';
 *
 * function Dashboard() {
 *   const { predictions, isLoading } = usePredictions('project-123');
 *   const { optimize, isOptimizing } = useWorkloadOptimization('team-123');
 *
 *   return (
 *     <div>
 *       {predictions?.map(p => <PredictionCard key={p.id} prediction={p} />)}
 *       <button onClick={() => optimize()} disabled={isOptimizing}>
 *         Optimize Workload
 *       </button>
 *     </div>
 *   );
 * }
 */

'use client';

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { excellenceApi } from './api';
import type {
  PredictionType,
  AllocationStrategy,
  PredictionsResponse,
  WorkloadResponse,
  NotificationsResponse,
  PerformanceResponse,
  NotificationPreferences,
  OptimizationResult,
} from './types';

// ============================================================================
// Query Keys
// ============================================================================

export const excellenceKeys = {
  all: ['excellence'] as const,
  predictions: (projectId: string) => [...excellenceKeys.all, 'predictions', projectId] as const,
  forecast: (projectId: string, metricType: PredictionType) =>
    [...excellenceKeys.all, 'forecast', projectId, metricType] as const,
  anomalies: (projectId: string) => [...excellenceKeys.all, 'anomalies', projectId] as const,
  recommendations: (projectId: string) =>
    [...excellenceKeys.all, 'recommendations', projectId] as const,
  workload: (teamId: string) => [...excellenceKeys.all, 'workload', teamId] as const,
  workloadMetrics: (teamId: string) =>
    [...excellenceKeys.all, 'workload', teamId, 'metrics'] as const,
  notifications: () => [...excellenceKeys.all, 'notifications'] as const,
  notificationPreferences: () =>
    [...excellenceKeys.all, 'notifications', 'preferences'] as const,
  performance: (projectId: string) => [...excellenceKeys.all, 'performance', projectId] as const,
  bottlenecks: (projectId: string) =>
    [...excellenceKeys.all, 'performance', projectId, 'bottlenecks'] as const,
};

// ============================================================================
// Predictive Analytics Hooks
// ============================================================================

/**
 * Hook for fetching predictions
 */
export function usePredictions(
  projectId: string,
  options?: {
    types?: PredictionType[];
    include_forecast?: boolean;
    include_anomalies?: boolean;
    enabled?: boolean;
  }
) {
  const { enabled = true, ...apiOptions } = options ?? {};

  return useQuery({
    queryKey: excellenceKeys.predictions(projectId),
    queryFn: () => excellenceApi.getPredictions(projectId, apiOptions),
    enabled: enabled && !!projectId,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

/**
 * Hook for fetching forecast
 */
export function useForecast(
  projectId: string,
  metricType: PredictionType,
  options?: {
    horizon_days?: number;
    enabled?: boolean;
  }
) {
  const { enabled = true, ...apiOptions } = options ?? {};

  return useQuery({
    queryKey: excellenceKeys.forecast(projectId, metricType),
    queryFn: () => excellenceApi.getForecast(projectId, metricType, apiOptions),
    enabled: enabled && !!projectId && !!metricType,
    staleTime: 10 * 60 * 1000, // 10 minutes
  });
}

/**
 * Hook for fetching anomalies
 */
export function useAnomalies(
  projectId: string,
  options?: {
    severity?: 'critical' | 'warning' | 'info';
    since?: string;
    enabled?: boolean;
  }
) {
  const { enabled = true, ...apiOptions } = options ?? {};

  return useQuery({
    queryKey: excellenceKeys.anomalies(projectId),
    queryFn: () => excellenceApi.getAnomalies(projectId, apiOptions),
    enabled: enabled && !!projectId,
    staleTime: 2 * 60 * 1000, // 2 minutes
  });
}

/**
 * Hook for fetching recommendations
 */
export function useRecommendations(
  projectId: string,
  options?: {
    category?: string;
    priority?: 'high' | 'medium' | 'low';
    limit?: number;
    enabled?: boolean;
  }
) {
  const { enabled = true, ...apiOptions } = options ?? {};

  return useQuery({
    queryKey: excellenceKeys.recommendations(projectId),
    queryFn: () => excellenceApi.getRecommendations(projectId, apiOptions),
    enabled: enabled && !!projectId,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

// ============================================================================
// Workload Optimization Hooks
// ============================================================================

/**
 * Hook for fetching workload data
 */
export function useWorkload(teamId: string, options?: { enabled?: boolean }) {
  const { enabled = true } = options ?? {};

  return useQuery({
    queryKey: excellenceKeys.workload(teamId),
    queryFn: () => excellenceApi.getWorkload(teamId),
    enabled: enabled && !!teamId,
    staleTime: 2 * 60 * 1000, // 2 minutes
  });
}

/**
 * Hook for fetching workload metrics
 */
export function useWorkloadMetrics(teamId: string, options?: { enabled?: boolean }) {
  const { enabled = true } = options ?? {};

  return useQuery({
    queryKey: excellenceKeys.workloadMetrics(teamId),
    queryFn: () => excellenceApi.getWorkloadMetrics(teamId),
    enabled: enabled && !!teamId,
    staleTime: 1 * 60 * 1000, // 1 minute
  });
}

/**
 * Hook for workload optimization
 */
export function useWorkloadOptimization(teamId: string) {
  const queryClient = useQueryClient();

  const optimizeMutation = useMutation({
    mutationFn: (options?: {
      strategy?: AllocationStrategy;
      work_item_ids?: string[];
      dry_run?: boolean;
    }) => excellenceApi.optimizeWorkload(teamId, options),
    onSuccess: () => {
      // Invalidate workload queries to refetch
      queryClient.invalidateQueries({ queryKey: excellenceKeys.workload(teamId) });
      queryClient.invalidateQueries({ queryKey: excellenceKeys.workloadMetrics(teamId) });
    },
  });

  const applyMutation = useMutation({
    mutationFn: (optimizationId: string) =>
      excellenceApi.applyOptimization(teamId, optimizationId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: excellenceKeys.workload(teamId) });
      queryClient.invalidateQueries({ queryKey: excellenceKeys.workloadMetrics(teamId) });
    },
  });

  return {
    optimize: optimizeMutation.mutate,
    optimizeAsync: optimizeMutation.mutateAsync,
    isOptimizing: optimizeMutation.isPending,
    optimizationResult: optimizeMutation.data,
    optimizationError: optimizeMutation.error,

    apply: applyMutation.mutate,
    applyAsync: applyMutation.mutateAsync,
    isApplying: applyMutation.isPending,
    applyError: applyMutation.error,

    reset: () => {
      optimizeMutation.reset();
      applyMutation.reset();
    },
  };
}

// ============================================================================
// Smart Notifications Hooks
// ============================================================================

/**
 * Hook for fetching notifications
 */
export function useNotifications(options?: {
  unread_only?: boolean;
  category?: string;
  limit?: number;
  enabled?: boolean;
}) {
  const { enabled = true, ...apiOptions } = options ?? {};

  return useQuery({
    queryKey: excellenceKeys.notifications(),
    queryFn: () => excellenceApi.getNotifications(apiOptions),
    enabled,
    staleTime: 30 * 1000, // 30 seconds
    refetchInterval: 60 * 1000, // Refetch every minute
  });
}

/**
 * Hook for notification actions
 */
export function useNotificationActions() {
  const queryClient = useQueryClient();

  const markReadMutation = useMutation({
    mutationFn: (notificationId: string) => excellenceApi.markNotificationRead(notificationId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: excellenceKeys.notifications() });
    },
  });

  const markAllReadMutation = useMutation({
    mutationFn: () => excellenceApi.markAllNotificationsRead(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: excellenceKeys.notifications() });
    },
  });

  return {
    markRead: markReadMutation.mutate,
    markReadAsync: markReadMutation.mutateAsync,
    isMarkingRead: markReadMutation.isPending,

    markAllRead: markAllReadMutation.mutate,
    markAllReadAsync: markAllReadMutation.mutateAsync,
    isMarkingAllRead: markAllReadMutation.isPending,
  };
}

/**
 * Hook for notification preferences
 */
export function useNotificationPreferences() {
  const queryClient = useQueryClient();

  const preferencesQuery = useQuery({
    queryKey: excellenceKeys.notificationPreferences(),
    queryFn: () => excellenceApi.getNotificationPreferences(),
    staleTime: 5 * 60 * 1000, // 5 minutes
  });

  const updateMutation = useMutation({
    mutationFn: (preferences: Partial<NotificationPreferences>) =>
      excellenceApi.updateNotificationPreferences(preferences),
    onSuccess: (data) => {
      queryClient.setQueryData(excellenceKeys.notificationPreferences(), data);
    },
  });

  return {
    preferences: preferencesQuery.data,
    isLoading: preferencesQuery.isLoading,
    error: preferencesQuery.error,

    updatePreferences: updateMutation.mutate,
    updatePreferencesAsync: updateMutation.mutateAsync,
    isUpdating: updateMutation.isPending,
    updateError: updateMutation.error,
  };
}

// ============================================================================
// Performance Insights Hooks
// ============================================================================

/**
 * Hook for fetching performance report
 */
export function usePerformanceReport(
  projectId: string,
  options?: {
    period_days?: number;
    include_history?: boolean;
    enabled?: boolean;
  }
) {
  const { enabled = true, ...apiOptions } = options ?? {};

  return useQuery({
    queryKey: excellenceKeys.performance(projectId),
    queryFn: () => excellenceApi.getPerformanceReport(projectId, apiOptions),
    enabled: enabled && !!projectId,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

/**
 * Hook for fetching bottlenecks
 */
export function useBottlenecks(
  projectId: string,
  options?: {
    severity?: 'critical' | 'high' | 'medium' | 'low';
    enabled?: boolean;
  }
) {
  const { enabled = true, ...apiOptions } = options ?? {};

  return useQuery({
    queryKey: excellenceKeys.bottlenecks(projectId),
    queryFn: () => excellenceApi.getBottlenecks(projectId, apiOptions),
    enabled: enabled && !!projectId,
    staleTime: 2 * 60 * 1000, // 2 minutes
  });
}

// ============================================================================
// Composite Hooks
// ============================================================================

/**
 * Hook for dashboard overview combining multiple excellence features
 */
export function useExcellenceDashboard(
  projectId: string,
  teamId: string,
  options?: { enabled?: boolean }
) {
  const { enabled = true } = options ?? {};

  const predictions = usePredictions(projectId, { enabled });
  const workload = useWorkload(teamId, { enabled });
  const notifications = useNotifications({ enabled });
  const performance = usePerformanceReport(projectId, { enabled });

  const isLoading =
    predictions.isLoading ||
    workload.isLoading ||
    notifications.isLoading ||
    performance.isLoading;

  const hasError =
    predictions.error || workload.error || notifications.error || performance.error;

  return {
    predictions: predictions.data,
    workload: workload.data,
    notifications: notifications.data,
    performance: performance.data,

    isLoading,
    hasError,

    refetchAll: () => {
      predictions.refetch();
      workload.refetch();
      notifications.refetch();
      performance.refetch();
    },
  };
}
