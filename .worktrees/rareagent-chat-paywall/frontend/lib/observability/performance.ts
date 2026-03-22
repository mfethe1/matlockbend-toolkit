/**
 * @fileoverview Performance Monitoring
 *
 * Tracks Core Web Vitals and custom performance metrics.
 * Helps identify and fix performance issues.
 *
 * @module lib/observability/performance
 *
 * @example
 * import { performanceMonitor } from '@/lib/observability/performance';
 *
 * // Start timing an operation
 * const end = performanceMonitor.startTimer('api-call');
 * await fetchData();
 * end(); // Records the duration
 *
 * // Track Web Vitals
 * performanceMonitor.trackWebVitals();
 */

import { logger } from './logger';

/**
 * Core Web Vitals metric names
 */
export type WebVitalName = 'CLS' | 'FCP' | 'FID' | 'INP' | 'LCP' | 'TTFB';

/**
 * Web Vital metric
 */
export interface WebVitalMetric {
  name: WebVitalName;
  value: number;
  rating: 'good' | 'needs-improvement' | 'poor';
  delta: number;
  id: string;
  navigationType?: string;
}

/**
 * Custom performance metric
 */
export interface PerformanceMetric {
  name: string;
  value: number;
  unit: 'ms' | 'count' | 'bytes' | 'percent';
  timestamp: string;
  tags?: Record<string, string>;
}

/**
 * Performance reporter interface
 */
export interface PerformanceReporter {
  name: string;
  reportMetric(metric: PerformanceMetric): void | Promise<void>;
  reportWebVital(metric: WebVitalMetric): void | Promise<void>;
}

/**
 * Performance budget thresholds
 */
export interface PerformanceBudgets {
  /** LCP budget in ms */
  LCP?: number;
  /** FID budget in ms */
  FID?: number;
  /** CLS budget (unitless) */
  CLS?: number;
  /** FCP budget in ms */
  FCP?: number;
  /** TTFB budget in ms */
  TTFB?: number;
  /** INP budget in ms */
  INP?: number;
  /** Custom metric budgets */
  [key: string]: number | undefined;
}

/**
 * Performance monitor configuration
 */
export interface PerformanceMonitorConfig {
  /** Whether monitoring is enabled */
  enabled: boolean;
  /** Whether to track Web Vitals */
  trackWebVitals: boolean;
  /** Whether to track long tasks */
  trackLongTasks: boolean;
  /** Long task threshold in ms */
  longTaskThreshold: number;
  /** Custom reporters */
  reporters: PerformanceReporter[];
  /** Sample rate (0-1) */
  sampleRate: number;
  /** Performance budgets */
  budgets?: PerformanceBudgets;
  /** Called when a budget is exceeded */
  onBudgetExceeded?: (metric: PerformanceMetric | WebVitalMetric, budget: number) => void;
}

/**
 * Web Vitals thresholds for rating
 */
const WEB_VITAL_THRESHOLDS: Record<WebVitalName, [number, number]> = {
  CLS: [0.1, 0.25],
  FCP: [1800, 3000],
  FID: [100, 300],
  INP: [200, 500],
  LCP: [2500, 4000],
  TTFB: [800, 1800],
};

/**
 * Performance Monitor class
 */
class PerformanceMonitor {
  private config: PerformanceMonitorConfig;
  private metrics: PerformanceMetric[] = [];
  private webVitals: WebVitalMetric[] = [];
  private timers = new Map<string, number>();
  private marks = new Map<string, number>();
  private longTaskObserver: PerformanceObserver | null = null;

  constructor(config: Partial<PerformanceMonitorConfig> = {}) {
    this.config = {
      enabled: config.enabled ?? true,
      trackWebVitals: config.trackWebVitals ?? true,
      trackLongTasks: config.trackLongTasks ?? true,
      longTaskThreshold: config.longTaskThreshold ?? 50,
      reporters: config.reporters ?? [],
      sampleRate: config.sampleRate ?? 1.0,
      budgets: config.budgets,
      onBudgetExceeded: config.onBudgetExceeded,
    };

    if (typeof window !== 'undefined' && this.config.enabled) {
      this.init();
    }
  }

  /**
   * Initialize performance monitoring
   */
  private init(): void {
    if (this.config.trackWebVitals) {
      this.initWebVitals();
    }

    if (this.config.trackLongTasks) {
      this.initLongTaskObserver();
    }
  }

  /**
   * Initialize Web Vitals tracking
   */
  private async initWebVitals(): Promise<void> {
    // Dynamic import to avoid SSR issues
    try {
      // Note: onFID was removed in web-vitals v4, replaced by onINP
      const { onCLS, onFCP, onINP, onLCP, onTTFB } = await import('web-vitals');

      const handleVital = (metric: { name: string; value: number; delta: number; id: string }) => {
        this.recordWebVital(metric as WebVitalMetric);
      };

      onCLS(handleVital);
      onFCP(handleVital);
      onINP(handleVital);
      onLCP(handleVital);
      onTTFB(handleVital);
    } catch {
      // web-vitals not available, skip
      logger.debug('Web Vitals library not available');
    }
  }

