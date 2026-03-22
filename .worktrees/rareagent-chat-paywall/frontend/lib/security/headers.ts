/**
 * @fileoverview Security Headers Configuration
 *
 * Provides utilities for configuring security headers including
 * Content Security Policy (CSP), HSTS, and other protective headers.
 *
 * @module lib/security/headers
 *
 * @example
 * // In next.config.js
 * const { createSecurityHeaders } = require('./lib/security/headers');
 *
 * module.exports = {
 *   async headers() {
 *     return [
 *       {
 *         source: '/(.*)',
 *         headers: createSecurityHeaders(),
 *       },
 *     ];
 *   },
 * };
 */

/**
 * Content Security Policy directives
 */
export interface CspDirectives {
  'default-src'?: string[];
  'script-src'?: string[];
  'style-src'?: string[];
  'img-src'?: string[];
  'font-src'?: string[];
  'connect-src'?: string[];
  'frame-src'?: string[];
  'object-src'?: string[];
  'base-uri'?: string[];
  'form-action'?: string[];
  'frame-ancestors'?: string[];
  'media-src'?: string[];
  'worker-src'?: string[];
  'manifest-src'?: string[];
  'report-uri'?: string[];
  'report-to'?: string[];
  'upgrade-insecure-requests'?: boolean;
  'block-all-mixed-content'?: boolean;
}

/**
 * Security header configuration options
 */
export interface SecurityHeadersOptions {
  /** Content Security Policy directives */
  csp?: CspDirectives;
  /** Enable HSTS (HTTP Strict Transport Security) */
  hsts?: boolean | { maxAge?: number; includeSubDomains?: boolean; preload?: boolean };
  /** X-Frame-Options value */
  frameOptions?: 'DENY' | 'SAMEORIGIN' | false;
  /** X-Content-Type-Options */
  contentTypeOptions?: boolean;
  /** X-XSS-Protection (legacy) */
  xssProtection?: boolean;
  /** Referrer-Policy value */
  referrerPolicy?: string;
  /** Permissions-Policy directives */
  permissionsPolicy?: Record<string, string[]>;
  /** Cross-Origin-Embedder-Policy */
  coep?: 'require-corp' | 'credentialless' | false;
  /** Cross-Origin-Opener-Policy */
  coop?: 'same-origin' | 'same-origin-allow-popups' | 'unsafe-none' | false;
  /** Cross-Origin-Resource-Policy */
  corp?: 'same-site' | 'same-origin' | 'cross-origin' | false;
}

/**
 * Default CSP directives for a secure Next.js application
 */
export const DEFAULT_CSP_DIRECTIVES: CspDirectives = {
  'default-src': ["'self'"],
  'script-src': ["'self'", "'unsafe-inline'"], // unsafe-inline needed for Next.js
  'style-src': ["'self'", "'unsafe-inline'"], // unsafe-inline needed for styled-jsx
  'img-src': ["'self'", 'data:', 'https:'],
  'font-src': ["'self'"],
  'connect-src': ["'self'"],
  'frame-src': ["'none'"],
  'object-src': ["'none'"],
  'base-uri': ["'self'"],
  'form-action': ["'self'"],
  'frame-ancestors': ["'none'"],
  'upgrade-insecure-requests': true,
};

/**
 * CSP directives for applications using Stripe
 */
export const STRIPE_CSP_ADDITIONS: Partial<CspDirectives> = {
  'script-src': ['js.stripe.com'],
  'frame-src': ['js.stripe.com', 'hooks.stripe.com'],
  'connect-src': ['https://api.stripe.com'],
};

/**
 * CSP directives for applications using Google Analytics
 */
export const GOOGLE_ANALYTICS_CSP_ADDITIONS: Partial<CspDirectives> = {
  'script-src': ['www.googletagmanager.com', 'www.google-analytics.com'],
  'img-src': ['www.google-analytics.com', 'www.googletagmanager.com'],
  'connect-src': ['www.google-analytics.com', 'analytics.google.com'],
};

/**
 * Merge CSP directives, combining arrays
 */
