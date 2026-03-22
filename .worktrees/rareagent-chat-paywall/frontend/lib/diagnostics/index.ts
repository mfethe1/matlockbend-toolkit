/**
 * @fileoverview Project Diagnostics Module
 *
 * Provides utilities for project health checks, browser diagnostics,
 * and automated maintenance tasks for ongoing project health.
 *
 * @module lib/diagnostics
 *
 * @example
 * import {
 *   runHealthCheck,
 *   ProjectDiagnostics,
 *   getMaintenanceTasks,
 *   runMaintenanceTask,
 * } from '@/lib/diagnostics';
 *
 * // Run health check
 * const health = await runHealthCheck();
 * console.log(health.status, health.issues);
 *
 * // Get full diagnostics
 * const diagnostics = new ProjectDiagnostics();
 * const report = await diagnostics.generateReport();
 */

// ============================================================================
// Types
// ============================================================================

export type HealthStatus = 'healthy' | 'degraded' | 'unhealthy';

export interface HealthCheckResult {
  name: string;
  status: HealthStatus;
  message: string;
  details?: Record<string, unknown>;
  duration: number;
}

export interface ProjectHealth {
  status: HealthStatus;
  timestamp: string;
  checks: HealthCheckResult[];
  issues: string[];
  recommendations: string[];
}

export interface DiagnosticItem {
  name: string;
  value: string | number | boolean;
  status?: 'ok' | 'warning' | 'error';
  recommendation?: string;
}

export interface DiagnosticResult {
  category: string;
  items: DiagnosticItem[];
}

export interface MaintenanceTask {
  id: string;
  name: string;
  description: string;
  schedule: 'daily' | 'weekly' | 'monthly' | 'manual';
  lastRun?: string;
  nextRun?: string;
  enabled: boolean;
  run: () => Promise<MaintenanceTaskResult>;
}

export interface MaintenanceTaskResult {
  success: boolean;
  message: string;
  details?: Record<string, unknown>;
  duration: number;
}

// ============================================================================
// Health Check Registry
// ============================================================================

type HealthCheckFn = () => Promise<Omit<HealthCheckResult, 'name' | 'duration'>>;

const healthChecks: Map<string, HealthCheckFn> = new Map();

/**
 * Register a health check function.
 */
export function registerHealthCheck(name: string, check: HealthCheckFn): void {
  healthChecks.set(name, check);
}

/**
 * Unregister a health check.
 */
export function unregisterHealthCheck(name: string): boolean {
  return healthChecks.delete(name);
}

/**
 * Run a single health check with timing.
 */
async function runSingleCheck(name: string, check: HealthCheckFn): Promise<HealthCheckResult> {
  const start = performance.now();
  try {
    const result = await check();
    return {
      ...result,
      name,
      duration: performance.now() - start,
    };
  } catch (error) {
    return {
      name,
      status: 'unhealthy',
      message: error instanceof Error ? error.message : 'Unknown error',
      duration: performance.now() - start,
    };
  }
}

/**
 * Run all registered health checks.
 */
export async function runHealthCheck(): Promise<ProjectHealth> {
  const results: HealthCheckResult[] = [];
  const issues: string[] = [];
  const recommendations: string[] = [];

  for (const [name, check] of Array.from(healthChecks.entries())) {
    const result = await runSingleCheck(name, check);
    results.push(result);

    if (result.status === 'unhealthy') {
      issues.push(`${name}: ${result.message}`);
    } else if (result.status === 'degraded') {
      recommendations.push(`${name}: ${result.message}`);
    }
  }

  // Determine overall status
  let status: HealthStatus = 'healthy';
  if (results.some((r) => r.status === 'unhealthy')) {
    status = 'unhealthy';
  } else if (results.some((r) => r.status === 'degraded')) {
    status = 'degraded';
  }

  return {
    status,
    timestamp: new Date().toISOString(),
    checks: results,
    issues,
    recommendations,
  };
}

