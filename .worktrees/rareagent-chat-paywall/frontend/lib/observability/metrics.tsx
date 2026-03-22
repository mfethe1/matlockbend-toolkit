/**
 * @fileoverview Metrics Aggregation
 *
 * Provides utilities for collecting, aggregating, and reporting
 * application metrics (counters, gauges, histograms).
 *
 * @module lib/observability/metrics
 *
 * @example
 * import { metrics } from '@/lib/observability/metrics';
 *
 * // Counter
 * metrics.increment('api.requests', { endpoint: '/tickets' });
 *
 * // Gauge
 * metrics.gauge('active.users', 42);
 *
 * // Histogram
 * metrics.histogram('api.latency', 150, { endpoint: '/tickets' });
 *
 * // Timer
 * const timer = metrics.startTimer('api.duration', { endpoint: '/tickets' });
 * await fetchData();
 * timer.end();
 */

import { logger } from './logger';

// =============================================================================
// Types
// =============================================================================

/**
 * Metric types
 */
export type MetricType = 'counter' | 'gauge' | 'histogram';

/**
 * Metric labels/tags
 */
export type MetricLabels = Record<string, string | number | boolean>;

/**
 * Single metric data point
 */
export interface MetricPoint {
  name: string;
  type: MetricType;
  value: number;
  labels: MetricLabels;
  timestamp: number;
}

/**
 * Histogram buckets configuration
 */
export interface HistogramBuckets {
  /** Bucket boundaries */
  boundaries: number[];
  /** Counts per bucket */
  counts: number[];
  /** Sum of all values */
  sum: number;
  /** Total count */
  count: number;
  /** Min value */
  min: number;
  /** Max value */
  max: number;
}

/**
 * Aggregated metric
 */
export interface AggregatedMetric {
  name: string;
  type: MetricType;
  labels: MetricLabels;
  /** For counters: total count */
  count?: number;
  /** For gauges: current value */
  value?: number;
  /** For histograms: bucket data */
  histogram?: HistogramBuckets;
  /** Last update timestamp */
  lastUpdated: number;
}

/**
 * Metrics reporter interface
 */
export interface MetricsReporter {
  name: string;
  report(metrics: AggregatedMetric[]): void | Promise<void>;
}

/**
 * Metrics configuration
 */
export interface MetricsConfig {
  /** Whether metrics collection is enabled */
  enabled: boolean;
  /** Prefix for all metric names */
  prefix?: string;
  /** Default labels added to all metrics */
  defaultLabels: MetricLabels;
  /** Histogram bucket boundaries */
  histogramBuckets: number[];
  /** Reporters for metric export */
  reporters: MetricsReporter[];
  /** Flush interval in ms */
  flushInterval: number;
  /** Maximum number of unique metrics to track */
  maxMetrics: number;
}

// =============================================================================
// Default Configuration
// =============================================================================

const DEFAULT_HISTOGRAM_BUCKETS = [
  5, 10, 25, 50, 100, 250, 500, 1000, 2500, 5000, 10000,
];

// =============================================================================
// Metrics Registry Class
// =============================================================================

/**
 * Metrics registry for collecting and aggregating metrics
 */
class MetricsRegistry {
  private config: MetricsConfig;
  private counters = new Map<string, { value: number; labels: MetricLabels }>();
  private gauges = new Map<string, { value: number; labels: MetricLabels }>();
  private histograms = new Map<string, HistogramBuckets & { labels: MetricLabels }>();
  private flushTimer: ReturnType<typeof setInterval> | null = null;

  constructor(config: Partial<MetricsConfig> = {}) {
    this.config = {
      enabled: config.enabled ?? true,
      prefix: config.prefix,
      defaultLabels: config.defaultLabels ?? {},
      histogramBuckets: config.histogramBuckets ?? DEFAULT_HISTOGRAM_BUCKETS,
      reporters: config.reporters ?? [],
      flushInterval: config.flushInterval ?? 60000,
      maxMetrics: config.maxMetrics ?? 10000,
    };

    if (typeof window !== 'undefined' && this.config.enabled) {
      this.startFlushTimer();
    }
  }

