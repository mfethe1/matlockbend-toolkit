'use client';

/**
 * @fileoverview Graceful Degradation Utilities
 *
 * Provides components and hooks for handling service failures gracefully,
 * including fallback data, degraded UI states, and service boundary management.
 *
 * @module lib/reliability/graceful-degradation
 *
 * @example
 * // Wrap components in service boundaries
 * <ServiceProvider>
 *   <ServiceBoundary name="billing" fallback={<BillingOffline />}>
 *     <BillingDashboard />
 *   </ServiceBoundary>
 * </ServiceProvider>
 *
 * @example
 * // Use graceful operations with fallbacks
 * const { execute, data, isUsingFallback } = useGracefulOperation({
 *   operation: fetchUserData,
 *   fallback: cachedUserData,
 * });
 */

import * as React from 'react';
import { useNetworkStatus } from './network-status';

// ============================================================================
// Types
// ============================================================================

export type ServiceStatus = 'healthy' | 'degraded' | 'unavailable' | 'unknown';

export interface ServiceConfig {
  /** Service identifier */
  name: string;
  /** Check interval in ms */
  checkInterval?: number;
  /** Custom health check function */
  healthCheck?: () => Promise<boolean>;
  /** Timeout for health check */
  timeout?: number;
}

export interface ServiceContextValue {
  /** Map of service statuses */
  services: Map<string, ServiceStatus>;
  /** Register a service */
  registerService: (config: ServiceConfig) => void;
  /** Unregister a service */
  unregisterService: (name: string) => void;
  /** Update service status */
  updateStatus: (name: string, status: ServiceStatus) => void;
  /** Get status for a service */
  getStatus: (name: string) => ServiceStatus;
  /** Whether any service is degraded */
  hasDegradedServices: boolean;
}

export interface FallbackData<T> {
  data: T;
  timestamp: number;
  source: 'cache' | 'default' | 'stale';
}

// ============================================================================
// Service Context
// ============================================================================

const ServiceContext = React.createContext<ServiceContextValue | null>(null);

export interface ServiceProviderProps {
  children: React.ReactNode;
}

/**
 * Provider for managing service health states across the application.
 */
export function ServiceProvider({ children }: ServiceProviderProps) {
  const [services, setServices] = React.useState<Map<string, ServiceStatus>>(
    new Map()
  );
  const checkIntervalsRef = React.useRef<Map<string, ReturnType<typeof setInterval>>>(
    new Map()
  );

  const registerService = React.useCallback((config: ServiceConfig) => {
    setServices((prev) => {
      const next = new Map(prev);
      next.set(config.name, 'unknown');
      return next;
    });

    // Set up health check interval if provided
    if (config.healthCheck && config.checkInterval) {
      const interval = setInterval(async () => {
        try {
          const timeoutPromise = new Promise<boolean>((_, reject) => {
            setTimeout(() => reject(new Error('Timeout')), config.timeout ?? 5000);
          });
          const healthy = await Promise.race([config.healthCheck!(), timeoutPromise]);
          setServices((prev) => {
            const next = new Map(prev);
            next.set(config.name, healthy ? 'healthy' : 'degraded');
            return next;
          });
        } catch {
          setServices((prev) => {
            const next = new Map(prev);
            next.set(config.name, 'unavailable');
            return next;
          });
        }
      }, config.checkInterval);

      checkIntervalsRef.current.set(config.name, interval);
    }
  }, []);

  const unregisterService = React.useCallback((name: string) => {
    const interval = checkIntervalsRef.current.get(name);
    if (interval) {
      clearInterval(interval);
      checkIntervalsRef.current.delete(name);
    }
    setServices((prev) => {
      const next = new Map(prev);
      next.delete(name);
      return next;
    });
  }, []);

  const updateStatus = React.useCallback((name: string, status: ServiceStatus) => {
    setServices((prev) => {
      const next = new Map(prev);
      next.set(name, status);
      return next;
    });
  }, []);

  const getStatus = React.useCallback(
    (name: string): ServiceStatus => {
      return services.get(name) ?? 'unknown';
    },
    [services]
  );

  const hasDegradedServices = React.useMemo(() => {
    for (const status of Array.from(services.values())) {
      if (status === 'degraded' || status === 'unavailable') {
        return true;
      }
    }
    return false;
  }, [services]);

  // Cleanup on unmount
  React.useEffect(() => {
    return () => {
      for (const interval of Array.from(checkIntervalsRef.current.values())) {
        clearInterval(interval);
      }
    };
  }, []);

  const value: ServiceContextValue = {
    services,
    registerService,
    unregisterService,
    updateStatus,
    getStatus,
    hasDegradedServices,
  };

  return (
    <ServiceContext.Provider value={value}>{children}</ServiceContext.Provider>
  );
}

