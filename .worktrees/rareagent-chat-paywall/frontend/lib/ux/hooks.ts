/**
 * @fileoverview UX React Hooks
 *
 * React Query hooks for UX features with caching and real-time updates.
 *
 * @module lib/ux/hooks
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { uxApi } from './api';
import type {
  UserPreferences,
  PreferencesUpdate,
  Notification,
  NotificationFilters,
  NotificationStats,
  HelpArticle,
  HelpTopic,
  ContextualHelp,
  AccessibilitySettings,
  Locale,
  KeyboardShortcut,
  OnboardingProgress,
  FeatureTour,
  TourProgress,
} from './types';

// =============================================================================
// Query Keys
// =============================================================================

export const uxKeys = {
  all: ['ux'] as const,
  // Preferences
  preferences: () => [...uxKeys.all, 'preferences'] as const,
  // Notifications
  notifications: () => [...uxKeys.all, 'notifications'] as const,
  notificationsList: (filters?: NotificationFilters) =>
    [...uxKeys.notifications(), 'list', filters] as const,
  notificationStats: () => [...uxKeys.notifications(), 'stats'] as const,
  // Help
  help: () => [...uxKeys.all, 'help'] as const,
  helpSearch: (query: string) => [...uxKeys.help(), 'search', query] as const,
  helpTopic: (topic: HelpTopic) => [...uxKeys.help(), 'topic', topic] as const,
  helpArticle: (slug: string) => [...uxKeys.help(), 'article', slug] as const,
  contextualHelp: (context: string) => [...uxKeys.help(), 'contextual', context] as const,
  // Accessibility
  accessibility: () => [...uxKeys.all, 'accessibility'] as const,
  accessibilitySettings: () => [...uxKeys.accessibility(), 'settings'] as const,
  locales: () => [...uxKeys.accessibility(), 'locales'] as const,
  currentLocale: () => [...uxKeys.accessibility(), 'currentLocale'] as const,
  // Shortcuts
  shortcuts: () => [...uxKeys.all, 'shortcuts'] as const,
  // Onboarding
  onboarding: () => [...uxKeys.all, 'onboarding'] as const,
  onboardingProgress: () => [...uxKeys.onboarding(), 'progress'] as const,
  // Tours
  tours: () => [...uxKeys.all, 'tours'] as const,
  tourProgress: (tourId: string) => [...uxKeys.tours(), tourId, 'progress'] as const,
};

// =============================================================================
// Preferences Hooks
// =============================================================================

/**
 * Get user preferences
 */
export function usePreferences() {
  return useQuery({
    queryKey: uxKeys.preferences(),
    queryFn: uxApi.getPreferences,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

/**
 * Update user preferences
 */
export function useUpdatePreferences() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: PreferencesUpdate) => uxApi.updatePreferences(data),
    onSuccess: (preferences) => {
      queryClient.setQueryData(uxKeys.preferences(), preferences);
    },
  });
}

/**
 * Reset preferences to defaults
 */
export function useResetPreferences() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: uxApi.resetPreferences,
    onSuccess: (preferences) => {
      queryClient.setQueryData(uxKeys.preferences(), preferences);
    },
  });
}

// =============================================================================
// Notification Hooks
// =============================================================================

/**
 * Get notifications with filters and pagination
 */
export function useNotifications(
  filters?: NotificationFilters,
  page = 1,
  pageSize = 20
) {
  return useQuery({
    queryKey: uxKeys.notificationsList(filters),
    queryFn: () => uxApi.getNotifications(filters, page, pageSize),
    refetchInterval: 30000, // Refresh every 30 seconds
  });
}

/**
 * Get notification statistics
 */
export function useNotificationStats() {
  return useQuery({
    queryKey: uxKeys.notificationStats(),
    queryFn: uxApi.getNotificationStats,
    refetchInterval: 30000,
  });
}

/**
 * Notification actions (mark read, archive, delete)
 */
