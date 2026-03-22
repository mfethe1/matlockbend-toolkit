/**
 * @fileoverview Request Caching and Deduplication
 *
 * Prevents duplicate concurrent requests and caches responses for a configurable duration.
 *
 * @module lib/reliability/request-cache
 *
 * @example
 * const cache = new RequestCache({ ttl: 5000 });
 *
 * // Multiple calls with same key will reuse the same request
 * const [result1, result2] = await Promise.all([
 *   cache.dedupe('users', () => fetchUsers()),
 *   cache.dedupe('users', () => fetchUsers()), // Won't make a second request
 * ]);
 */

/**
 * Cache entry with metadata
 */
interface CacheEntry<T> {
  data: T;
  timestamp: number;
  expiresAt: number;
}

/**
 * Pending request tracking
 */
interface PendingRequest<T> {
  promise: Promise<T>;
  timestamp: number;
}

/**
 * Request cache configuration
 */
export interface RequestCacheConfig {
  /** Time to live in milliseconds (default: 30000) */
  ttl: number;
  /** Maximum number of entries (default: 100) */
  maxEntries: number;
  /** Whether to use stale data while revalidating (default: true) */
  staleWhileRevalidate: boolean;
  /** Additional time to serve stale data while fetching fresh (default: ttl) */
  staleTime: number;
}

/**
 * Request cache for deduplication and caching
 */
export class RequestCache {
  private cache = new Map<string, CacheEntry<unknown>>();
  private pending = new Map<string, PendingRequest<unknown>>();
  private config: Required<RequestCacheConfig>;

  constructor(config: Partial<RequestCacheConfig> = {}) {
    this.config = {
      ttl: config.ttl ?? 30000,
      maxEntries: config.maxEntries ?? 100,
      staleWhileRevalidate: config.staleWhileRevalidate ?? true,
      staleTime: config.staleTime ?? config.ttl ?? 30000,
    };
  }

  /**
   * Deduplicate concurrent requests with the same key
   *
   * @example
   * // These will all use the same underlying request
   * const results = await Promise.all([
   *   cache.dedupe('user-123', () => fetchUser(123)),
   *   cache.dedupe('user-123', () => fetchUser(123)),
   *   cache.dedupe('user-123', () => fetchUser(123)),
   * ]);
   */
  async dedupe<T>(key: string, fetcher: () => Promise<T>): Promise<T> {
    // Check if there's already a pending request
    const pending = this.pending.get(key) as PendingRequest<T> | undefined;
    if (pending) {
      return pending.promise;
    }

    // Create new request
    const promise = this.executeRequest(key, fetcher);
    this.pending.set(key, { promise: promise as Promise<unknown>, timestamp: Date.now() });

    try {
      const result = await promise;
      return result;
    } finally {
      this.pending.delete(key);
    }
  }

  /**
   * Get cached data or fetch fresh data
   *
   * @example
   * const user = await cache.get('user-123', () => fetchUser(123));
   */
  async get<T>(key: string, fetcher: () => Promise<T>): Promise<T> {
    const cached = this.cache.get(key) as CacheEntry<T> | undefined;
    const now = Date.now();

    // Check if we have fresh cached data
    if (cached && cached.expiresAt > now) {
      return cached.data;
    }

    // Check if we can serve stale data while revalidating
    if (
      this.config.staleWhileRevalidate &&
      cached &&
      cached.expiresAt + this.config.staleTime > now
    ) {
      // Revalidate in background
      this.dedupe(key, fetcher).catch(() => {
        // Ignore errors during background revalidation
      });
      return cached.data;
    }

    // Fetch fresh data
    return this.dedupe(key, fetcher);
  }

  /**
   * Execute the request and cache the result
   */
  private async executeRequest<T>(key: string, fetcher: () => Promise<T>): Promise<T> {
    const data = await fetcher();
    const now = Date.now();

    // Enforce max entries
    if (this.cache.size >= this.config.maxEntries) {
      this.evictOldest();
    }

    // Store in cache
    this.cache.set(key, {
      data,
      timestamp: now,
      expiresAt: now + this.config.ttl,
    });

    return data;
  }