// ============================================================================
// Service Status Hooks
// ============================================================================

/**
 * Hook to access service status context (throws if not in provider).
 */
export function useServiceStatus(): ServiceContextValue {
  const context = React.useContext(ServiceContext);
  if (!context) {
    throw new Error('useServiceStatus must be used within a ServiceProvider');
  }
  return context;
}

/**
 * Hook to access service status context (returns null if not in provider).
 */
export function useOptionalServiceStatus(): ServiceContextValue | null {
  return React.useContext(ServiceContext);
}

// ============================================================================
// Service Boundary Component
// ============================================================================

export interface ServiceBoundaryProps {
  /** Service name to monitor */
  name: string;
  /** Fallback UI when service is unavailable */
  fallback: React.ReactNode;
  /** Fallback UI when service is degraded (optional) */
  degradedFallback?: React.ReactNode;
  /** Children to render when service is healthy */
  children: React.ReactNode;
  /** Health check function */
  healthCheck?: () => Promise<boolean>;
  /** Check interval in ms */
  checkInterval?: number;
}

/**
 * Component boundary that shows fallback when a service is unavailable.
 */
export function ServiceBoundary({
  name,
  fallback,
  degradedFallback,
  children,
  healthCheck,
  checkInterval = 30000,
}: ServiceBoundaryProps) {
  const context = useOptionalServiceStatus();
  const [localStatus, setLocalStatus] = React.useState<ServiceStatus>('unknown');

  // Use context if available, otherwise use local state
  const status = context?.getStatus(name) ?? localStatus;

  React.useEffect(() => {
    if (context && healthCheck) {
      context.registerService({
        name,
        healthCheck,
        checkInterval,
      });
      return () => context.unregisterService(name);
    }

    // Local health check if no context
    if (healthCheck && !context) {
      const runCheck = async () => {
        try {
          const healthy = await healthCheck();
          setLocalStatus(healthy ? 'healthy' : 'degraded');
        } catch {
          setLocalStatus('unavailable');
        }
      };

      runCheck();
      const interval = setInterval(runCheck, checkInterval);
      return () => clearInterval(interval);
    }
  }, [context, name, healthCheck, checkInterval]);

  if (status === 'unavailable') {
    return <>{fallback}</>;
  }

  if (status === 'degraded' && degradedFallback) {
    return <>{degradedFallback}</>;
  }

  return <>{children}</>;
}

// ============================================================================
// Offline-Aware Component
// ============================================================================

export interface OfflineAwareProps {
  /** Content to show when online */
  children: React.ReactNode;
  /** Content to show when offline */
  offlineFallback: React.ReactNode;
  /** Whether to show cached content when offline (default: false) */
  showCachedOffline?: boolean;
}

/**
 * Component that shows different content based on network status.
 */
export function OfflineAware({
  children,
  offlineFallback,
  showCachedOffline = false,
}: OfflineAwareProps) {
  const { isOnline } = useNetworkStatus();

  if (!isOnline && !showCachedOffline) {
    return <>{offlineFallback}</>;
  }

  return <>{children}</>;
}

// ============================================================================
// Fallback Data Provider
// ============================================================================

interface FallbackContextValue<T> {
  data: T | null;
  isUsingFallback: boolean;
  source: 'live' | 'cache' | 'default' | 'stale';
  lastUpdated: number | null;
}

const FallbackContext = React.createContext<FallbackContextValue<unknown> | null>(
  null
);

export interface FallbackProviderProps<T> {
  /** Primary data source */
  data: T | null | undefined;
  /** Fallback data when primary is unavailable */
  fallbackData: T;
  /** Whether primary data is loading */
  isLoading?: boolean;
  /** Whether primary data has error */
  hasError?: boolean;
  /** Cache key for persistence */
  cacheKey?: string;
  /** Stale time in ms (data older than this uses fallback) */
  staleTime?: number;
  children: React.ReactNode;
}

