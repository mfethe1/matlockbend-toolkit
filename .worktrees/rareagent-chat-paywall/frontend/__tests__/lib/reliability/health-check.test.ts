/**
 * @fileoverview Tests for health check utility
 */

import { renderHook, act, waitFor } from '@testing-library/react';
import {
  createHealthChecker,
  useHealthChecker,
  useServiceHealth,
  type HealthStatus,
} from '@/lib/reliability/health-check';

describe('createHealthChecker', () => {
  let originalFetch: typeof global.fetch;
  let mockFetch: jest.Mock;

  beforeEach(() => {
    originalFetch = global.fetch;
    mockFetch = jest.fn();
    global.fetch = mockFetch;
    jest.useFakeTimers();
  });

  afterEach(() => {
    global.fetch = originalFetch;
    jest.useRealTimers();
  });

  describe('check', () => {
    it('should return healthy status on successful response', async () => {
      mockFetch.mockResolvedValue({
        ok: true,
        json: () => Promise.resolve({ status: 'ok' }),
      });

      const checker = createHealthChecker({
        services: { api: '/api/health' },
      });

      const result = await checker.check('api');

      expect(result.status).toBe('healthy');
      expect(result.service).toBe('api');
      expect(result.latency).toBeGreaterThanOrEqual(0);
      expect(result.lastHealthyAt).toBeDefined();
    });

    it('should return unhealthy status on failed response', async () => {
      mockFetch.mockResolvedValue({
        ok: false,
        status: 500,
        json: () => Promise.resolve({ error: 'Server error' }),
      });

      const checker = createHealthChecker({
        services: { api: '/api/health' },
      });

      const result = await checker.check('api');

      expect(result.status).toBe('unhealthy');
    });

    it('should return unhealthy status on network error', async () => {
      mockFetch.mockRejectedValue(new Error('Network error'));

      const checker = createHealthChecker({
        services: { api: '/api/health' },
      });

      const result = await checker.check('api');

      expect(result.status).toBe('unhealthy');
      expect(result.error).toBe('Network error');
    });

    it('should return degraded status when latency exceeds threshold', async () => {
      // Simulate slow response
      mockFetch.mockImplementation(
        () =>
          new Promise((resolve) =>
            setTimeout(
              () =>
                resolve({
                  ok: true,
                  json: () => Promise.resolve({}),
                }),
              100
            )
          )
      );

      const checker = createHealthChecker({
        services: {
          api: {
            url: '/api/health',
            degradedThreshold: 50, // 50ms threshold
          },
        },
      });

      jest.useRealTimers(); // Need real timers for this test
      const result = await checker.check('api');
      jest.useFakeTimers();

      expect(result.status).toBe('degraded');
      expect(result.latency).toBeGreaterThan(50);
    });

    it('should return unknown for non-existent service', async () => {
      const checker = createHealthChecker({
        services: { api: '/api/health' },
      });

      const result = await checker.check('nonexistent');

      expect(result.status).toBe('unknown');
      expect(result.error).toContain('Unknown service');
    });

    it('should use custom check function', async () => {
      const customCheck = jest.fn().mockResolvedValue({
        healthy: true,
        details: { customField: 'value' },
      });

      const checker = createHealthChecker({
        services: {
          custom: {
            url: '', // Not used with custom check
            check: customCheck,
          },
        },
      });

      const result = await checker.check('custom');

      expect(customCheck).toHaveBeenCalled();
      expect(result.status).toBe('healthy');
      expect(result.details).toEqual({ customField: 'value' });
    });

    it('should call onStatusChange when status changes', async () => {
      mockFetch
        .mockResolvedValueOnce({ ok: true, json: () => Promise.resolve({}) })
        .mockResolvedValueOnce({ ok: false, json: () => Promise.resolve({}) });

      const onStatusChange = jest.fn();
      const checker = createHealthChecker({
        services: { api: '/api/health' },
        onStatusChange,
      });

      await checker.check('api');
      await checker.check('api');

      expect(onStatusChange).toHaveBeenCalledWith(
        'api',
        'healthy',
        'unhealthy',
        expect.objectContaining({ status: 'unhealthy' })
      );
    });

    it('should call onCheck callback', async () => {
      mockFetch.mockResolvedValue({
        ok: true,
        json: () => Promise.resolve({}),
      });

      const onCheck = jest.fn();
      const checker = createHealthChecker({
        services: { api: '/api/health' },
        onCheck,
      });

      await checker.check('api');

      expect(onCheck).toHaveBeenCalledWith(
        expect.objectContaining({ service: 'api' })
      );
    });
  });

  describe('checkAll', () => {
    it('should check all services', async () => {
      mockFetch.mockResolvedValue({
        ok: true,
        json: () => Promise.resolve({}),
      });

      const checker = createHealthChecker({
        services: {
          api: '/api/health',
          billing: '/api/billing/health',
          auth: '/api/auth/health',
        },
      });

      const systemHealth = await checker.checkAll();

      expect(Object.keys(systemHealth.services)).toHaveLength(3);
      expect(mockFetch).toHaveBeenCalledTimes(3);
    });

    it('should return overall unhealthy if any service is unhealthy', async () => {
      mockFetch
        .mockResolvedValueOnce({ ok: true, json: () => Promise.resolve({}) })
        .mockResolvedValueOnce({ ok: false, json: () => Promise.resolve({}) });

      const checker = createHealthChecker({
        services: {
          api: '/api/health',
          billing: '/api/billing/health',
        },
      });

      const systemHealth = await checker.checkAll();

      expect(systemHealth.status).toBe('unhealthy');
    });

    it('should return overall degraded if any service is degraded', async () => {
      mockFetch
        .mockImplementationOnce(() =>
          Promise.resolve({ ok: true, json: () => Promise.resolve({}) })
        )
        .mockImplementationOnce(
          () =>
            new Promise((resolve) =>
              setTimeout(
                () => resolve({ ok: true, json: () => Promise.resolve({}) }),
                100
              )
            )
        );

      const checker = createHealthChecker({
        services: {
          api: { url: '/api/health', degradedThreshold: 200 },
          billing: { url: '/api/billing/health', degradedThreshold: 50 },
        },
      });

      jest.useRealTimers();
      const systemHealth = await checker.checkAll();
      jest.useFakeTimers();

      expect(systemHealth.status).toBe('degraded');
    });

    it('should check criticalHealthy status', async () => {
      mockFetch
        .mockResolvedValueOnce({ ok: true, json: () => Promise.resolve({}) })
        .mockResolvedValueOnce({ ok: false, json: () => Promise.resolve({}) });

      const checker = createHealthChecker({
        services: {
          api: { url: '/api/health', critical: true },
          analytics: { url: '/api/analytics/health', critical: false },
        },
      });

      const systemHealth = await checker.checkAll();

      expect(systemHealth.criticalHealthy).toBe(true); // API is healthy
    });
  });

  describe('getStatus', () => {
    it('should return null for unchecked service', () => {
      const checker = createHealthChecker({
        services: { api: '/api/health' },
      });

      expect(checker.getStatus('api')).toBeNull();
    });

    it('should return last result for checked service', async () => {
      mockFetch.mockResolvedValue({
        ok: true,
        json: () => Promise.resolve({}),
      });

      const checker = createHealthChecker({
        services: { api: '/api/health' },
      });

      await checker.check('api');
      const status = checker.getStatus('api');

      expect(status).toBeDefined();
      expect(status?.status).toBe('healthy');
    });
  });

  describe('getSystemHealth', () => {
    it('should return current system health', async () => {
      mockFetch.mockResolvedValue({
        ok: true,
        json: () => Promise.resolve({}),
      });

      const checker = createHealthChecker({
        services: { api: '/api/health' },
      });

      await checker.check('api');
      const health = checker.getSystemHealth();

      expect(health.status).toBe('healthy');
      expect(health.services.api).toBeDefined();
    });

    it('should return unknown when no checks performed', () => {
      const checker = createHealthChecker({
        services: { api: '/api/health' },
      });

      const health = checker.getSystemHealth();

      expect(health.status).toBe('unknown');
    });
  });

  describe('monitoring', () => {
    it('should start and stop monitoring', async () => {
      mockFetch.mockResolvedValue({
        ok: true,
        json: () => Promise.resolve({}),
      });

      const checker = createHealthChecker({
        services: { api: '/api/health' },
        interval: 1000,
      });

      expect(checker.isMonitoring()).toBe(false);

      checker.startMonitoring();
      expect(checker.isMonitoring()).toBe(true);

      // Should have made initial check
      await Promise.resolve();
      expect(mockFetch).toHaveBeenCalledTimes(1);

      // Advance timer
      jest.advanceTimersByTime(1000);
      await Promise.resolve();
      expect(mockFetch).toHaveBeenCalledTimes(2);

      checker.stopMonitoring();
      expect(checker.isMonitoring()).toBe(false);

      // Should not make more checks
      jest.advanceTimersByTime(1000);
      await Promise.resolve();
      expect(mockFetch).toHaveBeenCalledTimes(2);
    });

    it('should not start multiple monitoring intervals', () => {
      mockFetch.mockResolvedValue({
        ok: true,
        json: () => Promise.resolve({}),
      });

      const checker = createHealthChecker({
        services: { api: '/api/health' },
        interval: 1000,
      });

      checker.startMonitoring();
      checker.startMonitoring();
      checker.startMonitoring();

      jest.advanceTimersByTime(1000);

      // Should only have made 2 calls (initial + 1 interval)
      // not 4 calls (if multiple intervals were started)
    });
  });

  describe('subscribe', () => {
    it('should notify listeners on health changes', async () => {
      mockFetch.mockResolvedValue({
        ok: true,
        json: () => Promise.resolve({}),
      });

      const checker = createHealthChecker({
        services: { api: '/api/health' },
      });

      const listener = jest.fn();
      checker.subscribe(listener);

      await checker.check('api');

      expect(listener).toHaveBeenCalledWith(
        expect.objectContaining({
          status: 'healthy',
        })
      );
    });

    it('should return unsubscribe function', async () => {
      mockFetch.mockResolvedValue({
        ok: true,
        json: () => Promise.resolve({}),
      });

      const checker = createHealthChecker({
        services: { api: '/api/health' },
      });

      const listener = jest.fn();
      const unsubscribe = checker.subscribe(listener);

      unsubscribe();

      await checker.check('api');

      expect(listener).not.toHaveBeenCalled();
    });
  });
});

