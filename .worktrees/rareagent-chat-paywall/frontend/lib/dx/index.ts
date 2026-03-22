/**
 * @fileoverview Developer Experience (DX) Utilities
 *
 * Tools and utilities for improving developer productivity,
 * code quality enforcement, and debugging experience.
 *
 * @module lib/dx
 *
 * @example
 * import {
 *   invariant,
 *   warning,
 *   devOnly,
 *   measurePerf,
 *   createDebugger,
 * } from '@/lib/dx';
 *
 * // Assert conditions in development
 * invariant(user != null, 'User must be authenticated');
 *
 * // Warn about deprecated usage
 * warning(false, 'This API is deprecated');
 *
 * // Run code only in development
 * devOnly(() => console.log('Debug info'));
 */

// =============================================================================
// Environment Detection
// =============================================================================

export const isDev = process.env.NODE_ENV === 'development';
export const isProd = process.env.NODE_ENV === 'production';
export const isTest = process.env.NODE_ENV === 'test';
export const isServer = typeof window === 'undefined';
export const isClient = !isServer;

// =============================================================================
// Invariant & Warning
// =============================================================================

/**
 * Assert a condition is true. Throws in development, no-op in production.
 *
 * @example
 * invariant(user != null, 'User must exist');
 */
export function invariant(
  condition: unknown,
  message: string | (() => string)
): asserts condition {
  if (!condition) {
    const msg = typeof message === 'function' ? message() : message;

    if (isProd) {
      throw new Error('Invariant violation');
    }

    throw new Error(`Invariant violation: ${msg}`);
  }
}

/**
 * Log a warning in development. No-op in production.
 *
 * @example
 * warning(props.size != null, 'Size prop will be required in v2.0');
 */
export function warning(condition: unknown, message: string): void {
  if (!condition && isDev) {
    console.warn(`Warning: ${message}`);
  }
}

/**
 * Log a deprecation warning. Only shows once per message.
 *
 * @example
 * deprecated('useOldHook', 'useNewHook');
 */
const deprecatedWarnings = new Set<string>();

export function deprecated(oldApi: string, newApi?: string): void {
  if (isDev && !deprecatedWarnings.has(oldApi)) {
    deprecatedWarnings.add(oldApi);
    const replacement = newApi ? ` Use ${newApi} instead.` : '';
    console.warn(`Deprecated: ${oldApi} is deprecated.${replacement}`);
  }
}

// =============================================================================
// Development-Only Execution
// =============================================================================

/**
 * Execute a function only in development mode.
 *
 * @example
 * devOnly(() => console.log('Debug info:', state));
 */
export function devOnly<T>(fn: () => T): T | undefined {
  if (isDev) {
    return fn();
  }
  return undefined;
}

/**
 * Execute a function only in test mode.
 */
export function testOnly<T>(fn: () => T): T | undefined {
  if (isTest) {
    return fn();
  }
  return undefined;
}

// =============================================================================
// Performance Measurement
// =============================================================================

export interface PerfMeasurement {
  name: string;
  duration: number;
  timestamp: number;
  metadata?: Record<string, unknown>;
}

const perfMeasurements: PerfMeasurement[] = [];

/**
 * Measure performance of a synchronous operation.
 *
 * @example
 * const result = measurePerf('heavyComputation', () => computeExpensiveThing());
 */
export function measurePerf<T>(
  name: string,
  fn: () => T,
  metadata?: Record<string, unknown>
): T {
  if (isProd) {
    return fn();
  }

  const start = performance.now();
  try {
    return fn();
  } finally {
    const duration = performance.now() - start;
    const measurement: PerfMeasurement = {
      name,
      duration,
      timestamp: Date.now(),
      metadata,
    };
    perfMeasurements.push(measurement);

    if (duration > 16) {
      // Longer than one frame
      console.warn(`[Perf] ${name} took ${duration.toFixed(2)}ms`);
    }
  }
}

/**
 * Measure performance of an async operation.
 *
 * @example
 * const data = await measurePerfAsync('fetchData', () => fetch('/api/data'));
 */
