/**
 * @fileoverview Analytics and Event Tracking
 *
 * Tracks user interactions and events for product analytics.
 * Supports multiple analytics providers (Mixpanel, Amplitude, etc.).
 *
 * @module lib/observability/analytics
 *
 * @example
 * import { analytics } from '@/lib/observability/analytics';
 *
 * // Track an event
 * analytics.track('button_clicked', { buttonId: 'submit', page: '/register' });
 *
 * // Identify a user
 * analytics.identify('user-123', { email: 'user@example.com', plan: 'team' });
 *
 * // Track a page view
 * analytics.page('/dashboard');
 */

import { logger } from './logger';

/**
 * Event properties type
 */
export type EventProperties = Record<string, string | number | boolean | null | undefined>;

/**
 * User traits for identification
 */
export interface UserTraits {
  email?: string;
  name?: string;
  plan?: string;
  organizationId?: string;
  organizationName?: string;
  createdAt?: string;
  [key: string]: string | number | boolean | null | undefined;
}

/**
 * Analytics event structure
 */
export interface AnalyticsEvent {
  name: string;
  properties: EventProperties;
  timestamp: string;
  userId?: string;
  anonymousId: string;
  sessionId: string;
}

/**
 * Analytics provider interface
 */
export interface AnalyticsProvider {
  name: string;
  initialize(): void | Promise<void>;
  identify(userId: string, traits?: UserTraits): void | Promise<void>;
  track(event: string, properties?: EventProperties): void | Promise<void>;
  page(name?: string, properties?: EventProperties): void | Promise<void>;
  reset(): void | Promise<void>;
}

/**
 * Analytics configuration
 */
export interface AnalyticsConfig {
  /** Whether analytics is enabled */
  enabled: boolean;
  /** Enable debug mode */
  debug: boolean;
  /** Track page views automatically */
  autoTrackPageViews: boolean;
  /** Track clicks automatically */
  autoTrackClicks: boolean;
  /** Analytics providers */
  providers: AnalyticsProvider[];
  /** Default properties added to all events */
  defaultProperties?: EventProperties;
}

/**
 * Generate anonymous ID
 */
function generateAnonymousId(): string {
  return `anon_${Date.now()}_${Math.random().toString(36).substring(2, 9)}`;
}

/**
 * Generate session ID
 */
function generateSessionId(): string {
  return `session_${Date.now()}_${Math.random().toString(36).substring(2, 9)}`;
}

/**
 * Analytics class
 */
class Analytics {
  private config: AnalyticsConfig;
  private userId: string | null = null;
  private anonymousId: string;
  private sessionId: string;
  private userTraits: UserTraits = {};
  private events: AnalyticsEvent[] = [];
  private initialized = false;

  constructor(config: Partial<AnalyticsConfig> = {}) {
    this.config = {
      enabled: config.enabled ?? true,
      debug: config.debug ?? false,
      autoTrackPageViews: config.autoTrackPageViews ?? true,
      autoTrackClicks: config.autoTrackClicks ?? false,
      providers: config.providers ?? [],
      defaultProperties: config.defaultProperties,
    };

    // Load or generate anonymous ID
    this.anonymousId = this.loadAnonymousId();
    this.sessionId = generateSessionId();

    if (typeof window !== 'undefined' && this.config.enabled) {
      this.init();
    }
  }

  /**
   * Load or create anonymous ID from storage
   */
  private loadAnonymousId(): string {
    if (typeof localStorage === 'undefined') {
      return generateAnonymousId();
    }

    const stored = localStorage.getItem('jiraflow_anonymous_id');
    if (stored) return stored;

    const newId = generateAnonymousId();
    localStorage.setItem('jiraflow_anonymous_id', newId);
    return newId;
  }

  /**
   * Initialize analytics
   */
  private async init(): Promise<void> {
    if (this.initialized) return;

    // Initialize all providers
    for (const provider of this.config.providers) {
      try {
        await provider.initialize();
        logger.debug(`Analytics provider ${provider.name} initialized`);
      } catch (err) {
        logger.error(`Failed to initialize analytics provider ${provider.name}`, err);
      }
    }

    // Setup auto-tracking
    if (this.config.autoTrackPageViews) {
      this.setupPageViewTracking();
    }

    if (this.config.autoTrackClicks) {
      this.setupClickTracking();
    }

    this.initialized = true;
  }

  /**
   * Setup automatic page view tracking
   */
  private setupPageViewTracking(): void {
    // Track initial page view
    this.page();

    // Track SPA navigation
    if (typeof window !== 'undefined') {
      const originalPushState = history.pushState;
      history.pushState = (...args) => {
        originalPushState.apply(history, args);
        this.page();
      };

      window.addEventListener('popstate', () => {
        this.page();
      });
    }
  }

  /**
   * Setup automatic click tracking
   */
  private setupClickTracking(): void {
    if (typeof document === 'undefined') return;

    document.addEventListener('click', (event) => {
      const target = event.target as HTMLElement;
      const trackable = target.closest('[data-track]');

      if (trackable) {
        const eventName = trackable.getAttribute('data-track') || 'element_clicked';
        const properties: EventProperties = {};

        // Extract data-track-* attributes
        Array.from(trackable.attributes).forEach((attr) => {
          if (attr.name.startsWith('data-track-') && attr.name !== 'data-track') {
            const key = attr.name.replace('data-track-', '');
            properties[key] = attr.value;
          }
        });

        this.track(eventName, properties);
      }
    });
  }

  /**
   * Configure analytics
   */
  configure(config: Partial<AnalyticsConfig>): void {
    this.config = { ...this.config, ...config };
  }

