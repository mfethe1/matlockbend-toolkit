/**
 * @fileoverview Snapshot Testing Utilities
 *
 * Provides utilities for component snapshot testing with
 * consistent configuration, dynamic value sanitization,
 * and helpful comparison tools.
 *
 * @module __tests__/utils/snapshot-utils
 *
 * @example
 * import {
 *   createSnapshot,
 *   expectSnapshotMatch,
 *   sanitizeSnapshot,
 * } from '@/__tests__/utils/snapshot-utils';
 *
 * test('component matches snapshot', () => {
 *   const { container } = render(<MyComponent />);
 *   expectSnapshotMatch(container);
 * });
 */

import { ReactElement } from 'react';
import { render, RenderResult } from '@testing-library/react';
import { AllTheProviders } from './test-utils';

// =============================================================================
// Types
// =============================================================================

export interface SnapshotConfig {
  /** Name for the snapshot file */
  name?: string;
  /** Whether to use inline snapshots */
  inline?: boolean;
  /** Properties to exclude from snapshot */
  excludeProps?: string[];
  /** Whether to sanitize dynamic values (dates, IDs) */
  sanitize?: boolean;
  /** Custom serializers */
  serializers?: SnapshotSerializer[];
}

export interface SnapshotSerializer {
  test: (value: unknown) => boolean;
  serialize: (value: unknown) => string;
}

// =============================================================================
// Dynamic Value Patterns
// =============================================================================

const DYNAMIC_PATTERNS = {
  // UUIDs
  uuid: /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/gi,
  // ISO dates
  isoDate: /\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{3})?Z?/g,
  // Unix timestamps
  timestamp: /\b\d{10,13}\b/g,
  // MongoDB ObjectIds
  objectId: /[0-9a-f]{24}/gi,
  // JWT tokens
  jwt: /eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+/g,
  // React unique IDs
  reactId: /r:[\w-]+/g,
  // Zustand store keys
  zustandKey: /__zustand_\w+/g,
  // Session IDs
  sessionId: /sess_[A-Za-z0-9]+/g,
  // Stripe IDs
  stripeId: /(cs_|pi_|pm_|cus_|sub_|inv_|in_|price_|prod_)[A-Za-z0-9]+/g,
};

// =============================================================================
// Sanitization
// =============================================================================

/**
 * Sanitize dynamic values in a string
 */
export function sanitizeString(str: string): string {
  let result = str;

  // Replace UUIDs
  result = result.replace(DYNAMIC_PATTERNS.uuid, '[UUID]');

  // Replace ISO dates
  result = result.replace(DYNAMIC_PATTERNS.isoDate, '[ISO_DATE]');

  // Replace timestamps
  result = result.replace(DYNAMIC_PATTERNS.timestamp, '[TIMESTAMP]');

  // Replace ObjectIds
  result = result.replace(DYNAMIC_PATTERNS.objectId, '[OBJECT_ID]');

  // Replace JWTs
  result = result.replace(DYNAMIC_PATTERNS.jwt, '[JWT_TOKEN]');

  // Replace React IDs
  result = result.replace(DYNAMIC_PATTERNS.reactId, 'r:[REACT_ID]');

  // Replace Zustand keys
  result = result.replace(DYNAMIC_PATTERNS.zustandKey, '__zustand_[KEY]');

  // Replace session IDs
  result = result.replace(DYNAMIC_PATTERNS.sessionId, 'sess_[SESSION_ID]');

  // Replace Stripe IDs
  result = result.replace(DYNAMIC_PATTERNS.stripeId, '$1[STRIPE_ID]');

  return result;
}

/**
 * Sanitize an object recursively
 */
export function sanitizeObject(obj: unknown): unknown {
  if (obj === null || obj === undefined) {
    return obj;
  }

  if (typeof obj === 'string') {
    return sanitizeString(obj);
  }

  if (typeof obj === 'number') {
    // Check if it looks like a timestamp
    if (obj > 1000000000000 && obj < 10000000000000) {
      return '[TIMESTAMP]';
    }
    return obj;
  }

  if (Array.isArray(obj)) {
    return obj.map(sanitizeObject);
  }

  if (typeof obj === 'object') {
    const result: Record<string, unknown> = {};
    for (const [key, value] of Object.entries(obj)) {
      // Skip common dynamic keys
      if (['createdAt', 'updatedAt', 'timestamp', 'id', '_id'].includes(key)) {
        result[key] = `[${key.toUpperCase()}]`;
      } else {
        result[key] = sanitizeObject(value);
      }
    }
    return result;
  }

  return obj;
}

