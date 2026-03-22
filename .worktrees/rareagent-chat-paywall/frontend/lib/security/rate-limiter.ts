/**
 * @fileoverview Client-side Rate Limiter
 *
 * Provides rate limiting for API requests to prevent abuse
 * and comply with backend rate limits.
 *
 * @module lib/security/rate-limiter
 *
 * @example
 * const limiter = new RateLimiter({ maxRequests: 10, windowMs: 60000 });
 *
 * async function makeRequest() {
 *   if (!limiter.canMakeRequest()) {
 *     throw new Error('Rate limit exceeded');
 *   }
 *   limiter.recordRequest();
 *   return fetch('/api/data');
 * }
 */

/**
 * Rate limiter configuration
 */
export interface RateLimiterConfig {
  /** Maximum requests allowed in the time window */
  maxRequests: number;
  /** Time window in milliseconds */
  windowMs: number;
  /** Optional key for namespacing (e.g., 'auth', 'api') */
  namespace?: string;
}

/**
 * Request record for tracking
 */
interface RequestRecord {
  timestamp: number;
}

/**
 * Client-side rate limiter using sliding window algorithm
 */
export class RateLimiter {
  private requests: RequestRecord[] = [];
  private config: Required<RateLimiterConfig>;

  constructor(config: RateLimiterConfig) {
    this.config = {
      maxRequests: config.maxRequests,
      windowMs: config.windowMs,
      namespace: config.namespace || 'default',
    };
  }

  /**
   * Clean up old requests outside the window
   */
  private cleanup(): void {
    const now = Date.now();
    const windowStart = now - this.config.windowMs;
    this.requests = this.requests.filter((r) => r.timestamp > windowStart);
  }

  /**
   * Check if a request can be made
   */
  canMakeRequest(): boolean {
    this.cleanup();
    return this.requests.length < this.config.maxRequests;
  }

  /**
   * Record a request
   */
  recordRequest(): void {
    this.cleanup();
    this.requests.push({ timestamp: Date.now() });
  }

  /**
   * Get remaining requests in current window
   */
  getRemainingRequests(): number {
    this.cleanup();
    return Math.max(0, this.config.maxRequests - this.requests.length);
  }

  /**
   * Get time until rate limit resets (in ms)
   */
  getResetTime(): number {
    if (this.requests.length === 0) {
      return 0;
    }
    const oldestRequest = this.requests[0];
    const resetTime = oldestRequest.timestamp + this.config.windowMs - Date.now();
    return Math.max(0, resetTime);
  }

  /**
   * Reset the rate limiter
   */
  reset(): void {
    this.requests = [];
  }
}

/**
 * Pre-configured rate limiters for different use cases
 */
export const rateLimiters = {
  /** Authentication attempts: 5 per minute */
  auth: new RateLimiter({
    maxRequests: 5,
    windowMs: 60 * 1000,
    namespace: 'auth',
  }),

  /** General API requests: 100 per minute */
  api: new RateLimiter({
    maxRequests: 100,
    windowMs: 60 * 1000,
    namespace: 'api',
  }),

  /** Password reset requests: 3 per hour */
  passwordReset: new RateLimiter({
    maxRequests: 3,
    windowMs: 60 * 60 * 1000,
    namespace: 'passwordReset',
  }),

  /** File uploads: 10 per minute */
  upload: new RateLimiter({
    maxRequests: 10,
    windowMs: 60 * 1000,
    namespace: 'upload',
  }),
};

/**
 * Rate limit error
 */
export class RateLimitError extends Error {
  constructor(
    message: string,
    public retryAfterMs: number
  ) {
    super(message);
    this.name = 'RateLimitError';
  }
}

/**
 * Wrapper function that applies rate limiting to any async function
 *
 * @example
 * const rateLimitedFetch = withRateLimit(fetch, rateLimiters.api);
 * await rateLimitedFetch('/api/data');
 */
export function withRateLimit<T extends (...args: unknown[]) => Promise<unknown>>(
  fn: T,
  limiter: RateLimiter
): T {
  return (async (...args: Parameters<T>) => {
    if (!limiter.canMakeRequest()) {
      const resetTime = limiter.getResetTime();
      throw new RateLimitError(
        `Rate limit exceeded. Try again in ${Math.ceil(resetTime / 1000)} seconds.`,
        resetTime
      );
    }

    limiter.recordRequest();
    return fn(...args);
  }) as T;
}

/**
 * React hook for rate limiting
 *
 * @example
 * const { canRequest, remainingRequests, makeRequest } = useRateLimit(rateLimiters.auth);
 *
 * const handleSubmit = async () => {
 *   if (!canRequest) {
 *     toast.error('Too many attempts. Please wait.');
 *     return;
 *   }
 *   await makeRequest(() => login(credentials));
 * };
 */
export function useRateLimit(limiter: RateLimiter) {
  const canRequest = limiter.canMakeRequest();
  const remainingRequests = limiter.getRemainingRequests();
  const resetTime = limiter.getResetTime();

  const makeRequest = async <T>(fn: () => Promise<T>): Promise<T> => {
    if (!limiter.canMakeRequest()) {
      throw new RateLimitError(
        'Rate limit exceeded',
        limiter.getResetTime()
      );
    }

    limiter.recordRequest();
    return fn();
  };

  return {
    canRequest,
    remainingRequests,
    resetTime,
    makeRequest,
  };
}