// ============================================================================
// Built-in Health Checks
// ============================================================================

// API Connectivity
registerHealthCheck('api-connectivity', async () => {
  if (typeof window === 'undefined') {
    return { status: 'healthy', message: 'Server-side: skipped' };
  }

  try {
    const response = await fetch('/api/health', { method: 'HEAD' });
    if (response.ok) {
      return { status: 'healthy', message: 'API reachable' };
    }
    return {
      status: 'degraded',
      message: `API returned ${response.status}`,
      details: { statusCode: response.status },
    };
  } catch (error) {
    return {
      status: 'unhealthy',
      message: 'API unreachable',
      details: { error: error instanceof Error ? error.message : 'Unknown' },
    };
  }
});

// memU Backend Health
registerHealthCheck('memu-backend', async () => {
  if (typeof window === 'undefined') {
    return { status: 'healthy', message: 'Server-side: skipped' };
  }

  try {
    const controller = new AbortController();
    const timeoutMs = 5000;
    const startedAt = (typeof performance !== 'undefined' ? performance.now() : Date.now());
    const timeout = setTimeout(() => controller.abort(), timeoutMs);
    const response = await fetch('/api/v1/memu/health', {
      method: 'GET',
      signal: controller.signal,
      cache: 'no-store',
    });
    clearTimeout(timeout);
    const latencyMs = Math.max(
      0,
      Math.round((typeof performance !== 'undefined' ? performance.now() : Date.now()) - startedAt),
    );

    if (!response.ok) {
      if (response.status === 401 || response.status === 403) {
        return {
          status: 'unhealthy',
          message: 'memU health endpoint blocked by auth (check route/public access config)',
          details: { statusCode: response.status, action: 'Allow unauthenticated GET /api/v1/memu/health' },
        };
      }

      return {
        status: 'degraded',
        message: `memU health returned ${response.status} (${latencyMs}ms)`,
        details: { statusCode: response.status, latencyMs },
      };
    }

    const body = (await response.json()) as {
      ok?: boolean;
      schema?: string;
      vector?: string;
      total_memories?: number;
    };

    if (!body.ok) {
      return { status: 'unhealthy', message: 'memU backend reported not ok', details: body };
    }

    if (body.schema !== 'ok' || body.vector !== 'ok') {
      return {
        status: 'unhealthy',
        message: `memU schema/vector issue (schema=${body.schema ?? 'unknown'}, vector=${body.vector ?? 'unknown'})`,
        details: body,
      };
    }

    const latencyBucket = latencyMs > 3000 ? 'slow' : latencyMs > 1200 ? 'moderate' : 'fast';

    return {
      status: 'healthy',
      message: `memU operational (${body.total_memories ?? 0} memories, ${latencyMs}ms ${latencyBucket})`,
      details: { ...body, latencyMs, latencyBucket },
    };
  } catch (error) {
    const isTimeout = error instanceof DOMException && error.name === 'AbortError';
    if (isTimeout) {
      return {
        status: 'degraded',
        message: 'memU health check timed out (>5s)',
        details: { timeoutMs: 5000, action: 'Investigate backend latency / Railway cold starts' },
      };
    }

    return {
      status: 'unhealthy',
      message: 'memU backend unreachable',
      details: { error: error instanceof Error ? error.message : 'Unknown' },
    };
  }
});

// Local Storage
registerHealthCheck('local-storage', async () => {
  if (typeof window === 'undefined') {
    return { status: 'healthy', message: 'Server-side: skipped' };
  }

  try {
    const testKey = '__health_check_test__';
    localStorage.setItem(testKey, 'test');
    localStorage.removeItem(testKey);

    const usage = JSON.stringify(localStorage).length;
    const maxSize = 5 * 1024 * 1024; // 5MB
    const usagePercent = (usage / maxSize) * 100;

    if (usagePercent > 90) {
      return {
        status: 'degraded',
        message: `Storage ${usagePercent.toFixed(1)}% full`,
        details: { usageBytes: usage, usagePercent },
      };
    }

    return {
      status: 'healthy',
      message: 'Storage operational',
      details: { usageBytes: usage, usagePercent },
    };
  } catch {
    return { status: 'unhealthy', message: 'Storage unavailable' };
  }
});

