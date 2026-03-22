/**
 * @fileoverview Deprecation Warning Utilities
 *
 * Provides utilities for managing deprecated code warnings and tracking.
 * Used to ensure smooth transitions when deprecating features.
 *
 * @module lib/deprecation
 *
 * @example
 * // In a deprecated function
 * export function oldFunction() {
 *   warnDeprecation('old-function', 'Use newFunction instead');
 *   return newFunction();
 * }
 *
 * @example
 * // In a deprecated component
 * function OldComponent(props) {
 *   useDeprecationWarning('old-component', {
 *     message: 'Use NewComponent instead',
 *     version: '2.0.0',
 *     link: 'https://docs.example.com/migrate',
 *   });
 *   return <NewComponent {...props} />;
 * }
 */

import { useEffect, useRef } from 'react';

/**
 * Configuration for deprecation warnings.
 */
export interface DeprecationConfig {
  /** Unique identifier for the deprecation */
  id: string;
  /** Human-readable message explaining the deprecation */
  message: string;
  /** Version when the feature will be removed */
  removalVersion?: string;
  /** Version when the feature was deprecated */
  deprecatedVersion?: string;
  /** Link to migration documentation */
  migrationLink?: string;
  /** Replacement feature name */
  replacement?: string;
}

/**
 * Options for deprecation warnings.
 */
export interface DeprecationOptions {
  /** Only warn once per session (default: true) */
  warnOnce?: boolean;
  /** Track deprecation usage in analytics (default: true in production) */
  trackUsage?: boolean;
  /** Custom logger function */
  logger?: (message: string) => void;
}

// Track which deprecations have been warned about
const warnedDeprecations = new Set<string>();

// Track deprecation usage counts
const deprecationUsage = new Map<string, number>();

/**
 * Formats a deprecation warning message.
 */
function formatWarning(config: DeprecationConfig): string {
  const parts: string[] = [`[DEPRECATED] ${config.message}`];

  if (config.replacement) {
    parts.push(`Use '${config.replacement}' instead.`);
  }

  if (config.removalVersion) {
    parts.push(`Will be removed in v${config.removalVersion}.`);
  }

  if (config.migrationLink) {
    parts.push(`Migration guide: ${config.migrationLink}`);
  }

  return parts.join(' ');
}

/**
 * Issues a deprecation warning for the given identifier.
 * By default, each unique deprecation is only warned once per session.
 *
 * @param id - Unique identifier for the deprecation
 * @param message - Warning message or full config
 * @param options - Additional options
 *
 * @example
 * // Simple usage
 * warnDeprecation('old-api', 'Use newApi instead');
 *
 * @example
 * // Full config
 * warnDeprecation('old-component', {
 *   id: 'old-component',
 *   message: 'OldComponent is deprecated',
 *   replacement: 'NewComponent',
 *   removalVersion: '2.0.0',
 *   migrationLink: 'https://docs.example.com/migrate',
 * });
 */
export function warnDeprecation(
  id: string,
  messageOrConfig: string | Omit<DeprecationConfig, 'id'>,
  options: DeprecationOptions = {}
): void {
  const { warnOnce = true, trackUsage = true, logger = console.warn } = options;

  // Don't warn in production unless explicitly enabled
  if (process.env.NODE_ENV === 'production' && !process.env.SHOW_DEPRECATION_WARNINGS) {
    // Still track usage in production
    if (trackUsage) {
      trackDeprecationUsage(id);
    }
    return;
  }

  // Check if already warned
  if (warnOnce && warnedDeprecations.has(id)) {
    return;
  }

  // Mark as warned
  if (warnOnce) {
    warnedDeprecations.add(id);
  }

  // Track usage
  if (trackUsage) {
    trackDeprecationUsage(id);
  }

  // Build config
  const config: DeprecationConfig =
    typeof messageOrConfig === 'string'
      ? { id, message: messageOrConfig }
      : { id, ...messageOrConfig };

  // Issue warning
  logger(formatWarning(config));
}

/**
 * Track deprecation usage for analytics.
 */
function trackDeprecationUsage(id: string): void {
  const currentCount = deprecationUsage.get(id) ?? 0;
  deprecationUsage.set(id, currentCount + 1);

  // In a real app, this would send to analytics
  // analytics.track('deprecation_usage', { id, count: currentCount + 1 });
}

/**
 * Get current deprecation usage statistics.
 * Useful for identifying which deprecated features are still in use.
 *
 * @returns Map of deprecation IDs to usage counts
 */
export function getDeprecationUsage(): Map<string, number> {
  return new Map(deprecationUsage);
}

/**
 * Clear deprecation warnings (useful for testing).
 */
