import {
  CircuitBreaker,
  CircuitOpenError,
  circuitBreakerRegistry,
  withCircuitBreaker,
} from '@/lib/reliability/circuit-breaker';

describe('CircuitBreaker', () => {
  let breaker: CircuitBreaker;

  beforeEach(() => {
    breaker = new CircuitBreaker('test-service', {
      failureThreshold: 3,
      recoveryTimeout: 100, // Short timeout for testing
      successThreshold: 2,
      failureWindow: 1000,
    });
  });

  afterEach(() => {
    circuitBreakerRegistry.clear();
  });

  describe('CLOSED state', () => {
    it('starts in CLOSED state', () => {
      expect(breaker.getState()).toBe('CLOSED');
    });

    it('allows requests through', async () => {
      const result = await breaker.execute(() => Promise.resolve('success'));
      expect(result).toBe('success');
    });

    it('tracks failures', async () => {
      const failingFn = () => Promise.reject(new Error('fail'));

      // Two failures shouldn't open the circuit
      await expect(breaker.execute(failingFn)).rejects.toThrow('fail');
      await expect(breaker.execute(failingFn)).rejects.toThrow('fail');

      expect(breaker.getState()).toBe('CLOSED');
      expect(breaker.getStats().failureCount).toBe(2);
    });

    it('opens circuit after threshold failures', async () => {
      const failingFn = () => Promise.reject(new Error('fail'));

      for (let i = 0; i < 3; i++) {
        await expect(breaker.execute(failingFn)).rejects.toThrow('fail');
      }

      expect(breaker.getState()).toBe('OPEN');
    });

    it('resets failure count on success', async () => {
      const failingFn = () => Promise.reject(new Error('fail'));
      const successFn = () => Promise.resolve('success');

      // Two failures
      await expect(breaker.execute(failingFn)).rejects.toThrow();
      await expect(breaker.execute(failingFn)).rejects.toThrow();

      // One success resets the count
      await breaker.execute(successFn);

      expect(breaker.getStats().failureCount).toBe(0);
    });
  });

  describe('OPEN state', () => {
    beforeEach(async () => {
      // Open the circuit
      const failingFn = () => Promise.reject(new Error('fail'));
      for (let i = 0; i < 3; i++) {
        try {
          await breaker.execute(failingFn);
        } catch {
          // Expected
        }
      }
    });

    it('rejects requests immediately', async () => {
      await expect(
        breaker.execute(() => Promise.resolve('success'))
      ).rejects.toThrow(CircuitOpenError);
    });

    it('includes retry-after in error', async () => {
      try {
        await breaker.execute(() => Promise.resolve('success'));
        fail('Should have thrown');
      } catch (error) {
        expect(error).toBeInstanceOf(CircuitOpenError);
        expect((error as CircuitOpenError).retryAfter).toBeGreaterThan(0);
      }
    });

    it('transitions to HALF_OPEN after recovery timeout', async () => {
      // Wait for recovery timeout
      await new Promise((resolve) => setTimeout(resolve, 150));

      expect(breaker.getState()).toBe('OPEN'); // Still OPEN until a request

      // This request triggers the transition
      await breaker.execute(() => Promise.resolve('success'));

      // After success, should still be HALF_OPEN (needs 2 successes)
      expect(breaker.getState()).toBe('HALF_OPEN');
    });
  });

  describe('HALF_OPEN state', () => {
    beforeEach(async () => {
      // Open then wait for half-open
      const failingFn = () => Promise.reject(new Error('fail'));
      for (let i = 0; i < 3; i++) {
        try {
          await breaker.execute(failingFn);
        } catch {
          // Expected
        }
      }
      await new Promise((resolve) => setTimeout(resolve, 150));
    });

    it('allows test requests', async () => {
      const result = await breaker.execute(() => Promise.resolve('success'));
      expect(result).toBe('success');
      expect(breaker.getState()).toBe('HALF_OPEN');
    });

    it('closes circuit after success threshold', async () => {
      // Two successes needed
      await breaker.execute(() => Promise.resolve('success'));
      await breaker.execute(() => Promise.resolve('success'));

      expect(breaker.getState()).toBe('CLOSED');
    });

    it('reopens on failure', async () => {
      // First success
      await breaker.execute(() => Promise.resolve('success'));
      expect(breaker.getState()).toBe('HALF_OPEN');

      // Then failure
      await expect(
        breaker.execute(() => Promise.reject(new Error('fail')))
      ).rejects.toThrow();

      expect(breaker.getState()).toBe('OPEN');
    });
  });

  describe('manual controls', () => {
    it('can force open', () => {
      breaker.forceOpen();
      expect(breaker.getState()).toBe('OPEN');
    });

    it('can force close', async () => {
      // Open the circuit
      breaker.forceOpen();
      expect(breaker.getState()).toBe('OPEN');

      breaker.forceClose();
      expect(breaker.getState()).toBe('CLOSED');
    });

    it('can reset', async () => {
      const failingFn = () => Promise.reject(new Error('fail'));
      await expect(breaker.execute(failingFn)).rejects.toThrow();
      await expect(breaker.execute(failingFn)).rejects.toThrow();

      expect(breaker.getStats().failureCount).toBe(2);

      breaker.reset();

      expect(breaker.getStats().failureCount).toBe(0);
      expect(breaker.getState()).toBe('CLOSED');
    });
  });

  describe('state change callback', () => {
    it('calls onStateChange when state changes', async () => {
      const onStateChange = jest.fn();
      const trackedBreaker = new CircuitBreaker('tracked', {
        failureThreshold: 2,
        recoveryTimeout: 50,
        onStateChange,
      });

      const failingFn = () => Promise.reject(new Error('fail'));

      // Open the circuit
      await expect(trackedBreaker.execute(failingFn)).rejects.toThrow();
      await expect(trackedBreaker.execute(failingFn)).rejects.toThrow();

      expect(onStateChange).toHaveBeenCalledWith('CLOSED', 'OPEN', 'tracked');
    });
  });
});

