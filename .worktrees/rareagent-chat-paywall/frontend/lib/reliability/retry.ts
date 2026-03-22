/**
 * @fileoverview Retry Logic with Exponential Backoff
 *
 * Provides utilities for retrying failed operations with configurable backoff.
 *
 * @module lib/reliability/retry
 *
 * @example
 * const data = await retry(
 *   () => fetchData('/api/data'),
 *   { maxAttempts: 3, baseDelay: 1000 }
 * );
 */

/**
 * Retry configuration options
 */
export interface RetryConfig {
  /** Maximum number of attempts (default: 3) */
  maxAttempts: number;
  /** Base delay in milliseconds (default: 1000) */
  baseDelay: number;
  /** Maximum delay in milliseconds (default: 30000) */
  maxDelay: number;
  /** Multiplier for exponential backoff (default: 2) */
  backoffMultiplier: number;
  /** Add random jitter to delays (default: true) */
  jitter: boolean;
  /** Custom function to determine if error is retryable */
  isRetryable?: (error: Error, attempt: number) => boolean;
  /** Callback on each retry attempt */
  onRetry?: (error: Error, attempt: number, delay: number) => void;
  /** Abort signal to cancel retries */
  signal?: AbortSignal;
}

/**
 * Default retry configuration
 */
const DEFAULT_CONFIG: RetryConfig = {
  maxAttempts: 3,
  baseDelay: 1000,
  maxDelay: 30000,
  backoffMultiplier: 2,
  jitter: true,
};

/**
 * Error thrown when all retry attempts are exhausted
 */
export class RetryExhaustedError extends Error {
  constructor(
    public readonly attempts: number,
    public readonly lastError: Error
  ) {
    super(`All ${attempts} retry attempts exhausted. Last error: ${lastError.message}`);
    this.name = 'RetryExhaustedError';
  }
}

/**
 * Error thrown when retry is aborted
 */
export class RetryAbortedError extends Error {
  constructor(public readonly attempt: number) {
    super(`Retry aborted after ${attempt} attempts`);
    this.name = 'RetryAbortedError';
  }
}

/**
 * Calculate delay with exponential backoff and optional jitter
 */
function calculateDelay(
  attempt: number,
  baseDelay: number,
  maxDelay: number,
  multiplier: number,
  jitter: boolean
): number {
  // Exponential backoff: baseDelay * multiplier^attempt
  let delay = baseDelay * Math.pow(multiplier, attempt - 1);

  // Cap at maxDelay
  delay = Math.min(delay, maxDelay);

  // Add jitter (random value between 0 and delay * 0.3)
  if (jitter) {
    const jitterAmount = delay * 0.3 * Math.random();
    delay += jitterAmount;
  }

  return Math.floor(delay);
}

/**
 * Default function to determine if an error is retryable
 */
function defaultIsRetryable(error: Error): boolean {
  // Don't retry client errors (4xx) except for specific cases
  if (error.name === 'ApiError' && 'status' in error) {
    const status = (error as Error & { status: number }).status;
    // Retry server errors (5xx) and rate limiting (429)
    if (status >= 500 || status === 429) {
      return true;
    }
    // Retry timeout (408)
    if (status === 408) {
      return true;
    }
    // Don't retry other client errors
    return false;
  }

  // Retry network errors
  if (error.name === 'TypeError' && error.message.includes('fetch')) {
    return true;
  }

  // Retry timeout errors
  if (error.name === 'AbortError' || error.message.includes('timeout')) {
    return true;
  }

  // Default to retrying unknown errors
  return true;
}

/**
 * Sleep for a specified duration
 */
function sleep(ms: number, signal?: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    if (signal?.aborted) {
      reject(new DOMException('Aborted', 'AbortError'));
      return;
    }

    const timeoutId = setTimeout(resolve, ms);

    signal?.addEventListener('abort', () => {
      clearTimeout(timeoutId);
      reject(new DOMException('Aborted', 'AbortError'));
    });
  });
}

/**
 * Retry an async function with exponential backoff
 *
 * @example
 * // Basic usage
 * const data = await retry(() => fetchData('/api/data'));
 *
 * // With custom config
 * const data = await retry(
 *   () => fetchData('/api/data'),
 *   {
 *     maxAttempts: 5,
 *     baseDelay: 500,
 *     onRetry: (error, attempt) => console.log(`Retry ${attempt}:`, error),
 *   }
 * );
 *
 * // With abort signal
 * const controller = new AbortController();
 * const data = await retry(
 *   () => fetchData('/api/data'),
 *   { signal: controller.signal }
 * );
 * // Later: controller.abort();
 */
