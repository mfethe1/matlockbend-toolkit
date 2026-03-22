/**
 * @fileoverview Unified Configuration System
 *
 * Single source of truth for all application configuration.
 * Handles both server-side and client-side environments correctly.
 *
 * Architecture:
 * - Server-side: Direct access to BACKEND_URL for NextAuth callbacks
 * - Client-side: Uses Next.js proxy (/api/v1/* -> BACKEND_URL/api/v1/*)
 *
 * @module lib/config
 */

import { z } from 'zod';

// =============================================================================
// Environment Schemas
// =============================================================================

/**
 * Server-side environment variables (not exposed to browser)
 */
const serverEnvSchema = z.object({
  NODE_ENV: z.enum(['development', 'production', 'test']).default('development'),

  // Backend API (server-side only - used by NextAuth)
  BACKEND_URL: z.string().url().default('http://localhost:8000'),

  // NextAuth Configuration
  NEXTAUTH_URL: z.string().url().optional(),
  NEXTAUTH_SECRET: z.string().min(32).optional(),

  // OAuth Providers
  GOOGLE_CLIENT_ID: z.string().optional(),
  GOOGLE_CLIENT_SECRET: z.string().optional(),
  MICROSOFT_CLIENT_ID: z.string().optional(),
  MICROSOFT_CLIENT_SECRET: z.string().optional(),
});

/**
 * Client-side environment variables (exposed to browser via NEXT_PUBLIC_)
 */
const clientEnvSchema = z.object({
  NEXT_PUBLIC_APP_URL: z.string().url().default('http://localhost:3000'),
  NEXT_PUBLIC_APP_NAME: z.string().default('JiraFlow'),
  NEXT_PUBLIC_API_BASE_PATH: z.string().default('/api/v1'),
  NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY: z.string().optional(),
  NEXT_PUBLIC_ENVIRONMENT: z.enum(['development', 'staging', 'production']).default('development'),
  NEXT_PUBLIC_GOOGLE_ENABLED: z.coerce.boolean().default(false),
  NEXT_PUBLIC_MICROSOFT_ENABLED: z.coerce.boolean().default(false),
});

// =============================================================================
// Type Exports
// =============================================================================

export type ServerEnv = z.infer<typeof serverEnvSchema>;
export type ClientEnv = z.infer<typeof clientEnvSchema>;

// =============================================================================
// Validation Functions
// =============================================================================

/**
 * Safely parse server environment with fallbacks for development
 */
function parseServerEnv(): ServerEnv {
  const isDev = process.env.NODE_ENV !== 'production';

  const result = serverEnvSchema.safeParse({
    NODE_ENV: process.env.NODE_ENV,
    BACKEND_URL: process.env.BACKEND_URL,
    NEXTAUTH_URL: process.env.NEXTAUTH_URL,
    NEXTAUTH_SECRET: process.env.NEXTAUTH_SECRET,
    GOOGLE_CLIENT_ID: process.env.GOOGLE_CLIENT_ID,
    GOOGLE_CLIENT_SECRET: process.env.GOOGLE_CLIENT_SECRET,
    MICROSOFT_CLIENT_ID: process.env.MICROSOFT_CLIENT_ID,
    MICROSOFT_CLIENT_SECRET: process.env.MICROSOFT_CLIENT_SECRET,
  });

  if (!result.success) {
    const issues = result.error.issues.map(i => `  - ${i.path.join('.')}: ${i.message}`);
    const message = `Server environment validation failed:\n${issues.join('\n')}`;

    if (isDev) {
      console.warn(`\n[config] ${message}\n`);
      // Return defaults in development
      return serverEnvSchema.parse({});
    }

    throw new Error(message);
  }

  return result.data;
}

/**
 * Safely parse client environment with fallbacks
 */
function parseClientEnv(): ClientEnv {
  const result = clientEnvSchema.safeParse({
    NEXT_PUBLIC_APP_URL: process.env.NEXT_PUBLIC_APP_URL,
    NEXT_PUBLIC_APP_NAME: process.env.NEXT_PUBLIC_APP_NAME,
    NEXT_PUBLIC_API_BASE_PATH: process.env.NEXT_PUBLIC_API_BASE_PATH,
    NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY: process.env.NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY,
    NEXT_PUBLIC_ENVIRONMENT: process.env.NEXT_PUBLIC_ENVIRONMENT,
    NEXT_PUBLIC_GOOGLE_ENABLED: process.env.NEXT_PUBLIC_GOOGLE_ENABLED,
    NEXT_PUBLIC_MICROSOFT_ENABLED: process.env.NEXT_PUBLIC_MICROSOFT_ENABLED,
  });

  if (!result.success) {
    console.warn('[config] Client environment validation warnings:', result.error.issues);
    return clientEnvSchema.parse({});
  }

  return result.data;
}

// =============================================================================
// Validated Environment Objects
// =============================================================================

/**
 * Server-side environment (only use in server components, API routes, etc.)
 */
export const serverEnv = parseServerEnv();

/**
 * Client-side environment (safe to use anywhere)
 */
export const clientEnv = parseClientEnv();

// =============================================================================
// Configuration Constants
// =============================================================================

/**
 * Application configuration
 */
