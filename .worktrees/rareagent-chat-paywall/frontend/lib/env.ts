/**
 * @fileoverview Environment Variable Validation
 *
 * Validates required environment variables at build/startup time.
 * Fails fast if critical configuration is missing.
 *
 * @module lib/env
 */

import { z } from 'zod';

/**
 * Server-side environment variables (not exposed to client)
 */
const serverEnvSchema = z.object({
  // NextAuth Configuration
  NEXTAUTH_URL: z.string().url().optional(),
  NEXTAUTH_SECRET: z.string().min(32, 'NEXTAUTH_SECRET must be at least 32 characters'),

  // Backend API
  BACKEND_URL: z.string().url().optional().default('http://localhost:8000'),

  // OAuth Providers (optional - app works without SSO)
  GOOGLE_CLIENT_ID: z.string().optional(),
  GOOGLE_CLIENT_SECRET: z.string().optional(),
  MICROSOFT_CLIENT_ID: z.string().optional(),
  MICROSOFT_CLIENT_SECRET: z.string().optional(),

  // Node environment
  NODE_ENV: z.enum(['development', 'production', 'test']).default('development'),
});

/**
 * Client-side environment variables (prefixed with NEXT_PUBLIC_)
 */
const clientEnvSchema = z.object({
  NEXT_PUBLIC_APP_URL: z.string().url().optional().default('http://localhost:3000'),
  NEXT_PUBLIC_APP_NAME: z.string().optional().default('JiraFlow'),
  NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY: z.string().optional(),
  NEXT_PUBLIC_ENVIRONMENT: z.enum(['development', 'staging', 'production']).optional(),
  NEXT_PUBLIC_GOOGLE_ENABLED: z.string().optional(),
  NEXT_PUBLIC_MICROSOFT_ENABLED: z.string().optional(),
});

/**
 * Validation result type
 */
export type ServerEnv = z.infer<typeof serverEnvSchema>;
export type ClientEnv = z.infer<typeof clientEnvSchema>;

/**
 * Validated server environment variables
 * @throws {Error} If validation fails in production
 */
function validateServerEnv(): ServerEnv {
  // In development, provide warnings instead of failing
  const isDev = process.env.NODE_ENV === 'development';

  try {
    return serverEnvSchema.parse(process.env);
  } catch (error) {
    if (error instanceof z.ZodError) {
      const issues = error.issues.map((issue) => {
        return `  - ${issue.path.join('.')}: ${issue.message}`;
      });

      const message = `Environment validation failed:\n${issues.join('\n')}`;

      if (isDev) {
        console.warn(`\n⚠️  ${message}\n`);
        // Return partial env in development
        return serverEnvSchema.partial().parse(process.env) as ServerEnv;
      }

      throw new Error(message);
    }
    throw error;
  }
}

/**
 * Validated client environment variables
 */
function validateClientEnv(): ClientEnv {
  try {
    return clientEnvSchema.parse({
      NEXT_PUBLIC_APP_URL: process.env.NEXT_PUBLIC_APP_URL,
      NEXT_PUBLIC_APP_NAME: process.env.NEXT_PUBLIC_APP_NAME,
      NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY: process.env.NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY,
      NEXT_PUBLIC_ENVIRONMENT: process.env.NEXT_PUBLIC_ENVIRONMENT,
      NEXT_PUBLIC_GOOGLE_ENABLED: process.env.NEXT_PUBLIC_GOOGLE_ENABLED,
      NEXT_PUBLIC_MICROSOFT_ENABLED: process.env.NEXT_PUBLIC_MICROSOFT_ENABLED,
    });
  } catch (error) {
    if (error instanceof z.ZodError) {
      console.warn('Client environment validation warnings:', error.issues);
    }
    return clientEnvSchema.partial().parse({}) as ClientEnv;
  }
}

/**
 * Validated server environment
 * Only use this in server-side code (API routes, getServerSideProps, etc.)
 */
export const serverEnv = validateServerEnv();

/**
 * Validated client environment
 * Safe to use in client-side code
 */
export const clientEnv = validateClientEnv();

/**
 * Check if OAuth provider is configured
 */
export function isOAuthProviderConfigured(provider: 'google' | 'microsoft'): boolean {
  switch (provider) {
    case 'google':
      return !!(serverEnv.GOOGLE_CLIENT_ID && serverEnv.GOOGLE_CLIENT_SECRET);
    case 'microsoft':
      return !!(serverEnv.MICROSOFT_CLIENT_ID && serverEnv.MICROSOFT_CLIENT_SECRET);
    default:
      return false;
  }
}

/**
 * Get required environment variable or throw
 * Use this for critical configuration that must exist
 *
 * @param key - Environment variable name
 * @param fallback - Optional fallback for development
 * @throws {Error} If variable is missing in production
 */
export function requireEnv(key: string, fallback?: string): string {
  const value = process.env[key] || fallback;

  if (!value) {
    if (process.env.NODE_ENV === 'production') {
      throw new Error(`Required environment variable ${key} is not set`);
    }
    console.warn(`Warning: Environment variable ${key} is not set`);
    return '';
  }

  return value;
}
