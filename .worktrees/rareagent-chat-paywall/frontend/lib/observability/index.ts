/**
 * @fileoverview Observability Module Exports
 *
 * Provides utilities for monitoring and debugging applications:
 * - Structured logging
 * - Error tracking and reporting
 * - Performance monitoring (Web Vitals)
 * - Analytics and event tracking
 *
 * @module lib/observability
 *
 * @example
 * import {
 *   logger,
 *   errorTracker,
 *   performanceMonitor,
 *   analytics,
 * } from '@/lib/observability';
 *
 * // Log something
 * logger.info('User action', { userId: '123' });
 *
 * // Track an error
 * errorTracker.captureError(error, { context: 'checkout' });
 *
 * // Measure performance
 * const end = performanceMonitor.startTimer('api-call');
 * await fetchData();
 * end();
 *
 * // Track analytics
 * analytics.track('button_clicked', { buttonId: 'submit' });
 */

// Logging
export {
  logger,
  createLogger,
  type LogLevel,
  type LogEntry,
  type LogTransport,
  type LoggerConfig,
} from './logger';

// Error tracking
export {
  errorTracker,
  createErrorTracker,
  captureReactError,
  type ErrorSeverity,
  type UserContext,
  type ErrorContext,
  type ErrorReport,
  type Breadcrumb,
  type ErrorReporter,
  type ErrorTrackerConfig,
} from './error-tracking';

// Performance monitoring
export {
  performanceMonitor,
  createPerformanceMonitor,
  type WebVitalName,
  type WebVitalMetric,
  type PerformanceMetric,
  type PerformanceReporter,
  type PerformanceMonitorConfig,
  type PerformanceBudgets,
} from './performance';

// Analytics
export {
  analytics,
  createAnalytics,
  ANALYTICS_EVENTS,
  type EventProperties,
  type UserTraits,
  type AnalyticsEvent,
  type AnalyticsProvider,
  type AnalyticsConfig,
} from './analytics';

// Setup and initialization
export {
  initializeObservability,
  setUserContext,
  clearUserContext,
  ObservabilityProvider,
  useObservability,
  withObservability,
  type ObservabilityOptions,
} from './setup';

// Distributed tracing
export {
  tracer,
  createTracer,
  Span,
  TracerProvider,
  useTracer,
  useSpan,
  type SpanStatus,
  type SpanContext,
  type SpanData,
  type TracerConfig,
  type SpanReporter,
} from './tracing';

// Metrics aggregation
export {
  metrics,
  createMetrics,
  MetricsProvider,
  useMetrics,
  useRenderMetric,
  useLifecycleMetric,
  useActiveInstanceMetric,
  type MetricType,
  type MetricLabels,
  type MetricPoint,
  type HistogramBuckets,
  type AggregatedMetric,
  type MetricsReporter,
  type MetricsConfig,
} from './metrics';

// Debug utilities
export {
  debug,
  Debugger,
  useRenderCount,
  useWhyDidYouRender,
  useLifecycleLog,
  useValueLog,
  useEffectTiming,
  DebugPanel,
  type DebugNamespace,
  type DebugOptions,
  type DebugSnapshot,
  type DebugPanelProps,
} from './debug';

// Alerting system
export {
  alertManager,
  AlertManager,
  useAlerts,
  useAlertRule,
  AlertBadge,
  AlertList,
  AlertRules,
  type AlertSeverity,
  type AlertStatus,
  type AlertRule,
  type Alert,
  type AlertManagerConfig,
  type AlertStats,
  type StandardMetrics,
} from './alerting';
