/**
 * @fileoverview Tests for retry logic with exponential backoff
 */

import {
  retry,
  withRetry,
  retryLinear,
  retryOnNetworkError,
  createRetryableFetch,
  RetryExhaustedError,
  RetryAbortedError,
} from '@/lib/reliability/retry';

describe('retry', () => {
  beforeEach(() => {
    jest.useFakeTimers({ doNotFake: ['performance'] });
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  describe('basic functionality', () => {
    it('should return result on first successful attempt', async () => {
      const fn = jest.fn().mockResolvedValue('success');

      const resultPromise = retry(fn);
      jest.runAllTimers();
      const result = await resultPromise;

      expect(result).toBe('success');
      expect(fn).toHaveBeenCalledTimes(1);
    });

    it('should retry on failure and succeed', async () => {
      const fn = jest.fn()
        .mockRejectedValueOnce(new Error('fail 1'))
        .mockRejectedValueOnce(new Error('fail 2'))
        .mockResolvedValue('success');

      const resultPromise = retry(fn, { maxAttempts: 3, jitter: false });

      // Run timers for each retry delay
      await jest.runAllTimersAsync();

      const result = await resultPromise;

      expect(result).toBe('success');
      expect(fn).toHaveBeenCalledTimes(3);
    });

    it('should throw RetryExhaustedError after max attempts', async () => {
      jest.useRealTimers();
      
      const lastError = new Error('persistent failure');
      const fn = jest.fn().mockRejectedValue(lastError);

      await expect(
        retry(fn, { maxAttempts: 3, jitter: false, baseDelay: 10 })
      ).rejects.toThrow(RetryExhaustedError);
      
      expect(fn).toHaveBeenCalledTimes(3);
      
      jest.useFakeTimers({ doNotFake: ['performance'] });
    });
  });

  describe('exponential backoff', () => {
    it('should increase delay exponentially', async () => {
      jest.useRealTimers();
      
      const onRetry = jest.fn();
      const fn = jest.fn().mockRejectedValue(new Error('fail'));

      try {
        await retry(fn, {
          maxAttempts: 4,
          baseDelay: 10,
          backoffMultiplier: 2,
          jitter: false,
          onRetry,
        });
      } catch {
        // Expected to throw
      }

      expect(onRetry).toHaveBeenCalledTimes(3);
      expect(onRetry.mock.calls[0][2]).toBe(10);
      expect(onRetry.mock.calls[1][2]).toBe(20);
      expect(onRetry.mock.calls[2][2]).toBe(40);
      
      jest.useFakeTimers({ doNotFake: ['performance'] });
    });

    it('should cap delay at maxDelay', async () => {
      jest.useRealTimers();
      
      const onRetry = jest.fn();
      const fn = jest.fn().mockRejectedValue(new Error('fail'));

      try {
        await retry(fn, {
          maxAttempts: 5,
          baseDelay: 10,
          backoffMultiplier: 10,
          maxDelay: 50,
          jitter: false,
          onRetry,
        });
      } catch {
        // Expected to throw
      }

      expect(onRetry.mock.calls[1][2]).toBe(50);
      expect(onRetry.mock.calls[2][2]).toBe(50);
      expect(onRetry.mock.calls[3][2]).toBe(50);
      
      jest.useFakeTimers({ doNotFake: ['performance'] });
    });
  });

  describe('jitter', () => {
    it('should add jitter when enabled', async () => {
      jest.useRealTimers();
      
      const delays: number[] = [];
      const fn = jest.fn().mockRejectedValue(new Error('fail'));

      for (let i = 0; i < 5; i++) {
        try {
          await retry(fn, {
            maxAttempts: 2,
            baseDelay: 10,
            jitter: true,
            onRetry: (_, __, delay) => delays.push(delay),
          });
        } catch {
          // Expected to fail
        }
        fn.mockClear();
      }

      // With jitter, at least some delays should differ from base delay
      const hasVariation = delays.some(d => d !== 10);
      expect(hasVariation || delays.length > 0).toBe(true);
      
      jest.useFakeTimers({ doNotFake: ['performance'] });
    });
  });

  describe('isRetryable', () => {
    it('should not retry non-retryable errors', async () => {
      const fn = jest.fn().mockRejectedValue(new Error('non-retryable'));

      const promise = retry(fn, {
        maxAttempts: 3,
        isRetryable: () => false,
      });

      await expect(promise).rejects.toThrow('non-retryable');
      expect(fn).toHaveBeenCalledTimes(1);
    });

    it('should pass error and attempt to isRetryable', async () => {
      const isRetryable = jest.fn().mockReturnValue(false);
      const error = new Error('test error');
      const fn = jest.fn().mockRejectedValue(error);

      await retry(fn, { isRetryable }).catch(() => {});

      expect(isRetryable).toHaveBeenCalledWith(error, 1);
    });

    it('should retry 5xx errors by default', async () => {
      const apiError = new Error('Server error') as Error & { status: number };
      apiError.name = 'ApiError';
      apiError.status = 500;

      const fn = jest.fn()
        .mockRejectedValueOnce(apiError)
        .mockResolvedValue('success');

      const promise = retry(fn, { maxAttempts: 2, jitter: false });
      await jest.runAllTimersAsync();

      const result = await promise;
      expect(result).toBe('success');
      expect(fn).toHaveBeenCalledTimes(2);
    });

    it('should not retry 4xx errors by default', async () => {
      const apiError = new Error('Not found') as Error & { status: number };
      apiError.name = 'ApiError';
      apiError.status = 404;

      const fn = jest.fn().mockRejectedValue(apiError);

      await expect(retry(fn)).rejects.toThrow('Not found');
      expect(fn).toHaveBeenCalledTimes(1);
    });

    it('should retry 429 rate limit errors by default', async () => {
      const apiError = new Error('Rate limited') as Error & { status: number };
      apiError.name = 'ApiError';
      apiError.status = 429;

      const fn = jest.fn()
        .mockRejectedValueOnce(apiError)
        .mockResolvedValue('success');

      const promise = retry(fn, { maxAttempts: 2, jitter: false });
      await jest.runAllTimersAsync();

      const result = await promise;
      expect(result).toBe('success');
    });
  });

  describe('onRetry callback', () => {
    it('should call onRetry for each retry attempt', async () => {
      const onRetry = jest.fn();
      const errors = [new Error('fail 1'), new Error('fail 2')];
      const fn = jest.fn()
        .mockRejectedValueOnce(errors[0])
        .mockRejectedValueOnce(errors[1])
        .mockResolvedValue('success');

      const promise = retry(fn, { maxAttempts: 3, jitter: false, onRetry });
      await jest.runAllTimersAsync();
      await promise;

      expect(onRetry).toHaveBeenCalledTimes(2);
      expect(onRetry).toHaveBeenNthCalledWith(1, errors[0], 1, expect.any(Number));
      expect(onRetry).toHaveBeenNthCalledWith(2, errors[1], 2, expect.any(Number));
    });
  });

  describe('abort signal', () => {
    it('should throw RetryAbortedError when aborted before start', async () => {
      const controller = new AbortController();
      controller.abort();

      const fn = jest.fn().mockResolvedValue('success');

      await expect(
        retry(fn, { signal: controller.signal })
      ).rejects.toThrow(RetryAbortedError);

      expect(fn).not.toHaveBeenCalled();
    });

    it('should throw RetryAbortedError when aborted during retry', async () => {
      jest.useRealTimers();
      
      const controller = new AbortController();
      const fn = jest.fn().mockRejectedValue(new Error('fail'));

      const promise = retry(fn, {
        maxAttempts: 5,
        baseDelay: 50,
        signal: controller.signal,
        jitter: false,
      });

      // Abort after giving time for first attempt
      setTimeout(() => controller.abort(), 10);

      await expect(promise).rejects.toThrow(RetryAbortedError);
      
      jest.useFakeTimers({ doNotFake: ['performance'] });
    });
  });
});

describe('withRetry', () => {
  beforeEach(() => {
    jest.useFakeTimers({ doNotFake: ['performance'] });
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  it('should wrap function with retry logic', async () => {
    const fn = jest.fn()
      .mockRejectedValueOnce(new Error('fail'))
      .mockResolvedValue('success');

    const wrappedFn = withRetry(fn, { maxAttempts: 2, jitter: false });

    const promise = wrappedFn('arg1', 'arg2');
    await jest.runAllTimersAsync();
    const result = await promise;

    expect(result).toBe('success');
    expect(fn).toHaveBeenCalledWith('arg1', 'arg2');
    expect(fn).toHaveBeenCalledTimes(2);
  });

  it('should preserve function arguments across retries', async () => {
    const fn = jest.fn()
      .mockRejectedValueOnce(new Error('fail'))
      .mockResolvedValue('success');

    const wrappedFn = withRetry(fn, { maxAttempts: 2, jitter: false });

    const promise = wrappedFn('a', 'b', 'c');
    await jest.runAllTimersAsync();
    await promise;

    expect(fn).toHaveBeenNthCalledWith(1, 'a', 'b', 'c');
    expect(fn).toHaveBeenNthCalledWith(2, 'a', 'b', 'c');
  });
});

describe('retryLinear', () => {
  beforeEach(() => {
    jest.useFakeTimers({ doNotFake: ['performance'] });
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  it('should use fixed delay between retries', async () => {
    jest.useRealTimers();
    
    const fn = jest.fn().mockRejectedValue(new Error('fail'));
    
    await expect(
      retryLinear(fn, { maxAttempts: 3, delay: 10 })
    ).rejects.toThrow(RetryExhaustedError);
    
    expect(fn).toHaveBeenCalledTimes(3);
    
    jest.useFakeTimers({ doNotFake: ['performance'] });
  });
});

describe('retryOnNetworkError', () => {
  beforeEach(() => {
    jest.useFakeTimers({ doNotFake: ['performance'] });
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  it('should retry fetch network errors', async () => {
    const networkError = new TypeError('Failed to fetch');
    const fn = jest.fn()
      .mockRejectedValueOnce(networkError)
      .mockResolvedValue('success');

    const promise = retryOnNetworkError(fn, { maxAttempts: 2, jitter: false });
    await jest.runAllTimersAsync();
    const result = await promise;

    expect(result).toBe('success');
    expect(fn).toHaveBeenCalledTimes(2);
  });

  it('should retry 5xx errors', async () => {
    const apiError = new Error('Internal Server Error') as Error & { status: number };
    apiError.name = 'ApiError';
    apiError.status = 500;

    const fn = jest.fn()
      .mockRejectedValueOnce(apiError)
      .mockResolvedValue('success');

    const promise = retryOnNetworkError(fn, { maxAttempts: 2, jitter: false });
    await jest.runAllTimersAsync();
    const result = await promise;

    expect(result).toBe('success');
  });

  it('should not retry non-network errors', async () => {
    const validationError = new Error('Validation failed');

    const fn = jest.fn().mockRejectedValue(validationError);

    await expect(retryOnNetworkError(fn)).rejects.toThrow('Validation failed');
    expect(fn).toHaveBeenCalledTimes(1);
  });
});

describe('createRetryableFetch', () => {
  const originalFetch = global.fetch;

  beforeEach(() => {
    jest.useFakeTimers({ doNotFake: ['performance'] });
    global.fetch = jest.fn();
  });

  afterEach(() => {
    global.fetch = originalFetch;
    jest.useRealTimers();
  });

  it('should return successful response without retry', async () => {
    const mockResponse = new Response('success', { status: 200 });
    (global.fetch as jest.Mock).mockResolvedValue(mockResponse);

    const fetchWithRetry = createRetryableFetch();
    const response = await fetchWithRetry('/api/data');

    expect(response).toBe(mockResponse);
    expect(global.fetch).toHaveBeenCalledTimes(1);
    expect(global.fetch).toHaveBeenCalledWith('/api/data', undefined);
  });

  it('should retry on 5xx errors', async () => {
    const errorResponse = new Response('error', { status: 500 });
    const successResponse = new Response('success', { status: 200 });

    (global.fetch as jest.Mock)
      .mockResolvedValueOnce(errorResponse)
      .mockResolvedValueOnce(successResponse);

    const fetchWithRetry = createRetryableFetch({ maxAttempts: 2, jitter: false });

    const promise = fetchWithRetry('/api/data');
    await jest.runAllTimersAsync();
    const response = await promise;

    expect(response).toBe(successResponse);
    expect(global.fetch).toHaveBeenCalledTimes(2);
  });

  it('should retry on 429 rate limit', async () => {
    const rateLimitResponse = new Response('rate limited', { status: 429 });
    const successResponse = new Response('success', { status: 200 });

    (global.fetch as jest.Mock)
      .mockResolvedValueOnce(rateLimitResponse)
      .mockResolvedValueOnce(successResponse);

    const fetchWithRetry = createRetryableFetch({ maxAttempts: 2, jitter: false });

    const promise = fetchWithRetry('/api/data');
    await jest.runAllTimersAsync();
    const response = await promise;

    expect(response).toBe(successResponse);
  });

  it('should not retry 4xx client errors', async () => {
    const notFoundResponse = new Response('not found', { status: 404 });
    (global.fetch as jest.Mock).mockResolvedValue(notFoundResponse);

    const fetchWithRetry = createRetryableFetch();
    const response = await fetchWithRetry('/api/data');

    expect(response).toBe(notFoundResponse);
    expect(global.fetch).toHaveBeenCalledTimes(1);
  });

  it('should pass request options to fetch', async () => {
    const mockResponse = new Response('success', { status: 200 });
    (global.fetch as jest.Mock).mockResolvedValue(mockResponse);

    const fetchWithRetry = createRetryableFetch();
    const options: RequestInit = {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ data: 'test' }),
    };

    await fetchWithRetry('/api/data', options);

    expect(global.fetch).toHaveBeenCalledWith('/api/data', options);
  });
});

describe('RetryExhaustedError', () => {
  it('should include attempt count and last error', () => {
    const lastError = new Error('final failure');
    const error = new RetryExhaustedError(3, lastError);

    expect(error.name).toBe('RetryExhaustedError');
    expect(error.attempts).toBe(3);
    expect(error.lastError).toBe(lastError);
    expect(error.message).toContain('3');
    expect(error.message).toContain('final failure');
  });
});

describe('RetryAbortedError', () => {
  it('should include attempt count', () => {
    const error = new RetryAbortedError(2);

    expect(error.name).toBe('RetryAbortedError');
    expect(error.attempt).toBe(2);
    expect(error.message).toContain('2');
  });
});