/**
 * Sanitize HTML snapshot
 */
export function sanitizeSnapshot(html: string): string {
  let result = sanitizeString(html);

  // Remove data-testid with dynamic values
  result = result.replace(/data-testid="[^"]+"/g, (match) => {
    if (match.includes('_')) {
      const base = match.split('_')[0];
      return `${base}_[ID]"`;
    }
    return match;
  });

  // Normalize whitespace
  result = result.replace(/\s+/g, ' ').trim();

  // Remove style attributes with dynamic values
  result = result.replace(/style="[^"]*"/g, 'style="[STYLES]"');

  return result;
}

// =============================================================================
// Snapshot Creation
// =============================================================================

/**
 * Create a snapshot from a container element
 */
export function createSnapshot(
  element: Element | null,
  config: SnapshotConfig = {}
): string {
  if (!element) {
    return '';
  }

  let html = element.innerHTML;

  if (config.sanitize !== false) {
    html = sanitizeSnapshot(html);
  }

  // Pretty print
  html = formatHtml(html);

  return html;
}

/**
 * Create a snapshot from a rendered component
 */
export function createComponentSnapshot(
  component: ReactElement,
  config: SnapshotConfig = {}
): string {
  const { container } = render(component, {
    wrapper: AllTheProviders,
  });

  return createSnapshot(container, config);
}

// =============================================================================
// Snapshot Assertions
// =============================================================================

/**
 * Assert that a container matches its snapshot
 */
export function expectSnapshotMatch(
  element: Element | null,
  config: SnapshotConfig = {}
): void {
  const snapshot = createSnapshot(element, config);
  expect(snapshot).toMatchSnapshot(config.name);
}

/**
 * Assert that a rendered result matches its snapshot
 */
export function expectRenderSnapshotMatch(
  result: RenderResult,
  config: SnapshotConfig = {}
): void {
  expectSnapshotMatch(result.container, config);
}

/**
 * Assert component matches inline snapshot
 */
export function expectInlineSnapshot(
  element: Element | null,
  snapshot: string
): void {
  const actual = createSnapshot(element, { sanitize: true });
  expect(actual).toMatchInlineSnapshot(snapshot);
}

// =============================================================================
// Comparison Utilities
// =============================================================================

/**
 * Get the diff between two snapshots
 */
export function getSnapshotDiff(
  expected: string,
  actual: string
): { added: string[]; removed: string[]; changed: string[] } {
  const expectedLines = expected.split('\n');
  const actualLines = actual.split('\n');

  const added: string[] = [];
  const removed: string[] = [];
  const changed: string[] = [];

  actualLines.forEach((line, i) => {
    if (!expectedLines.includes(line)) {
      if (expectedLines[i]) {
        changed.push(`Line ${i + 1}: "${expectedLines[i]}" -> "${line}"`);
      } else {
        added.push(`Line ${i + 1}: "${line}"`);
      }
    }
  });

  expectedLines.forEach((line, i) => {
    if (!actualLines.includes(line) && !actualLines[i]) {
      removed.push(`Line ${i + 1}: "${line}"`);
    }
  });

  return { added, removed, changed };
}

/**
 * Check if snapshot contains specific elements
 */
export function snapshotContains(
  element: Element | null,
  patterns: (string | RegExp)[]
): boolean {
  const snapshot = createSnapshot(element, { sanitize: false });

  return patterns.every((pattern) => {
    if (typeof pattern === 'string') {
      return snapshot.includes(pattern);
    }
    return pattern.test(snapshot);
  });
}

/**
 * Assert snapshot contains elements
 */
export function expectSnapshotContains(
  element: Element | null,
  patterns: (string | RegExp)[]
): void {
  patterns.forEach((pattern) => {
    const snapshot = createSnapshot(element, { sanitize: false });
    if (typeof pattern === 'string') {
      expect(snapshot).toContain(pattern);
    } else {
      expect(snapshot).toMatch(pattern);
    }
  });
}

// =============================================================================
// HTML Formatting
// =============================================================================

/**
 * Format HTML for readable snapshots
 */
