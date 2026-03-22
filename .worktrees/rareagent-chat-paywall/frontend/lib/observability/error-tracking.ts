/**
 * @fileoverview Error Tracking and Reporting
 *
 * Captures and reports errors to help identify and fix issues.
 * Integrates with external services (Sentry, etc.) when configured.
 *
 * @module lib/observability/error-tracking
 *
 * @example
 * import { errorTracker } from '@/lib/observability/error-tracking';
 *
 * // Capture an error
 * errorTracker.captureError(error, { userId: '123', page: '/dashboard' });
 *
 * // Capture a message
 * errorTracker.captureMessage('Unexpected state', 'warning', { state });
 */

import { logger } from './logger';

/**
 * Error severity levels
 */
export type ErrorSeverity = 'fatal' | 'error' | 'warning' | 'info';

/**
 * User context for error reports
 */
export interface UserContext {
  id?: string;
  email?: string;
  name?: string;
  role?: string;
}

/**
 * Error context for additional metadata
 */
export interface ErrorContext {
  tags?: Record<string, string>;
  extra?: Record<string, unknown>;
  user?: UserContext;
  fingerprint?: string[];
}

/**
 * Error report structure
 */
export interface ErrorReport {
  id: string;
  timestamp: string;
  error: {
    name: string;
    message: string;
    stack?: string;
  };
  severity: ErrorSeverity;
  context: ErrorContext;
  environment: {
    url?: string;
    userAgent?: string;
    referrer?: string;
    screenSize?: string;
  };
  breadcrumbs: Breadcrumb[];
}

/**
 * Breadcrumb for tracking user actions leading to an error
 */
export interface Breadcrumb {
  type: 'navigation' | 'click' | 'http' | 'console' | 'custom';
  category: string;
  message: string;
  timestamp: string;
  data?: Record<string, unknown>;
}

/**
 * Error reporter interface for external services
 */
export interface ErrorReporter {
  name: string;
  report(report: ErrorReport): void | Promise<void>;
}

/**
 * Error tracker configuration
 */
export interface ErrorTrackerConfig {
  /** Whether error tracking is enabled */
  enabled: boolean;
  /** Maximum breadcrumbs to keep */
  maxBreadcrumbs: number;
  /** Sample rate for errors (0-1) */
  sampleRate: number;
  /** Patterns to ignore */
  ignorePatterns: RegExp[];
  /** Custom reporters */
  reporters: ErrorReporter[];
  /** Release/version identifier */
  release?: string;
  /** Environment name */
  environment?: string;
}

/**
 * Error Tracker class
 */
class ErrorTracker {
  private config: ErrorTrackerConfig;
  private breadcrumbs: Breadcrumb[] = [];
  private userContext: UserContext = {};
  private globalTags: Record<string, string> = {};
  private errorCount = 0;

  constructor(config: Partial<ErrorTrackerConfig> = {}) {
    this.config = {
      enabled: config.enabled ?? true,
      maxBreadcrumbs: config.maxBreadcrumbs ?? 50,
      sampleRate: config.sampleRate ?? 1.0,
      ignorePatterns: config.ignorePatterns ?? [
        /ResizeObserver loop/i,
        /Script error/i,
        /Loading chunk/i,
      ],
      reporters: config.reporters ?? [],
      release: config.release,
      environment: config.environment ?? process.env.NODE_ENV,
    };

    if (typeof window !== 'undefined') {
      this.setupGlobalHandlers();
    }
  }

  /**
   * Setup global error handlers
   */
  private setupGlobalHandlers(): void {
    // Unhandled errors
    window.addEventListener('error', (event) => {
      this.captureError(event.error || new Error(event.message), {
        tags: { type: 'unhandled' },
        extra: {
          filename: event.filename,
          lineno: event.lineno,
          colno: event.colno,
        },
      });
    });

    // Unhandled promise rejections
    window.addEventListener('unhandledrejection', (event) => {
      const error = event.reason instanceof Error
        ? event.reason
        : new Error(String(event.reason));

      this.captureError(error, {
        tags: { type: 'unhandledrejection' },
      });
    });

    // Track navigation
    if (typeof window !== 'undefined') {
      const originalPushState = history.pushState;
      history.pushState = (...args) => {
        this.addBreadcrumb({
          type: 'navigation',
          category: 'navigation',
          message: `Navigate to ${args[2]}`,
          data: { from: window.location.href, to: String(args[2]) },
        });
        return originalPushState.apply(history, args);
      };
    }
  }

  /**
   * Check if error should be ignored
   */
  private shouldIgnore(error: Error): boolean {
    return this.config.ignorePatterns.some((pattern) =>
      pattern.test(error.message) || pattern.test(error.stack || '')
    );
  }

  /**
   * Check if error should be sampled
   */
  private shouldSample(): boolean {
    return Math.random() < this.config.sampleRate;
  }