describe('circuitBreakerRegistry', () => {
  afterEach(() => {
    circuitBreakerRegistry.clear();
  });

  it('creates and retrieves circuit breakers', () => {
    const breaker1 = circuitBreakerRegistry.get('service-1');
    const breaker2 = circuitBreakerRegistry.get('service-1');

    expect(breaker1).toBe(breaker2); // Same instance
  });

  it('creates different breakers for different services', () => {
    const breaker1 = circuitBreakerRegistry.get('service-1');
    const breaker2 = circuitBreakerRegistry.get('service-2');

    expect(breaker1).not.toBe(breaker2);
  });

  it('returns stats for all breakers', () => {
    circuitBreakerRegistry.get('service-1');
    circuitBreakerRegistry.get('service-2');

    const stats = circuitBreakerRegistry.getAllStats();

    expect(stats['service-1']).toBeDefined();
    expect(stats['service-2']).toBeDefined();
  });

  it('can reset all breakers', async () => {
    const breaker = circuitBreakerRegistry.get('service', { failureThreshold: 1 });
    await expect(breaker.execute(() => Promise.reject(new Error('fail')))).rejects.toThrow();

    expect(breaker.getState()).toBe('OPEN');

    circuitBreakerRegistry.resetAll();

    expect(breaker.getState()).toBe('CLOSED');
  });
});

describe('withCircuitBreaker', () => {
  afterEach(() => {
    circuitBreakerRegistry.clear();
  });

  it('wraps function with circuit breaker', async () => {
    const fn = jest.fn().mockResolvedValue('result');
    const protected_fn = withCircuitBreaker('test', fn);

    const result = await protected_fn();

    expect(result).toBe('result');
    expect(fn).toHaveBeenCalled();
  });

  it('opens circuit on repeated failures', async () => {
    const fn = jest.fn().mockRejectedValue(new Error('fail'));
    const protected_fn = withCircuitBreaker('test-fail', fn, { failureThreshold: 2 });

    await expect(protected_fn()).rejects.toThrow('fail');
    await expect(protected_fn()).rejects.toThrow('fail');
    await expect(protected_fn()).rejects.toThrow(CircuitOpenError);
  });
});