export function mergeCspDirectives(
  base: CspDirectives,
  ...additions: Partial<CspDirectives>[]
): CspDirectives {
  const result = { ...base };

  for (const addition of additions) {
    for (const [key, value] of Object.entries(addition)) {
      const directive = key as keyof CspDirectives;

      if (Array.isArray(value)) {
        const existing = result[directive];
        if (Array.isArray(existing)) {
          (result as Record<string, string[]>)[directive] = Array.from(new Set([...existing, ...value]));
        } else {
          (result as Record<string, string[]>)[directive] = value;
        }
      } else {
        (result as Record<string, unknown>)[directive] = value;
      }
    }
  }

  return result;
}

/**
 * Build CSP header string from directives
 */
export function buildCspHeader(directives: CspDirectives): string {
  const parts: string[] = [];

  for (const [directive, value] of Object.entries(directives)) {
    if (value === true) {
      // Boolean directives like upgrade-insecure-requests
      parts.push(directive);
    } else if (Array.isArray(value) && value.length > 0) {
      parts.push(`${directive} ${value.join(' ')}`);
    }
  }

  return parts.join('; ');
}

/**
 * Build Permissions-Policy header string
 */
export function buildPermissionsPolicy(
  permissions: Record<string, string[]>
): string {
  return Object.entries(permissions)
    .map(([feature, allowlist]) => {
      if (allowlist.length === 0) {
        return `${feature}=()`;
      }
      return `${feature}=(${allowlist.join(' ')})`;
    })
    .join(', ');
}

/**
 * Default Permissions-Policy (restrictive)
 */
export const DEFAULT_PERMISSIONS_POLICY: Record<string, string[]> = {
  camera: [],
  microphone: [],
  geolocation: [],
  'interest-cohort': [], // Disable FLoC
  accelerometer: [],
  gyroscope: [],
  magnetometer: [],
  payment: [], // Enable for payment sites
  usb: [],
  'screen-wake-lock': [],
};

/**
 * Create security headers array for Next.js config
 *
 * @param options - Configuration options
 * @returns Array of header objects for Next.js
 *
 * @example
 * // next.config.js
 * module.exports = {
 *   async headers() {
 *     return [
 *       {
 *         source: '/(.*)',
 *         headers: createSecurityHeaders({
 *           csp: mergeCspDirectives(DEFAULT_CSP_DIRECTIVES, STRIPE_CSP_ADDITIONS),
 *         }),
 *       },
 *     ];
 *   },
 * };
 */
export function createSecurityHeaders(
  options: SecurityHeadersOptions = {}
): Array<{ key: string; value: string }> {
  const headers: Array<{ key: string; value: string }> = [];

  // Content-Security-Policy
  if (options.csp) {
    headers.push({
      key: 'Content-Security-Policy',
      value: buildCspHeader(options.csp),
    });
  }

  // HTTP Strict Transport Security
  if (options.hsts !== false) {
    const hstsConfig =
      typeof options.hsts === 'object'
        ? options.hsts
        : { maxAge: 31536000, includeSubDomains: true, preload: false };

    let hstsValue = `max-age=${hstsConfig.maxAge ?? 31536000}`;
    if (hstsConfig.includeSubDomains) {
      hstsValue += '; includeSubDomains';
    }
    if (hstsConfig.preload) {
      hstsValue += '; preload';
    }

    headers.push({
      key: 'Strict-Transport-Security',
      value: hstsValue,
    });
  }

  // X-Frame-Options
  if (options.frameOptions !== false) {
    headers.push({
      key: 'X-Frame-Options',
      value: options.frameOptions ?? 'DENY',
    });
  }

  // X-Content-Type-Options
  if (options.contentTypeOptions !== false) {
    headers.push({
      key: 'X-Content-Type-Options',
      value: 'nosniff',
    });
  }

  // X-XSS-Protection (legacy but still useful)
  if (options.xssProtection !== false) {
    headers.push({
      key: 'X-XSS-Protection',
      value: '1; mode=block',
    });
  }

  // Referrer-Policy
  headers.push({
    key: 'Referrer-Policy',
    value: options.referrerPolicy ?? 'strict-origin-when-cross-origin',
  });

  // Permissions-Policy
  if (options.permissionsPolicy) {
    headers.push({
      key: 'Permissions-Policy',
      value: buildPermissionsPolicy(options.permissionsPolicy),
    });
  }

  // Cross-Origin-Embedder-Policy
  if (options.coep) {
    headers.push({
      key: 'Cross-Origin-Embedder-Policy',
      value: options.coep,
    });
  }

  // Cross-Origin-Opener-Policy
  if (options.coop) {
    headers.push({
      key: 'Cross-Origin-Opener-Policy',
      value: options.coop,
    });
  }

  // Cross-Origin-Resource-Policy
  if (options.corp) {
    headers.push({
      key: 'Cross-Origin-Resource-Policy',
      value: options.corp,
    });
  }

  return headers;
}

