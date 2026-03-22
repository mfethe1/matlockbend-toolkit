/**
 * @fileoverview Tests for observability setup utilities
 */

import React from 'react';
import { renderHook, act } from '@testing-library/react';
import {
  initializeObservability,
  setUserContext,
  clearUserContext,
  ObservabilityProvider,
  useObservability,
  withObservability,
} from '@/lib/observability/setup';
import { logger } from '@/lib/observability/logger';
import { errorTracker } from '@/lib/observability/error-tracking';
import { performanceMonitor } from '@/lib/observability/performance';
import { analytics } from '@/lib/observability/analytics';

// Mock all observability modules
jest.mock('@/lib/observability/logger', () => ({
  logger: {
    debug: jest.fn(),
    info: jest.fn(),
    warn: jest.fn(),
    error: jest.fn(),
    setGlobalContext: jest.fn(),
    child: jest.fn(() => ({
      debug: jest.fn(),
      info: jest.fn(),
      warn: jest.fn(),
      error: jest.fn(),
    })),
  },
}));

jest.mock('@/lib/observability/error-tracking', () => ({
  errorTracker: {
    setTags: jest.fn(),
    setUser: jest.fn(),
    captureError: jest.fn(),
    captureMessage: jest.fn(),
    addBreadcrumb: jest.fn(),
    wrap: jest.fn((fn) => fn),
  },
}));

jest.mock('@/lib/observability/performance', () => ({
  performanceMonitor: {
    configure: jest.fn(),
    trackPageLoad: jest.fn(),
    startTimer: jest.fn(() => jest.fn()),
    measure: jest.fn(),
    mark: jest.fn(),
    measureMarks: jest.fn(),
    recordMetric: jest.fn(),
  },
}));

jest.mock('@/lib/observability/analytics', () => ({
  analytics: {
    configure: jest.fn(),
    identify: jest.fn(),
    track: jest.fn(),
    page: jest.fn(),
    reset: jest.fn(),
  },
  ANALYTICS_EVENTS: {
    ERROR_OCCURRED: 'error_occurred',
  },
}));

// Mock next/navigation
jest.mock('next/navigation', () => ({
  usePathname: jest.fn(() => '/test-page'),
}));

describe('initializeObservability', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    // Reset initialization state by clearing module cache
    jest.resetModules();
  });

  it('should set up logger global context', () => {
    // Re-import to get fresh state
    const { initializeObservability: freshInit } = require('@/lib/observability/setup');

    freshInit({
      version: '1.0.0',
      environment: 'production',
      appName: 'test-app',
    });

    expect(logger.setGlobalContext).toHaveBeenCalledWith(
      expect.objectContaining({
        app: 'test-app',
        version: '1.0.0',
        environment: 'production',
      })
    );
  });

  it('should configure error tracking tags', () => {
    const { initializeObservability: freshInit } = require('@/lib/observability/setup');

    freshInit({
      version: '2.0.0',
      environment: 'staging',
    });

    expect(errorTracker.setTags).toHaveBeenCalledWith(
      expect.objectContaining({
        environment: 'staging',
        release: '2.0.0',
      })
    );
  });

  it('should configure performance monitor with budgets', () => {
    const { initializeObservability: freshInit } = require('@/lib/observability/setup');

    freshInit({
      performanceBudgets: {
        LCP: 3000,
        FID: 150,
        CLS: 0.15,
      },
    });

    expect(performanceMonitor.configure).toHaveBeenCalledWith(
      expect.objectContaining({
        budgets: expect.objectContaining({
          LCP: 3000,
          FID: 150,
          CLS: 0.15,
        }),
      })
    );
  });

  it('should configure analytics with default properties', () => {
    const { initializeObservability: freshInit } = require('@/lib/observability/setup');

    freshInit({
      appName: 'my-app',
      version: '1.0.0',
      environment: 'production',
    });

    expect(analytics.configure).toHaveBeenCalledWith(
      expect.objectContaining({
        defaultProperties: expect.objectContaining({
          app: 'my-app',
          version: '1.0.0',
          environment: 'production',
        }),
      })
    );
  });

  it('should track page load', () => {
    const { initializeObservability: freshInit } = require('@/lib/observability/setup');

    freshInit();

    expect(performanceMonitor.trackPageLoad).toHaveBeenCalled();
  });

  it('should log initialization', () => {
    const { initializeObservability: freshInit } = require('@/lib/observability/setup');

    freshInit({
      version: '1.0.0',
      environment: 'test',
    });

    expect(logger.info).toHaveBeenCalledWith(
      'Observability initialized',
      expect.objectContaining({
        version: '1.0.0',
        environment: 'test',
      })
    );
  });

  it('should set user context if provided', () => {
    const { initializeObservability: freshInit } = require('@/lib/observability/setup');

    freshInit({
      user: {
        id: 'user-123',
        email: 'test@example.com',
        name: 'Test User',
      },
    });

    expect(errorTracker.setUser).toHaveBeenCalledWith(
      expect.objectContaining({
        id: 'user-123',
        email: 'test@example.com',
      })
    );

    expect(analytics.identify).toHaveBeenCalledWith(
      'user-123',
      expect.objectContaining({
        email: 'test@example.com',
        name: 'Test User',
      })
    );
  });
});