/**
 * Provider that supplies fallback data when primary data is unavailable.
 */
export function FallbackProvider<T>({
  data,
  fallbackData,
  isLoading = false,
  hasError = false,
  cacheKey,
  staleTime,
  children,
}: FallbackProviderProps<T>) {
  const [cachedData, setCachedData] = React.useState<FallbackData<T> | null>(null);

  // Load from cache on mount
  React.useEffect(() => {
    if (cacheKey) {
      try {
        const stored = localStorage.getItem(`fallback:${cacheKey}`);
        if (stored) {
          const parsed = JSON.parse(stored) as FallbackData<T>;
          setCachedData(parsed);
        }
      } catch {
        // Ignore cache errors
      }
    }
  }, [cacheKey]);

  // Update cache when data changes
  React.useEffect(() => {
    if (data && cacheKey) {
      const cacheEntry: FallbackData<T> = {
        data,
        timestamp: Date.now(),
        source: 'cache',
      };
      try {
        localStorage.setItem(`fallback:${cacheKey}`, JSON.stringify(cacheEntry));
        setCachedData(cacheEntry);
      } catch {
        // Ignore cache errors
      }
    }
  }, [data, cacheKey]);

  // Determine what data to use
  let resolvedData: T | null = null;
  let source: FallbackContextValue<T>['source'] = 'live';
  let lastUpdated: number | null = null;

  if (data && !hasError) {
    resolvedData = data;
    source = 'live';
    lastUpdated = Date.now();
  } else if (cachedData) {
    const isStale = staleTime && Date.now() - cachedData.timestamp > staleTime;
    if (!isStale) {
      resolvedData = cachedData.data;
      source = 'cache';
      lastUpdated = cachedData.timestamp;
    } else {
      resolvedData = cachedData.data;
      source = 'stale';
      lastUpdated = cachedData.timestamp;
    }
  } else if (fallbackData) {
    resolvedData = fallbackData;
    source = 'default';
    lastUpdated = null;
  }

  const value: FallbackContextValue<T> = {
    data: resolvedData,
    isUsingFallback: source !== 'live',
    source,
    lastUpdated,
  };

  return (
    <FallbackContext.Provider value={value as FallbackContextValue<unknown>}>
      {children}
    </FallbackContext.Provider>
  );
}

/**
 * Hook to access fallback data from nearest FallbackProvider.
 */
export function useFallbackData<T>(): FallbackContextValue<T> {
  const context = React.useContext(FallbackContext);
  if (!context) {
    throw new Error('useFallbackData must be used within a FallbackProvider');
  }
  return context as FallbackContextValue<T>;
}

// ============================================================================
// Graceful Operation Hook
// ============================================================================

export interface GracefulOperationOptions<T, A extends unknown[]> {
  /** Primary operation to execute */
  operation: (...args: A) => Promise<T>;
  /** Fallback value when operation fails */
  fallback: T;
  /** Number of retries before using fallback */
  retries?: number;
  /** Timeout for operation in ms */
  timeout?: number;
  /** Callback when falling back */
  onFallback?: (error: Error) => void;
  /** Whether to cache successful results */
  cacheKey?: string;
}

export interface GracefulOperationResult<T, A extends unknown[]> {
  /** Execute the operation */
  execute: (...args: A) => Promise<T>;
  /** Current data (either from operation or fallback) */
  data: T | null;
  /** Whether currently using fallback data */
  isUsingFallback: boolean;
  /** Whether operation is in progress */
  isLoading: boolean;
  /** Last error (if any) */
  error: Error | null;
  /** Reset to initial state */
  reset: () => void;
}

/**
 * Hook for executing operations with graceful fallback on failure.
 */
