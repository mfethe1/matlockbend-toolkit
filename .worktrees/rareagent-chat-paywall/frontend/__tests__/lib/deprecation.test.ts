/**
 * @fileoverview Tests for deprecation warning utilities
 */

import { renderHook } from '@testing-library/react';
import {
  warnDeprecation,
  useDeprecationWarning,
  deprecate,
  createDeprecationRegistry,
  getDeprecationUsage,
  clearDeprecationWarnings,
  clearDeprecationUsage,
} from '@/lib/deprecation';

describe('warnDeprecation', () => {
  const originalEnv = process.env.NODE_ENV;
  let consoleWarnSpy: jest.SpyInstance;

  beforeEach(() => {
    clearDeprecationWarnings();
    clearDeprecationUsage();
    consoleWarnSpy = jest.spyOn(console, 'warn').mockImplementation();
    // Set to development to enable warnings
    process.env.NODE_ENV = 'development';
  });

  afterEach(() => {
    consoleWarnSpy.mockRestore();
    process.env.NODE_ENV = originalEnv;
  });

  it('should warn with simple message', () => {
    warnDeprecation('test-id', 'This is deprecated');

    expect(consoleWarnSpy).toHaveBeenCalledWith(
      expect.stringContaining('[DEPRECATED] This is deprecated')
    );
  });

  it('should only warn once by default', () => {
    warnDeprecation('once-id', 'Warn once');
    warnDeprecation('once-id', 'Warn once');
    warnDeprecation('once-id', 'Warn once');

    expect(consoleWarnSpy).toHaveBeenCalledTimes(1);
  });

  it('should warn multiple times when warnOnce is false', () => {
    warnDeprecation('multi-id', 'Warn multiple', { warnOnce: false });
    warnDeprecation('multi-id', 'Warn multiple', { warnOnce: false });

    expect(consoleWarnSpy).toHaveBeenCalledTimes(2);
  });

  it('should include replacement in message', () => {
    warnDeprecation('replace-id', {
      message: 'oldFunction is deprecated',
      replacement: 'newFunction',
    });

    expect(consoleWarnSpy).toHaveBeenCalledWith(
      expect.stringContaining("Use 'newFunction' instead")
    );
  });

  it('should include removal version in message', () => {
    warnDeprecation('version-id', {
      message: 'Feature deprecated',
      removalVersion: '2.0.0',
    });

    expect(consoleWarnSpy).toHaveBeenCalledWith(
      expect.stringContaining('Will be removed in v2.0.0')
    );
  });

  it('should include migration link in message', () => {
    warnDeprecation('link-id', {
      message: 'API deprecated',
      migrationLink: 'https://docs.example.com/migrate',
    });

    expect(consoleWarnSpy).toHaveBeenCalledWith(
      expect.stringContaining('https://docs.example.com/migrate')
    );
  });

  it('should use custom logger', () => {
    const customLogger = jest.fn();

    warnDeprecation('custom-logger-id', 'Custom log', { logger: customLogger });

    expect(customLogger).toHaveBeenCalled();
    expect(consoleWarnSpy).not.toHaveBeenCalled();
  });

  it('should track deprecation usage', () => {
    warnDeprecation('tracked-id', 'Tracked warning', { trackUsage: true });

    const usage = getDeprecationUsage();
    expect(usage.get('tracked-id')).toBe(1);
  });

  it('should not warn in production by default', () => {
    process.env.NODE_ENV = 'production';

    warnDeprecation('prod-id', 'Production warning');

    expect(consoleWarnSpy).not.toHaveBeenCalled();
  });
});

describe('useDeprecationWarning', () => {
  let consoleWarnSpy: jest.SpyInstance;

  beforeEach(() => {
    clearDeprecationWarnings();
    consoleWarnSpy = jest.spyOn(console, 'warn').mockImplementation();
    process.env.NODE_ENV = 'development';
  });

  afterEach(() => {
    consoleWarnSpy.mockRestore();
  });

  it('should warn on mount', () => {
    renderHook(() =>
      useDeprecationWarning('hook-id', {
        message: 'Component deprecated',
      })
    );

    expect(consoleWarnSpy).toHaveBeenCalledWith(
      expect.stringContaining('[DEPRECATED] Component deprecated')
    );
  });

  it('should only warn once even with re-renders', () => {
    const { rerender } = renderHook(() =>
      useDeprecationWarning('rerender-id', {
        message: 'Rerender test',
      })
    );

    rerender();
    rerender();

    expect(consoleWarnSpy).toHaveBeenCalledTimes(1);
  });
});

