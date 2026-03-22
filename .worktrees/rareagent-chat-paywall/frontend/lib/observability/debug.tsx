'use client';

/**
 * @fileoverview Debug Utilities
 *
 * Development-time debugging helpers for inspecting application state,
 * performance, and behavior. Automatically disabled in production.
 *
 * @module lib/observability/debug
 *
 * @example
 * // Enable debug mode
 * debug.enable('api', 'auth', 'render');
 *
 * // Log debug messages (only shown if namespace enabled)
 * debug.log('api', 'Request started', { url: '/users' });
 *
 * // Time operations
 * debug.time('api:fetch');
 * await fetch('/api/users');
 * debug.timeEnd('api:fetch'); // Logs: "api:fetch: 123ms"
 *
 * // Inspect React renders
 * function MyComponent() {
 *   debug.useRenderCount('MyComponent');
 *   debug.useWhyDidYouRender('MyComponent', props);
 * }
 */

import * as React from 'react';

// ============================================================================
// Types
// ============================================================================

export type DebugNamespace = string;

export interface DebugOptions {
  /** Whether debug is enabled (default: not in production) */
  enabled?: boolean;
  /** Namespaces to enable by default */
  namespaces?: string[];
  /** Custom output handler */
  output?: (namespace: string, message: string, data?: unknown) => void;
  /** Persist enabled namespaces to localStorage */
  persist?: boolean;
}

export interface DebugSnapshot {
  timestamp: number;
  namespace: string;
  message: string;
  data?: unknown;
  stack?: string;
}

// ============================================================================
// Debug Implementation
// ============================================================================

const IS_PRODUCTION = process.env.NODE_ENV === 'production';
const STORAGE_KEY = 'debug:namespaces';

class Debugger {
  private enabled: boolean;
  private namespaces: Set<string>;
  private timers: Map<string, number>;
  private snapshots: DebugSnapshot[];
  private maxSnapshots: number;
  private output: (namespace: string, message: string, data?: unknown) => void;

  constructor(options: DebugOptions = {}) {
    this.enabled = options.enabled ?? !IS_PRODUCTION;
    this.namespaces = new Set(options.namespaces ?? []);
    this.timers = new Map();
    this.snapshots = [];
    this.maxSnapshots = 1000;
    this.output = options.output ?? this.defaultOutput.bind(this);

    // Load persisted namespaces
    if (options.persist !== false && typeof window !== 'undefined') {
      try {
        const stored = localStorage.getItem(STORAGE_KEY);
        if (stored) {
          const parsed = JSON.parse(stored) as string[];
          parsed.forEach((ns) => this.namespaces.add(ns));
        }
      } catch {
        // Ignore storage errors
      }
    }
  }

  private defaultOutput(namespace: string, message: string, data?: unknown): void {
    const prefix = `%c[${namespace}]`;
    const style = `color: ${this.getNamespaceColor(namespace)}; font-weight: bold;`;

    if (data !== undefined) {
      console.log(prefix, style, message, data);
    } else {
      console.log(prefix, style, message);
    }
  }

  private getNamespaceColor(namespace: string): string {
    // Generate consistent color from namespace
    let hash = 0;
    for (let i = 0; i < namespace.length; i++) {
      hash = namespace.charCodeAt(i) + ((hash << 5) - hash);
    }
    const hue = Math.abs(hash % 360);
    return `hsl(${hue}, 70%, 40%)`;
  }

  private isNamespaceEnabled(namespace: string): boolean {
    if (!this.enabled) return false;
    if (this.namespaces.has('*')) return true;
    if (this.namespaces.has(namespace)) return true;

    // Check wildcard patterns (e.g., "api:*" matches "api:users")
    for (const ns of Array.from(this.namespaces)) {
      if (ns.endsWith(':*')) {
        const prefix = ns.slice(0, -1);
        if (namespace.startsWith(prefix)) return true;
      }
    }

    return false;
  }