  /**
   * Initialize long task observer
   */
  private initLongTaskObserver(): void {
    if (typeof PerformanceObserver === 'undefined') return;

    try {
      this.longTaskObserver = new PerformanceObserver((list) => {
        for (const entry of list.getEntries()) {
          if (entry.duration > this.config.longTaskThreshold) {
            this.recordMetric({
              name: 'long-task',
              value: entry.duration,
              unit: 'ms',
              tags: {
                type: entry.entryType,
              },
            });
          }
        }
      });

      this.longTaskObserver.observe({ entryTypes: ['longtask'] });
    } catch {
      // Long task observation not supported
    }
  }

  /**
   * Get rating for a Web Vital value
   */
  private getWebVitalRating(name: WebVitalName, value: number): 'good' | 'needs-improvement' | 'poor' {
    const thresholds = WEB_VITAL_THRESHOLDS[name];
    if (value <= thresholds[0]) return 'good';
    if (value <= thresholds[1]) return 'needs-improvement';
    return 'poor';
  }

  /**
   * Check if metric should be sampled
   */
  private shouldSample(): boolean {
    return Math.random() < this.config.sampleRate;
  }

  /**
   * Check if a metric exceeds its budget
   */
  private checkBudget(name: string, value: number, metric: PerformanceMetric | WebVitalMetric): void {
    if (!this.config.budgets || !this.config.onBudgetExceeded) return;

    const budget = this.config.budgets[name];
    if (budget !== undefined && value > budget) {
      this.config.onBudgetExceeded(metric, budget);
    }
  }

  /**
   * Record a Web Vital metric
   */
  private recordWebVital(metric: Omit<WebVitalMetric, 'rating'>): void {
    if (!this.config.enabled || !this.shouldSample()) return;

    const vitalWithRating: WebVitalMetric = {
      ...metric,
      rating: this.getWebVitalRating(metric.name as WebVitalName, metric.value),
    };

    this.webVitals.push(vitalWithRating);

    // Log the metric
    logger.info(`Web Vital: ${metric.name}`, {
      value: metric.value,
      rating: vitalWithRating.rating,
    });

    // Check budget
    this.checkBudget(metric.name, metric.value, vitalWithRating);

    // Send to reporters
    for (const reporter of this.config.reporters) {
      try {
        reporter.reportWebVital(vitalWithRating);
      } catch (err) {
        console.error(`Performance reporter ${reporter.name} failed:`, err);
      }
    }
  }

  /**
   * Configure the performance monitor
   */
  configure(config: Partial<PerformanceMonitorConfig>): void {
    this.config = { ...this.config, ...config };
  }

  /**
   * Add a reporter
   */
  addReporter(reporter: PerformanceReporter): void {
    this.config.reporters.push(reporter);
  }

  /**
   * Record a custom metric
   */
  recordMetric(metric: Omit<PerformanceMetric, 'timestamp'>): void {
    if (!this.config.enabled || !this.shouldSample()) return;

    const fullMetric: PerformanceMetric = {
      ...metric,
      timestamp: new Date().toISOString(),
    };

    this.metrics.push(fullMetric);

    // Keep only last 1000 metrics
    if (this.metrics.length > 1000) {
      this.metrics = this.metrics.slice(-1000);
    }

    // Log the metric
    logger.debug(`Performance metric: ${metric.name}`, {
      value: metric.value,
      unit: metric.unit,
      ...metric.tags,
    });

    // Check budget
    this.checkBudget(metric.name, metric.value, fullMetric);

    // Send to reporters
    for (const reporter of this.config.reporters) {
      try {
        reporter.reportMetric(fullMetric);
      } catch (err) {
        console.error(`Performance reporter ${reporter.name} failed:`, err);
      }
    }
  }

  /**
   * Start a timer for measuring duration
   */
  startTimer(name: string): () => number {
    const start = performance.now();
    this.timers.set(name, start);

    return () => {
      const end = performance.now();
      const duration = end - start;
      this.timers.delete(name);

      this.recordMetric({
        name,
        value: duration,
        unit: 'ms',
      });

      return duration;
    };
  }

  /**
   * Measure async function execution time
   */
  async measure<T>(name: string, fn: () => Promise<T>, tags?: Record<string, string>): Promise<T> {
    const start = performance.now();
    try {
      const result = await fn();
      const duration = performance.now() - start;

      this.recordMetric({
        name,
        value: duration,
        unit: 'ms',
        tags: { ...tags, status: 'success' },
      });

      return result;
    } catch (error) {
      const duration = performance.now() - start;

      this.recordMetric({
        name,
        value: duration,
        unit: 'ms',
        tags: { ...tags, status: 'error' },
      });

      throw error;
    }
  }

