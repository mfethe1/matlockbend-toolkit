/**
 * @fileoverview Maintenance Module Types
 *
 * TypeScript types for the JiraFlow Maintenance features:
 * - Deployment management
 * - System monitoring
 * - Alert management
 * - Database health
 *
 * @module lib/maintenance/types
 */

// ============================================================================
// Deployment Types
// ============================================================================

/**
 * Deployment strategy
 */
export type DeploymentStrategy = 'rolling' | 'blue_green' | 'canary' | 'recreate';

/**
 * Deployment status
 */
export type DeploymentStatus =
  | 'pending'
  | 'in_progress'
  | 'succeeded'
  | 'failed'
  | 'rolled_back'
  | 'cancelled';

/**
 * Pipeline stage status
 */
export type StageStatus = 'pending' | 'running' | 'succeeded' | 'failed' | 'skipped';

/**
 * Environment type
 */
export type EnvironmentType = 'development' | 'staging' | 'production';

/**
 * Health check result
 */
export interface HealthCheckResult {
  name: string;
  status: 'healthy' | 'unhealthy' | 'degraded';
  latency_ms: number;
  message?: string;
  timestamp: string;
}

/**
 * Environment configuration
 */
export interface Environment {
  id: string;
  name: string;
  type: EnvironmentType;
  url: string;
  health_status: 'healthy' | 'unhealthy' | 'degraded';
  last_deployment?: string;
  current_version?: string;
}

/**
 * Deployment artifact
 */
export interface Artifact {
  id: string;
  name: string;
  version: string;
  build_number: string;
  commit_sha: string;
  created_at: string;
  size_bytes: number;
  metadata?: Record<string, unknown>;
}

/**
 * Pipeline stage
 */
export interface PipelineStage {
  name: string;
  status: StageStatus;
  started_at?: string;
  completed_at?: string;
  duration_ms?: number;
  logs_url?: string;
  error_message?: string;
}

/**
 * Deployment configuration
 */
export interface DeploymentConfig {
  strategy: DeploymentStrategy;
  environment: EnvironmentType;
  artifact_id: string;
  auto_rollback: boolean;
  health_check_timeout_seconds: number;
  notification_channels: string[];
}

/**
 * Deployment record
 */
export interface Deployment {
  id: string;
  status: DeploymentStatus;
  environment: Environment;
  artifact: Artifact;
  config: DeploymentConfig;
  stages: PipelineStage[];
  started_at: string;
  completed_at?: string;
  duration_ms?: number;
  triggered_by: string;
  rollback_deployment_id?: string;
}

/**
 * Rollback plan
 */
export interface RollbackPlan {
  deployment_id: string;
  target_version: string;
  estimated_duration_ms: number;
  affected_services: string[];
  risks: string[];
}

/**
 * Deployment metrics
 */
export interface DeploymentMetrics {
  total_deployments: number;
  success_rate: number;
  average_duration_ms: number;
  rollback_rate: number;
  deployments_by_environment: Record<EnvironmentType, number>;
  recent_deployments: Deployment[];
}

// ============================================================================
// Monitoring Types
// ============================================================================

/**
 * Metric type
 */
export type MetricType = 'counter' | 'gauge' | 'histogram' | 'summary';

/**
 * Alert severity
 */
export type AlertSeverity = 'critical' | 'warning' | 'info';

/**
 * Alert status
 */
export type AlertStatus = 'firing' | 'resolved' | 'silenced' | 'acknowledged';

/**
 * Comparison operator for alert rules
 */
export type ComparisonOperator = 'gt' | 'gte' | 'lt' | 'lte' | 'eq' | 'neq';

/**
 * Aggregation type
 */
export type AggregationType = 'sum' | 'avg' | 'min' | 'max' | 'count' | 'p50' | 'p95' | 'p99';

/**
 * Alert channel
 */
export type AlertChannel = 'email' | 'slack' | 'pagerduty' | 'webhook';

/**
 * Metric data point
 */
export interface MetricPoint {
  timestamp: string;
  value: number;
  labels?: Record<string, string>;
}

/**
 * Metric definition
 */
export interface Metric {
  name: string;
  type: MetricType;
  description: string;
  unit: string;
  labels: string[];
  current_value: number;
  trend: 'up' | 'down' | 'stable';
}

/**
 * Alert rule definition
 */
export interface AlertRule {
  id: string;
  name: string;
  description: string;
  metric_name: string;
  operator: ComparisonOperator;
  threshold: number;
  duration_seconds: number;
  severity: AlertSeverity;
  channels: AlertChannel[];
  enabled: boolean;
  labels?: Record<string, string>;
}

