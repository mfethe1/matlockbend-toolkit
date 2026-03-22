import {
  RequestCache,
  requestCache,
  withCache,
  withDedupe,
} from '@/lib/reliability/request-cache';

describe('RequestCache', () => {
  let cache: RequestCache;

  beforeEach(() => {
    cache = new RequestCache({
      ttl: 100,
      maxEntries: 5,
      staleWhileRevalidate: true,
      staleTime: 50,
    });
  });

  describe('dedupe', () => {
    it('deduplicates concurrent requests', async () => {
      const fetcher = jest.fn().mockResolvedValue('result');

      // Start multiple requests simultaneously
      const [result1, result2, result3] = await Promise.all([
        cache.dedupe('key', fetcher),
        cache.dedupe('key', fetcher),
        cache.dedupe('key', fetcher),
      ]);

      expect(result1).toBe('result');
      expect(result2).toBe('result');
      expect(result3).toBe('result');

      // Should only have called the fetcher once
      expect(fetcher).toHaveBeenCalledTimes(1);
    });

    it('allows new request after previous completes', async () => {
      const fetcher = jest.fn().mockResolvedValue('result');

      await cache.dedupe('key', fetcher);
      await cache.dedupe('key', fetcher);

      expect(fetcher).toHaveBeenCalledTimes(2);
    });

    it('propagates errors to all callers', async () => {
      const fetcher = jest.fn().mockRejectedValue(new Error('fail'));

      const promises = [
        cache.dedupe('key', fetcher),
        cache.dedupe('key', fetcher),
      ];

      await expect(promises[0]).rejects.toThrow('fail');
      await expect(promises[1]).rejects.toThrow('fail');

      expect(fetcher).toHaveBeenCalledTimes(1);
    });
  });

  describe('get', () => {
    it('returns cached data when available', async () => {
      const fetcher = jest.fn().mockResolvedValue('result');

      const result1 = await cache.get('key', fetcher);
      const result2 = await cache.get('key', fetcher);

      expect(result1).toBe('result');
      expect(result2).toBe('result');
      expect(fetcher).toHaveBeenCalledTimes(1);
    });

    it('fetches fresh data after TTL expires', async () => {
      const fetcher = jest.fn()
        .mockResolvedValueOnce('result1')
        .mockResolvedValueOnce('result2');

      const result1 = await cache.get('key', fetcher);
      expect(result1).toBe('result1');

      // Wait for TTL to expire
      await new Promise((resolve) => setTimeout(resolve, 150));

      const result2 = await cache.get('key', fetcher);
      expect(result2).toBe('result2');
      expect(fetcher).toHaveBeenCalledTimes(2);
    });

    it('serves stale data while revalidating', async () => {
      const fetcher = jest.fn()
        .mockResolvedValueOnce('result1')
        .mockImplementationOnce(() => new Promise((resolve) => setTimeout(() => resolve('result2'), 50)));

      // First fetch
      const result1 = await cache.get('key', fetcher);
      expect(result1).toBe('result1');

      // Wait for data to become stale but not expired
      await new Promise((resolve) => setTimeout(resolve, 110));

      // Should return stale data immediately
      const result2 = await cache.get('key', fetcher);
      expect(result2).toBe('result1'); // Still stale data

      // Wait for revalidation to complete
      await new Promise((resolve) => setTimeout(resolve, 100));

      // Now should have fresh data
      const result3 = await cache.get('key', fetcher);
      expect(result3).toBe('result2');
    });
  });

  describe('invalidate', () => {
    it('removes specific cache entry', async () => {
      const fetcher = jest.fn().mockResolvedValue('result');

      await cache.get('key', fetcher);
      expect(fetcher).toHaveBeenCalledTimes(1);

      cache.invalidate('key');

      await cache.get('key', fetcher);
      expect(fetcher).toHaveBeenCalledTimes(2);
    });

    it('invalidates by pattern', async () => {
      const fetcher = jest.fn().mockResolvedValue('result');

      await cache.get('user-1', fetcher);
      await cache.get('user-2', fetcher);
      await cache.get('post-1', fetcher);

      cache.invalidatePattern('user-');

      // user-* should be refetched
      await cache.get('user-1', fetcher);
      await cache.get('user-2', fetcher);

      // post-* should still be cached
      await cache.get('post-1', fetcher);

      expect(fetcher).toHaveBeenCalledTimes(5); // 3 initial + 2 refetch
    });
  });

  describe('set', () => {
    it('manually sets cache entry', async () => {
      cache.set('key', 'manual-value');

      const fetcher = jest.fn().mockResolvedValue('fetched');
      const result = await cache.get('key', fetcher);

      expect(result).toBe('manual-value');
      expect(fetcher).not.toHaveBeenCalled();
    });

    it('respects custom TTL', async () => {
      cache.set('key', 'value', 50);

      expect(cache.has('key')).toBe(true);

      await new Promise((resolve) => setTimeout(resolve, 60));

      expect(cache.has('key')).toBe(false);
    });
  });

  describe('has', () => {
    it('returns true for cached and valid entries', async () => {
      const fetcher = jest.fn().mockResolvedValue('result');
      await cache.get('key', fetcher);

      expect(cache.has('key')).toBe(true);
    });

    it('returns false for expired entries', async () => {
      const fetcher = jest.fn().mockResolvedValue('result');
      await cache.get('key', fetcher);

      await new Promise((resolve) => setTimeout(resolve, 150));

      expect(cache.has('key')).toBe(false);
    });

    it('returns false for non-existent entries', () => {
      expect(cache.has('non-existent')).toBe(false);
    });
  });

  describe('maxEntries', () => {
    it('evicts oldest entry when limit reached', async () => {
      const fetcher = jest.fn().mockImplementation((key) => Promise.resolve(key));

      // Fill cache to limit
      for (let i = 0; i < 5; i++) {
        await cache.get(`key-${i}`, () => fetcher(`key-${i}`));
        // Small delay to ensure different timestamps
        await new Promise((resolve) => setTimeout(resolve, 10));
      }

      expect(cache.getStats().size).toBe(5);

      // Add one more
      await cache.get('key-5', () => fetcher('key-5'));

      expect(cache.getStats().size).toBe(5); // Still 5, oldest evicted
      expect(cache.has('key-0')).toBe(false); // First one evicted
      expect(cache.has('key-5')).toBe(true); // New one present
    });
  });

  describe('getStats', () => {
    it('returns correct statistics', async () => {
      const fetcher = jest.fn().mockResolvedValue('result');

      await cache.get('key-1', fetcher);
      await cache.get('key-2', fetcher);

      const stats = cache.getStats();

      expect(stats.size).toBe(2);
      expect(stats.pendingRequests).toBe(0);
      expect(stats.oldestEntry).toBeDefined();
      expect(stats.newestEntry).toBeDefined();
    });
  });
});