export function useNotificationActions() {
  const queryClient = useQueryClient();

  const markRead = useMutation({
    mutationFn: uxApi.markNotificationRead,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: uxKeys.notifications() });
    },
  });

  const markAllRead = useMutation({
    mutationFn: uxApi.markAllNotificationsRead,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: uxKeys.notifications() });
    },
  });

  const archive = useMutation({
    mutationFn: uxApi.archiveNotification,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: uxKeys.notifications() });
    },
  });

  const deleteNotification = useMutation({
    mutationFn: uxApi.deleteNotification,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: uxKeys.notifications() });
    },
  });

  return { markRead, markAllRead, archive, deleteNotification };
}

// =============================================================================
// Help Hooks
// =============================================================================

/**
 * Search help articles
 */
export function useHelpSearch(query: string) {
  const normalizedQuery = query.trim();

  return useQuery({
    queryKey: uxKeys.helpSearch(normalizedQuery),
    queryFn: () => uxApi.searchHelp(normalizedQuery),
    enabled: normalizedQuery.length >= 2,
    staleTime: 60000, // 1 minute
  });
}

/**
 * Get help articles by topic
 */
export function useHelpByTopic(topic: HelpTopic) {
  return useQuery({
    queryKey: uxKeys.helpTopic(topic),
    queryFn: () => uxApi.getHelpByTopic(topic),
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

/**
 * Get single help article
 */
export function useHelpArticle(slug: string) {
  return useQuery({
    queryKey: uxKeys.helpArticle(slug),
    queryFn: () => uxApi.getHelpArticle(slug),
    enabled: !!slug,
  });
}

/**
 * Get contextual help
 */
export function useContextualHelp(context: string) {
  return useQuery({
    queryKey: uxKeys.contextualHelp(context),
    queryFn: () => uxApi.getContextualHelp(context),
    enabled: !!context,
    staleTime: 5 * 60 * 1000,
  });
}

/**
 * Help article actions
 */
export function useHelpActions() {
  const queryClient = useQueryClient();

  const dismissContextualHelp = useMutation({
    mutationFn: uxApi.dismissContextualHelp,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: uxKeys.help() });
    },
  });

  const rateArticle = useMutation({
    mutationFn: ({ articleId, helpful }: { articleId: string; helpful: boolean }) =>
      uxApi.rateHelpArticle(articleId, helpful),
  });

  return { dismissContextualHelp, rateArticle };
}

// =============================================================================
// Accessibility Hooks
// =============================================================================

/**
 * Get accessibility settings
 */
export function useAccessibilitySettings() {
  return useQuery({
    queryKey: uxKeys.accessibilitySettings(),
    queryFn: uxApi.getAccessibilitySettings,
    staleTime: 5 * 60 * 1000,
  });
}

/**
 * Update accessibility settings
 */
export function useUpdateAccessibilitySettings() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (settings: Partial<AccessibilitySettings>) =>
      uxApi.updateAccessibilitySettings(settings),
    onSuccess: (settings) => {
      queryClient.setQueryData(uxKeys.accessibilitySettings(), settings);
    },
  });
}

/**
 * Get available locales
 */
export function useLocales() {
  return useQuery({
    queryKey: uxKeys.locales(),
    queryFn: uxApi.getLocales,
    staleTime: 24 * 60 * 60 * 1000, // 24 hours
  });
}

/**
 * Get current locale
 */
export function useCurrentLocale() {
  return useQuery({
    queryKey: uxKeys.currentLocale(),
    queryFn: uxApi.getCurrentLocale,
    staleTime: 5 * 60 * 1000,
  });
}

/**
 * Set locale
 */
export function useSetLocale() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (code: string) => uxApi.setLocale(code),
    onSuccess: (locale) => {
      queryClient.setQueryData(uxKeys.currentLocale(), locale);
    },
  });
}

// =============================================================================
// Keyboard Shortcut Hooks
// =============================================================================

/**
 * Get keyboard shortcuts
 */
export function useKeyboardShortcuts() {
  return useQuery({
    queryKey: uxKeys.shortcuts(),
    queryFn: uxApi.getKeyboardShortcuts,
    staleTime: 5 * 60 * 1000,
  });
}

/**
 * Update shortcut
 */
export function useUpdateShortcut() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({
      shortcutId,
      key,
      modifiers,
    }: {
      shortcutId: string;
      key: string;
      modifiers: string[];
    }) => uxApi.updateShortcut(shortcutId, { key, modifiers }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: uxKeys.shortcuts() });
    },
  });
}

