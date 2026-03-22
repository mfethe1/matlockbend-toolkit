/**
 * @fileoverview UX Module Types
 *
 * TypeScript types for frontend UX features matching backend models.
 *
 * @module lib/ux/types
 */

// =============================================================================
// Theme & Preferences
// =============================================================================

export type Theme = 'light' | 'dark' | 'system';

export type NotificationPreference = 'all' | 'important' | 'none';

export interface EditorPreferences {
  fontSize: number;
  tabSize: number;
  wordWrap: boolean;
  lineNumbers: boolean;
  minimap: boolean;
  theme: string;
}

export interface UserPreferences {
  id: string;
  userId: string;
  theme: Theme;
  language: string;
  timezone: string;
  dateFormat: string;
  timeFormat: '12h' | '24h';
  notifications: NotificationPreference;
  emailDigest: 'daily' | 'weekly' | 'none';
  soundEnabled: boolean;
  compactMode: boolean;
  sidebarCollapsed: boolean;
  defaultView: 'list' | 'board' | 'calendar';
  editor: EditorPreferences;
  keyboardShortcutsEnabled: boolean;
  accessibilityMode: boolean;
  createdAt: string;
  updatedAt: string;
}

export interface PreferencesUpdate {
  theme?: Theme;
  language?: string;
  timezone?: string;
  dateFormat?: string;
  timeFormat?: '12h' | '24h';
  notifications?: NotificationPreference;
  emailDigest?: 'daily' | 'weekly' | 'none';
  soundEnabled?: boolean;
  compactMode?: boolean;
  sidebarCollapsed?: boolean;
  defaultView?: 'list' | 'board' | 'calendar';
  editor?: Partial<EditorPreferences>;
  keyboardShortcutsEnabled?: boolean;
  accessibilityMode?: boolean;
}

// =============================================================================
// Notifications
// =============================================================================

export type NotificationType =
  | 'info'
  | 'success'
  | 'warning'
  | 'error'
  | 'mention'
  | 'assignment'
  | 'comment'
  | 'status_change'
  | 'due_date'
  | 'system';

export type NotificationPriority = 'low' | 'medium' | 'high' | 'urgent';

export type NotificationChannel = 'in_app' | 'email' | 'push' | 'slack';

export interface NotificationAction {
  label: string;
  href?: string;
  action?: string;
  primary?: boolean;
}

export interface Notification {
  id: string;
  userId: string;
  type: NotificationType;
  priority: NotificationPriority;
  title: string;
  message: string;
  read: boolean;
  archived: boolean;
  channels: NotificationChannel[];
  actions?: NotificationAction[];
  metadata?: Record<string, unknown>;
  sourceType?: string;
  sourceId?: string;
  createdAt: string;
  readAt?: string;
}

export interface NotificationFilters {
  type?: NotificationType[];
  priority?: NotificationPriority[];
  read?: boolean;
  archived?: boolean;
  startDate?: string;
  endDate?: string;
}

export interface NotificationStats {
  total: number;
  unread: number;
  byType: Record<NotificationType, number>;
  byPriority: Record<NotificationPriority, number>;
}

// =============================================================================
// Help System
// =============================================================================

export type HelpTopic =
  | 'getting_started'
  | 'tickets'
  | 'workflows'
  | 'integrations'
  | 'billing'
  | 'settings'
  | 'security'
  | 'api'
  | 'troubleshooting';

export interface HelpArticle {
  id: string;
  topic: HelpTopic;
  title: string;
  slug: string;
  summary: string;
  content: string;
  tags: string[];
  relatedArticles: string[];
  helpful: number;
  notHelpful: number;
  createdAt: string;
  updatedAt: string;
}

export interface ContextualHelp {
  id: string;
  context: string;
  title: string;
  content: string;
  learnMoreUrl?: string;
  dismissible: boolean;
  showOnce: boolean;
}

export interface HelpSearchResult {
  articles: HelpArticle[];
  totalResults: number;
  query: string;
}

// =============================================================================
// Accessibility
// =============================================================================

export type AccessibilityLevel = 'A' | 'AA' | 'AAA';

export type ColorScheme = 'normal' | 'protanopia' | 'deuteranopia' | 'tritanopia' | 'high_contrast';

export interface AccessibilitySettings {
  level: AccessibilityLevel;
  colorScheme: ColorScheme;
  reduceMotion: boolean;
  highContrast: boolean;
  largeText: boolean;
  screenReaderOptimized: boolean;
  focusIndicators: boolean;
  skipLinks: boolean;
  captions: boolean;
}

export interface Locale {
  code: string;
  name: string;
  nativeName: string;
  direction: 'ltr' | 'rtl';
  dateFormat: string;
  timeFormat: string;
  numberFormat: {
    decimal: string;
    thousands: string;
    currency: string;
  };
}

// =============================================================================
// Keyboard Shortcuts
// =============================================================================

export interface KeyboardShortcut {
  id: string;
  key: string;
  modifiers: ('ctrl' | 'alt' | 'shift' | 'meta')[];
  action: string;
  description: string;
  category: string;
  global: boolean;
  customizable: boolean;
}

export interface ShortcutCategory {
  id: string;
  name: string;
  shortcuts: KeyboardShortcut[];
}

// =============================================================================
// Onboarding
// =============================================================================

export type OnboardingStepStatus = 'pending' | 'in_progress' | 'completed' | 'skipped';

export interface OnboardingStep {
  id: string;
  title: string;
  description: string;
  status: OnboardingStepStatus;
  order: number;
  required: boolean;
  actionUrl?: string;
  actionLabel?: string;
  completedAt?: string;
}

export interface OnboardingProgress {
  userId: string;
  steps: OnboardingStep[];
  completedSteps: number;
  totalSteps: number;
  percentComplete: number;
  startedAt: string;
  completedAt?: string;
}

// =============================================================================
// Feature Tours
// =============================================================================

export interface TourStep {
  id: string;
  target: string;
  title: string;
  content: string;
  placement: 'top' | 'bottom' | 'left' | 'right' | 'center';
  highlightPadding?: number;
  action?: {
    label: string;
    onClick?: string;
  };
}

export interface FeatureTour {
  id: string;
  name: string;
  description: string;
  steps: TourStep[];
  trigger?: string;
  showOnce: boolean;
  enabled: boolean;
}

export interface TourProgress {
  tourId: string;
  currentStep: number;
  completed: boolean;
  dismissedAt?: string;
  completedAt?: string;
}

// =============================================================================
// API Responses
// =============================================================================

export interface PreferencesResponse {
  preferences: UserPreferences;
}

export interface NotificationsResponse {
  notifications: Notification[];
  total: number;
  unread: number;
  page: number;
  pageSize: number;
}

export interface HelpResponse {
  articles: HelpArticle[];
  contextualHelp: ContextualHelp[];
}

export interface AccessibilityResponse {
  settings: AccessibilitySettings;
  locales: Locale[];
}

export interface OnboardingResponse {
  progress: OnboardingProgress;
  tours: TourProgress[];
}
