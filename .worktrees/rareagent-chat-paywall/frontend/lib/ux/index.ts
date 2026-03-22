/**
 * @fileoverview UX Module
 *
 * Frontend module for JiraFlow UX features:
 * - User Preferences: Theme, notifications, editor settings
 * - Notifications: In-app notifications with actions
 * - Help System: Contextual help and documentation
 * - Accessibility: Screen reader, color schemes, localization
 * - Keyboard Shortcuts: Customizable shortcuts
 * - Onboarding: Step-by-step user onboarding
 * - Feature Tours: Interactive feature tours
 *
 * @module lib/ux
 *
 * @example
 * // Import types
 * import type {
 *   UserPreferences,
 *   Notification,
 *   HelpArticle,
 *   AccessibilitySettings,
 * } from '@/lib/ux';
 *
 * // Import API client
 * import { uxApi } from '@/lib/ux';
 *
 * // Import hooks
 * import {
 *   usePreferences,
 *   useNotifications,
 *   useContextualHelp,
 *   useAccessibilitySettings,
 *   useOnboardingProgress,
 * } from '@/lib/ux';
 */

// Types
export type {
  // Preferences
  Theme,
  NotificationPreference,
  EditorPreferences,
  UserPreferences,
  PreferencesUpdate,
  // Notifications
  NotificationType,
  NotificationPriority,
  NotificationChannel,
  NotificationAction,
  Notification,
  NotificationFilters,
  NotificationStats,
  // Help
  HelpTopic,
  HelpArticle,
  ContextualHelp,
  HelpSearchResult,
  // Accessibility
  AccessibilityLevel,
  ColorScheme,
  AccessibilitySettings,
  Locale,
  // Keyboard Shortcuts
  KeyboardShortcut,
  ShortcutCategory,
  // Onboarding
  OnboardingStepStatus,
  OnboardingStep,
  OnboardingProgress,
  // Feature Tours
  TourStep,
  FeatureTour,
  TourProgress,
  // API Responses
  PreferencesResponse,
  NotificationsResponse,
  HelpResponse,
  AccessibilityResponse,
  OnboardingResponse,
} from './types';

// API Client
export { uxApi, default as uxApiClient } from './api';

// React Hooks
export {
  // Query Keys
  uxKeys,
  // Preferences
  usePreferences,
  useUpdatePreferences,
  useResetPreferences,
  // Notifications
  useNotifications,
  useNotificationStats,
  useNotificationActions,
  // Help
  useHelpSearch,
  useHelpByTopic,
  useHelpArticle,
  useContextualHelp,
  useHelpActions,
  // Accessibility
  useAccessibilitySettings,
  useUpdateAccessibilitySettings,
  useLocales,
  useCurrentLocale,
  useSetLocale,
  // Keyboard Shortcuts
  useKeyboardShortcuts,
  useUpdateShortcut,
  useResetShortcuts,
  // Onboarding
  useOnboardingProgress,
  useOnboardingActions,
  // Feature Tours
  useFeatureTours,
  useTourProgress,
  useTourActions,
  // Composite Hooks
  useUXInitialization,
  useNotificationCenter,
} from './hooks';

// Optimistic UI Helpers
export {
  useOptimisticUpdate,
  useOptimisticList,
  useOptimisticToggle,
  createTempId,
  isTempId,
  replaceTempId,
  mergeOptimisticData,
  type OptimisticState,
  type OptimisticUpdateOptions,
  type OptimisticListOptions,
  type OptimisticToggleOptions,
} from './optimistic';
