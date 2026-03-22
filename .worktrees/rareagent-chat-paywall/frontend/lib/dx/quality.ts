/**
 * @fileoverview Code Quality Utilities
 *
 * Runtime code quality checks, complexity warnings,
 * and performance budgets for maintaining code excellence.
 *
 * @module lib/dx/quality
 */

import { isDev, warning } from './index';

// =============================================================================
// Types
// =============================================================================

export interface ComponentMetrics {
  name: string;
  renderCount: number;
  lastRenderDuration: number;
  averageRenderDuration: number;
  maxRenderDuration: number;
  propsChangeCount: number;
  stateChangeCount: number;
  effectRunCount: number;
}

export interface PerformanceBudget {
  maxRenderTime: number;
  maxBundleSize: number;
  maxInitialLoadTime: number;
  maxApiResponseTime: number;
  maxMemoryUsage: number;
}

export interface QualityReport {
  timestamp: number;
  violations: QualityViolation[];
  metrics: Record<string, ComponentMetrics>;
  summary: QualitySummary;
}

export interface QualityViolation {
  type: 'render' | 'memory' | 'api' | 'bundle' | 'complexity';
  severity: 'warning' | 'error';
  message: string;
  component?: string;
  value: number;
  threshold: number;
}

export interface QualitySummary {
  totalViolations: number;
  warnings: number;
  errors: number;
  componentsTracked: number;
  averageRenderTime: number;
}

// =============================================================================
// Performance Budgets
// =============================================================================

const DEFAULT_BUDGETS: PerformanceBudget = {
  maxRenderTime: 16, // 60fps frame budget
  maxBundleSize: 250 * 1024, // 250KB
  maxInitialLoadTime: 3000, // 3 seconds
  maxApiResponseTime: 2000, // 2 seconds
  maxMemoryUsage: 50 * 1024 * 1024, // 50MB
};

let budgets: PerformanceBudget = { ...DEFAULT_BUDGETS };

/**
 * Configure performance budgets.
 */
export function setBudgets(newBudgets: Partial<PerformanceBudget>): void {
  budgets = { ...budgets, ...newBudgets };
}

/**
 * Get current performance budgets.
 */
export function getBudgets(): PerformanceBudget {
  return { ...budgets };
}

/**
 * Reset budgets to defaults.
 */
export function resetBudgets(): void {
  budgets = { ...DEFAULT_BUDGETS };
}

// =============================================================================
// Component Metrics Tracking
// =============================================================================

const componentMetrics = new Map<string, ComponentMetrics>();
const violations: QualityViolation[] = [];

/**
 * Record a component render.
 */
export function recordRender(
  componentName: string,
  duration: number,
  propsChanged: boolean,
  stateChanged: boolean
): void {
  if (!isDev) return;

  const existing = componentMetrics.get(componentName);

  if (existing) {
    existing.renderCount++;
    existing.lastRenderDuration = duration;
    existing.averageRenderDuration =
      (existing.averageRenderDuration * (existing.renderCount - 1) + duration) /
      existing.renderCount;
    existing.maxRenderDuration = Math.max(existing.maxRenderDuration, duration);
    if (propsChanged) existing.propsChangeCount++;
    if (stateChanged) existing.stateChangeCount++;
  } else {
    componentMetrics.set(componentName, {
      name: componentName,
      renderCount: 1,
      lastRenderDuration: duration,
      averageRenderDuration: duration,
      maxRenderDuration: duration,
      propsChangeCount: propsChanged ? 1 : 0,
      stateChangeCount: stateChanged ? 1 : 0,
      effectRunCount: 0,
    });
  }

  // Check budget violations
  if (duration > budgets.maxRenderTime) {
    addViolation({
      type: 'render',
      severity: duration > budgets.maxRenderTime * 2 ? 'error' : 'warning',
      message: `${componentName} render took ${duration.toFixed(2)}ms (budget: ${budgets.maxRenderTime}ms)`,
      component: componentName,
      value: duration,
      threshold: budgets.maxRenderTime,
    });
  }
}