describe('setUserContext', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('should set user context on logger', () => {
    setUserContext({
      id: 'user-456',
      organizationId: 'org-789',
    });

    expect(logger.setGlobalContext).toHaveBeenCalledWith(
      expect.objectContaining({
        userId: 'user-456',
        organizationId: 'org-789',
      })
    );
  });

  it('should set user on error tracker', () => {
    setUserContext({
      id: 'user-456',
      email: 'user@example.com',
      name: 'John Doe',
      role: 'admin',
    });

    expect(errorTracker.setUser).toHaveBeenCalledWith({
      id: 'user-456',
      email: 'user@example.com',
      name: 'John Doe',
      role: 'admin',
    });
  });

  it('should identify user in analytics', () => {
    setUserContext({
      id: 'user-456',
      email: 'user@example.com',
      organizationId: 'org-123',
    });

    expect(analytics.identify).toHaveBeenCalledWith(
      'user-456',
      expect.objectContaining({
        email: 'user@example.com',
        organizationId: 'org-123',
      })
    );
  });
});

describe('clearUserContext', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('should clear logger context', () => {
    clearUserContext();

    expect(logger.setGlobalContext).toHaveBeenCalledWith({
      userId: undefined,
      organizationId: undefined,
    });
  });

  it('should clear error tracker user', () => {
    clearUserContext();

    expect(errorTracker.setUser).toHaveBeenCalledWith(null);
  });

  it('should reset analytics', () => {
    clearUserContext();

    expect(analytics.reset).toHaveBeenCalled();
  });

  it('should log context cleared', () => {
    clearUserContext();

    expect(logger.info).toHaveBeenCalledWith('User context cleared');
  });
});

describe('ObservabilityProvider', () => {
  it('should render children', () => {
    const { result } = renderHook(
      () => {
        return 'test';
      },
      {
        wrapper: ({ children }) => (
          <ObservabilityProvider>{children}</ObservabilityProvider>
        ),
      }
    );

    expect(result.current).toBe('test');
  });
});

describe('useObservability', () => {
  it('should return observability utilities', () => {
    const { result } = renderHook(() => useObservability());

    expect(result.current.trackEvent).toBeDefined();
    expect(result.current.trackPage).toBeDefined();
    expect(result.current.identify).toBeDefined();
    expect(result.current.log).toBeDefined();
    expect(result.current.log.debug).toBeDefined();
    expect(result.current.log.info).toBeDefined();
    expect(result.current.log.warn).toBeDefined();
    expect(result.current.log.error).toBeDefined();
    expect(result.current.captureError).toBeDefined();
    expect(result.current.captureMessage).toBeDefined();
    expect(result.current.addBreadcrumb).toBeDefined();
    expect(result.current.startTimer).toBeDefined();
    expect(result.current.measureAsync).toBeDefined();
    expect(result.current.mark).toBeDefined();
    expect(result.current.measureMarks).toBeDefined();
    expect(result.current.recordMetric).toBeDefined();
  });

  it('should bind analytics methods', () => {
    const { result } = renderHook(() => useObservability());

    act(() => {
      result.current.trackEvent('test_event', { key: 'value' });
    });

    expect(analytics.track).toHaveBeenCalledWith('test_event', { key: 'value' });
  });

  it('should bind logger methods', () => {
    const { result } = renderHook(() => useObservability());

    act(() => {
      result.current.log.info('Test message', { data: 'test' });
    });

    expect(logger.info).toHaveBeenCalledWith('Test message', { data: 'test' });
  });

  it('should bind error tracker methods', () => {
    const { result } = renderHook(() => useObservability());

    act(() => {
      result.current.addBreadcrumb({
        type: 'custom',
        category: 'test',
        message: 'Test breadcrumb',
      });
    });

    expect(errorTracker.addBreadcrumb).toHaveBeenCalledWith({
      type: 'custom',
      category: 'test',
      message: 'Test breadcrumb',
    });
  });

  it('should bind performance methods', () => {
    const { result } = renderHook(() => useObservability());

    act(() => {
      result.current.mark('test-mark');
    });

    expect(performanceMonitor.mark).toHaveBeenCalledWith('test-mark');
  });
});

describe('withObservability', () => {
  it('should wrap component with observability tracking', () => {
    const TestComponent: React.FC<{ value: string }> = ({ value }) => (
      <div>{value}</div>
    );

    const WrappedComponent = withObservability(TestComponent, {
      name: 'TestComponent',
    });

    expect(WrappedComponent.displayName).toBe('withObservability(TestComponent)');
  });

  it('should track render when trackRender is true', () => {
    const TestComponent: React.FC = () => <div>Test</div>;

    const WrappedComponent = withObservability(TestComponent, {
      name: 'TestComponent',
      trackRender: true,
    });

    // Render the component
    const { result } = renderHook(
      () => 'test',
      {
        wrapper: ({ children }) => (
          <>
            <WrappedComponent />
            {children}
          </>
        ),
      }
    );

    // Should track component rendered
    expect(analytics.track).toHaveBeenCalledWith(
      'component_rendered',
      { component: 'TestComponent' }
    );
  });

  it('should pass props to wrapped component', () => {
    const TestComponent: React.FC<{ message: string }> = ({ message }) => (
      <div>{message}</div>
    );

    const WrappedComponent = withObservability(TestComponent, {
      name: 'TestComponent',
    });

    // The component should accept props
    expect(() => <WrappedComponent message="Hello" />).not.toThrow();
  });
});