export function clearDeprecationWarnings(): void {
  warnedDeprecations.clear();
}

/**
 * Clear deprecation usage tracking (useful for testing).
 */
export function clearDeprecationUsage(): void {
  deprecationUsage.clear();
}

/**
 * Hook for deprecation warnings in React components.
 * Warns once when the component mounts.
 *
 * @param id - Unique identifier for the deprecation
 * @param config - Deprecation configuration
 *
 * @example
 * function OldButton(props) {
 *   useDeprecationWarning('old-button', {
 *     message: 'OldButton is deprecated',
 *     replacement: 'Button from @/components/ui/button',
 *     removalVersion: '2.0.0',
 *   });
 *
 *   return <Button {...props} />;
 * }
 */
export function useDeprecationWarning(
  id: string,
  config: Omit<DeprecationConfig, 'id'>
): void {
  const hasWarned = useRef(false);

  useEffect(() => {
    if (!hasWarned.current) {
      hasWarned.current = true;
      warnDeprecation(id, config);
    }
  }, [id, config]);
}

/**
 * Creates a deprecated version of a function that warns when called.
 *
 * @param fn - The original function
 * @param id - Deprecation identifier
 * @param config - Deprecation configuration
 * @returns A wrapped function that warns and calls the original
 *
 * @example
 * const oldFetch = deprecate(
 *   newFetch,
 *   'old-fetch',
 *   { message: 'oldFetch is deprecated', replacement: 'newFetch' }
 * );
 */
export function deprecate<T extends (...args: unknown[]) => unknown>(
  fn: T,
  id: string,
  config: Omit<DeprecationConfig, 'id'>
): T {
  const wrapped = ((...args: Parameters<T>) => {
    warnDeprecation(id, config);
    return fn(...args);
  }) as T;

  // Preserve function name for debugging
  Object.defineProperty(wrapped, 'name', {
    value: `deprecated_${fn.name || 'anonymous'}`,
    configurable: true,
  });

  return wrapped;
}

/**
 * Decorator for deprecating class methods.
 * Note: Requires experimentalDecorators in tsconfig.
 *
 * @param config - Deprecation configuration
 *
 * @example
 * class MyClass {
 *   @deprecated({ message: 'Use newMethod instead', removalVersion: '2.0.0' })
 *   oldMethod() {
 *     return this.newMethod();
 *   }
 * }
 */
export function deprecated(config: Omit<DeprecationConfig, 'id'>) {
  return function (
    target: object,
    propertyKey: string,
    descriptor: PropertyDescriptor
  ): PropertyDescriptor {
    const originalMethod = descriptor.value;
    const id = `${target.constructor.name}.${propertyKey}`;

    descriptor.value = function (...args: unknown[]) {
      warnDeprecation(id, config);
      return originalMethod.apply(this, args);
    };

    return descriptor;
  };
}

/**
 * Creates a deprecation registry for managing multiple deprecations.
 * Useful for large codebases with many deprecations.
 *
 * @example
 * const deprecations = createDeprecationRegistry({
 *   'old-api': {
 *     message: 'oldApi is deprecated',
 *     replacement: 'newApi',
 *     removalVersion: '2.0.0',
 *   },
 *   'legacy-component': {
 *     message: 'LegacyComponent is deprecated',
 *     replacement: 'ModernComponent',
 *     removalVersion: '2.0.0',
 *   },
 * });
 *
 * // Later in code
 * deprecations.warn('old-api');
 */
export function createDeprecationRegistry(
  configs: Record<string, Omit<DeprecationConfig, 'id'>>
): {
  warn: (id: string) => void;
  getConfig: (id: string) => DeprecationConfig | undefined;
  getAllConfigs: () => Record<string, DeprecationConfig>;
} {
  const registry = new Map<string, DeprecationConfig>();

  for (const [id, config] of Object.entries(configs)) {
    registry.set(id, { id, ...config });
  }

  return {
    warn: (id: string) => {
      const config = registry.get(id);
      if (config) {
        warnDeprecation(id, config);
      } else {
        console.warn(`Unknown deprecation: ${id}`);
      }
    },
    getConfig: (id: string) => registry.get(id),
    getAllConfigs: () => Object.fromEntries(registry),
  };
}

/**
 * List of all registered deprecations in the application.
 * Keep this updated when adding new deprecations.
 */
export const DEPRECATIONS = createDeprecationRegistry({
  // Example deprecations - update as needed
  // 'old-function': {
  //   message: 'oldFunction is deprecated',
  //   replacement: 'newFunction',
  //   removalVersion: '2.0.0',
  //   migrationLink: 'https://docs.example.com/migrate-old-function',
  // },
});
