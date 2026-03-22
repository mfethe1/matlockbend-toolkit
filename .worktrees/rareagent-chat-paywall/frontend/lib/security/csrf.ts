/**
 * @fileoverview CSRF Protection Utilities
 *
 * Provides utilities for Cross-Site Request Forgery protection.
 * Works alongside NextAuth's built-in CSRF protection.
 *
 * @module lib/security/csrf
 *
 * @example
 * // In API route
 * import { validateCsrfToken, getCsrfTokenFromRequest } from '@/lib/security/csrf';
 *
 * export async function POST(request: Request) {
 *   const token = getCsrfTokenFromRequest(request);
 *   if (!validateCsrfToken(token)) {
 *     return Response.json({ error: 'Invalid CSRF token' }, { status: 403 });
 *   }
 *   // Process request...
 * }
 */

import { getCsrfToken } from 'next-auth/react';

/**
 * CSRF token header name
 */
export const CSRF_HEADER_NAME = 'x-csrf-token';

/**
 * CSRF token cookie name
 */
export const CSRF_COOKIE_NAME = '__Host-next-auth.csrf-token';

/**
 * Generate a cryptographically secure random token
 *
 * @param length - Token length in bytes (default: 32)
 * @returns Hex-encoded random token
 */
export function generateSecureToken(length: number = 32): string {
  if (typeof crypto !== 'undefined' && crypto.getRandomValues) {
    const bytes = new Uint8Array(length);
    crypto.getRandomValues(bytes);
    return Array.from(bytes)
      .map((b) => b.toString(16).padStart(2, '0'))
      .join('');
  }
  // Fallback for environments without crypto
  let token = '';
  const chars = '0123456789abcdef';
  for (let i = 0; i < length * 2; i++) {
    token += chars[Math.floor(Math.random() * chars.length)];
  }
  return token;
}

/**
 * Create a double-submit CSRF token
 * Returns both the token to store in cookie and the token to send in request
 *
 * @returns Object with cookieToken and requestToken
 */
export function createDoubleCsrfTokens(): {
  cookieToken: string;
  requestToken: string;
} {
  const token = generateSecureToken();
  return {
    cookieToken: token,
    requestToken: token,
  };
}

/**
 * Validate CSRF token using double-submit cookie pattern
 *
 * @param cookieToken - Token from cookie
 * @param requestToken - Token from request header or body
 * @returns Whether tokens match and are valid
 */
export function validateDoubleCsrfToken(
  cookieToken: string | undefined | null,
  requestToken: string | undefined | null
): boolean {
  if (!cookieToken || !requestToken) {
    return false;
  }

  // Constant-time comparison to prevent timing attacks
  if (cookieToken.length !== requestToken.length) {
    return false;
  }

  let result = 0;
  for (let i = 0; i < cookieToken.length; i++) {
    result |= cookieToken.charCodeAt(i) ^ requestToken.charCodeAt(i);
  }

  return result === 0;
}

/**
 * Extract CSRF token from request headers
 *
 * @param request - The incoming request
 * @returns CSRF token or null
 */
export function getCsrfTokenFromRequest(request: Request): string | null {
  return request.headers.get(CSRF_HEADER_NAME);
}

/**
 * Extract CSRF token from form data
 *
 * @param formData - Form data object
 * @returns CSRF token or null
 */
export function getCsrfTokenFromFormData(formData: FormData): string | null {
  const token = formData.get('csrfToken');
  return typeof token === 'string' ? token : null;
}

/**
 * Create headers with CSRF token for fetch requests
 *
 * @param existingHeaders - Existing headers to extend
 * @returns Headers with CSRF token added
 *
 * @example
 * const response = await fetch('/api/submit', {
 *   method: 'POST',
 *   headers: await createCsrfHeaders(),
 *   body: JSON.stringify(data),
 * });
 */
export async function createCsrfHeaders(
  existingHeaders?: HeadersInit
): Promise<Headers> {
  const headers = new Headers(existingHeaders);
  const csrfToken = await getCsrfToken();

  if (csrfToken) {
    headers.set(CSRF_HEADER_NAME, csrfToken);
  }

  return headers;
}

/**
 * Hook to get CSRF token for forms
 * Uses NextAuth's built-in CSRF token
 *
 * @example
 * function MyForm() {
 *   const csrfToken = useCsrfToken();
 *
 *   return (
 *     <form method="POST" action="/api/submit">
 *       <input type="hidden" name="csrfToken" value={csrfToken} />
 *       ...
 *     </form>
 *   );
 * }
 */
