/**
 * @fileoverview Feature Flags Infrastructure
 *
 * Provides a simple feature flag system for gradual rollout of features.
 * Supports environment-based flags, percentage rollouts, and user-based targeting.
 *
 * @module lib/feature-flags
 *
 * @example
 * // Check if a feature is enabled
 * if (isFeatureEnabled('new-billing-ui')) {
 *   return <NewBillingUI />;
 * }
 *
 * @example
 * // Use with React hook
 * const { isEnabled, isLoading } = useFeatureFlag('new-billing-ui');
 */

import { useCallback, useEffect, useState } from 'react';

/**
 * Feature flag configuration
 */
export interface FeatureFlag {
  /** Unique flag identifier */
  id: string;
  /** Human-readable description */
  description: string;
  /** Whether the flag is enabled by default */
  defaultValue: boolean;
  /** Optional percentage of users to enable (0-100) */
  percentage?: number;
  /** Optional list of user IDs to always enable for */
  enabledForUsers?: string[];
  /** Optional list of organization IDs to always enable for */
  enabledForOrgs?: string[];
  /** Environment overrides */
  environments?: {
    development?: boolean;
    staging?: boolean;
    production?: boolean;
  };
}

/**
 * Feature flag definitions
 *
 * Add new flags here as the application grows.
 * Each flag should have a clear description and default value.
 */
export const FEATURE_FLAGS: Record<string, FeatureFlag> = {
  'new-billing-ui': {
    id: 'new-billing-ui',
    description: 'Enable the redesigned billing interface',
    defaultValue: false,
    environments: {
      development: true,
      staging: true,
      production: false,
    },
  },
  'ai-triage-v2': {
    id: 'ai-triage-v2',
    description: 'Enable AI triage v2 with improved accuracy',
    defaultValue: false,
    percentage: 10, // 10% rollout
  },
  'dark-mode': {
    id: 'dark-mode',
    description: 'Enable dark mode toggle in settings',
    defaultValue: true,
  },
  'sso-okta': {
    id: 'sso-okta',
    description: 'Enable Okta SSO integration',
    defaultValue: false,
    environments: {
      development: true,
      staging: true,
      production: false,
    },
  },
  'advanced-analytics': {
    id: 'advanced-analytics',
    description: 'Enable advanced analytics dashboard',
    defaultValue: false,
  },
  'team-collaboration': {
    id: 'team-collaboration',
    description: 'Enable real-time team collaboration features',
    defaultValue: false,
    percentage: 25,
  },
} as const;

/**
 * Feature flag keys type for autocomplete
 */
export type FeatureFlagKey = keyof typeof FEATURE_FLAGS;

/**
 * Get current environment
 */
function getCurrentEnvironment(): 'development' | 'staging' | 'production' {
  if (process.env.NODE_ENV === 'development') {
    return 'development';
  }
  if (process.env.NEXT_PUBLIC_ENVIRONMENT === 'staging') {
    return 'staging';
  }
  return 'production';
}

/**
 * Generate a deterministic hash for percentage rollouts
 * Uses user ID to ensure consistent experience across sessions
 */
function hashUserId(userId: string, flagId: string): number {
  const combined = `${userId}:${flagId}`;
  let hash = 0;
  for (let i = 0; i < combined.length; i++) {
    const char = combined.charCodeAt(i);
    hash = ((hash << 5) - hash) + char;
    hash = hash & hash; // Convert to 32bit integer
  }
  return Math.abs(hash) % 100;
}

/**
 * Feature flag evaluation context
 */
export interface FlagContext {
  /** Current user ID */
  userId?: string;
  /** Current organization ID */
  organizationId?: string;
  /** Custom attributes for targeting */
  attributes?: Record<string, string | number | boolean>;
}

/**
 * Check if a feature flag is enabled
 *
 * @param flagKey - The flag identifier
 * @param context - Optional context for user/org targeting
 * @returns boolean indicating if the feature is enabled
 *
 * @example
 * // Simple check
 * if (isFeatureEnabled('new-billing-ui')) {
 *   // Show new UI
 * }
 *
 * @example
 * // With user context for percentage rollout
 * if (isFeatureEnabled('ai-triage-v2', { userId: 'user-123' })) {
 *   // User is in the rollout group
 * }
 */
export function isFeatureEnabled(
  flagKey: FeatureFlagKey,
  context?: FlagContext
): boolean {
  const flag = FEATURE_FLAGS[flagKey];

  if (!flag) {
    console.warn(`[FeatureFlags] Unknown flag: ${flagKey}`);
    return false;
  }

  // Check environment override
  const env = getCurrentEnvironment();
  if (flag.environments?.[env] !== undefined) {
    return flag.environments[env]!;
  }

  // Check user-specific enablement
  if (context?.userId && flag.enabledForUsers?.includes(context.userId)) {
    return true;
  }

  // Check organization-specific enablement
  if (context?.organizationId && flag.enabledForOrgs?.includes(context.organizationId)) {
    return true;
  }

  // Check percentage rollout
  if (flag.percentage !== undefined && context?.userId) {
    const userPercentile = hashUserId(context.userId, flag.id);
    return userPercentile < flag.percentage;
  }

  // Return default value
  return flag.defaultValue;
}

/**
 * React hook for feature flags
 *
 * @param flagKey - The flag identifier
 * @param context - Optional context for user/org targeting
 * @returns Object with isEnabled status and loading state
 *
 * @example
 * function BillingPage() {
 *   const { isEnabled, isLoading } = useFeatureFlag('new-billing-ui');
 *
 *   if (isLoading) return <Skeleton />;
 *   if (isEnabled) return <NewBillingUI />;
 *   return <LegacyBillingUI />;
 * }
 */
export function useFeatureFlag(
  flagKey: FeatureFlagKey,
  context?: FlagContext
): { isEnabled: boolean; isLoading: boolean } {
  const [isEnabled, setIsEnabled] = useState(false);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    // Simulate async check (useful for remote flag providers)
    setIsEnabled(isFeatureEnabled(flagKey, context));
    setIsLoading(false);
  }, [flagKey, context]);

  return { isEnabled, isLoading };
}

/**
 * Get all enabled features for debugging/analytics
 */
export function getEnabledFeatures(context?: FlagContext): FeatureFlagKey[] {
  return (Object.keys(FEATURE_FLAGS) as FeatureFlagKey[]).filter(
    (key) => isFeatureEnabled(key, context)
  );
}

/**
 * Feature flag provider props for React context (future enhancement)
 *
 * @deprecated Not yet implemented. Use useFeatureFlag hook directly.
 */
export interface FeatureFlagProviderProps {
  children: React.ReactNode;
  context?: FlagContext;
  /** Optional remote config URL for dynamic flags */
  remoteConfigUrl?: string;
}
