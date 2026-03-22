/**
 * @fileoverview Health Check Utilities
 *
 * Provides utilities for monitoring service health and managing
 * graceful degradation based on service status.
 *
 * @module lib/reliability/health-check
 *
 * @example
 * const health = createHealthChecker({
 *   services: {
 *     api: '/api/health',
 *     billing: '/api/billing/health',
 *   },
 *   interval: 30000,
 * });
 *
 * // Check health
 * const status = await health.check('api');
 */

import { useState, useEffect, useCallback, useRef } from 'react';

/**
 * Health status for a service
 */
export type HealthStatus = 'healthy' | 'degraded' | 'unhealthy' | 'unknown';

/**
 * Health check result
 */
export interface HealthCheckResult {
  /** Service name */
  service: string;
  /** Health status */
  status: HealthStatus;
  /** Response time in ms */
  latency: number;
  /** Last successful check timestamp */
  lastHealthyAt: number | null;
  /** Last check timestamp */
  lastCheckedAt: number;
  /** Error message if unhealthy */
  error?: string;
  /** Additional details from health endpoint */
  details?: Record<string, unknown>;
}

/**
 * Health check configuration for a service
 */
export interface ServiceHealthConfig {
  /** Health endpoint URL */
  url: string;
  /** Request timeout in ms */
  timeout?: number;
  /** Latency threshold for degraded status (ms) */
  degradedThreshold?: number;
  /** Custom health check function */
  check?: () => Promise<{ healthy: boolean; details?: Record<string, unknown> }>;
  /** Required for critical services */
  critical?: boolean;
}

/**
 * Health checker configuration
 */
export interface HealthCheckerConfig {
  /** Service health configurations */
  services: Record<string, string | ServiceHealthConfig>;
  /** Default check interval in ms */
  interval?: number;
  /** Default timeout in ms */
  timeout?: number;
  /** Default degraded threshold in ms */
  degradedThreshold?: number;
  /** Called when service status changes */
  onStatusChange?: (
    service: string,
    from: HealthStatus,
    to: HealthStatus,
    result: HealthCheckResult
  ) => void;
  /** Called when any check completes */
  onCheck?: (result: HealthCheckResult) => void;
}

/**
 * Overall system health
 */
export interface SystemHealth {
  /** Overall status */
  status: HealthStatus;
  /** Individual service results */
  services: Record<string, HealthCheckResult>;
  /** Whether all critical services are healthy */
  criticalHealthy: boolean;
  /** Last full check timestamp */
  lastCheckedAt: number;
}

/**
 * Default configuration values
 */
const DEFAULTS = {
  timeout: 5000,
  interval: 30000,
  degradedThreshold: 2000,
};

/**
 * Perform a health check on a single service
 */
async function checkService(
  name: string,
  config: ServiceHealthConfig
): Promise<HealthCheckResult> {
  const {
    url,
    timeout = DEFAULTS.timeout,
    degradedThreshold = DEFAULTS.degradedThreshold,
    check,
  } = config;

  const startTime = performance.now();

  try {
    let healthy = false;
    let details: Record<string, unknown> | undefined;

    if (check) {
      // Custom health check
      const result = await Promise.race([
        check(),
        new Promise<never>((_, reject) =>
          setTimeout(() => reject(new Error('Health check timeout')), timeout)
        ),
      ]);
      healthy = result.healthy;
      details = result.details;
    } else {
      // HTTP health check
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), timeout);

      try {
        const response = await fetch(url, {
          method: 'GET',
          signal: controller.signal,
          headers: { Accept: 'application/json' },
        });

        clearTimeout(timeoutId);

        healthy = response.ok;

        // Try to parse JSON response for details
        try {
          const json = await response.json();
          details = json;
        } catch {
          // Ignore JSON parse errors
        }
      } catch (error) {
        clearTimeout(timeoutId);
        throw error;
      }
    }

    const latency = performance.now() - startTime;

    // Determine status
    let status: HealthStatus;
    if (!healthy) {
      status = 'unhealthy';
    } else if (latency > degradedThreshold) {
      status = 'degraded';
    } else {
      status = 'healthy';
    }

    return {
      service: name,
      status,
      latency: Math.round(latency),
      lastHealthyAt: healthy ? Date.now() : null,
      lastCheckedAt: Date.now(),
      details,
    };
  } catch (error) {
    const latency = performance.now() - startTime;
    const errorMessage =
      error instanceof Error ? error.message : 'Unknown error';

    return {
      service: name,
      status: 'unhealthy',
      latency: Math.round(latency),
      lastHealthyAt: null,
      lastCheckedAt: Date.now(),
      error: errorMessage,
    };
  }
}