  /**
   * Enable debug output for specific namespaces.
   */
  enable(...namespaces: string[]): void {
    namespaces.forEach((ns) => this.namespaces.add(ns));
    this.persistNamespaces();
  }

  /**
   * Disable debug output for specific namespaces.
   */
  disable(...namespaces: string[]): void {
    namespaces.forEach((ns) => this.namespaces.delete(ns));
    this.persistNamespaces();
  }

  /**
   * Disable all debug output.
   */
  disableAll(): void {
    this.namespaces.clear();
    this.persistNamespaces();
  }

  private persistNamespaces(): void {
    if (typeof window !== 'undefined') {
      try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(Array.from(this.namespaces)));
      } catch {
        // Ignore
      }
    }
  }

  /**
   * Log a debug message.
   */
  log(namespace: string, message: string, data?: unknown): void {
    if (!this.isNamespaceEnabled(namespace)) return;

    this.output(namespace, message, data);
    this.recordSnapshot(namespace, message, data);
  }

  /**
   * Log a warning.
   */
  warn(namespace: string, message: string, data?: unknown): void {
    if (!this.isNamespaceEnabled(namespace)) return;

    console.warn(`[${namespace}]`, message, data ?? '');
    this.recordSnapshot(namespace, `WARN: ${message}`, data);
  }

  /**
   * Log an error.
   */
  error(namespace: string, message: string, data?: unknown): void {
    if (!this.isNamespaceEnabled(namespace)) return;

    console.error(`[${namespace}]`, message, data ?? '');
    this.recordSnapshot(namespace, `ERROR: ${message}`, data);
  }

  /**
   * Start a timer.
   */
  time(label: string): void {
    if (!this.enabled) return;
    this.timers.set(label, performance.now());
  }

  /**
   * End a timer and log the duration.
   */
  timeEnd(label: string): number | undefined {
    if (!this.enabled) return undefined;

    const start = this.timers.get(label);
    if (start === undefined) {
      console.warn(`Timer '${label}' does not exist`);
      return undefined;
    }

    const duration = performance.now() - start;
    this.timers.delete(label);

    console.log(`%c⏱ ${label}: ${duration.toFixed(2)}ms`, 'color: #9333ea;');
    return duration;
  }

  /**
   * Log a table of data.
   */
  table(namespace: string, data: unknown[], columns?: string[]): void {
    if (!this.isNamespaceEnabled(namespace)) return;

    console.log(`[${namespace}]`);
    if (columns) {
      console.table(data, columns);
    } else {
      console.table(data);
    }
  }

  /**
   * Create a collapsible group.
   */
  group(namespace: string, label: string, collapsed = false): void {
    if (!this.isNamespaceEnabled(namespace)) return;

    if (collapsed) {
      console.groupCollapsed(`[${namespace}] ${label}`);
    } else {
      console.group(`[${namespace}] ${label}`);
    }
  }

  /**
   * End a group.
   */
  groupEnd(): void {
    if (!this.enabled) return;
    console.groupEnd();
  }

  /**
   * Assert a condition.
   */
  assert(namespace: string, condition: boolean, message: string): void {
    if (!this.isNamespaceEnabled(namespace)) return;

    if (!condition) {
      console.assert(condition, `[${namespace}] ${message}`);
      this.recordSnapshot(namespace, `ASSERT FAILED: ${message}`);
    }
  }

  /**
   * Count occurrences.
   */
  count(label: string): void {
    if (!this.enabled) return;
    console.count(label);
  }

  /**
   * Reset a counter.
   */
  countReset(label: string): void {
    if (!this.enabled) return;
    console.countReset(label);
  }

  /**
   * Log with stack trace.
   */
  trace(namespace: string, message: string): void {
    if (!this.isNamespaceEnabled(namespace)) return;

    console.trace(`[${namespace}] ${message}`);
    this.recordSnapshot(namespace, message, undefined, new Error().stack);
  }

  private recordSnapshot(
    namespace: string,
    message: string,
    data?: unknown,
    stack?: string
  ): void {
    this.snapshots.push({
      timestamp: Date.now(),
      namespace,
      message,
      data,
      stack,
    });

    // Trim old snapshots
    if (this.snapshots.length > this.maxSnapshots) {
      this.snapshots = this.snapshots.slice(-this.maxSnapshots);
    }
  }

  /**
   * Get all recorded debug snapshots.
   */
  getSnapshots(namespace?: string): DebugSnapshot[] {
    if (namespace) {
      return this.snapshots.filter((s) => s.namespace === namespace);
    }
    return [...this.snapshots];
  }

  /**
   * Clear all snapshots.
   */
  clearSnapshots(): void {
    this.snapshots = [];
  }

  /**
   * Get currently enabled namespaces.
   */
  getEnabledNamespaces(): string[] {
    return Array.from(this.namespaces);
  }
}