// Memory Usage
registerHealthCheck('memory', async () => {
  if (typeof window === 'undefined' || !('memory' in performance)) {
    return { status: 'healthy', message: 'Memory check unavailable' };
  }

  const memory = (
    performance as unknown as { memory: { usedJSHeapSize: number; jsHeapSizeLimit: number } }
  ).memory;
  const usagePercent = (memory.usedJSHeapSize / memory.jsHeapSizeLimit) * 100;

  if (usagePercent > 90) {
    return {
      status: 'unhealthy',
      message: `Memory critical: ${usagePercent.toFixed(1)}%`,
      details: {
        usedMB: Math.round(memory.usedJSHeapSize / 1024 / 1024),
        limitMB: Math.round(memory.jsHeapSizeLimit / 1024 / 1024),
      },
    };
  }

  if (usagePercent > 70) {
    return {
      status: 'degraded',
      message: `Memory elevated: ${usagePercent.toFixed(1)}%`,
    };
  }

  return { status: 'healthy', message: 'Memory normal' };
});

// Network Status
registerHealthCheck('network', async () => {
  if (typeof window === 'undefined') {
    return { status: 'healthy', message: 'Server-side: skipped' };
  }

  if (!navigator.onLine) {
    return { status: 'unhealthy', message: 'Offline' };
  }

  const connection = (navigator as Navigator & { connection?: { effectiveType?: string; downlink?: number } }).connection;
  if (connection?.effectiveType) {
    const slowConnections = ['slow-2g', '2g'];
    if (slowConnections.includes(connection.effectiveType)) {
      return {
        status: 'degraded',
        message: `Slow connection: ${connection.effectiveType}`,
        details: { effectiveType: connection.effectiveType, downlink: connection.downlink },
      };
    }
  }

  return { status: 'healthy', message: 'Online' };
});

// ============================================================================
// Project Diagnostics
// ============================================================================

/**
 * Collect comprehensive project diagnostics.
 */
export class ProjectDiagnostics {
  private results: DiagnosticResult[] = [];

  /**
   * Collect environment information.
   */
  collectEnvironment(): DiagnosticResult {
    const items: DiagnosticItem[] = [
      { name: 'Node Environment', value: process.env.NODE_ENV || 'development' },
      { name: 'Version', value: process.env.NEXT_PUBLIC_VERSION || 'unknown' },
    ];

    if (typeof window !== 'undefined') {
      items.push(
        { name: 'User Agent', value: navigator.userAgent },
        { name: 'Language', value: navigator.language },
        { name: 'Online', value: navigator.onLine, status: navigator.onLine ? 'ok' : 'error' },
        { name: 'Cookies Enabled', value: navigator.cookieEnabled },
        { name: 'Screen', value: `${screen.width}x${screen.height}` },
        { name: 'Viewport', value: `${window.innerWidth}x${window.innerHeight}` },
        { name: 'Device Pixel Ratio', value: window.devicePixelRatio }
      );
    }

    return { category: 'Environment', items };
  }