export function formatHtml(html: string): string {
  const SELF_CLOSING = ['br', 'hr', 'img', 'input', 'link', 'meta'];
  let formatted = '';
  let indent = 0;
  const tokens = html.match(/<[^>]+>|[^<]+/g) || [];

  for (const token of tokens) {
    if (token.startsWith('</')) {
      // Closing tag
      indent--;
      formatted += '\n' + '  '.repeat(Math.max(0, indent)) + token;
    } else if (token.startsWith('<')) {
      // Opening tag
      const tagName = token.match(/<(\w+)/)?.[1] || '';
      const isSelfClosing =
        SELF_CLOSING.includes(tagName.toLowerCase()) || token.endsWith('/>');

      formatted += '\n' + '  '.repeat(indent) + token;

      if (!isSelfClosing) {
        indent++;
      }
    } else {
      // Text content
      const text = token.trim();
      if (text) {
        formatted += '\n' + '  '.repeat(indent) + text;
      }
    }
  }

  return formatted.trim();
}

// =============================================================================
// State Snapshots
// =============================================================================

/**
 * Create a snapshot of component state
 */
export function createStateSnapshot(state: Record<string, unknown>): string {
  const sanitized = sanitizeObject(state);
  return JSON.stringify(sanitized, null, 2);
}

/**
 * Assert state matches snapshot
 */
export function expectStateSnapshot(
  state: Record<string, unknown>,
  name?: string
): void {
  const snapshot = createStateSnapshot(state);
  expect(snapshot).toMatchSnapshot(name);
}

// =============================================================================
// Props Snapshots
// =============================================================================

/**
 * Create a snapshot of component props
 */
export function createPropsSnapshot(
  props: Record<string, unknown>,
  excludeProps: string[] = []
): string {
  const filtered = Object.entries(props).reduce(
    (acc, [key, value]) => {
      if (
        !excludeProps.includes(key) &&
        typeof value !== 'function'
      ) {
        acc[key] = value;
      } else if (typeof value === 'function') {
        acc[key] = '[Function]';
      }
      return acc;
    },
    {} as Record<string, unknown>
  );

  return JSON.stringify(sanitizeObject(filtered), null, 2);
}

/**
 * Assert props match snapshot
 */
export function expectPropsSnapshot(
  props: Record<string, unknown>,
  excludeProps: string[] = [],
  name?: string
): void {
  const snapshot = createPropsSnapshot(props, excludeProps);
  expect(snapshot).toMatchSnapshot(name);
}

// =============================================================================
// Custom Jest Matchers
// =============================================================================

declare global {
  namespace jest {
    interface Matchers<R> {
      toMatchSanitizedSnapshot(config?: SnapshotConfig): R;
      toContainElements(patterns: (string | RegExp)[]): R;
    }
  }
}

expect.extend({
  toMatchSanitizedSnapshot(
    received: Element | null,
    config: SnapshotConfig = {}
  ) {
    const snapshot = createSnapshot(received, { ...config, sanitize: true });

    // Use Jest's snapshot matching
    try {
      expect(snapshot).toMatchSnapshot(config.name);
      return {
        pass: true,
        message: () => 'Snapshot matches',
      };
    } catch {
      return {
        pass: false,
        message: () => 'Snapshot does not match',
      };
    }
  },

  toContainElements(
    received: Element | null,
    patterns: (string | RegExp)[]
  ) {
    const pass = snapshotContains(received, patterns);
    const snapshot = createSnapshot(received, { sanitize: false });

    if (pass) {
      return {
        pass: true,
        message: () =>
          `Expected snapshot not to contain elements: ${patterns.join(', ')}`,
      };
    }

    return {
      pass: false,
      message: () => {
        const missing = patterns.filter((p) => {
          if (typeof p === 'string') return !snapshot.includes(p);
          return !p.test(snapshot);
        });
        return `Expected snapshot to contain: ${missing.join(', ')}\nActual snapshot:\n${snapshot}`;
      },
    };
  },
});

// =============================================================================
// Export
// =============================================================================

export default {
  sanitizeString,
  sanitizeObject,
  sanitizeSnapshot,
  createSnapshot,
  createComponentSnapshot,
  expectSnapshotMatch,
  expectRenderSnapshotMatch,
  expectInlineSnapshot,
  getSnapshotDiff,
  snapshotContains,
  expectSnapshotContains,
  formatHtml,
  createStateSnapshot,
  expectStateSnapshot,
  createPropsSnapshot,
  expectPropsSnapshot,
};
