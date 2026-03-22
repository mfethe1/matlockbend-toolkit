/**
 * @fileoverview 10X Excellence Types
 *
 * TypeScript types for the JiraFlow 10X Excellence features:
 * - Predictive analytics
 * - Workload optimization
 * - Smart notifications
 * - Performance insights
 *
 * @module lib/excellence/types
 */

// ============================================================================
// Predictive Analytics Types
// ============================================================================

/**
 * Types of predictions the system can make
 */
export type PredictionType =
  | 'completion_date'
  | 'velocity'
  | 'burndown'
  | 'risk_score'
  | 'quality_score';

/**
 * Direction of a trend
 */
export type TrendDirection = 'increasing' | 'decreasing' | 'stable' | 'volatile';

/**
 * Types of anomalies that can be detected
 */
export type AnomalyType = 'spike' | 'drop' | 'trend_change' | 'seasonality_break';

/**
 * Confidence level for predictions
 */
export type ConfidenceLevel = 'high' | 'medium' | 'low';

/**
 * A single data point in a time series
 */
export interface TimeSeriesPoint {
  timestamp: string;
  value: number;
  metadata?: Record<string, unknown>;
}

/**
 * A complete time series
 */
export interface TimeSeries {
  id: string;
  name: string;
  points: TimeSeriesPoint[];
  unit?: string;
}

/**
 * A prediction from the forecasting engine
 */
export interface Prediction {
  id: string;
  type: PredictionType;
  value: number;
  confidence: ConfidenceLevel;
  confidence_score: number;
  range_low: number;
  range_high: number;
  generated_at: string;
  valid_until: string;
  factors: string[];
}

/**
 * A forecast with multiple time points
 */
export interface Forecast {
  id: string;
  type: PredictionType;
  predictions: Array<{
    timestamp: string;
    value: number;
    range_low: number;
    range_high: number;
  }>;
  confidence: ConfidenceLevel;
  generated_at: string;
}

/**
 * Trend analysis result
 */
export interface TrendAnalysis {
  direction: TrendDirection;
  slope: number;
  strength: number;
  change_points: string[];
  seasonal_pattern?: string;
}

/**
 * Detected anomaly
 */
export interface Anomaly {
  id: string;
  type: AnomalyType;
  timestamp: string;
  value: number;
  expected_value: number;
  deviation: number;
  severity: 'critical' | 'warning' | 'info';
  message: string;
}

/**
 * System recommendation
 */
export interface Recommendation {
  id: string;
  category: string;
  priority: 'high' | 'medium' | 'low';
  title: string;
  description: string;
  impact: string;
  action: string;
  confidence: number;
}

// ============================================================================
// Workload Optimization Types
// ============================================================================

/**
 * Skill level for team members
 */
export type SkillLevel = 'beginner' | 'intermediate' | 'advanced' | 'expert';

/**
 * Work item priority
 */
export type WorkItemPriority = 'critical' | 'high' | 'medium' | 'low';

/**
 * Work item status
 */
export type WorkItemStatus = 'todo' | 'in_progress' | 'review' | 'done' | 'blocked';

/**
 * Strategy for allocating work
 */
export type AllocationStrategy = 'balanced' | 'skill_based' | 'priority_first' | 'deadline_driven';

/**
 * A skill possessed by a team member
 */
export interface Skill {
  name: string;
  level: SkillLevel;
  years_experience?: number;
}

/**
 * A team member in the workload system
 */
export interface TeamMember {
  id: string;
  name: string;
  email: string;
  skills: Skill[];
  capacity_hours: number;
  current_load: number;
  availability: number;
}

/**
 * A work item to be assigned
 */
export interface WorkItem {
  id: string;
  title: string;
  description?: string;
  priority: WorkItemPriority;
  status: WorkItemStatus;
  estimated_hours: number;
  required_skills: string[];
  deadline?: string;
  assignee_id?: string;
}

/**
 * An assignment suggestion
 */