  /**
   * Collect performance metrics.
   */
  collectPerformance(): DiagnosticResult {
    const items: DiagnosticItem[] = [];

    if (typeof window !== 'undefined' && 'performance' in window) {
      const navigation = performance.getEntriesByType('navigation')[0] as
        | PerformanceNavigationTiming
        | undefined;

      if (navigation) {
        const loadTime = navigation.loadEventEnd - navigation.startTime;
        const domReady = navigation.domContentLoadedEventEnd - navigation.startTime;
        const ttfb = navigation.responseStart - navigation.requestStart;

        items.push(
          {
            name: 'Page Load',
            value: `${Math.round(loadTime)}ms`,
            status: loadTime < 3000 ? 'ok' : loadTime < 5000 ? 'warning' : 'error',
          },
          {
            name: 'DOM Ready',
            value: `${Math.round(domReady)}ms`,
            status: domReady < 1500 ? 'ok' : domReady < 3000 ? 'warning' : 'error',
          },
          {
            name: 'TTFB',
            value: `${Math.round(ttfb)}ms`,
            status: ttfb < 600 ? 'ok' : ttfb < 1000 ? 'warning' : 'error',
          }
        );
      }

      const resources = performance.getEntriesByType('resource') as PerformanceResourceTiming[];
      items.push(
        { name: 'Total Resources', value: resources.length },
        { name: 'Scripts', value: resources.filter((r) => r.initiatorType === 'script').length },
        { name: 'Stylesheets', value: resources.filter((r) => r.initiatorType === 'link').length },
        { name: 'Images', value: resources.filter((r) => r.initiatorType === 'img').length }
      );
    }

    return { category: 'Performance', items };
  }

  /**
   * Collect feature support information.
   */
  collectFeatureSupport(): DiagnosticResult {
    const items: DiagnosticItem[] = [];

    if (typeof window !== 'undefined') {
      const features = [
        { name: 'LocalStorage', check: () => 'localStorage' in window },
        { name: 'SessionStorage', check: () => 'sessionStorage' in window },
        { name: 'IndexedDB', check: () => 'indexedDB' in window },
        { name: 'Service Workers', check: () => 'serviceWorker' in navigator },
        { name: 'Web Workers', check: () => 'Worker' in window },
        { name: 'WebSockets', check: () => 'WebSocket' in window },
        { name: 'Fetch API', check: () => 'fetch' in window },
        { name: 'IntersectionObserver', check: () => 'IntersectionObserver' in window },
        { name: 'ResizeObserver', check: () => 'ResizeObserver' in window },
        { name: 'Clipboard API', check: () => 'clipboard' in navigator },
      ];

      for (const feature of features) {
        const supported = feature.check();
        items.push({
          name: feature.name,
          value: supported,
          status: supported ? 'ok' : 'warning',
        });
      }
    }

    return { category: 'Feature Support', items };
  }

  /**
   * Generate full diagnostic report.
   */
  async generateReport(): Promise<DiagnosticResult[]> {
    this.results = [
      this.collectEnvironment(),
      this.collectPerformance(),
      this.collectFeatureSupport(),
    ];
    return this.results;
  }

  /**
   * Format report as text.
   */
  formatAsText(results: DiagnosticResult[]): string {
    const lines: string[] = ['PROJECT DIAGNOSTICS REPORT', '='.repeat(50), ''];

    for (const section of results) {
      lines.push(`## ${section.category}`, '');

      for (const item of section.items) {
        const emoji =
          item.status === 'ok' ? '✅' : item.status === 'warning' ? '⚠️' : item.status === 'error' ? '❌' : '  ';
        lines.push(`${emoji} ${item.name}: ${item.value}`);
        if (item.recommendation) {
          lines.push(`   → ${item.recommendation}`);
        }
      }
      lines.push('');
    }

    return lines.join('\n');
  }
}

// ============================================================================
// Maintenance Task Registry
// ============================================================================

const maintenanceTasks: Map<string, MaintenanceTask> = new Map();

/**
 * Register a maintenance task.
 */
export function registerMaintenanceTask(task: MaintenanceTask): void {
  maintenanceTasks.set(task.id, task);
}

/**
 * Get all registered maintenance tasks.
 */
export function getMaintenanceTasks(): MaintenanceTask[] {
  return Array.from(maintenanceTasks.values());
}

/**
 * Run a specific maintenance task by ID.
 */