// ============================================================================
// React Debug Hooks
// ============================================================================

/**
 * Track render counts for a component.
 */
export function useRenderCount(componentName: string): number {
  const countRef = React.useRef(0);

  React.useEffect(() => {
    countRef.current += 1;
    if (!IS_PRODUCTION) {
      debug.log('render', `${componentName} rendered`, { count: countRef.current });
    }
  });

  return countRef.current;
}

/**
 * Debug why a component re-rendered.
 */
export function useWhyDidYouRender<T extends Record<string, unknown>>(
  componentName: string,
  props: T
): void {
  const prevPropsRef = React.useRef<T | undefined>(undefined);

  React.useEffect(() => {
    if (IS_PRODUCTION) return;

    if (prevPropsRef.current !== undefined) {
      const changedProps: Record<string, { from: unknown; to: unknown }> = {};

      const allKeys = new Set([
        ...Object.keys(prevPropsRef.current),
        ...Object.keys(props),
      ]);

      for (const key of Array.from(allKeys)) {
        const prev = prevPropsRef.current[key];
        const curr = props[key];

        if (!Object.is(prev, curr)) {
          changedProps[key] = { from: prev, to: curr };
        }
      }

      if (Object.keys(changedProps).length > 0) {
        debug.log('render', `${componentName} re-rendered due to:`, changedProps);
      }
    }

    prevPropsRef.current = props;
  });
}

/**
 * Log mount/unmount lifecycle.
 */
export function useLifecycleLog(componentName: string): void {
  React.useEffect(() => {
    if (IS_PRODUCTION) return;

    debug.log('lifecycle', `${componentName} mounted`);

    return () => {
      debug.log('lifecycle', `${componentName} unmounted`);
    };
  }, [componentName]);
}

/**
 * Debug hook to inspect value changes.
 */
export function useValueLog<T>(name: string, value: T): void {
  const prevRef = React.useRef<T>(value);

  React.useEffect(() => {
    if (IS_PRODUCTION) return;

    if (!Object.is(prevRef.current, value)) {
      debug.log('value', `${name} changed`, {
        from: prevRef.current,
        to: value,
      });
      prevRef.current = value;
    }
  }, [name, value]);
}

/**
 * Time how long an effect takes.
 */
