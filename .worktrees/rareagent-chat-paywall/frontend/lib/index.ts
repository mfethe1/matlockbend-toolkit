/**
 * @fileoverview Library Barrel Export
 *
 * Re-exports all library modules for convenient imports.
 * Import from '@/lib' instead of individual files.
 *
 * @module lib
 *
 * @example
 * // Instead of:
 * import { cn, getErrorMessage } from '@/lib/utils';
 * import { loginSchema } from '@/lib/validation';
 * import { authApi } from '@/lib/api';
 *
 * // You can use:
 * import { cn, getErrorMessage, loginSchema, authApi } from '@/lib';
 */

// Utility functions
export {
  cn,
  formatCurrency,
  formatDate,
  formatNumber,
  formatDisplayDate,
  getErrorMessage,
  getSafeRedirectUrl,
} from './utils';

// Validation schemas and types
export {
  passwordSchema,
  loginPasswordSchema,
  emailSchema,
  fullNameSchema,
  organizationNameSchema,
  registrationStep1Schema,
  registrationStep2Schema,
  registerSchema,
  loginSchema,
  forgotPasswordSchema,
  resetPasswordSchema,
  type RegistrationStep1Data,
  type RegistrationStep2Data,
  type RegisterFormData,
  type LoginFormData,
  type ForgotPasswordFormData,
  type ResetPasswordFormData,
} from './validation';

// Constants
export {
  API_BASE_URL,
  API_TIMEOUT,
  MAX_API_RETRIES,
  RETRY_BASE_DELAY,
  RETRYABLE_STATUS_CODES,
  REGISTRATION_REDIRECT_DELAY,
  DEFAULT_REDIRECT_PATH,
  ANIMATION_DURATIONS,
  PASSWORD_REQUIREMENTS,
  NAME_REQUIREMENTS,
  ORG_NAME_REQUIREMENTS,
  TEAM_SIZES,
  SUBSCRIPTION_STATUS_COLORS,
  PLAN_FEATURES,
  REGISTRATION_STEPS,
  ERROR_MESSAGES,
  SUCCESS_MESSAGES,
  SSO_PROVIDERS,
  type TeamSizeOption,
  type SubscriptionStatus,
  type BadgeVariant,
  type RegistrationStep,
  type SSOProvider,
} from './constants';

// Hooks
export * from './hooks';

// Feature Flags
export {
  isFeatureEnabled,
  useFeatureFlag,
  getEnabledFeatures,
  FEATURE_FLAGS,
  type FeatureFlagKey,
  type FeatureFlag,
  type FlagContext,
} from './feature-flags';

// Payment Providers
export * from './payments';

// Auth (re-exports)
export * from './auth';

// Security utilities
export * from './security';

// Reliability utilities
export * from './reliability';

// Observability utilities
export * from './observability';

// Accessibility utilities
export * from './a11y';

// Deprecation utilities
export {
  warnDeprecation,
  useDeprecationWarning,
  deprecate,
  deprecated,
  createDeprecationRegistry,
  getDeprecationUsage,
  clearDeprecationWarnings,
  clearDeprecationUsage,
  DEPRECATIONS,
  type DeprecationConfig,
  type DeprecationOptions,
} from './deprecation';

// Migration utilities
export {
  createMigrationRunner,
  createVersionedStorage,
  composeMigrations,
  addField,
  renameField,
  removeField,
  transformField,
  MigrationError,
  type Migration,
  type MigrationResult,
  type MigrationOptions,
} from './migrations';

// API client and types
export {
  ApiError,
  NetworkError,
  TimeoutError,
  CancelledError,
  ValidationError,
  validatedRequest,
  createApiClient,
  authApi,
  billingApi,
  organizationsApi,
  type RegisterInput,
  type LoginInput,
  type AuthResponse,
  type User,
  type Organization,
  type OrganizationMember,
  type Plan,
  type Subscription,
  type UsageStats,
  type Invoice,
} from './api';