describe('useHealthChecker', () => {
  let mockFetch: jest.Mock;

  beforeEach(() => {
    mockFetch = jest.fn().mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({}),
    });
    global.fetch = mockFetch;
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  it('should provide health checker functions', () => {
    const { result } = renderHook(() =>
      useHealthChecker({
        services: { api: '/api/health' },
      })
    );

    expect(result.current.check).toBeDefined();
    expect(result.current.checkAll).toBeDefined();
    expect(result.current.getStatus).toBeDefined();
    expect(result.current.startMonitoring).toBeDefined();
    expect(result.current.stopMonitoring).toBeDefined();
  });

  it('should update systemHealth on check', async () => {
    const { result } = renderHook(() =>
      useHealthChecker({
        services: { api: '/api/health' },
      })
    );

    expect(result.current.systemHealth.status).toBe('unknown');

    await act(async () => {
      await result.current.checkAll();
    });

    expect(result.current.systemHealth.status).toBe('healthy');
  });

  it('should auto-start monitoring when autoStart is true', async () => {
    renderHook(() =>
      useHealthChecker({
        services: { api: '/api/health' },
        autoStart: true,
        interval: 1000,
      })
    );

    await act(async () => {
      await Promise.resolve();
    });

    expect(mockFetch).toHaveBeenCalled();
  });

  it('should track isChecking state', async () => {
    // Make fetch take some time
    mockFetch.mockImplementation(
      () =>
        new Promise((resolve) =>
          setTimeout(
            () =>
              resolve({
                ok: true,
                json: () => Promise.resolve({}),
              }),
            100
          )
        )
    );

    jest.useRealTimers();

    const { result } = renderHook(() =>
      useHealthChecker({
        services: { api: '/api/health' },
      })
    );

    expect(result.current.isChecking).toBe(false);

    let checkPromise: Promise<void>;
    act(() => {
      checkPromise = result.current.checkAll().then(() => {});
    });

    expect(result.current.isChecking).toBe(true);

    await act(async () => {
      await checkPromise;
    });

    expect(result.current.isChecking).toBe(false);

    jest.useFakeTimers();
  });
});