/**
 * Record an effect execution.
 */
export function recordEffect(componentName: string): void {
  if (!isDev) return;

  const metrics = componentMetrics.get(componentName);
  if (metrics) {
    metrics.effectRunCount++;
  }
}

/**
 * Get metrics for a specific component.
 */
export function getComponentMetrics(componentName: string): ComponentMetrics | undefined {
  return componentMetrics.get(componentName);
}

/**
 * Get all component metrics.
 */
export function getAllComponentMetrics(): Record<string, ComponentMetrics> {
  return Object.fromEntries(componentMetrics);
}

/**
 * Clear all metrics.
 */
export function clearMetrics(): void {
  componentMetrics.clear();
}

// =============================================================================
// Violation Tracking
// =============================================================================

/**
 * Add a quality violation.
 */
export function addViolation(violation: QualityViolation): void {
  violations.push(violation);

  if (isDev) {
    const method = violation.severity === 'error' ? 'error' : 'warn';
    console[method](`[Quality ${violation.type}] ${violation.message}`);
  }
}

/**
 * Get all violations.
 */
export function getViolations(): QualityViolation[] {
  return [...violations];
}

/**
 * Clear violations.
 */
export function clearViolations(): void {
  violations.length = 0;
}

// =============================================================================
// API Response Time Tracking
// =============================================================================

const apiTimings = new Map<string, number[]>();

/**
 * Record an API response time.
 */
export function recordApiTiming(endpoint: string, duration: number): void {
  if (!isDev) return;

  const existing = apiTimings.get(endpoint) || [];
  existing.push(duration);
  apiTimings.set(endpoint, existing);

  if (duration > budgets.maxApiResponseTime) {
    addViolation({
      type: 'api',
      severity: duration > budgets.maxApiResponseTime * 2 ? 'error' : 'warning',
      message: `API ${endpoint} took ${duration.toFixed(0)}ms (budget: ${budgets.maxApiResponseTime}ms)`,
      value: duration,
      threshold: budgets.maxApiResponseTime,
    });
  }
}

/**
 * Get average API timing for an endpoint.
 */
export function getAverageApiTiming(endpoint: string): number | undefined {
  const timings = apiTimings.get(endpoint);
  if (!timings || timings.length === 0) return undefined;
  return timings.reduce((a, b) => a + b, 0) / timings.length;
}

/**
 * Get all API timings.
 */
export function getAllApiTimings(): Record<string, { average: number; max: number; count: number }> {
  const result: Record<string, { average: number; max: number; count: number }> = {};

  apiTimings.forEach((timings, endpoint) => {
    result[endpoint] = {
      average: timings.reduce((a, b) => a + b, 0) / timings.length,
      max: Math.max(...timings),
      count: timings.length,
    };
  });

  return result;
}

// =============================================================================
// Memory Monitoring
// =============================================================================

/**
 * Check current memory usage.
 */
export function checkMemoryUsage(): number | undefined {
  if (!isDev || typeof window === 'undefined') return undefined;

  const memory = (performance as unknown as { memory?: { usedJSHeapSize: number } }).memory;
  if (!memory) return undefined;

  const used = memory.usedJSHeapSize;

  if (used > budgets.maxMemoryUsage) {
    addViolation({
      type: 'memory',
      severity: used > budgets.maxMemoryUsage * 1.5 ? 'error' : 'warning',
      message: `Memory usage: ${(used / 1024 / 1024).toFixed(2)}MB (budget: ${budgets.maxMemoryUsage / 1024 / 1024}MB)`,
      value: used,
      threshold: budgets.maxMemoryUsage,
    });
  }

  return used;
}

// =============================================================================
// Quality Report Generation
// =============================================================================

/**
 * Generate a quality report.
 */