/**
 * Reset shortcuts
 */
export function useResetShortcuts() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: uxApi.resetShortcuts,
    onSuccess: (shortcuts) => {
      queryClient.setQueryData(uxKeys.shortcuts(), shortcuts);
    },
  });
}

// =============================================================================
// Onboarding Hooks
// =============================================================================

/**
 * Get onboarding progress
 */
export function useOnboardingProgress() {
  return useQuery({
    queryKey: uxKeys.onboardingProgress(),
    queryFn: uxApi.getOnboardingProgress,
  });
}

/**
 * Onboarding actions
 */
export function useOnboardingActions() {
  const queryClient = useQueryClient();

  const completeStep = useMutation({
    mutationFn: uxApi.completeOnboardingStep,
    onSuccess: (progress) => {
      queryClient.setQueryData(uxKeys.onboardingProgress(), progress);
    },
  });

  const skipStep = useMutation({
    mutationFn: uxApi.skipOnboardingStep,
    onSuccess: (progress) => {
      queryClient.setQueryData(uxKeys.onboardingProgress(), progress);
    },
  });

  const dismissOnboarding = useMutation({
    mutationFn: uxApi.dismissOnboarding,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: uxKeys.onboarding() });
    },
  });

  return { completeStep, skipStep, dismissOnboarding };
}

// =============================================================================
// Feature Tour Hooks
// =============================================================================

/**
 * Get available feature tours
 */
export function useFeatureTours() {
  return useQuery({
    queryKey: uxKeys.tours(),
    queryFn: uxApi.getFeatureTours,
    staleTime: 5 * 60 * 1000,
  });
}

/**
 * Get tour progress
 */
export function useTourProgress(tourId: string) {
  return useQuery({
    queryKey: uxKeys.tourProgress(tourId),
    queryFn: () => uxApi.getTourProgress(tourId),
    enabled: !!tourId,
  });
}

/**
 * Tour actions
 */
export function useTourActions(tourId: string) {
  const queryClient = useQueryClient();

  const updateProgress = useMutation({
    mutationFn: (data: { currentStep: number; completed?: boolean }) =>
      uxApi.updateTourProgress(tourId, data),
    onSuccess: (progress) => {
      queryClient.setQueryData(uxKeys.tourProgress(tourId), progress);
    },
  });

  const dismiss = useMutation({
    mutationFn: () => uxApi.dismissTour(tourId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: uxKeys.tourProgress(tourId) });
    },
  });

  const reset = useMutation({
    mutationFn: () => uxApi.resetTour(tourId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: uxKeys.tourProgress(tourId) });
    },
  });

  return { updateProgress, dismiss, reset };
}

// =============================================================================
// Composite Hooks
// =============================================================================

/**
 * Combined UX state for app initialization
 */
export function useUXInitialization() {
  const preferences = usePreferences();
  const accessibilitySettings = useAccessibilitySettings();
  const currentLocale = useCurrentLocale();
  const onboardingProgress = useOnboardingProgress();

  const isLoading =
    preferences.isLoading ||
    accessibilitySettings.isLoading ||
    currentLocale.isLoading;

  const isError =
    preferences.isError ||
    accessibilitySettings.isError ||
    currentLocale.isError;

  return {
    preferences: preferences.data,
    accessibilitySettings: accessibilitySettings.data,
    currentLocale: currentLocale.data,
    onboardingProgress: onboardingProgress.data,
    isLoading,
    isError,
    refetch: () => {
      preferences.refetch();
      accessibilitySettings.refetch();
      currentLocale.refetch();
      onboardingProgress.refetch();
    },
  };
}

/**
 * Notification center hook with all notification features
 */
export function useNotificationCenter() {
  const notifications = useNotifications({ archived: false });
  const stats = useNotificationStats();
  const actions = useNotificationActions();

  return {
    notifications: notifications.data?.notifications ?? [],
    total: notifications.data?.total ?? 0,
    unread: notifications.data?.unread ?? stats.data?.unread ?? 0,
    stats: stats.data,
    isLoading: notifications.isLoading,
    ...actions,
    refetch: notifications.refetch,
  };
}