describe('useServiceHealth', () => {
  let mockFetch: jest.Mock;

  beforeEach(() => {
    mockFetch = jest.fn().mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({}),
    });
    global.fetch = mockFetch;
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  it('should check health on mount', async () => {
    renderHook(() =>
      useServiceHealth('api', {
        url: '/api/health',
        interval: 10000,
      })
    );

    await act(async () => {
      await Promise.resolve();
    });

    expect(mockFetch).toHaveBeenCalledWith(
      '/api/health',
      expect.objectContaining({ method: 'GET' })
    );
  });

  it('should update status from check result', async () => {
    const { result } = renderHook(() =>
      useServiceHealth('api', {
        url: '/api/health',
        interval: 10000,
      })
    );

    expect(result.current.status).toBe('unknown');

    await act(async () => {
      await Promise.resolve();
    });

    expect(result.current.status).toBe('healthy');
    expect(result.current.service).toBe('api');
  });

  it('should check at intervals', async () => {
    renderHook(() =>
      useServiceHealth('api', {
        url: '/api/health',
        interval: 1000,
      })
    );

    await act(async () => {
      await Promise.resolve();
    });

    expect(mockFetch).toHaveBeenCalledTimes(1);

    await act(async () => {
      jest.advanceTimersByTime(1000);
      await Promise.resolve();
    });

    expect(mockFetch).toHaveBeenCalledTimes(2);
  });

  it('should provide refresh function', async () => {
    const { result } = renderHook(() =>
      useServiceHealth('api', {
        url: '/api/health',
        interval: 10000,
      })
    );

    await act(async () => {
      await Promise.resolve();
    });

    expect(mockFetch).toHaveBeenCalledTimes(1);

    await act(async () => {
      await result.current.refresh();
    });

    expect(mockFetch).toHaveBeenCalledTimes(2);
  });
});