export function useEffectTiming(
  name: string,
  effect: React.EffectCallback,
  deps?: React.DependencyList
): void {
  React.useEffect(() => {
    if (IS_PRODUCTION) {
      return effect();
    }

    const start = performance.now();
    const cleanup = effect();
    const duration = performance.now() - start;

    debug.log('effect', `${name} took ${duration.toFixed(2)}ms`);

    return cleanup;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
}

// ============================================================================
// Debug Panel Component
// ============================================================================

export interface DebugPanelProps {
  /** Position of the panel */
  position?: 'bottom-right' | 'bottom-left' | 'top-right' | 'top-left';
  /** Default collapsed state */
  defaultCollapsed?: boolean;
}

/**
 * Floating debug panel for development.
 */
export function DebugPanel({
  position = 'bottom-right',
  defaultCollapsed = true,
}: DebugPanelProps): React.ReactNode {
  const [collapsed, setCollapsed] = React.useState(defaultCollapsed);
  const [activeTab, setActiveTab] = React.useState<'logs' | 'namespaces'>('logs');
  const [snapshots, setSnapshots] = React.useState<DebugSnapshot[]>([]);

  React.useEffect(() => {
    if (IS_PRODUCTION) return;

    const interval = setInterval(() => {
      setSnapshots(debug.getSnapshots().slice(-50));
    }, 1000);

    return () => clearInterval(interval);
  }, []);

  if (IS_PRODUCTION) return null;

  const positionClasses = {
    'bottom-right': 'bottom-4 right-4',
    'bottom-left': 'bottom-4 left-4',
    'top-right': 'top-4 right-4',
    'top-left': 'top-4 left-4',
  };

  if (collapsed) {
    return (
      <button
        onClick={() => setCollapsed(false)}
        className={`fixed ${positionClasses[position]} z-50 p-2 bg-gray-800 text-white rounded-full shadow-lg hover:bg-gray-700`}
        title="Open Debug Panel"
      >
        🐛
      </button>
    );
  }

  return (
    <div
      className={`fixed ${positionClasses[position]} z-50 w-96 max-h-96 bg-gray-900 text-white rounded-lg shadow-xl overflow-hidden`}
    >
      <div className="flex items-center justify-between p-2 bg-gray-800 border-b border-gray-700">
        <span className="text-sm font-medium">Debug Panel</span>
        <button
          onClick={() => setCollapsed(true)}
          className="p-1 hover:bg-gray-700 rounded"
        >
          ✕
        </button>
      </div>

      <div className="flex border-b border-gray-700">
        <button
          onClick={() => setActiveTab('logs')}
          className={`flex-1 px-3 py-1.5 text-xs ${activeTab === 'logs' ? 'bg-gray-700' : 'hover:bg-gray-800'}`}
        >
          Logs
        </button>
        <button
          onClick={() => setActiveTab('namespaces')}
          className={`flex-1 px-3 py-1.5 text-xs ${activeTab === 'namespaces' ? 'bg-gray-700' : 'hover:bg-gray-800'}`}
        >
          Namespaces
        </button>
      </div>

      <div className="overflow-y-auto max-h-72 p-2">
        {activeTab === 'logs' && (
          <div className="space-y-1">
            {snapshots.length === 0 ? (
              <p className="text-gray-500 text-xs">No debug logs yet</p>
            ) : (
              snapshots.map((s, i) => (
                <div key={i} className="text-xs font-mono">
                  <span className="text-gray-500">
                    {new Date(s.timestamp).toLocaleTimeString()}
                  </span>{' '}
                  <span className="text-blue-400">[{s.namespace}]</span>{' '}
                  <span className="text-gray-300">{s.message}</span>
                </div>
              ))
            )}
          </div>
        )}

        {activeTab === 'namespaces' && (
          <div className="space-y-2">
            <p className="text-xs text-gray-400">Enabled namespaces:</p>
            <div className="flex flex-wrap gap-1">
              {debug.getEnabledNamespaces().map((ns) => (
                <span
                  key={ns}
                  className="px-2 py-0.5 bg-blue-600 rounded text-xs cursor-pointer hover:bg-blue-700"
                  onClick={() => {
                    debug.disable(ns);
                    setSnapshots([...snapshots]); // Force re-render
                  }}
                >
                  {ns} ✕
                </span>
              ))}
            </div>
            <input
              type="text"
              placeholder="Add namespace..."
              className="w-full px-2 py-1 text-xs bg-gray-800 border border-gray-700 rounded"
              onKeyDown={(e) => {
                if (e.key === 'Enter') {
                  const input = e.currentTarget;
                  if (input.value) {
                    debug.enable(input.value);
                    input.value = '';
                    setSnapshots([...snapshots]); // Force re-render
                  }
                }
              }}
            />
          </div>
        )}
      </div>
    </div>
  );
}

// ============================================================================
// Singleton Export
// ============================================================================

export const debug = new Debugger({
  enabled: !IS_PRODUCTION,
  persist: true,
});

export { Debugger };
