/**
 * @fileoverview Maintenance Module
 *
 * Frontend module for JiraFlow Maintenance features:
 * - Deployment Management: Deploy, rollback, monitor deployments
 * - System Monitoring: Metrics, dashboards, health checks
 * - Alert Management: View, acknowledge, silence alerts
 * - Database Health: Query analysis, index recommendations
 *
 * @module lib/maintenance
 *
 * @example
 * // Import types
 * import type { Deployment, Alert, DatabaseHealth } from '@/lib/maintenance';
 *
 * // Import API client
 * import { maintenanceApi } from '@/lib/maintenance';
 *
 * // Import hooks
 * import {
 *   useDeployments,
 *   useAlerts,
 *   useDatabaseHealth,
 *   useMaintenanceDashboard,
 * } from '@/lib/maintenance';
 */

// Types
export type {
  // Deployment
  DeploymentStrategy,
  DeploymentStatus,
  StageStatus,
  EnvironmentType,
  HealthCheckResult,
  Environment,
  Artifact,
  PipelineStage,
  DeploymentConfig,
  Deployment,
  RollbackPlan,
  DeploymentMetrics,
  // Monitoring
  MetricType,
  AlertSeverity,
  AlertStatus,
  ComparisonOperator,
  AggregationType,
  AlertChannel,
  MetricPoint,
  Metric,
  AlertRule,
  Alert,
  AlertGroup,
  SilenceRule,
  OnCallSchedule,
  Incident,
  DashboardPanel,
  Dashboard,
  // Database
  QueryType,
  IndexType,
  HealthStatus,
  QueryStats,
  IndexRecommendation,
  TableStats,
  ConnectionPoolStats,
  DatabaseHealth,
  // API Responses
  DeploymentsResponse,
  MonitoringResponse,
  AlertsResponse,
  DatabaseHealthResponse,
} from './types';

// API Client
export { maintenanceApi, default as maintenanceApiClient } from './api';

// React Hooks
export {
  // Query Keys
  maintenanceKeys,
  // Deployment
  useDeployments,
  useDeployment,
  useDeploymentActions,
  useDeploymentMetrics,
  useEnvironments,
  useArtifacts,
  // Monitoring
  useMonitoringOverview,
  useMetrics,
  useDashboards,
  useDashboard,
  // Alerts
  useAlerts,
  useAlertActions,
  useAlertRules,
  useOnCallSchedule,
  // Incidents
  useIncidents,
  useIncident,
  useIncidentActions,
  // Database
  useDatabaseHealth,
  useSlowQueries,
  useIndexRecommendations,
  // Composite
  useMaintenanceDashboard,
} from './hooks';