/**
 * Create a complete set of security headers with sensible defaults
 *
 * @param additions - Additional CSP directives to merge
 * @returns Array of header objects
 */
export function createDefaultSecurityHeaders(
  additions?: Partial<CspDirectives>
): Array<{ key: string; value: string }> {
  const csp = additions
    ? mergeCspDirectives(DEFAULT_CSP_DIRECTIVES, additions)
    : DEFAULT_CSP_DIRECTIVES;

  return createSecurityHeaders({
    csp,
    hsts: { maxAge: 31536000, includeSubDomains: true },
    frameOptions: 'DENY',
    contentTypeOptions: true,
    xssProtection: true,
    referrerPolicy: 'strict-origin-when-cross-origin',
    permissionsPolicy: DEFAULT_PERMISSIONS_POLICY,
  });
}

/**
 * Generate a nonce for inline scripts (for stricter CSP)
 *
 * @returns Base64-encoded nonce
 */
export function generateCspNonce(): string {
  if (typeof crypto !== 'undefined' && crypto.getRandomValues) {
    const bytes = new Uint8Array(16);
    crypto.getRandomValues(bytes);
    return btoa(String.fromCharCode.apply(null, Array.from(bytes)));
  }
  // Fallback
  return btoa(Math.random().toString(36).substring(2));
}

/**
 * Create CSP header with nonce support
 *
 * @param directives - Base CSP directives
 * @param nonce - Nonce value to add to script-src
 * @returns CSP header string
 */
export function buildCspWithNonce(
  directives: CspDirectives,
  nonce: string
): string {
  const withNonce = { ...directives };

  if (withNonce['script-src']) {
    withNonce['script-src'] = [
      ...withNonce['script-src'].filter((s) => s !== "'unsafe-inline'"),
      `'nonce-${nonce}'`,
    ];
  }

  return buildCspHeader(withNonce);
}

/**
 * Validate CSP directives for common issues
 *
 * @param directives - CSP directives to validate
 * @returns Array of warnings
 */
export function validateCspDirectives(directives: CspDirectives): string[] {
  const warnings: string[] = [];

  // Check for unsafe-inline in script-src
  if (
    directives['script-src']?.includes("'unsafe-inline'") &&
    !directives['script-src']?.some((s) => s.startsWith("'nonce-"))
  ) {
    warnings.push(
      "script-src contains 'unsafe-inline' without nonce. Consider using nonces for stricter security."
    );
  }

  // Check for unsafe-eval
  if (directives['script-src']?.includes("'unsafe-eval'")) {
    warnings.push(
      "script-src contains 'unsafe-eval' which allows eval(). This is generally unsafe."
    );
  }

  // Check for wildcard
  if (directives['script-src']?.includes('*')) {
    warnings.push(
      "script-src contains '*' which allows scripts from any origin."
    );
  }

  // Check for missing default-src
  if (!directives['default-src']) {
    warnings.push(
      'Missing default-src directive. Consider adding a restrictive default.'
    );
  }

  // Check for object-src
  if (!directives['object-src']?.includes("'none'")) {
    warnings.push(
      "Consider setting object-src to 'none' to prevent plugin-based attacks."
    );
  }

  return warnings;
}