  /**
   * Start the flush timer
   */
  private startFlushTimer(): void {
    if (this.flushTimer) return;

    this.flushTimer = setInterval(() => {
      this.flush();
    }, this.config.flushInterval);
  }

  /**
   * Get full metric name with prefix
   */
  private getMetricName(name: string): string {
    return this.config.prefix ? `${this.config.prefix}.${name}` : name;
  }

  /**
   * Get metric key for storage
   */
  private getMetricKey(name: string, labels: MetricLabels): string {
    const sortedLabels = Object.keys(labels)
      .sort()
      .map((k) => `${k}=${labels[k]}`)
      .join(',');
    return `${name}|${sortedLabels}`;
  }

  /**
   * Merge labels with defaults
   */
  private mergeLabels(labels?: MetricLabels): MetricLabels {
    return { ...this.config.defaultLabels, ...labels };
  }

  /**
   * Create empty histogram buckets
   */
  private createHistogramBuckets(): HistogramBuckets {
    return {
      boundaries: [...this.config.histogramBuckets],
      counts: new Array(this.config.histogramBuckets.length + 1).fill(0),
      sum: 0,
      count: 0,
      min: Infinity,
      max: -Infinity,
    };
  }

  /**
   * Configure the registry
   */
  configure(config: Partial<MetricsConfig>): void {
    this.config = { ...this.config, ...config };
  }

  /**
   * Add a reporter
   */
  addReporter(reporter: MetricsReporter): void {
    this.config.reporters.push(reporter);
  }

  /**
   * Set default labels
   */
  setDefaultLabels(labels: MetricLabels): void {
    this.config.defaultLabels = { ...this.config.defaultLabels, ...labels };
  }

  /**
   * Increment a counter
   */
  increment(name: string, labels?: MetricLabels, value: number = 1): void {
    if (!this.config.enabled) return;

    const fullName = this.getMetricName(name);
    const mergedLabels = this.mergeLabels(labels);
    const key = this.getMetricKey(fullName, mergedLabels);

    const existing = this.counters.get(key);
    if (existing) {
      existing.value += value;
    } else {
      if (this.counters.size >= this.config.maxMetrics) {
        logger.warn('Max metrics limit reached, skipping counter', { name });
        return;
      }
      this.counters.set(key, { value, labels: mergedLabels });
    }
  }

  /**
   * Decrement a counter (convenience method)
   */
  decrement(name: string, labels?: MetricLabels, value: number = 1): void {
    this.increment(name, labels, -value);
  }

  /**
   * Set a gauge value
   */
  gauge(name: string, value: number, labels?: MetricLabels): void {
    if (!this.config.enabled) return;

    const fullName = this.getMetricName(name);
    const mergedLabels = this.mergeLabels(labels);
    const key = this.getMetricKey(fullName, mergedLabels);

    if (!this.gauges.has(key) && this.gauges.size >= this.config.maxMetrics) {
      logger.warn('Max metrics limit reached, skipping gauge', { name });
      return;
    }

    this.gauges.set(key, { value, labels: mergedLabels });
  }

  /**
   * Record a histogram value
   */
  histogram(name: string, value: number, labels?: MetricLabels): void {
    if (!this.config.enabled) return;

    const fullName = this.getMetricName(name);
    const mergedLabels = this.mergeLabels(labels);
    const key = this.getMetricKey(fullName, mergedLabels);

    let hist = this.histograms.get(key);
    if (!hist) {
      if (this.histograms.size >= this.config.maxMetrics) {
        logger.warn('Max metrics limit reached, skipping histogram', { name });
        return;
      }
      hist = { ...this.createHistogramBuckets(), labels: mergedLabels };
      this.histograms.set(key, hist);
    }

    // Update histogram data
    hist.sum += value;
    hist.count++;
    hist.min = Math.min(hist.min, value);
    hist.max = Math.max(hist.max, value);

    // Find bucket and increment
    let bucketIndex = hist.boundaries.length;
    for (let i = 0; i < hist.boundaries.length; i++) {
      if (value <= hist.boundaries[i]) {
        bucketIndex = i;
        break;
      }
    }
    hist.counts[bucketIndex]++;
  }