  /**
   * Generate unique error ID
   */
  private generateId(): string {
    return `err_${Date.now()}_${Math.random().toString(36).substring(2, 9)}`;
  }

  /**
   * Get environment context
   */
  private getEnvironmentContext(): ErrorReport['environment'] {
    if (typeof window === 'undefined') return {};

    return {
      url: window.location.href,
      userAgent: navigator.userAgent,
      referrer: document.referrer,
      screenSize: `${window.screen.width}x${window.screen.height}`,
    };
  }

  /**
   * Create error report
   */
  private createReport(
    error: Error,
    severity: ErrorSeverity,
    context: ErrorContext
  ): ErrorReport {
    return {
      id: this.generateId(),
      timestamp: new Date().toISOString(),
      error: {
        name: error.name,
        message: error.message,
        stack: error.stack,
      },
      severity,
      context: {
        ...context,
        tags: { ...this.globalTags, ...context.tags },
        user: { ...this.userContext, ...context.user },
      },
      environment: this.getEnvironmentContext(),
      breadcrumbs: [...this.breadcrumbs],
    };
  }

  /**
   * Send report to reporters
   */
  private async sendReport(report: ErrorReport): Promise<void> {
    // Log locally
    logger.error(`[${report.id}] ${report.error.message}`, report.error, {
      severity: report.severity,
      ...report.context.extra,
    });

    // Send to external reporters
    for (const reporter of this.config.reporters) {
      try {
        await reporter.report(report);
      } catch (err) {
        console.error(`Error reporter ${reporter.name} failed:`, err);
      }
    }
  }

  /**
   * Configure the error tracker
   */
  configure(config: Partial<ErrorTrackerConfig>): void {
    this.config = { ...this.config, ...config };
  }

  /**
   * Add a reporter
   */
  addReporter(reporter: ErrorReporter): void {
    this.config.reporters.push(reporter);
  }

  /**
   * Set user context for error reports
   */
  setUser(user: UserContext | null): void {
    this.userContext = user || {};
  }

  /**
   * Set global tags for all error reports
   */
  setTags(tags: Record<string, string>): void {
    this.globalTags = { ...this.globalTags, ...tags };
  }

  /**
   * Add a breadcrumb
   */
  addBreadcrumb(breadcrumb: Omit<Breadcrumb, 'timestamp'>): void {
    this.breadcrumbs.push({
      ...breadcrumb,
      timestamp: new Date().toISOString(),
    });

    // Trim to max breadcrumbs
    if (this.breadcrumbs.length > this.config.maxBreadcrumbs) {
      this.breadcrumbs = this.breadcrumbs.slice(-this.config.maxBreadcrumbs);
    }
  }

  /**
   * Clear breadcrumbs
   */
  clearBreadcrumbs(): void {
    this.breadcrumbs = [];
  }

  /**
   * Capture an error
   */
  captureError(
    error: Error,
    context: ErrorContext = {},
    severity: ErrorSeverity = 'error'
  ): string | null {
    if (!this.config.enabled) return null;
    if (this.shouldIgnore(error)) return null;
    if (!this.shouldSample()) return null;

    this.errorCount++;
    const report = this.createReport(error, severity, context);
    this.sendReport(report);

    return report.id;
  }

  /**
   * Capture a message (non-error)
   */
  captureMessage(
    message: string,
    severity: ErrorSeverity = 'info',
    context: ErrorContext = {}
  ): string | null {
    const error = new Error(message);
    error.name = 'CapturedMessage';
    return this.captureError(error, context, severity);
  }

  /**
   * Wrap a function to capture errors
   */
  wrap<T extends (...args: unknown[]) => unknown>(
    fn: T,
    context?: ErrorContext
  ): T {
    return ((...args: unknown[]) => {
      try {
        const result = fn(...args);

        // Handle async functions
        if (result instanceof Promise) {
          return result.catch((error) => {
            this.captureError(error, context);
            throw error;
          });
        }

        return result;
      } catch (error) {
        this.captureError(error as Error, context);
        throw error;
      }
    }) as T;
  }

  /**
   * Get error statistics
   */
  getStats(): { errorCount: number; breadcrumbCount: number } {
    return {
      errorCount: this.errorCount,
      breadcrumbCount: this.breadcrumbs.length,
    };
  }
}

// Singleton instance
export const errorTracker = new ErrorTracker();

/**
 * Create a new error tracker with custom configuration
 */
export function createErrorTracker(config?: Partial<ErrorTrackerConfig>): ErrorTracker {
  return new ErrorTracker(config);
}

/**
 * React error boundary helper
 */
export function captureReactError(
  error: Error,
  errorInfo: { componentStack?: string }
): void {
  errorTracker.captureError(error, {
    tags: { type: 'react-error-boundary' },
    extra: { componentStack: errorInfo.componentStack },
  });
}