export async function measurePerfAsync<T>(
  name: string,
  fn: () => Promise<T>,
  metadata?: Record<string, unknown>
): Promise<T> {
  if (isProd) {
    return fn();
  }

  const start = performance.now();
  try {
    return await fn();
  } finally {
    const duration = performance.now() - start;
    const measurement: PerfMeasurement = {
      name,
      duration,
      timestamp: Date.now(),
      metadata,
    };
    perfMeasurements.push(measurement);

    if (duration > 1000) {
      console.warn(`[Perf] ${name} took ${duration.toFixed(2)}ms`);
    }
  }
}

/**
 * Get all performance measurements.
 */
export function getPerfMeasurements(): PerfMeasurement[] {
  return [...perfMeasurements];
}

/**
 * Clear performance measurements.
 */
export function clearPerfMeasurements(): void {
  perfMeasurements.length = 0;
}

/**
 * Create a performance timer.
 *
 * @example
 * const timer = createTimer('apiCall');
 * await fetch('/api');
 * timer.end(); // Logs duration
 */
export function createTimer(name: string) {
  const start = performance.now();

  return {
    end: (metadata?: Record<string, unknown>) => {
      const duration = performance.now() - start;
      if (isDev) {
        console.log(`[Timer] ${name}: ${duration.toFixed(2)}ms`, metadata);
      }
      return duration;
    },
  };
}

// =============================================================================
// Debug Logging
// =============================================================================

export interface Debugger {
  log: (...args: unknown[]) => void;
  warn: (...args: unknown[]) => void;
  error: (...args: unknown[]) => void;
  group: (label: string) => void;
  groupEnd: () => void;
  table: (data: unknown) => void;
  time: (label: string) => void;
  timeEnd: (label: string) => void;
  enabled: boolean;
}

const debuggers = new Map<string, Debugger>();

/**
 * Create a namespaced debugger.
 *
 * @example
 * const debug = createDebugger('auth');
 * debug.log('User logged in', { userId });
 */
export function createDebugger(namespace: string): Debugger {
  const existing = debuggers.get(namespace);
  if (existing) {
    return existing;
  }

  const isEnabled = isDev && (
    // Check localStorage for debug namespaces
    (isClient && localStorage.getItem('debug')?.includes(namespace)) ||
    // Or enable all in dev
    localStorage.getItem('debug') === '*'
  );

  const prefix = `[${namespace}]`;

  const debuggerInstance: Debugger = {
    enabled: isEnabled,
    log: (...args) => isEnabled && console.log(prefix, ...args),
    warn: (...args) => isEnabled && console.warn(prefix, ...args),
    error: (...args) => console.error(prefix, ...args), // Errors always show
    group: (label) => isEnabled && console.group(`${prefix} ${label}`),
    groupEnd: () => isEnabled && console.groupEnd(),
    table: (data) => isEnabled && console.table(data),
    time: (label) => isEnabled && console.time(`${prefix} ${label}`),
    timeEnd: (label) => isEnabled && console.timeEnd(`${prefix} ${label}`),
  };

  debuggers.set(namespace, debuggerInstance);
  return debuggerInstance;
}

/**
 * Enable debugging for specific namespaces.
 *
 * @example
 * enableDebug('auth', 'api'); // Enable auth and api debuggers
 * enableDebug('*'); // Enable all debuggers
 */
export function enableDebug(...namespaces: string[]): void {
  if (isClient) {
    localStorage.setItem('debug', namespaces.join(','));
    // Update existing debuggers
    debuggers.forEach((dbg, ns) => {
      dbg.enabled = namespaces.includes('*') || namespaces.includes(ns);
    });
  }
}

/**
 * Disable all debugging.
 */
export function disableDebug(): void {
  if (isClient) {
    localStorage.removeItem('debug');
    debuggers.forEach((dbg) => {
      dbg.enabled = false;
    });
  }
}

// =============================================================================
// Error Enhancement
// =============================================================================

/**
 * Create an error with additional context.
 *
 * @example
 * throw createError('Failed to fetch user', { userId, status: 404 });
 */