/**
 * Alert instance
 */
export interface Alert {
  id: string;
  rule: AlertRule;
  status: AlertStatus;
  value: number;
  started_at: string;
  resolved_at?: string;
  acknowledged_by?: string;
  acknowledged_at?: string;
  annotations?: Record<string, string>;
}

/**
 * Alert group
 */
export interface AlertGroup {
  key: string;
  alerts: Alert[];
  severity: AlertSeverity;
  count: number;
}

/**
 * Silence rule
 */
export interface SilenceRule {
  id: string;
  matchers: Record<string, string>;
  starts_at: string;
  ends_at: string;
  created_by: string;
  comment?: string;
}

/**
 * On-call schedule entry
 */
export interface OnCallSchedule {
  id: string;
  user_id: string;
  user_name: string;
  user_email: string;
  starts_at: string;
  ends_at: string;
  is_current: boolean;
}

/**
 * Incident record
 */
export interface Incident {
  id: string;
  title: string;
  description: string;
  severity: AlertSeverity;
  status: 'open' | 'investigating' | 'mitigating' | 'resolved' | 'closed';
  alerts: Alert[];
  started_at: string;
  resolved_at?: string;
  postmortem_url?: string;
  timeline: Array<{
    timestamp: string;
    action: string;
    user?: string;
  }>;
}

/**
 * Dashboard panel
 */
export interface DashboardPanel {
  id: string;
  title: string;
  type: 'chart' | 'stat' | 'table' | 'alert_list';
  metric_queries: string[];
  position: { x: number; y: number; w: number; h: number };
}

/**
 * Dashboard definition
 */
export interface Dashboard {
  id: string;
  name: string;
  description?: string;
  panels: DashboardPanel[];
  refresh_interval_seconds: number;
  time_range: string;
  created_by: string;
  updated_at: string;
}

// ============================================================================
// Database Health Types
// ============================================================================

/**
 * Query type
 */
export type QueryType = 'select' | 'insert' | 'update' | 'delete' | 'other';

/**
 * Index type
 */
export type IndexType = 'btree' | 'hash' | 'gin' | 'gist' | 'brin';

/**
 * Health status
 */
export type HealthStatus = 'healthy' | 'warning' | 'critical';

/**
 * Query statistics
 */
export interface QueryStats {
  query_pattern: string;
  query_type: QueryType;
  calls: number;
  total_time_ms: number;
  mean_time_ms: number;
  rows_returned: number;
  cache_hit_ratio: number;
}

/**
 * Index recommendation
 */
export interface IndexRecommendation {
  table_name: string;
  column_names: string[];
  index_type: IndexType;
  estimated_improvement: number;
  reason: string;
  create_statement: string;
}

/**
 * Table statistics
 */
export interface TableStats {
  table_name: string;
  row_count: number;
  size_bytes: number;
  index_size_bytes: number;
  dead_tuples: number;
  last_vacuum?: string;
  last_analyze?: string;
}

/**
 * Connection pool statistics
 */
export interface ConnectionPoolStats {
  pool_size: number;
  active_connections: number;
  idle_connections: number;
  waiting_clients: number;
  max_connections: number;
  utilization_percent: number;
}

/**
 * Database health report
 */
export interface DatabaseHealth {
  status: HealthStatus;
  connection_pool: ConnectionPoolStats;
  slow_queries: QueryStats[];
  table_stats: TableStats[];
  index_recommendations: IndexRecommendation[];
  replication_lag_ms?: number;
  disk_usage_percent: number;
  last_backup?: string;
}

// ============================================================================
// API Response Types
// ============================================================================

/**
 * Deployments API response
 */
export interface DeploymentsResponse {
  deployments: Deployment[];
  metrics: DeploymentMetrics;
  environments: Environment[];
}

/**
 * Monitoring API response
 */
export interface MonitoringResponse {
  metrics: Metric[];
  alerts: Alert[];
  incidents: Incident[];
  on_call: OnCallSchedule[];
}

/**
 * Alerts API response
 */
export interface AlertsResponse {
  alerts: Alert[];
  groups: AlertGroup[];
  rules: AlertRule[];
  silences: SilenceRule[];
}

/**
 * Database health API response
 */
export interface DatabaseHealthResponse {
  health: DatabaseHealth;
  recommendations: IndexRecommendation[];
  slow_queries: QueryStats[];
}