  /**
   * Add an analytics provider
   */
  addProvider(provider: AnalyticsProvider): void {
    this.config.providers.push(provider);
    if (this.initialized) {
      Promise.resolve(provider.initialize()).catch((err) => {
        logger.error(`Failed to initialize analytics provider ${provider.name}`, err);
      });
    }
  }

  /**
   * Identify a user
   */
  async identify(userId: string, traits?: UserTraits): Promise<void> {
    if (!this.config.enabled) return;

    this.userId = userId;
    this.userTraits = { ...this.userTraits, ...traits };

    if (this.config.debug) {
      logger.debug('Analytics identify', { userId, traits });
    }

    // Send to all providers
    for (const provider of this.config.providers) {
      try {
        await provider.identify(userId, this.userTraits);
      } catch (err) {
        logger.error(`Analytics provider ${provider.name} identify failed`, err);
      }
    }
  }

  /**
   * Track an event
   */
  async track(eventName: string, properties?: EventProperties): Promise<void> {
    if (!this.config.enabled) return;

    const fullProperties: EventProperties = {
      ...this.config.defaultProperties,
      ...properties,
    };

    // Create event record
    const event: AnalyticsEvent = {
      name: eventName,
      properties: fullProperties,
      timestamp: new Date().toISOString(),
      userId: this.userId || undefined,
      anonymousId: this.anonymousId,
      sessionId: this.sessionId,
    };

    // Store event
    this.events.push(event);
    if (this.events.length > 1000) {
      this.events = this.events.slice(-1000);
    }

    if (this.config.debug) {
      logger.debug('Analytics track', { eventName, properties: fullProperties });
    }

    // Send to all providers
    for (const provider of this.config.providers) {
      try {
        await provider.track(eventName, fullProperties);
      } catch (err) {
        logger.error(`Analytics provider ${provider.name} track failed`, err);
      }
    }
  }

  /**
   * Track a page view
   */
  async page(name?: string, properties?: EventProperties): Promise<void> {
    if (!this.config.enabled) return;

    const pageName = name || (typeof window !== 'undefined' ? window.location.pathname : '/');
    const fullProperties: EventProperties = {
      ...this.config.defaultProperties,
      ...properties,
      url: typeof window !== 'undefined' ? window.location.href : undefined,
      path: typeof window !== 'undefined' ? window.location.pathname : undefined,
      referrer: typeof document !== 'undefined' ? document.referrer : undefined,
      title: typeof document !== 'undefined' ? document.title : undefined,
    };

    if (this.config.debug) {
      logger.debug('Analytics page', { pageName, properties: fullProperties });
    }

    // Send to all providers
    for (const provider of this.config.providers) {
      try {
        await provider.page(pageName, fullProperties);
      } catch (err) {
        logger.error(`Analytics provider ${provider.name} page failed`, err);
      }
    }

    // Also track as event
    await this.track('page_viewed', { page: pageName, ...fullProperties });
  }

  /**
   * Reset analytics (e.g., on logout)
   */
  async reset(): Promise<void> {
    this.userId = null;
    this.userTraits = {};
    this.anonymousId = generateAnonymousId();
    this.sessionId = generateSessionId();

    if (typeof localStorage !== 'undefined') {
      localStorage.setItem('jiraflow_anonymous_id', this.anonymousId);
    }

    // Reset all providers
    for (const provider of this.config.providers) {
      try {
        await provider.reset();
      } catch (err) {
        logger.error(`Analytics provider ${provider.name} reset failed`, err);
      }
    }
  }

  /**
   * Get current user ID
   */
  getUserId(): string | null {
    return this.userId;
  }

  /**
   * Get anonymous ID
   */
  getAnonymousId(): string {
    return this.anonymousId;
  }

  /**
   * Get session ID
   */
  getSessionId(): string {
    return this.sessionId;
  }

  /**
   * Get all tracked events
   */
  getEvents(): AnalyticsEvent[] {
    return [...this.events];
  }

  /**
   * Clear event history
   */
  clearEvents(): void {
    this.events = [];
  }
}

// Singleton instance
export const analytics = new Analytics();

/**
 * Create analytics with custom configuration
 */
export function createAnalytics(config?: Partial<AnalyticsConfig>): Analytics {
  return new Analytics(config);
}

/**
 * Common event names for consistency
 */
export const ANALYTICS_EVENTS = {
  // Auth events
  USER_SIGNED_UP: 'user_signed_up',
  USER_LOGGED_IN: 'user_logged_in',
  USER_LOGGED_OUT: 'user_logged_out',
  PASSWORD_RESET_REQUESTED: 'password_reset_requested',
  PASSWORD_RESET_COMPLETED: 'password_reset_completed',

  // Billing events
  PLAN_VIEWED: 'plan_viewed',
  CHECKOUT_STARTED: 'checkout_started',
  CHECKOUT_COMPLETED: 'checkout_completed',
  SUBSCRIPTION_UPGRADED: 'subscription_upgraded',
  SUBSCRIPTION_DOWNGRADED: 'subscription_downgraded',
  SUBSCRIPTION_CANCELLED: 'subscription_cancelled',

  // Feature events
  FEATURE_USED: 'feature_used',
  TICKET_CREATED: 'ticket_created',
  TICKET_RESOLVED: 'ticket_resolved',
  INTEGRATION_CONNECTED: 'integration_connected',
  TEAM_MEMBER_INVITED: 'team_member_invited',

  // Error events
  ERROR_OCCURRED: 'error_occurred',
  API_ERROR: 'api_error',

  // Engagement events
  BUTTON_CLICKED: 'button_clicked',
  FORM_SUBMITTED: 'form_submitted',
  SEARCH_PERFORMED: 'search_performed',
  FILTER_APPLIED: 'filter_applied',
} as const;