export async function runMaintenanceTask(taskId: string): Promise<MaintenanceTaskResult> {
  const task = maintenanceTasks.get(taskId);
  if (!task) {
    return { success: false, message: `Task ${taskId} not found`, duration: 0 };
  }

  const start = performance.now();
  try {
    const result = await task.run();
    task.lastRun = new Date().toISOString();
    return result;
  } catch (error) {
    return {
      success: false,
      message: error instanceof Error ? error.message : 'Unknown error',
      duration: performance.now() - start,
    };
  }
}

// ============================================================================
// Built-in Maintenance Tasks
// ============================================================================

// Clear stale cache
registerMaintenanceTask({
  id: 'clear-stale-cache',
  name: 'Clear Stale Cache',
  description: 'Remove cached data older than 7 days',
  schedule: 'weekly',
  enabled: true,
  run: async () => {
    if (typeof window === 'undefined') {
      return { success: true, message: 'Server-side: skipped', duration: 0 };
    }

    const start = performance.now();
    let clearedCount = 0;
    const maxAge = 7 * 24 * 60 * 60 * 1000;

    for (let i = localStorage.length - 1; i >= 0; i--) {
      const key = localStorage.key(i);
      if (!key) continue;

      try {
        const item = JSON.parse(localStorage.getItem(key) || '{}');
        if (item.timestamp && Date.now() - item.timestamp > maxAge) {
          localStorage.removeItem(key);
          clearedCount++;
        }
      } catch {
        // Not timestamped JSON, skip
      }
    }

    return {
      success: true,
      message: `Cleared ${clearedCount} stale items`,
      details: { clearedCount },
      duration: performance.now() - start,
    };
  },
});

// Compact storage
registerMaintenanceTask({
  id: 'compact-storage',
  name: 'Compact Storage',
  description: 'Optimize local storage by re-serializing JSON',
  schedule: 'monthly',
  enabled: true,
  run: async () => {
    if (typeof window === 'undefined') {
      return { success: true, message: 'Server-side: skipped', duration: 0 };
    }

    const start = performance.now();
    const beforeSize = JSON.stringify(localStorage).length;

    for (let i = 0; i < localStorage.length; i++) {
      const key = localStorage.key(i);
      if (!key) continue;

      try {
        const value = JSON.parse(localStorage.getItem(key) || '');
        localStorage.setItem(key, JSON.stringify(value));
      } catch {
        // Not JSON, skip
      }
    }

    const afterSize = JSON.stringify(localStorage).length;
    const savedBytes = beforeSize - afterSize;

    return {
      success: true,
      message: `Saved ${savedBytes} bytes`,
      details: { beforeSize, afterSize, savedBytes },
      duration: performance.now() - start,
    };
  },
});

// Clear error logs
registerMaintenanceTask({
  id: 'clear-error-logs',
  name: 'Clear Error Logs',
  description: 'Remove old error logs from storage',
  schedule: 'daily',
  enabled: true,
  run: async () => {
    if (typeof window === 'undefined') {
      return { success: true, message: 'Server-side: skipped', duration: 0 };
    }

    const start = performance.now();
    const errorLogKey = '__error_logs__';
    const existingLogs = localStorage.getItem(errorLogKey);

    if (existingLogs) {
      try {
        const logs = JSON.parse(existingLogs);
        const maxAge = 24 * 60 * 60 * 1000; // 24 hours
        const filtered = logs.filter(
          (log: { timestamp: number }) => Date.now() - log.timestamp < maxAge
        );
        localStorage.setItem(errorLogKey, JSON.stringify(filtered));

        return {
          success: true,
          message: `Removed ${logs.length - filtered.length} old logs`,
          details: { before: logs.length, after: filtered.length },
          duration: performance.now() - start,
        };
      } catch {
        return { success: false, message: 'Invalid error log format', duration: performance.now() - start };
      }
    }

    return { success: true, message: 'No logs to clear', duration: performance.now() - start };
  },
});

// ============================================================================
// Exports
// ============================================================================

export { healthChecks, maintenanceTasks };
