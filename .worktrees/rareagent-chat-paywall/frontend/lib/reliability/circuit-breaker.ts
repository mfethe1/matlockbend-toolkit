/**
 * @fileoverview Circuit Breaker Pattern Implementation
 *
 * Prevents cascading failures by temporarily stopping requests to failing services.
 *
 * States:
 * - CLOSED: Normal operation, requests flow through
 * - OPEN: Service is failing, requests are rejected immediately
 * - HALF_OPEN: Testing if service has recovered
 *
 * @module lib/reliability/circuit-breaker
 *
 * @example
 * const breaker = new CircuitBreaker('payment-api', {
 *   failureThreshold: 5,
 *   recoveryTimeout: 30000,
 * });
 *
 * async function processPayment(data) {
 *   return breaker.execute(() => paymentApi.charge(data));
 * }
 */

/**
 * Circuit breaker states
 */
export type CircuitState = 'CLOSED' | 'OPEN' | 'HALF_OPEN';

/**
 * Circuit breaker configuration
 */
export interface CircuitBreakerConfig {
  /** Number of failures before opening circuit (default: 5) */
  failureThreshold: number;
  /** Time in ms before attempting recovery (default: 30000) */
  recoveryTimeout: number;
  /** Number of successes needed to close circuit from half-open (default: 2) */
  successThreshold: number;
  /** Time window in ms to count failures (default: 60000) */
  failureWindow: number;
  /** Callback when state changes */
  onStateChange?: (from: CircuitState, to: CircuitState, serviceName: string) => void;
}

/**
 * Circuit breaker error
 */
export class CircuitOpenError extends Error {
  constructor(
    public serviceName: string,
    public retryAfter: number
  ) {
    super(`Circuit breaker is open for ${serviceName}. Retry after ${Math.ceil(retryAfter / 1000)}s`);
    this.name = 'CircuitOpenError';
  }
}

/**
 * Failure record for tracking
 */
interface FailureRecord {
  timestamp: number;
  error: Error;
}

/**
 * Circuit Breaker implementation
 */
export class CircuitBreaker {
  private state: CircuitState = 'CLOSED';
  private failures: FailureRecord[] = [];
  private successCount = 0;
  private lastFailureTime = 0;
  private config: Required<CircuitBreakerConfig>;

  constructor(
    public readonly serviceName: string,
    config: Partial<CircuitBreakerConfig> = {}
  ) {
    this.config = {
      failureThreshold: config.failureThreshold ?? 5,
      recoveryTimeout: config.recoveryTimeout ?? 30000,
      successThreshold: config.successThreshold ?? 2,
      failureWindow: config.failureWindow ?? 60000,
      onStateChange: config.onStateChange ?? (() => {}),
    };
  }

  /**
   * Execute a function through the circuit breaker
   */
  async execute<T>(fn: () => Promise<T>): Promise<T> {
    // Check if we can proceed
    if (!this.canExecute()) {
      const retryAfter = this.lastFailureTime + this.config.recoveryTimeout - Date.now();
      throw new CircuitOpenError(this.serviceName, retryAfter);
    }

    try {
      const result = await fn();
      this.onSuccess();
      return result;
    } catch (error) {
      this.onFailure(error instanceof Error ? error : new Error(String(error)));
      throw error;
    }
  }

  /**
   * Check if execution is allowed
   */
  private canExecute(): boolean {
    this.cleanupOldFailures();

    switch (this.state) {
      case 'CLOSED':
        return true;

      case 'OPEN':
        // Check if recovery timeout has passed
        if (Date.now() - this.lastFailureTime >= this.config.recoveryTimeout) {
          this.transitionTo('HALF_OPEN');
          return true;
        }
        return false;

      case 'HALF_OPEN':
        return true;

      default:
        return true;
    }
  }

  /**
   * Handle successful execution
   */
  private onSuccess(): void {
    switch (this.state) {
      case 'HALF_OPEN':
        this.successCount++;
        if (this.successCount >= this.config.successThreshold) {
          this.transitionTo('CLOSED');
          this.reset();
        }
        break;

      case 'CLOSED':
        // Reset failure count on success
        this.failures = [];
        break;
    }
  }

  /**
   * Handle failed execution
   */
  private onFailure(error: Error): void {
    this.failures.push({ timestamp: Date.now(), error });
    this.lastFailureTime = Date.now();

    switch (this.state) {
      case 'CLOSED':
        if (this.getRecentFailureCount() >= this.config.failureThreshold) {
          this.transitionTo('OPEN');
        }
        break;

      case 'HALF_OPEN':
        // Any failure in half-open goes back to open
        this.transitionTo('OPEN');
        break;
    }
  }