  /**
   * Start a timer that records to a histogram
   */
  startTimer(name: string, labels?: MetricLabels): { end: () => number } {
    const start = performance.now();

    return {
      end: () => {
        const duration = performance.now() - start;
        this.histogram(name, duration, labels);
        return duration;
      },
    };
  }

  /**
   * Time an async function
   */
  async time<T>(
    name: string,
    fn: () => Promise<T>,
    labels?: MetricLabels
  ): Promise<T> {
    const timer = this.startTimer(name, labels);
    try {
      const result = await fn();
      return result;
    } finally {
      timer.end();
    }
  }

  /**
   * Get all aggregated metrics
   */
  getMetrics(): AggregatedMetric[] {
    const metrics: AggregatedMetric[] = [];

    // Counters
    for (const [key, data] of Array.from(this.counters.entries())) {
      const name = key.split('|')[0];
      metrics.push({
        name,
        type: 'counter',
        labels: data.labels,
        count: data.value,
        lastUpdated: Date.now(),
      });
    }

    // Gauges
    for (const [key, data] of Array.from(this.gauges.entries())) {
      const name = key.split('|')[0];
      metrics.push({
        name,
        type: 'gauge',
        labels: data.labels,
        value: data.value,
        lastUpdated: Date.now(),
      });
    }

    // Histograms
    for (const [key, data] of Array.from(this.histograms.entries())) {
      const name = key.split('|')[0];
      const { labels, ...histogram } = data;
      metrics.push({
        name,
        type: 'histogram',
        labels,
        histogram,
        lastUpdated: Date.now(),
      });
    }

    return metrics;
  }

  /**
   * Get histogram percentiles
   */
  getPercentiles(name: string, percentiles: number[], labels?: MetricLabels): Record<number, number> {
    const fullName = this.getMetricName(name);
    const mergedLabels = this.mergeLabels(labels);
    const key = this.getMetricKey(fullName, mergedLabels);
    const hist = this.histograms.get(key);

    if (!hist || hist.count === 0) {
      return Object.fromEntries(percentiles.map((p) => [p, 0]));
    }

    const result: Record<number, number> = {};

    for (const percentile of percentiles) {
      const targetCount = (percentile / 100) * hist.count;
      let cumulativeCount = 0;

      for (let i = 0; i < hist.boundaries.length; i++) {
        cumulativeCount += hist.counts[i];
        if (cumulativeCount >= targetCount) {
          // Linear interpolation within bucket
          const prevCount = cumulativeCount - hist.counts[i];
          const prevBoundary = i === 0 ? 0 : hist.boundaries[i - 1];
          const fraction = (targetCount - prevCount) / hist.counts[i];
          result[percentile] =
            prevBoundary + fraction * (hist.boundaries[i] - prevBoundary);
          break;
        }
      }

      if (result[percentile] === undefined) {
        result[percentile] = hist.max;
      }
    }

    return result;
  }