  /**
   * Evict the oldest cache entry
   */
  private evictOldest(): void {
    let oldestKey: string | null = null;
    let oldestTime = Infinity;

    this.cache.forEach((entry, key) => {
      if (entry.timestamp < oldestTime) {
        oldestTime = entry.timestamp;
        oldestKey = key;
      }
    });

    if (oldestKey) {
      this.cache.delete(oldestKey);
    }
  }

  /**
   * Invalidate a specific cache entry
   */
  invalidate(key: string): void {
    this.cache.delete(key);
  }

  /**
   * Invalidate all cache entries matching a pattern
   *
   * @example
   * cache.invalidatePattern('user-'); // Invalidates all user-* keys
   */
  invalidatePattern(pattern: string): void {
    this.cache.forEach((_, key) => {
      if (key.startsWith(pattern)) {
        this.cache.delete(key);
      }
    });
  }

  /**
   * Clear all cached data
   */
  clear(): void {
    this.cache.clear();
  }

  /**
   * Manually set a cache entry
   */
  set<T>(key: string, data: T, ttl?: number): void {
    const now = Date.now();
    this.cache.set(key, {
      data,
      timestamp: now,
      expiresAt: now + (ttl ?? this.config.ttl),
    });
  }

  /**
   * Check if a key is cached and not expired
   */
  has(key: string): boolean {
    const cached = this.cache.get(key);
    return cached !== undefined && cached.expiresAt > Date.now();
  }

  /**
   * Get cache statistics
   */
  getStats(): {
    size: number;
    pendingRequests: number;
    oldestEntry: number | null;
    newestEntry: number | null;
  } {
    let oldest = Infinity;
    let newest = 0;

    this.cache.forEach((entry) => {
      if (entry.timestamp < oldest) oldest = entry.timestamp;
      if (entry.timestamp > newest) newest = entry.timestamp;
    });

    return {
      size: this.cache.size,
      pendingRequests: this.pending.size,
      oldestEntry: this.cache.size > 0 ? oldest : null,
      newestEntry: this.cache.size > 0 ? newest : null,
    };
  }
}

// Default cache instance
export const requestCache = new RequestCache();

/**
 * Decorator to add caching to an async function
 *
 * @example
 * const cachedFetchUser = withCache(
 *   'user',
 *   (id: string) => fetchUser(id),
 *   { ttl: 60000 }
 * );
 *
 * const user = await cachedFetchUser('123');
 */
export function withCache<TArgs extends unknown[], TResult>(
  keyPrefix: string,
  fn: (...args: TArgs) => Promise<TResult>,
  config?: Partial<RequestCacheConfig>
): (...args: TArgs) => Promise<TResult> {
  const cache = config ? new RequestCache(config) : requestCache;

  return (...args: TArgs) => {
    const key = `${keyPrefix}:${JSON.stringify(args)}`;
    return cache.get(key, () => fn(...args));
  };
}

/**
 * Decorator to add deduplication only (no caching)
 *
 * @example
 * const dedupedSave = withDedupe(
 *   'save-user',
 *   (user: User) => saveUser(user)
 * );
 *
 * // Multiple rapid calls will only execute once
 * await Promise.all([
 *   dedupedSave(user),
 *   dedupedSave(user),
 *   dedupedSave(user),
 * ]);
 */
export function withDedupe<TArgs extends unknown[], TResult>(
  keyPrefix: string,
  fn: (...args: TArgs) => Promise<TResult>
): (...args: TArgs) => Promise<TResult> {
  const cache = new RequestCache({ ttl: 0 }); // No caching, just deduplication

  return (...args: TArgs) => {
    const key = `${keyPrefix}:${JSON.stringify(args)}`;
    return cache.dedupe(key, () => fn(...args));
  };
}