  /**
   * Get number of failures within the failure window
   */
  private getRecentFailureCount(): number {
    const cutoff = Date.now() - this.config.failureWindow;
    return this.failures.filter((f) => f.timestamp > cutoff).length;
  }

  /**
   * Remove failures outside the failure window
   */
  private cleanupOldFailures(): void {
    const cutoff = Date.now() - this.config.failureWindow;
    this.failures = this.failures.filter((f) => f.timestamp > cutoff);
  }

  /**
   * Transition to a new state
   */
  private transitionTo(newState: CircuitState): void {
    const oldState = this.state;
    this.state = newState;
    this.successCount = 0;
    this.config.onStateChange(oldState, newState, this.serviceName);
  }

  /**
   * Reset the circuit breaker
   */
  reset(): void {
    this.failures = [];
    this.successCount = 0;
    this.lastFailureTime = 0;
    if (this.state !== 'CLOSED') {
      this.transitionTo('CLOSED');
    }
  }

  /**
   * Force the circuit open (for testing or manual intervention)
   */
  forceOpen(): void {
    this.lastFailureTime = Date.now();
    this.transitionTo('OPEN');
  }

  /**
   * Force the circuit closed (for testing or manual intervention)
   */
  forceClose(): void {
    this.reset();
  }

  /**
   * Get current state
   */
  getState(): CircuitState {
    return this.state;
  }

  /**
   * Get circuit breaker statistics
   */
  getStats(): {
    state: CircuitState;
    failureCount: number;
    successCount: number;
    lastFailureTime: number | null;
    retryAfter: number | null;
  } {
    const retryAfter =
      this.state === 'OPEN'
        ? Math.max(0, this.lastFailureTime + this.config.recoveryTimeout - Date.now())
        : null;

    return {
      state: this.state,
      failureCount: this.getRecentFailureCount(),
      successCount: this.successCount,
      lastFailureTime: this.lastFailureTime || null,
      retryAfter,
    };
  }
}

/**
 * Registry of circuit breakers for different services
 */
class CircuitBreakerRegistry {
  private breakers = new Map<string, CircuitBreaker>();
  private defaultConfig: Partial<CircuitBreakerConfig> = {};

  /**
   * Set default configuration for new circuit breakers
   */
  setDefaultConfig(config: Partial<CircuitBreakerConfig>): void {
    this.defaultConfig = config;
  }

  /**
   * Get or create a circuit breaker for a service
   */
  get(serviceName: string, config?: Partial<CircuitBreakerConfig>): CircuitBreaker {
    if (!this.breakers.has(serviceName)) {
      this.breakers.set(
        serviceName,
        new CircuitBreaker(serviceName, { ...this.defaultConfig, ...config })
      );
    }
    return this.breakers.get(serviceName)!;
  }

  /**
   * Get all circuit breakers
   */
  getAll(): Map<string, CircuitBreaker> {
    return new Map(this.breakers);
  }

  /**
   * Get statistics for all circuit breakers
   */
  getAllStats(): Record<string, ReturnType<CircuitBreaker['getStats']>> {
    const stats: Record<string, ReturnType<CircuitBreaker['getStats']>> = {};
    this.breakers.forEach((breaker, name) => {
      stats[name] = breaker.getStats();
    });
    return stats;
  }

  /**
   * Reset all circuit breakers
   */
  resetAll(): void {
    this.breakers.forEach((breaker) => breaker.reset());
  }

  /**
   * Remove a circuit breaker
   */
  remove(serviceName: string): boolean {
    return this.breakers.delete(serviceName);
  }

  /**
   * Clear all circuit breakers
   */
  clear(): void {
    this.breakers.clear();
  }
}

// Singleton registry
export const circuitBreakerRegistry = new CircuitBreakerRegistry();

/**
 * Decorator function to wrap an async function with circuit breaker protection
 *
 * @example
 * const protectedFetch = withCircuitBreaker('api', async (url) => {
 *   const response = await fetch(url);
 *   return response.json();
 * });
 *
 * const data = await protectedFetch('/api/data');
 */
export function withCircuitBreaker<TArgs extends unknown[], TResult>(
  serviceName: string,
  fn: (...args: TArgs) => Promise<TResult>,
  config?: Partial<CircuitBreakerConfig>
): (...args: TArgs) => Promise<TResult> {
  const breaker = circuitBreakerRegistry.get(serviceName, config);

  return (...args: TArgs) => {
    return breaker.execute(() => fn(...args));
  };
}