export const config = {
  /**
   * Application name
   */
  appName: clientEnv.NEXT_PUBLIC_APP_NAME,

  /**
   * Application URL (frontend)
   */
  appUrl: clientEnv.NEXT_PUBLIC_APP_URL,

  /**
   * Current environment
   */
  environment: clientEnv.NEXT_PUBLIC_ENVIRONMENT,

  /**
   * Whether we're in development mode
   */
  isDev: serverEnv.NODE_ENV === 'development',

  /**
   * Whether we're in production mode
   */
  isProd: serverEnv.NODE_ENV === 'production',

  /**
   * Whether we're in test mode
   */
  isTest: serverEnv.NODE_ENV === 'test',
} as const;

/**
 * API configuration
 */
export const apiConfig = {
  /**
   * Base path for API requests (client-side)
   * This goes through Next.js proxy which rewrites to BACKEND_URL
   */
  basePath: clientEnv.NEXT_PUBLIC_API_BASE_PATH,

  /**
   * Backend URL (server-side only)
   * Used by NextAuth for direct backend communication
   */
  get backendUrl(): string {
    if (typeof window !== 'undefined') {
      console.warn('[config] backendUrl should only be accessed server-side');
      return '';
    }
    return serverEnv.BACKEND_URL;
  },

  /**
   * Full backend API URL (server-side only)
   * Used by NextAuth callbacks
   */
  get backendApiUrl(): string {
    return `${this.backendUrl}/api/v1`;
  },

  /**
   * Default request timeout in milliseconds
   */
  timeout: 30000,

  /**
   * Maximum retry attempts for transient failures
   */
  maxRetries: 3,

  /**
   * Base delay for exponential backoff (ms)
   */
  retryBaseDelay: 1000,

  /**
   * HTTP status codes that are safe to retry
   */
  retryableStatusCodes: [408, 429, 500, 502, 503, 504] as const,
} as const;

/**
 * Authentication configuration
 */
export const authConfig = {
  /**
   * Session configuration
   */
  session: {
    strategy: 'jwt' as const,
    maxAge: 30 * 24 * 60 * 60, // 30 days
  },

  /**
   * JWT configuration
   */
  jwt: {
    maxAge: 30 * 24 * 60 * 60, // 30 days
  },

  /**
   * OAuth providers configuration
   */
  providers: {
    google: {
      enabled: clientEnv.NEXT_PUBLIC_GOOGLE_ENABLED,
      clientId: serverEnv.GOOGLE_CLIENT_ID,
      clientSecret: serverEnv.GOOGLE_CLIENT_SECRET,
    },
    microsoft: {
      enabled: clientEnv.NEXT_PUBLIC_MICROSOFT_ENABLED,
      clientId: serverEnv.MICROSOFT_CLIENT_ID,
      clientSecret: serverEnv.MICROSOFT_CLIENT_SECRET,
    },
  },

  /**
   * Custom pages configuration
   */
  pages: {
    signIn: '/login',
    signOut: '/login',
    error: '/login',
    newUser: '/dashboard',
  },

  /**
   * Redirect configuration
   */
  redirects: {
    afterLogin: '/dashboard',
    afterLogout: '/login',
    afterRegister: '/dashboard',
  },
} as const;

/**
 * API routes configuration (centralized endpoint definitions)
 */
export const apiRoutes = {
  auth: {
    login: '/auth/login',
    register: '/auth/register',
    logout: '/auth/logout',
    refresh: '/auth/refresh',
    me: '/auth/me',
    forgotPassword: '/auth/password/reset/request',
    resetPassword: '/auth/password/reset/confirm',
    changePassword: '/auth/password/change',
    verifyEmail: '/auth/verify-email',
    sso: {
      init: '/auth/sso/init',
      callback: '/auth/sso/callback',
    },
    mfa: {
      setup: '/auth/mfa/setup',
      verify: '/auth/mfa/verify',
    },
  },
  billing: {
    plans: '/billing/plans',
    subscription: '/billing/subscription',
    usage: '/billing/usage',
    checkout: '/billing/checkout',
    portal: '/billing/portal',
    invoices: '/billing/invoices',
    cancel: '/billing/subscription/cancel',
    resume: '/billing/subscription/resume',
  },
  organizations: {
    current: '/organizations/current',
    members: '/organizations/current/members',
    member: (id: string) => `/organizations/current/members/${id}`,
  },
  tickets: {
    list: '/tickets',
    get: (id: string) => `/tickets/${id}`,
    dispatch: (id: string) => `/tickets/${id}/dispatch`,
  },
  triage: {
    analyze: '/triage/analyze',
  },
} as const;

// =============================================================================
// Helper Functions
// =============================================================================

/**
 * Check if an OAuth provider is properly configured
 */
export function isOAuthProviderConfigured(provider: 'google' | 'microsoft'): boolean {
  const config = authConfig.providers[provider];
  return !!(config.clientId && config.clientSecret);
}

/**
 * Get full API URL for an endpoint
 * @param endpoint - API endpoint (e.g., '/auth/login')
 * @returns Full URL using the API base path
 */
export function getApiUrl(endpoint: string): string {
  const basePath = apiConfig.basePath.replace(/\/$/, '');
  const cleanEndpoint = endpoint.startsWith('/') ? endpoint : `/${endpoint}`;
  return `${basePath}${cleanEndpoint}`;
}

/**
 * Get full backend API URL for server-side requests
 * @param endpoint - API endpoint (e.g., '/auth/login')
 * @returns Full backend URL
 */
export function getBackendApiUrl(endpoint: string): string {
  if (typeof window !== 'undefined') {
    throw new Error('getBackendApiUrl should only be called server-side');
  }
  const cleanEndpoint = endpoint.startsWith('/') ? endpoint : `/${endpoint}`;
  return `${apiConfig.backendApiUrl}${cleanEndpoint}`;
}
