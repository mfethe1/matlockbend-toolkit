/**
 * @fileoverview 10X Excellence Module
 *
 * Frontend module for JiraFlow 10X Excellence features:
 * - Predictive Analytics: ML-powered forecasting and anomaly detection
 * - Workload Optimization: Intelligent work assignment and capacity planning
 * - Smart Notifications: Priority-based, context-aware notifications
 * - Performance Insights: Bottleneck detection and optimization recommendations
 *
 * @module lib/excellence
 *
 * @example
 * // Import types
 * import type { Prediction, Recommendation, WorkloadMetrics } from '@/lib/excellence';
 *
 * // Import API client
 * import { excellenceApi } from '@/lib/excellence';
 *
 * // Import hooks
 * import {
 *   usePredictions,
 *   useWorkloadOptimization,
 *   useNotifications,
 *   usePerformanceReport,
 * } from '@/lib/excellence';
 */

// Types
export type {
  // Predictive Analytics
  PredictionType,
  TrendDirection,
  AnomalyType,
  ConfidenceLevel,
  TimeSeriesPoint,
  TimeSeries,
  Prediction,
  Forecast,
  TrendAnalysis,
  Anomaly,
  Recommendation,
  // Workload Optimization
  SkillLevel,
  WorkItemPriority,
  WorkItemStatus,
  AllocationStrategy,
  Skill,
  TeamMember,
  WorkItem,
  Assignment,
  WorkloadMetrics,
  OptimizationResult,
  // Smart Notifications
  NotificationPriority,
  NotificationCategory,
  DeliveryChannel,
  Notification,
  NotificationPreferences,
  // Performance Insights
  MetricType,
  BottleneckType,
  PerformanceMetric,
  Bottleneck,
  PerformanceReport,
  // API Responses
  PredictionsResponse,
  WorkloadResponse,
  NotificationsResponse,
  PerformanceResponse,
} from './types';

// API Client
export { excellenceApi, default as excellenceApiClient } from './api';

// React Hooks
export {
  // Query Keys
  excellenceKeys,
  // Predictive Analytics
  usePredictions,
  useForecast,
  useAnomalies,
  useRecommendations,
  // Workload Optimization
  useWorkload,
  useWorkloadMetrics,
  useWorkloadOptimization,
  // Smart Notifications
  useNotifications,
  useNotificationActions,
  useNotificationPreferences,
  // Performance Insights
  usePerformanceReport,
  useBottlenecks,
  // Composite
  useExcellenceDashboard,
} from './hooks';
