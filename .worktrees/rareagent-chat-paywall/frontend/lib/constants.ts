/**
 * @fileoverview Application Constants
 *
 * Centralized configuration and constants for the JiraFlow frontend.
 * This module provides type-safe access to application-wide values.
 *
 * NOTE: API configuration is now centralized in lib/config.ts
 * These exports are maintained for backward compatibility.
 *
 * @module lib/constants
 */

import { apiConfig } from './config';

// ============================================================================
// API Configuration (re-exported from config.ts for backward compatibility)
// ============================================================================

/** Base URL for API requests */
export const API_BASE_URL = apiConfig.basePath;

/** Default timeout for API requests in milliseconds */
export const API_TIMEOUT = apiConfig.timeout;

/** Maximum retry attempts for transient failures */
export const MAX_API_RETRIES = apiConfig.maxRetries;

/** Base delay for exponential backoff in milliseconds */
export const RETRY_BASE_DELAY = apiConfig.retryBaseDelay;

/** HTTP status codes that are safe to retry */
export const RETRYABLE_STATUS_CODES = apiConfig.retryableStatusCodes;

// ============================================================================
// UI Configuration
// ============================================================================

/** Delay before redirect after successful registration (ms) */
export const REGISTRATION_REDIRECT_DELAY = 3000;

/** Default redirect path after authentication */
export const DEFAULT_REDIRECT_PATH = '/dashboard';

/** Animation durations (ms) */
export const ANIMATION_DURATIONS = {
  fast: 150,
  normal: 300,
  slow: 500,
} as const;

// ============================================================================
// Validation Rules
// ============================================================================

/** Password validation requirements */
export const PASSWORD_REQUIREMENTS = {
  minLength: 12,
  patterns: {
    uppercase: /[A-Z]/,
    lowercase: /[a-z]/,
    number: /[0-9]/,
  },
  messages: {
    minLength: 'Password must be at least 12 characters',
    uppercase: 'Password must contain at least one uppercase letter',
    lowercase: 'Password must contain at least one lowercase letter',
    number: 'Password must contain at least one number',
  },
} as const;

/** Name field validation */
export const NAME_REQUIREMENTS = {
  minLength: 2,
  messages: {
    minLength: 'Name must be at least 2 characters',
  },
} as const;

/** Organization name validation */
export const ORG_NAME_REQUIREMENTS = {
  minLength: 2,
  messages: {
    minLength: 'Organization name must be at least 2 characters',
  },
} as const;

// ============================================================================
// Team Size Options
// ============================================================================

export interface TeamSizeOption {
  value: string;
  label: string;
}

/** Available team size options for registration */
export const TEAM_SIZES: readonly TeamSizeOption[] = [
  { value: '1-5', label: '1-5 people' },
  { value: '6-20', label: '6-20 people' },
  { value: '21-50', label: '21-50 people' },
  { value: '51-200', label: '51-200 people' },
  { value: '201-500', label: '201-500 people' },
  { value: '500+', label: '500+ people' },
] as const;

// ============================================================================
// Subscription Status Configuration
// ============================================================================

export type SubscriptionStatus = 'active' | 'trialing' | 'canceled' | 'past_due' | 'incomplete';

export type BadgeVariant = 'success' | 'warning' | 'destructive' | 'secondary';

/** Mapping of subscription status to badge variant */
export const SUBSCRIPTION_STATUS_COLORS: Record<SubscriptionStatus, BadgeVariant> = {
  active: 'success',
  trialing: 'success',
  canceled: 'destructive',
  past_due: 'warning',
  incomplete: 'warning',
} as const;

// ============================================================================
// Plan Features Configuration
// ============================================================================

/** Features included in each plan */
export const PLAN_FEATURES: Record<string, readonly string[]> = {
  Free: [
    '100 tickets/month',
    '1 team member',
    '1 repository',
    'Basic AI triage',
  ],
  Starter: [
    '1,000 tickets/month',
    '5 team members',
    '5 repositories',
    'Email support',
  ],
  Team: [
    '10,000 tickets/month',
    '25 team members',
    '25 repositories',
    'Priority chat support',
    'SSO/SAML',
  ],
  Enterprise: [
    'Unlimited tickets',
    'Unlimited members',
    'Unlimited repositories',
    '24/7 phone support',
    'Custom integrations',
  ],
} as const;

// ============================================================================
// Registration Steps
// ============================================================================

export interface RegistrationStep {
  number: number;
  title: string;
}

/** Registration wizard steps */
export const REGISTRATION_STEPS: readonly RegistrationStep[] = [
  { number: 1, title: 'Account' },
  { number: 2, title: 'Organization' },
  { number: 3, title: 'Complete' },
] as const;

// ============================================================================
// Error Messages
// ============================================================================

/** Default error messages for common scenarios */
export const ERROR_MESSAGES = {
  generic: 'An unexpected error occurred',
  network: 'Network request failed',
  timeout: 'Request timed out',
  cancelled: 'Request was cancelled',
  registration: 'An error occurred during registration',
  login: 'Login failed',
  subscription: {
    cancel: 'Failed to cancel subscription',
    resume: 'Failed to resume subscription',
    portal: 'Failed to open billing portal',
  },
} as const;

/** Success messages for common scenarios */
export const SUCCESS_MESSAGES = {
  registration: {
    title: 'Account created!',
    description: 'Please check your email to verify your account.',
  },
  subscription: {
    cancel: {
      title: 'Subscription canceled',
      description: 'Your subscription will remain active until the end of the billing period.',
    },
    resume: {
      title: 'Subscription resumed',
      description: 'Your subscription has been reactivated.',
    },
  },
} as const;

// ============================================================================
// SSO Providers
// ============================================================================

export interface SSOProvider {
  id: string;
  name: string;
  bgColor: string;
  textColor: string;
}

/** Supported SSO provider configuration (without icons - those are in the component) */
export const SSO_PROVIDERS: readonly SSOProvider[] = [
  {
    id: 'google',
    name: 'Google',
    bgColor: 'bg-white hover:bg-gray-50',
    textColor: 'text-gray-900',
  },
  {
    id: 'azure-ad',
    name: 'Microsoft',
    bgColor: 'bg-[#2F2F2F] hover:bg-[#3F3F3F]',
    textColor: 'text-white',
  },
] as const;