  /**
   * Get metric summary for a specific metric
   */
  getSummary(name: string, labels?: MetricLabels): {
    type: MetricType | null;
    count?: number;
    value?: number;
    mean?: number;
    min?: number;
    max?: number;
    p50?: number;
    p95?: number;
    p99?: number;
  } | null {
    const fullName = this.getMetricName(name);
    const mergedLabels = this.mergeLabels(labels);
    const key = this.getMetricKey(fullName, mergedLabels);

    // Check counter
    const counter = this.counters.get(key);
    if (counter) {
      return { type: 'counter', count: counter.value };
    }

    // Check gauge
    const gauge = this.gauges.get(key);
    if (gauge) {
      return { type: 'gauge', value: gauge.value };
    }

    // Check histogram
    const hist = this.histograms.get(key);
    if (hist) {
      const percentiles = this.getPercentiles(name, [50, 95, 99], labels);
      return {
        type: 'histogram',
        count: hist.count,
        mean: hist.count > 0 ? hist.sum / hist.count : 0,
        min: hist.min === Infinity ? 0 : hist.min,
        max: hist.max === -Infinity ? 0 : hist.max,
        p50: percentiles[50],
        p95: percentiles[95],
        p99: percentiles[99],
      };
    }

    return null;
  }

  /**
   * Flush metrics to reporters
   */
  async flush(): Promise<void> {
    if (this.config.reporters.length === 0) return;

    const allMetrics = this.getMetrics();

    for (const reporter of this.config.reporters) {
      try {
        await reporter.report(allMetrics);
      } catch (error) {
        logger.error('Metrics reporter failed', error, { reporter: reporter.name });
      }
    }
  }

  /**
   * Reset a specific metric
   */
  reset(name: string, labels?: MetricLabels): void {
    const fullName = this.getMetricName(name);
    const mergedLabels = this.mergeLabels(labels ?? {});
    const key = this.getMetricKey(fullName, mergedLabels);

    this.counters.delete(key);
    this.gauges.delete(key);
    this.histograms.delete(key);
  }

  /**
   * Clear all metrics
   */
  clear(): void {
    this.counters.clear();
    this.gauges.clear();
    this.histograms.clear();
  }

  /**
   * Cleanup
   */
  destroy(): void {
    if (this.flushTimer) {
      clearInterval(this.flushTimer);
    }
    this.flush();
  }
}

// =============================================================================
// Singleton Instance
// =============================================================================

export const metrics = new MetricsRegistry();

/**
 * Create a metrics registry with custom configuration
 */
export function createMetrics(config?: Partial<MetricsConfig>): MetricsRegistry {
  return new MetricsRegistry(config);
}

// =============================================================================
// React Hooks
// =============================================================================

import * as React from 'react';

const MetricsContext = React.createContext<MetricsRegistry>(metrics);

/**
 * Provider for metrics context
 */
export function MetricsProvider({
  registry,
  children,
}: {
  registry?: MetricsRegistry;
  children: React.ReactNode;
}) {
  return (
    <MetricsContext.Provider value={registry ?? metrics}>
      {children}
    </MetricsContext.Provider>
  );
}

/**
 * Hook to access metrics registry
 */
export function useMetrics(): MetricsRegistry {
  return React.useContext(MetricsContext);
}

/**
 * Hook to track component render count
 */
export function useRenderMetric(componentName: string): void {
  const metricsInstance = useMetrics();

  React.useEffect(() => {
    metricsInstance.increment('component.renders', { component: componentName });
  });
}

/**
 * Hook to track component mount/unmount
 */
export function useLifecycleMetric(componentName: string): void {
  const metricsInstance = useMetrics();

  React.useEffect(() => {
    metricsInstance.increment('component.mounts', { component: componentName });

    return () => {
      metricsInstance.increment('component.unmounts', { component: componentName });
    };
  }, [metricsInstance, componentName]);
}

/**
 * Hook to gauge active component instances
 */
export function useActiveInstanceMetric(componentName: string): void {
  const metricsInstance = useMetrics();
  const countRef = React.useRef(0);

  React.useEffect(() => {
    countRef.current++;
    metricsInstance.gauge('component.active', countRef.current, {
      component: componentName,
    });

    return () => {
      countRef.current--;
      metricsInstance.gauge('component.active', countRef.current, {
        component: componentName,
      });
    };
  }, [metricsInstance, componentName]);
}