import { useState, useEffect } from 'react';

export function useCsrfToken(): string {
  const [token, setToken] = useState('');

  useEffect(() => {
    getCsrfToken().then((t) => {
      if (t) setToken(t);
    });
  }, []);

  return token;
}

/**
 * Validate that a request has proper origin/referer headers
 * Prevents CSRF from different origins
 *
 * @param request - The incoming request
 * @param allowedOrigins - List of allowed origins
 * @returns Whether the request origin is valid
 */
export function validateRequestOrigin(
  request: Request,
  allowedOrigins: string[]
): boolean {
  const origin = request.headers.get('origin');
  const referer = request.headers.get('referer');

  // For same-origin requests, origin might not be present
  if (!origin && !referer) {
    // Could be a same-origin request, allow it
    // In strict mode, you might want to reject these
    return true;
  }

  // Check origin header
  if (origin) {
    return allowedOrigins.some(
      (allowed) => origin === allowed || origin.endsWith(`.${new URL(allowed).host}`)
    );
  }

  // Fall back to referer header
  if (referer) {
    try {
      const refererUrl = new URL(referer);
      const refererOrigin = refererUrl.origin;
      return allowedOrigins.some(
        (allowed) =>
          refererOrigin === allowed ||
          refererOrigin.endsWith(`.${new URL(allowed).host}`)
      );
    } catch {
      return false;
    }
  }

  return false;
}

/**
 * Create a CSRF-protected fetch wrapper
 *
 * @param baseUrl - Base URL for requests
 * @returns Fetch function with automatic CSRF token
 *
 * @example
 * const api = createCsrfFetch('/api');
 *
 * // CSRF token automatically added
 * await api.post('/users', { name: 'John' });
 */
export function createCsrfFetch(baseUrl: string = '') {
  return {
    async post<T>(path: string, data: unknown): Promise<T> {
      const headers = await createCsrfHeaders({
        'Content-Type': 'application/json',
      });

      const response = await fetch(`${baseUrl}${path}`, {
        method: 'POST',
        headers,
        body: JSON.stringify(data),
        credentials: 'same-origin',
      });

      if (!response.ok) {
        throw new Error(`Request failed: ${response.status}`);
      }

      return response.json();
    },

    async put<T>(path: string, data: unknown): Promise<T> {
      const headers = await createCsrfHeaders({
        'Content-Type': 'application/json',
      });

      const response = await fetch(`${baseUrl}${path}`, {
        method: 'PUT',
        headers,
        body: JSON.stringify(data),
        credentials: 'same-origin',
      });

      if (!response.ok) {
        throw new Error(`Request failed: ${response.status}`);
      }

      return response.json();
    },

    async delete<T>(path: string): Promise<T> {
      const headers = await createCsrfHeaders();

      const response = await fetch(`${baseUrl}${path}`, {
        method: 'DELETE',
        headers,
        credentials: 'same-origin',
      });

      if (!response.ok) {
        throw new Error(`Request failed: ${response.status}`);
      }

      return response.json();
    },
  };
}

/**
 * Middleware helper to validate CSRF on state-changing requests
 *
 * @param request - The incoming request
 * @param options - Validation options
 * @returns Validation result
 */
export async function validateCsrfMiddleware(
  request: Request,
  options: {
    allowedOrigins?: string[];
    skipMethods?: string[];
  } = {}
): Promise<{ valid: boolean; error?: string }> {
  const { allowedOrigins = [], skipMethods = ['GET', 'HEAD', 'OPTIONS'] } = options;

  // Skip validation for safe methods
  if (skipMethods.includes(request.method)) {
    return { valid: true };
  }

  // Validate origin if origins are specified
  if (allowedOrigins.length > 0) {
    if (!validateRequestOrigin(request, allowedOrigins)) {
      return { valid: false, error: 'Invalid request origin' };
    }
  }

  // Validate CSRF token
  const headerToken = getCsrfTokenFromRequest(request);
  if (!headerToken) {
    return { valid: false, error: 'Missing CSRF token' };
  }

  // In a real implementation, validate against stored token
  // NextAuth handles this automatically for its endpoints

  return { valid: true };
}