describe('withCache', () => {
  it('creates cached version of function', async () => {
    const fn = jest.fn().mockResolvedValue('result');
    const cachedFn = withCache('test', fn);

    await cachedFn('arg1');
    await cachedFn('arg1');

    expect(fn).toHaveBeenCalledTimes(1);
  });

  it('uses different cache keys for different arguments', async () => {
    const fn = jest.fn().mockImplementation((arg) => Promise.resolve(arg));
    const cachedFn = withCache('test', fn);

    await cachedFn('arg1');
    await cachedFn('arg2');
    await cachedFn('arg1');

    expect(fn).toHaveBeenCalledTimes(2);
  });
});

describe('withDedupe', () => {
  it('deduplicates concurrent calls', async () => {
    const fn = jest.fn().mockImplementation(
      () => new Promise((resolve) => setTimeout(() => resolve('result'), 50))
    );
    const dedupedFn = withDedupe('test', fn);

    const [result1, result2] = await Promise.all([
      dedupedFn('arg'),
      dedupedFn('arg'),
    ]);

    expect(result1).toBe('result');
    expect(result2).toBe('result');
    expect(fn).toHaveBeenCalledTimes(1);
  });

  it('does not cache results', async () => {
    const fn = jest.fn().mockResolvedValue('result');
    const dedupedFn = withDedupe('test', fn);

    await dedupedFn('arg');
    await dedupedFn('arg');

    expect(fn).toHaveBeenCalledTimes(2);
  });
});