export function generateQualityReport(): QualityReport {
  const metrics = getAllComponentMetrics();
  const allViolations = getViolations();

  let totalRenderTime = 0;
  let renderCount = 0;

  Object.values(metrics).forEach((m) => {
    totalRenderTime += m.averageRenderDuration * m.renderCount;
    renderCount += m.renderCount;
  });

  return {
    timestamp: Date.now(),
    violations: allViolations,
    metrics,
    summary: {
      totalViolations: allViolations.length,
      warnings: allViolations.filter((v) => v.severity === 'warning').length,
      errors: allViolations.filter((v) => v.severity === 'error').length,
      componentsTracked: Object.keys(metrics).length,
      averageRenderTime: renderCount > 0 ? totalRenderTime / renderCount : 0,
    },
  };
}

/**
 * Log the quality report to console.
 */
export function logQualityReport(): void {
  if (!isDev) return;

  const report = generateQualityReport();

  console.group('📊 Quality Report');
  console.log('Timestamp:', new Date(report.timestamp).toISOString());
  console.log('Summary:', report.summary);

  if (report.violations.length > 0) {
    console.group('Violations');
    report.violations.forEach((v) => {
      const icon = v.severity === 'error' ? '❌' : '⚠️';
      console.log(`${icon} [${v.type}] ${v.message}`);
    });
    console.groupEnd();
  }

  if (Object.keys(report.metrics).length > 0) {
    console.group('Component Metrics');
    console.table(report.metrics);
    console.groupEnd();
  }

  const apiTimingsReport = getAllApiTimings();
  if (Object.keys(apiTimingsReport).length > 0) {
    console.group('API Timings');
    console.table(apiTimingsReport);
    console.groupEnd();
  }

  console.groupEnd();
}

// =============================================================================
// Complexity Warnings
// =============================================================================

/**
 * Warn if a component has too many props.
 */
export function warnManyProps(componentName: string, propCount: number, threshold = 10): void {
  warning(
    propCount <= threshold,
    `${componentName} has ${propCount} props. Consider refactoring to reduce complexity.`
  );

  if (propCount > threshold) {
    addViolation({
      type: 'complexity',
      severity: 'warning',
      message: `${componentName} has ${propCount} props (threshold: ${threshold})`,
      component: componentName,
      value: propCount,
      threshold,
    });
  }
}

/**
 * Warn if a component re-renders too frequently.
 */
export function warnFrequentRenders(
  componentName: string,
  renderCount: number,
  windowMs: number,
  threshold = 10
): void {
  const metrics = componentMetrics.get(componentName);
  if (!metrics) return;

  // Simple check - in real implementation, track render timestamps
  if (renderCount > threshold) {
    warning(
      false,
      `${componentName} rendered ${renderCount} times in ${windowMs}ms. Consider memoization.`
    );

    addViolation({
      type: 'render',
      severity: 'warning',
      message: `${componentName} rendered ${renderCount} times in ${windowMs}ms`,
      component: componentName,
      value: renderCount,
      threshold,
    });
  }
}

/**
 * Warn if state is too deeply nested.
 */
export function warnDeepState(
  componentName: string,
  depth: number,
  threshold = 4
): void {
  warning(
    depth <= threshold,
    `${componentName} has state nested ${depth} levels deep. Consider flattening.`
  );

  if (depth > threshold) {
    addViolation({
      type: 'complexity',
      severity: 'warning',
      message: `${componentName} has state nested ${depth} levels (threshold: ${threshold})`,
      component: componentName,
      value: depth,
      threshold,
    });
  }
}

// =============================================================================
// Export
// =============================================================================

export default {
  setBudgets,
  getBudgets,
  resetBudgets,
  recordRender,
  recordEffect,
  getComponentMetrics,
  getAllComponentMetrics,
  clearMetrics,
  addViolation,
  getViolations,
  clearViolations,
  recordApiTiming,
  getAverageApiTiming,
  getAllApiTimings,
  checkMemoryUsage,
  generateQualityReport,
  logQualityReport,
  warnManyProps,
  warnFrequentRenders,
  warnDeepState,
};