  /**
   * Track page load performance
   */
  trackPageLoad(): void {
    if (typeof window === 'undefined') return;

    // Wait for load event
    if (document.readyState === 'complete') {
      this.recordPageLoadMetrics();
    } else {
      window.addEventListener('load', () => this.recordPageLoadMetrics());
    }
  }

  /**
   * Record page load metrics from Navigation Timing API
   */
  private recordPageLoadMetrics(): void {
    const timing = performance.getEntriesByType('navigation')[0] as PerformanceNavigationTiming;
    if (!timing) return;

    this.recordMetric({
      name: 'page-load-time',
      value: timing.loadEventEnd - timing.fetchStart,
      unit: 'ms',
    });

    this.recordMetric({
      name: 'dom-content-loaded',
      value: timing.domContentLoadedEventEnd - timing.fetchStart,
      unit: 'ms',
    });

    this.recordMetric({
      name: 'dns-lookup',
      value: timing.domainLookupEnd - timing.domainLookupStart,
      unit: 'ms',
    });

    this.recordMetric({
      name: 'tcp-connection',
      value: timing.connectEnd - timing.connectStart,
      unit: 'ms',
    });
  }

  /**
   * Get all recorded metrics
   */
  getMetrics(): PerformanceMetric[] {
    return [...this.metrics];
  }

  /**
   * Get all recorded Web Vitals
   */
  getWebVitals(): WebVitalMetric[] {
    return [...this.webVitals];
  }

  /**
   * Get summary statistics
   */
  getSummary(): {
    metricsCount: number;
    webVitalsCount: number;
    activeTimers: number;
    averagesByMetric: Record<string, number>;
  } {
    const averages: Record<string, { sum: number; count: number }> = {};

    for (const metric of this.metrics) {
      if (!averages[metric.name]) {
        averages[metric.name] = { sum: 0, count: 0 };
      }
      averages[metric.name].sum += metric.value;
      averages[metric.name].count++;
    }

    const averagesByMetric: Record<string, number> = {};
    for (const [name, { sum, count }] of Object.entries(averages)) {
      averagesByMetric[name] = sum / count;
    }

    return {
      metricsCount: this.metrics.length,
      webVitalsCount: this.webVitals.length,
      activeTimers: this.timers.size,
      averagesByMetric,
    };
  }

  /**
   * Mark a performance point (uses Performance API when available)
   */
  mark(name: string): void {
    if (!this.config.enabled) return;

    // Use Performance API if available
    if (typeof performance !== 'undefined' && performance.mark) {
      try {
        performance.mark(name);
      } catch {
        // Ignore errors (e.g., duplicate marks)
      }
    }

    // Also store locally for fallback
    this.marks.set(name, performance.now());
  }

  /**
   * Measure duration between two marks
   */
  measureMarks(name: string, startMark: string, endMark: string): number | null {
    if (!this.config.enabled) return null;

    let duration: number | null = null;

    // Try Performance API first
    if (typeof performance !== 'undefined' && performance.measure) {
      try {
        const measure = performance.measure(name, startMark, endMark);
        duration = measure.duration;
      } catch {
        // Fall back to local marks
      }
    }

    // Fallback to local marks
    if (duration === null) {
      const start = this.marks.get(startMark);
      const end = this.marks.get(endMark);
      if (start !== undefined && end !== undefined) {
        duration = end - start;
      }
    }

    if (duration !== null) {
      this.recordMetric({
        name,
        value: duration,
        unit: 'ms',
        tags: { startMark, endMark },
      });
    }

    return duration;
  }

  /**
   * Clear a specific mark
   */
  clearMark(name: string): void {
    this.marks.delete(name);
    if (typeof performance !== 'undefined' && performance.clearMarks) {
      try {
        performance.clearMarks(name);
      } catch {
        // Ignore errors
      }
    }
  }

  /**
   * Clear all marks
   */
  clearMarks(): void {
    this.marks.clear();
    if (typeof performance !== 'undefined' && performance.clearMarks) {
      try {
        performance.clearMarks();
      } catch {
        // Ignore errors
      }
    }
  }

  /**
   * Clear all metrics
   */
  clear(): void {
    this.metrics = [];
    this.webVitals = [];
    this.timers.clear();
    this.marks.clear();
  }

  /**
   * Cleanup
   */
  destroy(): void {
    if (this.longTaskObserver) {
      this.longTaskObserver.disconnect();
    }
  }
}

// Singleton instance
export const performanceMonitor = new PerformanceMonitor();

/**
 * Create a performance monitor with custom configuration
 */
export function createPerformanceMonitor(config?: Partial<PerformanceMonitorConfig>): PerformanceMonitor {
  return new PerformanceMonitor(config);
}
