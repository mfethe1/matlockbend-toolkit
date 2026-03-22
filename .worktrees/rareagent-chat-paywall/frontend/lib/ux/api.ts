/**
 * @fileoverview UX API Client
 *
 * API client for UX-related backend endpoints.
 *
 * @module lib/ux/api
 */

import { apiClient } from '@/lib/api';
import type {
  UserPreferences,
  PreferencesUpdate,
  Notification,
  NotificationFilters,
  NotificationStats,
  HelpArticle,
  HelpTopic,
  ContextualHelp,
  HelpSearchResult,
  AccessibilitySettings,
  Locale,
  KeyboardShortcut,
  OnboardingProgress,
  FeatureTour,
  TourProgress,
} from './types';

const BASE_URL = '/api/v1/ux';

/**
 * UX API client
 */
export const uxApi = {
  // ===========================================================================
  // Preferences
  // ===========================================================================

  /**
   * Get current user preferences
   */
  async getPreferences(): Promise<UserPreferences> {
    const response = await apiClient.get<{ preferences: UserPreferences }>(
      `${BASE_URL}/preferences`
    );
    return response.preferences;
  },

  /**
   * Update user preferences
   */
  async updatePreferences(data: PreferencesUpdate): Promise<UserPreferences> {
    const response = await apiClient.patch<{ preferences: UserPreferences }>(
      `${BASE_URL}/preferences`,
      data
    );
    return response.preferences;
  },

  /**
   * Reset preferences to defaults
   */
  async resetPreferences(): Promise<UserPreferences> {
    const response = await apiClient.post<{ preferences: UserPreferences }>(
      `${BASE_URL}/preferences/reset`
    );
    return response.preferences;
  },

  // ===========================================================================
  // Notifications
  // ===========================================================================

  /**
   * Get notifications with optional filters
   */
  async getNotifications(
    filters?: NotificationFilters,
    page = 1,
    pageSize = 20
  ): Promise<{ notifications: Notification[]; total: number; unread: number }> {
    const params = new URLSearchParams();
    params.append('page', String(page));
    params.append('pageSize', String(pageSize));

    if (filters) {
      if (filters.type) params.append('type', filters.type.join(','));
      if (filters.priority) params.append('priority', filters.priority.join(','));
      if (filters.read !== undefined) params.append('read', String(filters.read));
      if (filters.archived !== undefined) params.append('archived', String(filters.archived));
      if (filters.startDate) params.append('startDate', filters.startDate);
      if (filters.endDate) params.append('endDate', filters.endDate);
    }

    return apiClient.get(`${BASE_URL}/notifications?${params.toString()}`);
  },

  /**
   * Get notification statistics
   */
  async getNotificationStats(): Promise<NotificationStats> {
    return apiClient.get(`${BASE_URL}/notifications/stats`);
  },

  /**
   * Mark notification as read
   */
  async markNotificationRead(notificationId: string): Promise<Notification> {
    return apiClient.patch(`${BASE_URL}/notifications/${notificationId}/read`);
  },

  /**
   * Mark all notifications as read
   */
  async markAllNotificationsRead(): Promise<{ count: number }> {
    return apiClient.post(`${BASE_URL}/notifications/mark-all-read`);
  },

  /**
   * Archive notification
   */
  async archiveNotification(notificationId: string): Promise<Notification> {
    return apiClient.patch(`${BASE_URL}/notifications/${notificationId}/archive`);
  },

  /**
   * Delete notification
   */
  async deleteNotification(notificationId: string): Promise<void> {
    return apiClient.delete(`${BASE_URL}/notifications/${notificationId}`);
  },

  // ===========================================================================
  // Help System
  // ===========================================================================

  /**
   * Search help articles
   */
  async searchHelp(query: string): Promise<HelpSearchResult> {
    return apiClient.get(`${BASE_URL}/help/search?q=${encodeURIComponent(query)}`);
  },

  /**
   * Get help articles by topic
   */
  async getHelpByTopic(topic: HelpTopic): Promise<HelpArticle[]> {
    const response = await apiClient.get<{ articles: HelpArticle[] }>(
      `${BASE_URL}/help/topics/${topic}`
    );
    return response.articles;
  },

  /**
   * Get help article by slug
   */
  async getHelpArticle(slug: string): Promise<HelpArticle> {
    return apiClient.get(`${BASE_URL}/help/articles/${slug}`);
  },

  /**
   * Get contextual help for a specific context
   */
  async getContextualHelp(context: string): Promise<ContextualHelp | null> {
    const response = await apiClient.get<{ help: ContextualHelp | null }>(
      `${BASE_URL}/help/contextual/${context}`
    );
    return response.help;
  },

  /**
   * Mark contextual help as dismissed
   */
  async dismissContextualHelp(helpId: string): Promise<void> {
    return apiClient.post(`${BASE_URL}/help/contextual/${helpId}/dismiss`);
  },

  /**
   * Rate help article
   */
  async rateHelpArticle(articleId: string, helpful: boolean): Promise<void> {
    return apiClient.post(`${BASE_URL}/help/articles/${articleId}/rate`, { helpful });
  },

  // ===========================================================================
  // Accessibility
  // ===========================================================================

  /**
   * Get accessibility settings
   */
  async getAccessibilitySettings(): Promise<AccessibilitySettings> {
    return apiClient.get(`${BASE_URL}/accessibility/settings`);
  },

  /**
   * Update accessibility settings
   */
  async updateAccessibilitySettings(
    settings: Partial<AccessibilitySettings>
  ): Promise<AccessibilitySettings> {
    return apiClient.patch(`${BASE_URL}/accessibility/settings`, settings);
  },

  /**
   * Get available locales
   */
  async getLocales(): Promise<Locale[]> {
    const response = await apiClient.get<{ locales: Locale[] }>(`${BASE_URL}/locales`);
    return response.locales;
  },

  /**
   * Get current locale
   */
  async getCurrentLocale(): Promise<Locale> {
    return apiClient.get(`${BASE_URL}/locales/current`);
  },

  /**
   * Set locale
   */
  async setLocale(code: string): Promise<Locale> {
    return apiClient.post(`${BASE_URL}/locales/set`, { code });
  },

  // ===========================================================================
  // Keyboard Shortcuts
  // ===========================================================================

  /**
   * Get keyboard shortcuts
   */
  async getKeyboardShortcuts(): Promise<KeyboardShortcut[]> {
    const response = await apiClient.get<{ shortcuts: KeyboardShortcut[] }>(
      `${BASE_URL}/shortcuts`
    );
    return response.shortcuts;
  },

  /**
   * Update custom shortcut
   */
  async updateShortcut(
    shortcutId: string,
    data: { key: string; modifiers: string[] }
  ): Promise<KeyboardShortcut> {
    return apiClient.patch(`${BASE_URL}/shortcuts/${shortcutId}`, data);
  },

  /**
   * Reset shortcuts to defaults
   */
  async resetShortcuts(): Promise<KeyboardShortcut[]> {
    const response = await apiClient.post<{ shortcuts: KeyboardShortcut[] }>(
      `${BASE_URL}/shortcuts/reset`
    );
    return response.shortcuts;
  },

  // ===========================================================================
  // Onboarding
  // ===========================================================================

  /**
   * Get onboarding progress
   */
  async getOnboardingProgress(): Promise<OnboardingProgress> {
    return apiClient.get(`${BASE_URL}/onboarding/progress`);
  },

  /**
   * Mark onboarding step as completed
   */
  async completeOnboardingStep(stepId: string): Promise<OnboardingProgress> {
    return apiClient.post(`${BASE_URL}/onboarding/steps/${stepId}/complete`);
  },

  /**
   * Skip onboarding step
   */
  async skipOnboardingStep(stepId: string): Promise<OnboardingProgress> {
    return apiClient.post(`${BASE_URL}/onboarding/steps/${stepId}/skip`);
  },

  /**
   * Dismiss onboarding entirely
   */
  async dismissOnboarding(): Promise<void> {
    return apiClient.post(`${BASE_URL}/onboarding/dismiss`);
  },

  // ===========================================================================
  // Feature Tours
  // ===========================================================================

  /**
   * Get available feature tours
   */
  async getFeatureTours(): Promise<FeatureTour[]> {
    const response = await apiClient.get<{ tours: FeatureTour[] }>(`${BASE_URL}/tours`);
    return response.tours;
  },

  /**
   * Get tour progress
   */
  async getTourProgress(tourId: string): Promise<TourProgress> {
    return apiClient.get(`${BASE_URL}/tours/${tourId}/progress`);
  },

  /**
   * Update tour progress
   */
  async updateTourProgress(
    tourId: string,
    data: { currentStep: number; completed?: boolean }
  ): Promise<TourProgress> {
    return apiClient.patch(`${BASE_URL}/tours/${tourId}/progress`, data);
  },

  /**
   * Dismiss tour
   */
  async dismissTour(tourId: string): Promise<void> {
    return apiClient.post(`${BASE_URL}/tours/${tourId}/dismiss`);
  },

  /**
   * Reset tour (allow replay)
   */
  async resetTour(tourId: string): Promise<void> {
    return apiClient.post(`${BASE_URL}/tours/${tourId}/reset`);
  },
};

export default uxApi;