export interface Assignment {
  work_item_id: string;
  assignee_id: string;
  confidence: number;
  rationale: string;
  alternative_assignees: Array<{
    id: string;
    confidence: number;
  }>;
}

/**
 * Workload metrics for a team or individual
 */
export interface WorkloadMetrics {
  total_capacity: number;
  total_allocated: number;
  utilization_rate: number;
  overloaded_members: string[];
  underutilized_members: string[];
  risk_items: string[];
}

/**
 * Result of workload optimization
 */
export interface OptimizationResult {
  assignments: Assignment[];
  metrics_before: WorkloadMetrics;
  metrics_after: WorkloadMetrics;
  improvement_score: number;
  warnings: string[];
}

// ============================================================================
// Smart Notifications Types
// ============================================================================

/**
 * Notification priority
 */
export type NotificationPriority = 'urgent' | 'high' | 'normal' | 'low';

/**
 * Notification category
 */
export type NotificationCategory =
  | 'assignment'
  | 'deadline'
  | 'mention'
  | 'update'
  | 'alert'
  | 'insight';

/**
 * Delivery channel for notifications
 */
export type DeliveryChannel = 'in_app' | 'email' | 'push' | 'slack' | 'teams';

/**
 * A notification
 */
export interface Notification {
  id: string;
  priority: NotificationPriority;
  category: NotificationCategory;
  title: string;
  message: string;
  action_url?: string;
  created_at: string;
  read_at?: string;
  channels: DeliveryChannel[];
}

/**
 * User notification preferences
 */
export interface NotificationPreferences {
  channels: Record<NotificationCategory, DeliveryChannel[]>;
  quiet_hours?: {
    start: string;
    end: string;
    timezone: string;
  };
  digest_frequency?: 'realtime' | 'hourly' | 'daily';
  muted_categories?: NotificationCategory[];
}

// ============================================================================
// Performance Insights Types
// ============================================================================

/**
 * Types of performance metrics
 */
export type MetricType =
  | 'velocity'
  | 'cycle_time'
  | 'lead_time'
  | 'throughput'
  | 'quality'
  | 'efficiency';

/**
 * Bottleneck type
 */
export type BottleneckType =
  | 'resource_constraint'
  | 'process_inefficiency'
  | 'dependency_blocker'
  | 'skill_gap';

/**
 * A performance metric
 */
export interface PerformanceMetric {
  type: MetricType;
  value: number;
  unit: string;
  trend: TrendDirection;
  change_percent: number;
  benchmark?: number;
  is_healthy: boolean;
}

/**
 * A detected bottleneck
 */
export interface Bottleneck {
  id: string;
  type: BottleneckType;
  severity: 'critical' | 'high' | 'medium' | 'low';
  location: string;
  impact: string;
  recommendation: string;
  affected_items: string[];
}

/**
 * Performance report
 */
export interface PerformanceReport {
  period_start: string;
  period_end: string;
  metrics: PerformanceMetric[];
  bottlenecks: Bottleneck[];
  recommendations: Recommendation[];
  health_score: number;
  comparison_to_previous: {
    change_percent: number;
    improved_metrics: string[];
    declined_metrics: string[];
  };
}

// ============================================================================
// API Response Types
// ============================================================================

/**
 * Predictions API response
 */
export interface PredictionsResponse {
  predictions: Prediction[];
  forecast?: Forecast;
  trend?: TrendAnalysis;
  anomalies?: Anomaly[];
}

/**
 * Workload API response
 */
export interface WorkloadResponse {
  team_members: TeamMember[];
  work_items: WorkItem[];
  metrics: WorkloadMetrics;
  optimization?: OptimizationResult;
}

/**
 * Notifications API response
 */
export interface NotificationsResponse {
  notifications: Notification[];
  unread_count: number;
  preferences: NotificationPreferences;
}

/**
 * Performance API response
 */
export interface PerformanceResponse {
  report: PerformanceReport;
  historical_reports?: PerformanceReport[];
}