describe('deprecate', () => {
  let consoleWarnSpy: jest.SpyInstance;

  beforeEach(() => {
    clearDeprecationWarnings();
    consoleWarnSpy = jest.spyOn(console, 'warn').mockImplementation();
    process.env.NODE_ENV = 'development';
  });

  afterEach(() => {
    consoleWarnSpy.mockRestore();
  });

  it('should wrap function and warn on call', () => {
    const originalFn = jest.fn((x: number) => x * 2);
    const deprecatedFn = deprecate(originalFn, 'deprecated-fn', {
      message: 'Use newFn instead',
    });

    const result = deprecatedFn(5);

    expect(result).toBe(10);
    expect(originalFn).toHaveBeenCalledWith(5);
    expect(consoleWarnSpy).toHaveBeenCalled();
  });

  it('should preserve function behavior', () => {
    const add = (a: number, b: number) => a + b;
    const deprecatedAdd = deprecate(add, 'deprecated-add', {
      message: 'Use sum instead',
    });

    expect(deprecatedAdd(2, 3)).toBe(5);
    expect(deprecatedAdd(10, 20)).toBe(30);
  });

  it('should only warn once by default', () => {
    const fn = jest.fn();
    const deprecatedFn = deprecate(fn, 'once-fn', {
      message: 'Deprecated',
    });

    deprecatedFn();
    deprecatedFn();
    deprecatedFn();

    expect(consoleWarnSpy).toHaveBeenCalledTimes(1);
    expect(fn).toHaveBeenCalledTimes(3);
  });
});

describe('createDeprecationRegistry', () => {
  let consoleWarnSpy: jest.SpyInstance;

  beforeEach(() => {
    clearDeprecationWarnings();
    consoleWarnSpy = jest.spyOn(console, 'warn').mockImplementation();
    process.env.NODE_ENV = 'development';
  });

  afterEach(() => {
    consoleWarnSpy.mockRestore();
  });

  it('should create registry with multiple deprecations', () => {
    const registry = createDeprecationRegistry({
      'old-api': {
        message: 'oldApi deprecated',
        replacement: 'newApi',
      },
      'legacy-component': {
        message: 'LegacyComponent deprecated',
        removalVersion: '2.0.0',
      },
    });

    expect(registry.getConfig('old-api')).toEqual({
      id: 'old-api',
      message: 'oldApi deprecated',
      replacement: 'newApi',
    });
  });

  it('should warn through registry', () => {
    const registry = createDeprecationRegistry({
      'test-deprecation': {
        message: 'Test deprecation',
      },
    });

    registry.warn('test-deprecation');

    expect(consoleWarnSpy).toHaveBeenCalledWith(
      expect.stringContaining('[DEPRECATED] Test deprecation')
    );
  });

  it('should warn for unknown deprecation', () => {
    const registry = createDeprecationRegistry({});

    registry.warn('unknown-id');

    expect(consoleWarnSpy).toHaveBeenCalledWith('Unknown deprecation: unknown-id');
  });

  it('should return all configs', () => {
    const registry = createDeprecationRegistry({
      one: { message: 'One' },
      two: { message: 'Two' },
    });

    const configs = registry.getAllConfigs();

    expect(Object.keys(configs)).toHaveLength(2);
    expect(configs.one.message).toBe('One');
    expect(configs.two.message).toBe('Two');
  });
});

describe('getDeprecationUsage', () => {
  beforeEach(() => {
    clearDeprecationUsage();
    clearDeprecationWarnings();
    jest.spyOn(console, 'warn').mockImplementation();
    process.env.NODE_ENV = 'development';
  });

  afterEach(() => {
    jest.restoreAllMocks();
  });

  it('should track usage counts', () => {
    warnDeprecation('usage-1', 'First', { warnOnce: false });
    warnDeprecation('usage-1', 'First', { warnOnce: false });
    warnDeprecation('usage-2', 'Second');

    const usage = getDeprecationUsage();

    expect(usage.get('usage-1')).toBe(2);
    expect(usage.get('usage-2')).toBe(1);
  });

  it('should return empty map when no usage', () => {
    const usage = getDeprecationUsage();
    expect(usage.size).toBe(0);
  });
});

describe('clearDeprecationWarnings', () => {
  let consoleWarnSpy: jest.SpyInstance;

  beforeEach(() => {
    consoleWarnSpy = jest.spyOn(console, 'warn').mockImplementation();
    process.env.NODE_ENV = 'development';
  });

  afterEach(() => {
    consoleWarnSpy.mockRestore();
  });

  it('should allow warnings to be shown again after clearing', () => {
    warnDeprecation('clear-test', 'Test');
    expect(consoleWarnSpy).toHaveBeenCalledTimes(1);

    warnDeprecation('clear-test', 'Test');
    expect(consoleWarnSpy).toHaveBeenCalledTimes(1); // Still 1

    clearDeprecationWarnings();

    warnDeprecation('clear-test', 'Test');
    expect(consoleWarnSpy).toHaveBeenCalledTimes(2); // Now 2
  });
});
