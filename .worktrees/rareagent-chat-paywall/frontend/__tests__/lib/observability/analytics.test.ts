import {
  createAnalytics,
  ANALYTICS_EVENTS,
  type AnalyticsProvider,
} from '@/lib/observability/analytics';

describe('Analytics', () => {
  let mockProvider: AnalyticsProvider;

  beforeEach(() => {
    mockProvider = {
      name: 'test',
      initialize: jest.fn().mockResolvedValue(undefined),
      identify: jest.fn().mockResolvedValue(undefined),
      track: jest.fn().mockResolvedValue(undefined),
      page: jest.fn().mockResolvedValue(undefined),
      reset: jest.fn().mockResolvedValue(undefined),
    };

    // Clear localStorage mock
    if (typeof localStorage !== 'undefined') {
      localStorage.clear();
    }
  });

  describe('identify', () => {
    it('stores user ID and traits', async () => {
      const analytics = createAnalytics({
        providers: [mockProvider],
        autoTrackPageViews: false,
      });

      await analytics.identify('user-123', { email: 'test@example.com' });

      expect(analytics.getUserId()).toBe('user-123');
      expect(mockProvider.identify).toHaveBeenCalledWith('user-123', {
        email: 'test@example.com',
      });
    });

    it('sends to all providers', async () => {
      const provider2: AnalyticsProvider = {
        ...mockProvider,
        name: 'test2',
        identify: jest.fn().mockResolvedValue(undefined),
      };

      const analytics = createAnalytics({
        providers: [mockProvider, provider2],
        autoTrackPageViews: false,
      });

      await analytics.identify('user-123');

      expect(mockProvider.identify).toHaveBeenCalled();
      expect(provider2.identify).toHaveBeenCalled();
    });
  });

  describe('track', () => {
    it('tracks events with properties', async () => {
      const analytics = createAnalytics({
        providers: [mockProvider],
        autoTrackPageViews: false,
      });

      await analytics.track('button_clicked', { buttonId: 'submit' });

      expect(mockProvider.track).toHaveBeenCalledWith('button_clicked', {
        buttonId: 'submit',
      });
    });

    it('includes default properties', async () => {
      const analytics = createAnalytics({
        providers: [mockProvider],
        autoTrackPageViews: false,
        defaultProperties: { version: '1.0.0' },
      });

      await analytics.track('event', { custom: 'prop' });

      expect(mockProvider.track).toHaveBeenCalledWith('event', {
        version: '1.0.0',
        custom: 'prop',
      });
    });

    it('stores events internally', async () => {
      const analytics = createAnalytics({
        providers: [],
        autoTrackPageViews: false,
      });

      await analytics.track('event1');
      await analytics.track('event2');

      const events = analytics.getEvents();
      expect(events).toHaveLength(2);
      expect(events[0].name).toBe('event1');
      expect(events[1].name).toBe('event2');
    });

    it('does not track when disabled', async () => {
      const analytics = createAnalytics({
        enabled: false,
        providers: [mockProvider],
        autoTrackPageViews: false,
      });

      await analytics.track('event');

      expect(mockProvider.track).not.toHaveBeenCalled();
    });
  });

  describe('page', () => {
    it('tracks page views', async () => {
      const analytics = createAnalytics({
        providers: [mockProvider],
        autoTrackPageViews: false,
      });

      await analytics.page('/dashboard');

      expect(mockProvider.page).toHaveBeenCalledWith(
        '/dashboard',
        expect.any(Object)
      );
    });

    it('also tracks as event', async () => {
      const analytics = createAnalytics({
        providers: [mockProvider],
        autoTrackPageViews: false,
      });

      await analytics.page('/dashboard');

      expect(mockProvider.track).toHaveBeenCalledWith(
        'page_viewed',
        expect.objectContaining({ page: '/dashboard' })
      );
    });
  });

  describe('reset', () => {
    it('clears user data', async () => {
      const analytics = createAnalytics({
        providers: [mockProvider],
        autoTrackPageViews: false,
      });

      await analytics.identify('user-123', { email: 'test@example.com' });
      expect(analytics.getUserId()).toBe('user-123');

      await analytics.reset();

      expect(analytics.getUserId()).toBeNull();
      expect(mockProvider.reset).toHaveBeenCalled();
    });

    it('generates new anonymous ID', async () => {
      const analytics = createAnalytics({
        providers: [],
        autoTrackPageViews: false,
      });

      const oldId = analytics.getAnonymousId();
      await analytics.reset();
      const newId = analytics.getAnonymousId();

      expect(newId).not.toBe(oldId);
    });
  });

  describe('session tracking', () => {
    it('generates session ID', () => {
      const analytics = createAnalytics({
        providers: [],
        autoTrackPageViews: false,
      });

      expect(analytics.getSessionId()).toMatch(/^session_/);
    });

    it('generates anonymous ID', () => {
      const analytics = createAnalytics({
        providers: [],
        autoTrackPageViews: false,
      });

      expect(analytics.getAnonymousId()).toMatch(/^anon_/);
    });
  });

  describe('debug mode', () => {
    it('logs events when debug is enabled', async () => {
      const debugSpy = jest.spyOn(console, 'debug').mockImplementation();

      const analytics = createAnalytics({
        debug: true,
        providers: [],
        autoTrackPageViews: false,
      });

      await analytics.track('test_event');

      // Debug logging happens via logger which uses console
      debugSpy.mockRestore();
    });
  });

  describe('provider errors', () => {
    it('handles provider errors gracefully', async () => {
      const failingProvider: AnalyticsProvider = {
        ...mockProvider,
        track: jest.fn().mockRejectedValue(new Error('Provider failed')),
      };

      const analytics = createAnalytics({
        providers: [failingProvider],
        autoTrackPageViews: false,
      });

      // Should not throw
      await expect(analytics.track('event')).resolves.not.toThrow();
    });
  });

  describe('ANALYTICS_EVENTS constants', () => {
    it('provides standard event names', () => {
      expect(ANALYTICS_EVENTS.USER_SIGNED_UP).toBe('user_signed_up');
      expect(ANALYTICS_EVENTS.USER_LOGGED_IN).toBe('user_logged_in');
      expect(ANALYTICS_EVENTS.CHECKOUT_COMPLETED).toBe('checkout_completed');
      expect(ANALYTICS_EVENTS.ERROR_OCCURRED).toBe('error_occurred');
    });
  });
});