/**
 * Create a health checker for monitoring multiple services
 *
 * @example
 * const health = createHealthChecker({
 *   services: {
 *     api: '/api/health',
 *     billing: {
 *       url: '/api/billing/health',
 *       critical: true,
 *       timeout: 3000,
 *     },
 *     external: {
 *       url: 'https://api.external.com/health',
 *       degradedThreshold: 1000,
 *     },
 *   },
 *   interval: 30000,
 *   onStatusChange: (service, from, to) => {
 *     if (to === 'unhealthy') {
 *       alertOps(`${service} is unhealthy`);
 *     }
 *   },
 * });
 *
 * // Start monitoring
 * health.startMonitoring();
 *
 * // Check single service
 * const result = await health.check('api');
 *
 * // Check all services
 * const systemHealth = await health.checkAll();
 *
 * // Get current status
 * const status = health.getStatus('billing');
 */
export function createHealthChecker(config: HealthCheckerConfig): {
  /** Check a single service */
  check: (service: string) => Promise<HealthCheckResult>;
  /** Check all services */
  checkAll: () => Promise<SystemHealth>;
  /** Get current status of a service */
  getStatus: (service: string) => HealthCheckResult | null;
  /** Get system health */
  getSystemHealth: () => SystemHealth;
  /** Start automatic monitoring */
  startMonitoring: () => void;
  /** Stop automatic monitoring */
  stopMonitoring: () => void;
  /** Whether monitoring is active */
  isMonitoring: () => boolean;
  /** Subscribe to health changes */
  subscribe: (listener: (health: SystemHealth) => void) => () => void;
} {
  const {
    services: serviceConfigs,
    interval = DEFAULTS.interval,
    timeout = DEFAULTS.timeout,
    degradedThreshold = DEFAULTS.degradedThreshold,
    onStatusChange,
    onCheck,
  } = config;

  // Normalize service configs
  const services: Record<string, ServiceHealthConfig> = {};
  for (const [name, configOrUrl] of Object.entries(serviceConfigs)) {
    if (typeof configOrUrl === 'string') {
      services[name] = {
        url: configOrUrl,
        timeout,
        degradedThreshold,
      };
    } else {
      services[name] = {
        timeout,
        degradedThreshold,
        ...configOrUrl,
      };
    }
  }

  // State
  const results: Record<string, HealthCheckResult> = {};
  let monitoringInterval: NodeJS.Timeout | null = null;
  const listeners = new Set<(health: SystemHealth) => void>();

  const getSystemHealth = (): SystemHealth => {
    const serviceResults = { ...results };
    const statuses = Object.values(serviceResults).map((r) => r.status);

    // Calculate overall status
    let status: HealthStatus;
    if (statuses.some((s) => s === 'unhealthy')) {
      status = 'unhealthy';
    } else if (statuses.some((s) => s === 'degraded')) {
      status = 'degraded';
    } else if (statuses.every((s) => s === 'healthy')) {
      status = 'healthy';
    } else {
      status = 'unknown';
    }

    // Check critical services
    const criticalHealthy = Object.entries(services)
      .filter(([, config]) => config.critical)
      .every(([name]) => {
        const result = results[name];
        return result && result.status !== 'unhealthy';
      });

    return {
      status,
      services: serviceResults,
      criticalHealthy,
      lastCheckedAt: Date.now(),
    };
  };

  const notify = () => {
    const health = getSystemHealth();
    listeners.forEach((listener) => listener(health));
  };

  const check = async (serviceName: string): Promise<HealthCheckResult> => {
    const serviceConfig = services[serviceName];
    if (!serviceConfig) {
      return {
        service: serviceName,
        status: 'unknown',
        latency: 0,
        lastHealthyAt: null,
        lastCheckedAt: Date.now(),
        error: `Unknown service: ${serviceName}`,
      };
    }

    const previousResult = results[serviceName];
    const result = await checkService(serviceName, serviceConfig);

    // Update results
    if (previousResult && result.status === 'healthy') {
      result.lastHealthyAt = Date.now();
    } else if (previousResult?.lastHealthyAt && result.status !== 'healthy') {
      result.lastHealthyAt = previousResult.lastHealthyAt;
    }

    results[serviceName] = result;

    // Notify status change
    if (previousResult && previousResult.status !== result.status) {
      onStatusChange?.(serviceName, previousResult.status, result.status, result);
    }

    onCheck?.(result);
    notify();

    return result;
  };

  const checkAll = async (): Promise<SystemHealth> => {
    const checks = Object.keys(services).map((name) => check(name));
    await Promise.all(checks);
    return getSystemHealth();
  };

  const getStatus = (service: string): HealthCheckResult | null => {
    return results[service] ?? null;
  };

  const startMonitoring = () => {
    if (monitoringInterval) return;

    // Initial check
    checkAll();

    // Set up interval
    monitoringInterval = setInterval(checkAll, interval);
  };

  const stopMonitoring = () => {
    if (monitoringInterval) {
      clearInterval(monitoringInterval);
      monitoringInterval = null;
    }
  };

  const isMonitoring = () => monitoringInterval !== null;

  const subscribe = (listener: (health: SystemHealth) => void): (() => void) => {
    listeners.add(listener);
    return () => listeners.delete(listener);
  };

  return {
    check,
    checkAll,
    getStatus,
    getSystemHealth,
    startMonitoring,
    stopMonitoring,
    isMonitoring,
    subscribe,
  };
}

