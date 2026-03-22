/**
 * @fileoverview SSO Providers Configuration
 *
 * Centralized configuration for SSO providers. This makes it easy to
 * add, remove, or modify providers without changing component code.
 *
 * @module lib/auth/providers-config
 *
 * @example
 * // In a component
 * import { getEnabledSSOProviders } from '@/lib/auth/providers-config';
 *
 * function SSOButtons() {
 *   const providers = getEnabledSSOProviders();
 *   return providers.map(p => <Button onClick={() => signIn(p.id)}>{p.name}</Button>);
 * }
 */

import { isFeatureEnabled } from '../feature-flags';

/**
 * SSO provider display configuration
 */
export interface SSOProviderDisplay {
  /** Provider ID matching NextAuth provider */
  id: string;
  /** Display name */
  name: string;
  /** Tailwind classes for background */
  bgColor: string;
  /** Tailwind classes for text */
  textColor: string;
  /** SVG icon component or path */
  iconPath?: string;
  /** Whether provider requires feature flag */
  featureFlag?: string;
  /** Environment variable that must be set for provider to be enabled */
  requiredEnvVar?: string;
}

/**
 * Google provider icon SVG paths
 */
export const GOOGLE_ICON_PATHS = [
  { fill: '#4285F4', d: 'M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z' },
  { fill: '#34A853', d: 'M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z' },
  { fill: '#FBBC05', d: 'M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z' },
  { fill: '#EA4335', d: 'M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z' },
];

/**
 * Microsoft provider icon SVG paths
 */
export const MICROSOFT_ICON_PATHS = [
  { fill: '#f25022', d: 'M1 1h10v10H1z' },
  { fill: '#00a4ef', d: 'M1 13h10v10H1z' },
  { fill: '#7fba00', d: 'M13 1h10v10H13z' },
  { fill: '#ffb900', d: 'M13 13h10v10H13z' },
];

/**
 * All available SSO providers
 *
 * To add a new provider:
 * 1. Add configuration here
 * 2. Add NextAuth provider in lib/auth.ts
 * 3. Optionally add a feature flag
 */
const ALL_SSO_PROVIDERS: SSOProviderDisplay[] = [
  {
    id: 'google',
    name: 'Google',
    bgColor: 'bg-white hover:bg-gray-50',
    textColor: 'text-gray-900',
    requiredEnvVar: 'NEXT_PUBLIC_GOOGLE_ENABLED',
  },
  {
    id: 'azure-ad',
    name: 'Microsoft',
    bgColor: 'bg-[#2F2F2F] hover:bg-[#3F3F3F]',
    textColor: 'text-white',
    requiredEnvVar: 'NEXT_PUBLIC_MICROSOFT_ENABLED',
  },
  {
    id: 'okta',
    name: 'Okta',
    bgColor: 'bg-[#007DC1] hover:bg-[#006BA1]',
    textColor: 'text-white',
    featureFlag: 'sso-okta',
    requiredEnvVar: 'NEXT_PUBLIC_OKTA_ENABLED',
  },
];

/**
 * Check if a provider is enabled
 */
function isProviderEnabled(provider: SSOProviderDisplay): boolean {
  // Check feature flag if required
  if (provider.featureFlag && !isFeatureEnabled(provider.featureFlag as any)) {
    return false;
  }

  // In development, show all providers for testing
  if (process.env.NODE_ENV === 'development') {
    // Still respect feature flags, but ignore env vars
    return true;
  }

  // Check if required env var is set
  if (provider.requiredEnvVar) {
    const envValue = process.env[provider.requiredEnvVar];
    return envValue === 'true' || envValue === '1';
  }

  return true;
}

/**
 * Get list of enabled SSO providers
 *
 * Filters providers based on:
 * - Feature flags
 * - Environment configuration
 * - Required environment variables
 *
 * @returns Array of enabled provider configurations
 *
 * @example
 * const providers = getEnabledSSOProviders();
 * // Returns only providers that are properly configured
 */
export function getEnabledSSOProviders(): SSOProviderDisplay[] {
  return ALL_SSO_PROVIDERS.filter(isProviderEnabled);
}

/**
 * Get provider configuration by ID
 *
 * @param id - Provider ID
 * @returns Provider configuration or undefined if not found
 */
export function getProviderById(id: string): SSOProviderDisplay | undefined {
  return ALL_SSO_PROVIDERS.find((p) => p.id === id);
}

/**
 * Check if any SSO providers are available
 */
export function hasSSOProviders(): boolean {
  return getEnabledSSOProviders().length > 0;
}
