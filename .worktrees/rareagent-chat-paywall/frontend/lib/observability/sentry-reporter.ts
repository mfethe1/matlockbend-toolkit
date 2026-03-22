/**
 * @fileoverview Sentry Error Reporter
 *
 * Integrates error tracking with Sentry for production error monitoring.
 *
 * @module lib/observability/sentry-reporter
 */

import * as Sentry from '@sentry/nextjs';
import type { ErrorReport, ErrorReporter } from './error-tracking';

/**
 * Sentry reporter configuration
 */
export interface SentryReporterConfig {
  dsn: string;
  environment?: string;
  release?: string;
  tracesSampleRate?: number;
  profilesSampleRate?: number;
  replaysSessionSampleRate?: number;
  replaysOnErrorSampleRate?: number;
}

/**
 * Sentry error reporter implementation
 */
export class SentryReporter implements ErrorReporter {
  name = 'sentry';
  private initialized = false;

  constructor(config: SentryReporterConfig) {
    this.initialize(config);
  }

  /**
   * Initialize Sentry SDK
   */
  private initialize(config: SentryReporterConfig): void {
    if (this.initialized) return;
    if (!config.dsn) return;

    try {
      Sentry.init({
        dsn: config.dsn,
        environment: config.environment || process.env.NODE_ENV,
        release: config.release,
        
        // Performance monitoring
        tracesSampleRate: config.tracesSampleRate ?? 0.1,
        
        // Profiling
        profilesSampleRate: config.profilesSampleRate ?? 0.1,
        
        // Session Replay
        replaysSessionSampleRate: config.replaysSessionSampleRate ?? 0.1,
        replaysOnErrorSampleRate: config.replaysOnErrorSampleRate ?? 1.0,
        
        // Integrations
        integrations: [
          Sentry.replayIntegration({
            maskAllText: true,
            blockAllMedia: true,
          }),
        ],

        // Ignore common noise
        ignoreErrors: [
          'ResizeObserver loop limit exceeded',
          'ResizeObserver loop completed with undelivered notifications',
          'Non-Error promise rejection captured',
          'Script error',
          'Loading chunk',
        ],

        // Before send hook for additional filtering
        beforeSend(event, hint) {
          // Don't send events in development
          if (process.env.NODE_ENV === 'development') {
            console.log('[Sentry] Would send:', event);
            return null;
          }

          // Filter out low-value errors
          const error = hint.originalException;
          if (error instanceof Error) {
            // Skip network errors that are user connectivity issues
            if (error.message.includes('NetworkError') || error.message.includes('Failed to fetch')) {
              return null;
            }
          }

          return event;
        },
      });

      this.initialized = true;
    } catch (error) {
      console.error('Failed to initialize Sentry:', error);
    }
  }

  /**
   * Report error to Sentry
   */
  report(report: ErrorReport): void {
    if (!this.initialized) return;

    try {
      // Set user context
      if (report.context.user) {
        Sentry.setUser({
          id: report.context.user.id,
          email: report.context.user.email,
          username: report.context.user.name,
        });
      }

      // Set tags
      if (report.context.tags) {
        Sentry.setTags(report.context.tags);
      }

      // Set extra context
      if (report.context.extra) {
        Sentry.setExtras(report.context.extra);
      }

      // Add breadcrumbs
      for (const breadcrumb of report.breadcrumbs) {
        Sentry.addBreadcrumb({
          type: breadcrumb.type,
          category: breadcrumb.category,
          message: breadcrumb.message,
          timestamp: new Date(breadcrumb.timestamp).getTime() / 1000,
          data: breadcrumb.data,
        });
      }

      // Capture exception
      Sentry.captureException(new Error(report.error.message), {
        level: this.mapSeverity(report.severity),
        fingerprint: report.context.fingerprint,
        contexts: {
          environment: report.environment,
        },
      });
    } catch (error) {
      console.error('Failed to report to Sentry:', error);
    }
  }

  /**
   * Map error severity to Sentry level
   */
  private mapSeverity(severity: string): Sentry.SeverityLevel {
    switch (severity) {
      case 'fatal':
        return 'fatal';
      case 'error':
        return 'error';
      case 'warning':
        return 'warning';
      case 'info':
        return 'info';
      default:
        return 'error';
    }
  }
}

/**
 * Create Sentry reporter from environment variables
 */
export function createSentryReporter(): SentryReporter | null {
  const dsn = process.env.NEXT_PUBLIC_SENTRY_DSN;
  
  if (!dsn) {
    console.warn('NEXT_PUBLIC_SENTRY_DSN not configured - Sentry error reporting disabled');
    return null;
  }

  return new SentryReporter({
    dsn,
    environment: process.env.NEXT_PUBLIC_SENTRY_ENVIRONMENT || process.env.NODE_ENV,
    release: process.env.NEXT_PUBLIC_SENTRY_RELEASE,
    tracesSampleRate: parseFloat(process.env.NEXT_PUBLIC_SENTRY_TRACES_SAMPLE_RATE || '0.1'),
    replaysSessionSampleRate: parseFloat(process.env.NEXT_PUBLIC_SENTRY_REPLAYS_SESSION_SAMPLE_RATE || '0.1'),
    replaysOnErrorSampleRate: parseFloat(process.env.NEXT_PUBLIC_SENTRY_REPLAYS_ON_ERROR_SAMPLE_RATE || '1.0'),
  });
}