export async function retry<T>(
  fn: () => Promise<T>,
  config: Partial<RetryConfig> = {}
): Promise<T> {
  const options: RetryConfig = { ...DEFAULT_CONFIG, ...config };
  const isRetryable = options.isRetryable ?? defaultIsRetryable;

  let lastError: Error = new Error('No attempts made');

  for (let attempt = 1; attempt <= options.maxAttempts; attempt++) {
    // Check if aborted
    if (options.signal?.aborted) {
      throw new RetryAbortedError(attempt);
    }

    try {
      return await fn();
    } catch (error) {
      lastError = error instanceof Error ? error : new Error(String(error));

      // Check if this is the last attempt
      if (attempt >= options.maxAttempts) {
        break;
      }

      // Check if error is retryable
      if (!isRetryable(lastError, attempt)) {
        throw lastError;
      }

      // Calculate delay
      const delay = calculateDelay(
        attempt,
        options.baseDelay,
        options.maxDelay,
        options.backoffMultiplier,
        options.jitter
      );

      // Call onRetry callback
      options.onRetry?.(lastError, attempt, delay);

      // Wait before next attempt
      try {
        await sleep(delay, options.signal);
      } catch {
        throw new RetryAbortedError(attempt);
      }
    }
  }

  throw new RetryExhaustedError(options.maxAttempts, lastError);
}

/**
 * Higher-order function to wrap an async function with retry logic
 *
 * @example
 * const fetchWithRetry = withRetry(fetchData, { maxAttempts: 3 });
 * const data = await fetchWithRetry('/api/data');
 */
export function withRetry<TArgs extends unknown[], TResult>(
  fn: (...args: TArgs) => Promise<TResult>,
  config: Partial<RetryConfig> = {}
): (...args: TArgs) => Promise<TResult> {
  return (...args: TArgs) => retry(() => fn(...args), config);
}

/**
 * Retry with linear backoff instead of exponential
 *
 * @example
 * const data = await retryLinear(() => fetchData('/api/data'), {
 *   maxAttempts: 3,
 *   delay: 1000, // Fixed 1 second between retries
 * });
 */
export async function retryLinear<T>(
  fn: () => Promise<T>,
  config: { maxAttempts?: number; delay?: number; signal?: AbortSignal } = {}
): Promise<T> {
  const { maxAttempts = 3, delay = 1000, signal } = config;

  return retry(fn, {
    maxAttempts,
    baseDelay: delay,
    backoffMultiplier: 1, // Linear = no multiplier
    jitter: false,
    signal,
  });
}

/**
 * Retry only for specific error types
 *
 * @example
 * const data = await retryOnNetworkError(() => fetchData('/api/data'));
 */
export async function retryOnNetworkError<T>(
  fn: () => Promise<T>,
  config: Partial<RetryConfig> = {}
): Promise<T> {
  return retry(fn, {
    ...config,
    isRetryable: (error) => {
      // Only retry network-related errors
      if (error.name === 'TypeError' && error.message.includes('fetch')) {
        return true;
      }
      if (error.message.includes('network') || error.message.includes('Network')) {
        return true;
      }
      if (error.name === 'ApiError' && 'status' in error) {
        const status = (error as Error & { status: number }).status;
        return status >= 500 || status === 429 || status === 408;
      }
      return false;
    },
  });
}

/**
 * Create a retryable fetch wrapper
 *
 * @example
 * const fetchWithRetry = createRetryableFetch({ maxAttempts: 3 });
 * const response = await fetchWithRetry('/api/data');
 */
export function createRetryableFetch(
  config: Partial<RetryConfig> = {}
): typeof fetch {
  return async (input: RequestInfo | URL, init?: RequestInit) => {
    return retry(
      async () => {
        const response = await fetch(input, init);

        // Throw on server errors so they can be retried
        if (response.status >= 500 || response.status === 429) {
          const error = new Error(`HTTP ${response.status}`) as Error & { status: number };
          error.name = 'ApiError';
          error.status = response.status;
          throw error;
        }

        return response;
      },
      {
        ...config,
        // Combine abort signals
        signal: init?.signal ?? config.signal,
      }
    );
  };
}
