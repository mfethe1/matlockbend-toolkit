/**
 * @fileoverview Reliability Module Exports
 *
 * Provides utilities for building reliable frontend applications:
 * - Network status detection (online/offline)
 * - Circuit breaker pattern for failing services
 * - Request caching and deduplication
 * - Retry logic with exponential backoff
 * - Offline action queuing with auto-sync
 * - Service health monitoring
 *
 * @module lib/reliability
 *
 * @example
 * import {
 *   useNetworkStatus,
 *   CircuitBreaker,
 *   RequestCache,
 *   retry,
 *   withRetry,
 *   createOfflineQueue,
 *   useHealthChecker,
 * } from '@/lib/reliability';
 */

// Network status
export {
  useNetworkStatus,
  getNetworkStatusManager,
  OfflineBanner,
  type NetworkStatus,
} from './network-status';

// Circuit breaker
export {
  CircuitBreaker,
  CircuitOpenError,
  circuitBreakerRegistry,
  withCircuitBreaker,
  type CircuitState,
  type CircuitBreakerConfig,
} from './circuit-breaker';

// Request caching
export {
  RequestCache,
  requestCache,
  withCache,
  withDedupe,
  type RequestCacheConfig,
} from './request-cache';

// Retry logic
export {
  retry,
  withRetry,
  retryLinear,
  retryOnNetworkError,
  createRetryableFetch,
  RetryExhaustedError,
  RetryAbortedError,
  type RetryConfig,
} from './retry';

// Offline queue
export {
  createOfflineQueue,
  useOfflineQueue,
  withOfflineQueue,
  type QueuedAction,
  type OfflineQueueConfig,
  type QueueState,
} from './offline-queue';

// Health checks
export {
  createHealthChecker,
  useHealthChecker,
  useServiceHealth,
  type HealthStatus,
  type HealthCheckResult,
  type ServiceHealthConfig,
  type HealthCheckerConfig,
  type SystemHealth,
} from './health-check';

// Graceful degradation
export {
  ServiceProvider,
  ServiceBoundary,
  useServiceStatus,
  useOptionalServiceStatus,
  OfflineAware,
  FallbackProvider,
  useFallbackData,
  useGracefulOperation,
  DegradedBanner,
  ServiceUnavailable,
  type ServiceConfig,
  type ServiceContextValue,
} from './graceful-degradation';

// IndexedDB storage
export {
  createIndexedDB,
  createCacheStore,
  useIndexedDB,
  type IndexConfig,
  type StoreConfig,
  type IndexedDBConfig,
  type QueryOptions,
} from './indexed-db';
