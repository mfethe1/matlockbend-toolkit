/**
 * @fileoverview Tests for error tracking and reporting
 */

import {
  errorTracker,
  createErrorTracker,
  captureReactError,
  type ErrorReporter,
  type ErrorReport,
} from '@/lib/observability/error-tracking';

// Mock the logger
jest.mock('@/lib/observability/logger', () => ({
  logger: {
    error: jest.fn(),
    warn: jest.fn(),
    info: jest.fn(),
    debug: jest.fn(),
  },
}));

describe('ErrorTracker', () => {
  let tracker: ReturnType<typeof createErrorTracker>;
  let mockReporter: ErrorReporter;
  let reportedErrors: ErrorReport[];

  beforeEach(() => {
    reportedErrors = [];
    mockReporter = {
      name: 'test-reporter',
      report: jest.fn((report: ErrorReport) => {
        reportedErrors.push(report);
      }),
    };

    tracker = createErrorTracker({
      enabled: true,
      sampleRate: 1.0,
      reporters: [mockReporter],
      ignorePatterns: [],
    });
  });

  describe('captureError', () => {
    it('should capture and report an error', () => {
      const error = new Error('Test error');

      const errorId = tracker.captureError(error);

      expect(errorId).toBeTruthy();
      expect(mockReporter.report).toHaveBeenCalled();
      expect(reportedErrors[0].error.message).toBe('Test error');
    });

    it('should include error details in report', () => {
      const error = new Error('Detailed error');
      error.name = 'CustomError';

      tracker.captureError(error);

      expect(reportedErrors[0].error.name).toBe('CustomError');
      expect(reportedErrors[0].error.message).toBe('Detailed error');
      expect(reportedErrors[0].error.stack).toBeDefined();
    });

    it('should include custom context in report', () => {
      const error = new Error('Context error');

      tracker.captureError(error, {
        tags: { feature: 'checkout' },
        extra: { orderId: '123' },
      });

      expect(reportedErrors[0].context.tags).toEqual(
        expect.objectContaining({ feature: 'checkout' })
      );
      expect(reportedErrors[0].context.extra).toEqual(
        expect.objectContaining({ orderId: '123' })
      );
    });

    it('should set severity level', () => {
      const error = new Error('Fatal error');

      tracker.captureError(error, {}, 'fatal');

      expect(reportedErrors[0].severity).toBe('fatal');
    });

    it('should return null when disabled', () => {
      const disabledTracker = createErrorTracker({ enabled: false });
      const error = new Error('Disabled error');

      const errorId = disabledTracker.captureError(error);

      expect(errorId).toBeNull();
    });

    it('should respect ignore patterns', () => {
      const trackerWithIgnore = createErrorTracker({
        enabled: true,
        ignorePatterns: [/ResizeObserver/i],
        reporters: [mockReporter],
      });

      const error = new Error('ResizeObserver loop limit exceeded');
      const errorId = trackerWithIgnore.captureError(error);

      expect(errorId).toBeNull();
      expect(mockReporter.report).not.toHaveBeenCalled();
    });

    it('should respect sample rate', () => {
      // Create tracker with 0% sample rate
      const noSampleTracker = createErrorTracker({
        enabled: true,
        sampleRate: 0,
        reporters: [mockReporter],
      });

      const error = new Error('Unsampled error');
      const errorId = noSampleTracker.captureError(error);

      expect(errorId).toBeNull();
    });
  });

  describe('captureMessage', () => {
    it('should capture a message as an error', () => {
      const errorId = tracker.captureMessage('Important notice', 'warning');

      expect(errorId).toBeTruthy();
      expect(reportedErrors[0].error.name).toBe('CapturedMessage');
      expect(reportedErrors[0].error.message).toBe('Important notice');
      expect(reportedErrors[0].severity).toBe('warning');
    });

    it('should default to info severity', () => {
      tracker.captureMessage('Info message');

      expect(reportedErrors[0].severity).toBe('info');
    });
  });

  describe('setUser', () => {
    it('should include user context in reports', () => {
      tracker.setUser({
        id: 'user-123',
        email: 'test@example.com',
        name: 'Test User',
      });

      tracker.captureError(new Error('User error'));

      expect(reportedErrors[0].context.user).toEqual(
        expect.objectContaining({
          id: 'user-123',
          email: 'test@example.com',
          name: 'Test User',
        })
      );
    });

    it('should clear user context when set to null', () => {
      tracker.setUser({ id: 'user-123' });
      tracker.setUser(null);

      tracker.captureError(new Error('Anonymous error'));

      expect(reportedErrors[0].context.user).toEqual({});
    });
  });

  describe('setTags', () => {
    it('should include global tags in all reports', () => {
      tracker.setTags({ environment: 'test', version: '1.0.0' });

      tracker.captureError(new Error('Tagged error'));

      expect(reportedErrors[0].context.tags).toEqual(
        expect.objectContaining({
          environment: 'test',
          version: '1.0.0',
        })
      );
    });

    it('should merge with error-specific tags', () => {
      tracker.setTags({ global: 'true' });

      tracker.captureError(new Error('Mixed tags'), {
        tags: { specific: 'true' },
      });

      expect(reportedErrors[0].context.tags).toEqual(
        expect.objectContaining({
          global: 'true',
          specific: 'true',
        })
      );
    });
  });

  describe('addBreadcrumb', () => {
    it('should add breadcrumbs to reports', () => {
      tracker.addBreadcrumb({
        type: 'navigation',
        category: 'route',
        message: 'Navigated to /dashboard',
      });

      tracker.addBreadcrumb({
        type: 'click',
        category: 'ui',
        message: 'Clicked submit button',
      });

      tracker.captureError(new Error('Breadcrumb error'));

      expect(reportedErrors[0].breadcrumbs).toHaveLength(2);
      expect(reportedErrors[0].breadcrumbs[0].message).toBe('Navigated to /dashboard');
      expect(reportedErrors[0].breadcrumbs[1].message).toBe('Clicked submit button');
    });

    it('should add timestamp to breadcrumbs', () => {
      tracker.addBreadcrumb({
        type: 'custom',
        category: 'test',
        message: 'Test breadcrumb',
      });

      tracker.captureError(new Error('Timestamp error'));

      expect(reportedErrors[0].breadcrumbs[0].timestamp).toBeDefined();
    });

    it('should limit breadcrumbs to maxBreadcrumbs', () => {
      const limitedTracker = createErrorTracker({
        enabled: true,
        maxBreadcrumbs: 3,
        reporters: [mockReporter],
      });

      for (let i = 0; i < 10; i++) {
        limitedTracker.addBreadcrumb({
          type: 'custom',
          category: 'test',
          message: `Breadcrumb ${i}`,
        });
      }

      limitedTracker.captureError(new Error('Limited breadcrumbs'));

      expect(reportedErrors[0].breadcrumbs).toHaveLength(3);
      expect(reportedErrors[0].breadcrumbs[0].message).toBe('Breadcrumb 7');
      expect(reportedErrors[0].breadcrumbs[2].message).toBe('Breadcrumb 9');
    });
  });

  describe('clearBreadcrumbs', () => {
    it('should clear all breadcrumbs', () => {
      tracker.addBreadcrumb({
        type: 'custom',
        category: 'test',
        message: 'Test breadcrumb',
      });

      tracker.clearBreadcrumbs();
      tracker.captureError(new Error('No breadcrumbs'));

      expect(reportedErrors[0].breadcrumbs).toHaveLength(0);
    });
  });

  describe('wrap', () => {
    it('should capture errors from wrapped sync functions', () => {
      const riskyFn = () => {
        throw new Error('Wrapped sync error');
      };

      const wrappedFn = tracker.wrap(riskyFn);

      expect(() => wrappedFn()).toThrow('Wrapped sync error');
      expect(reportedErrors).toHaveLength(1);
    });

    it('should capture errors from wrapped async functions', async () => {
      const riskyAsyncFn = async () => {
        throw new Error('Wrapped async error');
      };

      const wrappedFn = tracker.wrap(riskyAsyncFn);

      await expect(wrappedFn()).rejects.toThrow('Wrapped async error');
      expect(reportedErrors).toHaveLength(1);
    });

    it('should return result from successful wrapped functions', () => {
      const successFn = (x: number) => x * 2;

      const wrappedFn = tracker.wrap(successFn);

      expect(wrappedFn(5)).toBe(10);
      expect(reportedErrors).toHaveLength(0);
    });

    it('should include context in wrapped error reports', () => {
      const riskyFn = () => {
        throw new Error('Contextual error');
      };

      const wrappedFn = tracker.wrap(riskyFn, {
        tags: { function: 'riskyFn' },
      });

      expect(() => wrappedFn()).toThrow();
      expect(reportedErrors[0].context.tags).toEqual(
        expect.objectContaining({ function: 'riskyFn' })
      );
    });
  });

  describe('configure', () => {
    it('should update configuration', () => {
      tracker.configure({ enabled: false });

      const errorId = tracker.captureError(new Error('Config test'));

      expect(errorId).toBeNull();
    });
  });

  describe('addReporter', () => {
    it('should add a new reporter', () => {
      const newReporter: ErrorReporter = {
        name: 'new-reporter',
        report: jest.fn(),
      };

      tracker.addReporter(newReporter);
      tracker.captureError(new Error('Multi-reporter error'));

      expect(mockReporter.report).toHaveBeenCalled();
      expect(newReporter.report).toHaveBeenCalled();
    });
  });

  describe('getStats', () => {
    it('should return error statistics', () => {
      tracker.captureError(new Error('Error 1'));
      tracker.captureError(new Error('Error 2'));
      tracker.addBreadcrumb({ type: 'custom', category: 'test', message: 'Test' });

      const stats = tracker.getStats();

      expect(stats.errorCount).toBe(2);
      expect(stats.breadcrumbCount).toBe(1);
    });
  });

  describe('error report structure', () => {
    it('should have correct report structure', () => {
      tracker.captureError(new Error('Structure test'));

      const report = reportedErrors[0];

      expect(report).toMatchObject({
        id: expect.stringMatching(/^err_/),
        timestamp: expect.any(String),
        error: {
          name: expect.any(String),
          message: expect.any(String),
        },
        severity: expect.any(String),
        context: expect.any(Object),
        breadcrumbs: expect.any(Array),
      });
    });

    it('should generate unique IDs', () => {
      tracker.captureError(new Error('Error 1'));
      tracker.captureError(new Error('Error 2'));

      expect(reportedErrors[0].id).not.toBe(reportedErrors[1].id);
    });
  });
});

describe('captureReactError', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('should capture React error boundary errors', () => {
    const error = new Error('React render error');
    const errorInfo = { componentStack: '<App>\n  <Dashboard>' };

    // Mock errorTracker.captureError
    const captureErrorSpy = jest.spyOn(errorTracker, 'captureError');

    captureReactError(error, errorInfo);

    expect(captureErrorSpy).toHaveBeenCalledWith(
      error,
      expect.objectContaining({
        tags: { type: 'react-error-boundary' },
        extra: { componentStack: errorInfo.componentStack },
      })
    );

    captureErrorSpy.mockRestore();
  });
});

describe('createErrorTracker', () => {
  it('should create a new error tracker instance', () => {
    const tracker1 = createErrorTracker();
    const tracker2 = createErrorTracker();

    expect(tracker1).not.toBe(tracker2);
  });

  it('should accept custom configuration', () => {
    const customReporter: ErrorReporter = {
      name: 'custom',
      report: jest.fn(),
    };

    const tracker = createErrorTracker({
      enabled: true,
      maxBreadcrumbs: 10,
      reporters: [customReporter],
    });

    tracker.captureError(new Error('Custom config test'));

    expect(customReporter.report).toHaveBeenCalled();
  });
});