export function createError(
  message: string,
  context?: Record<string, unknown>,
  cause?: Error
): Error {
  const error = new Error(message, { cause });

  if (context) {
    Object.assign(error, { context });
  }

  return error;
}

/**
 * Wrap an async function with error context.
 *
 * @example
 * const fetchUser = withErrorContext('fetchUser', async (id) => {
 *   // If this throws, error will have fetchUser context
 * });
 */
export function withErrorContext<Args extends unknown[], R>(
  name: string,
  fn: (...args: Args) => Promise<R>
): (...args: Args) => Promise<R> {
  return async (...args: Args) => {
    try {
      return await fn(...args);
    } catch (error) {
      const enhancedError = createError(
        `Error in ${name}: ${error instanceof Error ? error.message : 'Unknown error'}`,
        { functionName: name, args: isProd ? undefined : args },
        error instanceof Error ? error : undefined
      );
      throw enhancedError;
    }
  };
}

// =============================================================================
// Type Guards & Assertions
// =============================================================================

/**
 * Assert a value is not null or undefined.
 *
 * @example
 * const user = assertDefined(maybeUser, 'User not found');
 */
export function assertDefined<T>(
  value: T | null | undefined,
  message = 'Value is null or undefined'
): T {
  invariant(value != null, message);
  return value;
}

/**
 * Assert a value is a specific type.
 *
 * @example
 * assertType<User>(data, (v) => typeof v.email === 'string', 'Invalid user');
 */
export function assertType<T>(
  value: unknown,
  check: (value: unknown) => boolean,
  message = 'Type assertion failed'
): asserts value is T {
  invariant(check(value), message);
}

/**
 * Exhaustive check for switch statements.
 *
 * @example
 * switch (status) {
 *   case 'pending': return <Pending />;
 *   case 'done': return <Done />;
 *   default: return assertNever(status);
 * }
 */
export function assertNever(value: never, message = 'Unexpected value'): never {
  throw new Error(`${message}: ${JSON.stringify(value)}`);
}

// =============================================================================
// Development Tools
// =============================================================================

/**
 * Freeze an object in development for immutability checks.
 */
export function freezeInDev<T extends object>(obj: T): T {
  if (isDev) {
    return Object.freeze(obj);
  }
  return obj;
}

/**
 * Deep freeze an object in development.
 */
export function deepFreezeInDev<T extends object>(obj: T): T {
  if (!isDev) return obj;

  Object.freeze(obj);
  Object.getOwnPropertyNames(obj).forEach((prop) => {
    const value = (obj as Record<string, unknown>)[prop];
    if (value && typeof value === 'object' && !Object.isFrozen(value)) {
      deepFreezeInDev(value as object);
    }
  });

  return obj;
}

/**
 * Log render count for a component (use in useEffect).
 *
 * @example
 * useEffect(() => {
 *   logRenderCount('MyComponent');
 * });
 */
const renderCounts = new Map<string, number>();

export function logRenderCount(componentName: string): void {
  if (!isDev) return;

  const count = (renderCounts.get(componentName) || 0) + 1;
  renderCounts.set(componentName, count);
  console.log(`[Render] ${componentName}: ${count}`);
}

/**
 * Get render counts for all tracked components.
 */
export function getRenderCounts(): Record<string, number> {
  return Object.fromEntries(renderCounts);
}

/**
 * Reset render counts.
 */
export function resetRenderCounts(): void {
  renderCounts.clear();
}

// =============================================================================
// React DevTools Integration
// =============================================================================

/**
 * Set a display name for a component (useful for HOCs).
 *
 * @example
 * const EnhancedComponent = withFeature(MyComponent);
 * setDisplayName(EnhancedComponent, 'withFeature(MyComponent)');
 */
export function setDisplayName<T extends { displayName?: string }>(
  component: T,
  name: string
): T {
  component.displayName = name;
  return component;
}

/**
 * Get the display name of a component.
 */
export function getDisplayName(component: { displayName?: string; name?: string }): string {
  return component.displayName || component.name || 'Component';
}

// Types are exported inline with their definitions above