export function useGracefulOperation<T, A extends unknown[]>({
  operation,
  fallback,
  retries = 1,
  timeout = 10000,
  onFallback,
  cacheKey,
}: GracefulOperationOptions<T, A>): GracefulOperationResult<T, A> {
  const [data, setData] = React.useState<T | null>(null);
  const [isUsingFallback, setIsUsingFallback] = React.useState(false);
  const [isLoading, setIsLoading] = React.useState(false);
  const [error, setError] = React.useState<Error | null>(null);

  // Load cached data on mount
  React.useEffect(() => {
    if (cacheKey) {
      try {
        const cached = localStorage.getItem(`graceful:${cacheKey}`);
        if (cached) {
          setData(JSON.parse(cached));
        }
      } catch {
        // Ignore
      }
    }
  }, [cacheKey]);

  const execute = React.useCallback(
    async (...args: A): Promise<T> => {
      setIsLoading(true);
      setError(null);

      let lastError: Error | null = null;
      let attempts = 0;

      while (attempts <= retries) {
        try {
          const timeoutPromise = new Promise<never>((_, reject) => {
            setTimeout(() => reject(new Error('Operation timeout')), timeout);
          });

          const result = await Promise.race([operation(...args), timeoutPromise]);

          // Success - cache and return
          setData(result);
          setIsUsingFallback(false);
          setIsLoading(false);

          if (cacheKey) {
            try {
              localStorage.setItem(`graceful:${cacheKey}`, JSON.stringify(result));
            } catch {
              // Ignore cache errors
            }
          }

          return result;
        } catch (e) {
          lastError = e instanceof Error ? e : new Error(String(e));
          attempts++;
        }
      }

      // All retries exhausted - use fallback
      setError(lastError);
      setData(fallback);
      setIsUsingFallback(true);
      setIsLoading(false);
      onFallback?.(lastError!);

      return fallback;
    },
    [operation, fallback, retries, timeout, onFallback, cacheKey]
  );

  const reset = React.useCallback(() => {
    setData(null);
    setIsUsingFallback(false);
    setIsLoading(false);
    setError(null);
  }, []);

  return {
    execute,
    data,
    isUsingFallback,
    isLoading,
    error,
    reset,
  };
}

// ============================================================================
// Degradation UI Components
// ============================================================================

export interface DegradedBannerProps {
  /** Message to display */
  message?: string;
  /** Services that are degraded */
  services?: string[];
  /** Additional class names */
  className?: string;
}

/**
 * Banner to show when services are in degraded state.
 */
export function DegradedBanner({
  message = 'Some features may be limited due to service issues.',
  services = [],
  className,
}: DegradedBannerProps) {
  return (
    <div
      className={`bg-yellow-50 border-l-4 border-yellow-400 p-4 ${className ?? ''}`}
      role="alert"
    >
      <div className="flex">
        <div className="flex-shrink-0">
          <svg
            className="h-5 w-5 text-yellow-400"
            viewBox="0 0 20 20"
            fill="currentColor"
          >
            <path
              fillRule="evenodd"
              d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z"
              clipRule="evenodd"
            />
          </svg>
        </div>
        <div className="ml-3">
          <p className="text-sm text-yellow-700">{message}</p>
          {services.length > 0 && (
            <p className="mt-1 text-xs text-yellow-600">
              Affected services: {services.join(', ')}
            </p>
          )}
        </div>
      </div>
    </div>
  );
}

export interface ServiceUnavailableProps {
  /** Service name */
  serviceName: string;
  /** Custom message */
  message?: string;
  /** Retry callback */
  onRetry?: () => void;
  /** Additional class names */
  className?: string;
}

/**
 * Component to show when a service is completely unavailable.
 */
export function ServiceUnavailable({
  serviceName,
  message,
  onRetry,
  className,
}: ServiceUnavailableProps) {
  const defaultMessage = `The ${serviceName} service is currently unavailable. Please try again later.`;

  return (
    <div
      className={`flex flex-col items-center justify-center p-8 text-center ${className ?? ''}`}
      role="alert"
    >
      <svg
        className="h-16 w-16 text-gray-400 mb-4"
        fill="none"
        viewBox="0 0 24 24"
        stroke="currentColor"
      >
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={1.5}
          d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
        />
      </svg>
      <h3 className="text-lg font-medium text-gray-900 mb-2">Service Unavailable</h3>
      <p className="text-gray-600 mb-4">{message ?? defaultMessage}</p>
      {onRetry && (
        <button
          onClick={onRetry}
          className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors"
        >
          Try Again
        </button>
      )}
    </div>
  );
}