/**
 * Hook to use health checker in React components
 *
 * @example
 * function Dashboard() {
 *   const { systemHealth, checkAll, isChecking } = useHealthChecker({
 *     services: {
 *       api: '/api/health',
 *       billing: '/api/billing/health',
 *     },
 *     autoStart: true,
 *   });
 *
 *   return (
 *     <div>
 *       <StatusBadge status={systemHealth.status} />
 *       {!systemHealth.criticalHealthy && (
 *         <Alert>Some critical services are unavailable</Alert>
 *       )}
 *       <button onClick={checkAll} disabled={isChecking}>
 *         Refresh Status
 *       </button>
 *     </div>
 *   );
 * }
 */
export function useHealthChecker(
  config: HealthCheckerConfig & { autoStart?: boolean }
): {
  systemHealth: SystemHealth;
  check: (service: string) => Promise<HealthCheckResult>;
  checkAll: () => Promise<SystemHealth>;
  getStatus: (service: string) => HealthCheckResult | null;
  isChecking: boolean;
  startMonitoring: () => void;
  stopMonitoring: () => void;
} {
  const { autoStart = false, ...checkerConfig } = config;

  const checkerRef = useRef(createHealthChecker(checkerConfig));
  const [systemHealth, setSystemHealth] = useState<SystemHealth>(
    checkerRef.current.getSystemHealth
  );
  const [isChecking, setIsChecking] = useState(false);

  // Subscribe to health changes
  useEffect(() => {
    return checkerRef.current.subscribe(setSystemHealth);
  }, []);

  // Auto-start monitoring
  useEffect(() => {
    if (autoStart) {
      checkerRef.current.startMonitoring();
      return () => checkerRef.current.stopMonitoring();
    }
  }, [autoStart]);

  const check = useCallback(async (service: string) => {
    setIsChecking(true);
    try {
      return await checkerRef.current.check(service);
    } finally {
      setIsChecking(false);
    }
  }, []);

  const checkAll = useCallback(async () => {
    setIsChecking(true);
    try {
      return await checkerRef.current.checkAll();
    } finally {
      setIsChecking(false);
    }
  }, []);

  const getStatus = useCallback(
    (service: string) => checkerRef.current.getStatus(service),
    []
  );

  const startMonitoring = useCallback(
    () => checkerRef.current.startMonitoring(),
    []
  );

  const stopMonitoring = useCallback(
    () => checkerRef.current.stopMonitoring(),
    []
  );

  return {
    systemHealth,
    check,
    checkAll,
    getStatus,
    isChecking,
    startMonitoring,
    stopMonitoring,
  };
}

/**
 * Hook to get service-specific health status
 *
 * @example
 * function BillingSection() {
 *   const { status, latency, lastHealthyAt, error } = useServiceHealth('billing', {
 *     url: '/api/billing/health',
 *     interval: 60000,
 *   });
 *
 *   if (status === 'unhealthy') {
 *     return <BillingUnavailable />;
 *   }
 *
 *   return <BillingDashboard />;
 * }
 */
export function useServiceHealth(
  serviceName: string,
  config: ServiceHealthConfig & { interval?: number }
): HealthCheckResult & { isChecking: boolean; refresh: () => Promise<void> } {
  const { interval = DEFAULTS.interval, ...serviceConfig } = config;

  const [result, setResult] = useState<HealthCheckResult>({
    service: serviceName,
    status: 'unknown',
    latency: 0,
    lastHealthyAt: null,
    lastCheckedAt: 0,
  });
  const [isChecking, setIsChecking] = useState(false);

  const checkHealth = useCallback(async () => {
    setIsChecking(true);
    try {
      const newResult = await checkService(serviceName, serviceConfig);
      setResult((prev) => ({
        ...newResult,
        lastHealthyAt:
          newResult.status === 'healthy'
            ? Date.now()
            : prev.lastHealthyAt,
      }));
    } finally {
      setIsChecking(false);
    }
  }, [serviceName, serviceConfig]);

  // Initial check and interval
  useEffect(() => {
    checkHealth();
    const intervalId = setInterval(checkHealth, interval);
    return () => clearInterval(intervalId);
  }, [checkHealth, interval]);

  return {
    ...result,
    isChecking,
    refresh: checkHealth,
  };
}
