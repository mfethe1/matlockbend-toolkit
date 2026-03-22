# Observability Guide

Monitoring, logging, and debugging infrastructure for the JiraFlow frontend.

## Table of Contents

- [Overview](#overview)
- [Logging](#logging)
- [Error Tracking](#error-tracking)
- [Performance Monitoring](#performance-monitoring)
- [Analytics](#analytics)
- [Integration Examples](#integration-examples)
- [Production Setup](#production-setup)

---

## Overview

The observability module (`lib/observability/`) provides four core utilities:

| Utility | Purpose | Use Case |
|---------|---------|----------|
| Logger | Structured logging | Debug info, audit trails |
| Error Tracker | Error capture & reporting | Bug detection, crash reports |
| Performance Monitor | Web Vitals & custom metrics | Performance optimization |
| Analytics | User behavior tracking | Product insights |

### Quick Import

```typescript
import {
  logger,
  errorTracker,
  performanceMonitor,
  analytics,
} from '@/lib/observability';
```

---

## Logging

Structured logging with levels, context, and remote transport support.

### Basic Usage

```typescript
import { logger } from '@/lib/observability';

// Log levels
logger.debug('Debug info', { details: 'value' });
logger.info('User action', { userId: '123', action: 'click' });
logger.warn('Potential issue', { warning: 'rate limit approaching' });
logger.error('Operation failed', error, { context: 'checkout' });
```

### Log Levels

| Level | When to Use | Example |
|-------|-------------|---------|
| `debug` | Development debugging | Variable values, flow tracing |
| `info` | Normal operations | User actions, state changes |
| `warn` | Potential problems | Deprecations, approaching limits |
| `error` | Failures | Exceptions, failed operations |

### Child Loggers

Create contextual loggers for specific modules:

```typescript
// Create child logger with context
const billingLogger = logger.child({ module: 'billing' });

billingLogger.info('Processing payment', { amount: 99.99 });
// Output: [INFO] Processing payment { module: 'billing', amount: 99.99 }

// Nest further
const stripeLogger = billingLogger.child({ provider: 'stripe' });
stripeLogger.info('Charge created', { chargeId: 'ch_xxx' });
// Output: [INFO] Charge created { module: 'billing', provider: 'stripe', chargeId: 'ch_xxx' }
```

### Global Context

Add context to all log entries:

```typescript
// Set user context globally
logger.setGlobalContext({
  userId: user.id,
  organizationId: org.id,
  sessionId: session.id,
});

// All subsequent logs include this context
logger.info('Page viewed'); // Automatically includes userId, orgId, sessionId
```

### Custom Configuration

```typescript
import { createLogger } from '@/lib/observability';

const customLogger = createLogger({
  minLevel: 'info',        // Skip debug in production
  timestamps: true,        // Include ISO timestamps
  console: true,           // Output to console
  transports: [],          // Remote log transports
  globalContext: {
    app: 'jiraflow-frontend',
    version: '1.0.0',
  },
});
```

### Remote Log Transport

Ship logs to external services:

```typescript
import { logger, LogTransport, LogEntry } from '@/lib/observability';

// Example: Datadog transport
const datadogTransport: LogTransport = {
  name: 'datadog',
  async send(entry: LogEntry) {
    await fetch('https://http-intake.logs.datadoghq.com/v1/input', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'DD-API-KEY': process.env.DATADOG_API_KEY!,
      },
      body: JSON.stringify({
        message: entry.message,
        level: entry.level,
        timestamp: entry.timestamp,
        ...entry.context,
      }),
    });
  },
};

logger.addTransport(datadogTransport);
```

---

## Error Tracking

Capture, report, and analyze errors with full context.

### Basic Usage

```typescript
import { errorTracker } from '@/lib/observability';

// Capture an error
try {
  await riskyOperation();
} catch (error) {
  errorTracker.captureError(error, {
    tags: { feature: 'checkout' },
    extra: { cartItems: cart.items.length },
  });
}

// Capture a message (non-error)
errorTracker.captureMessage('Unusual behavior detected', 'warning', {
  extra: { behavior: 'multiple rapid clicks' },
});
```

### Error Severity

| Severity | When to Use |
|----------|-------------|
| `fatal` | App crash, unrecoverable |
| `error` | Operation failed, needs attention |
| `warning` | Unexpected but handled |
| `info` | Notable events for tracking |

### User Context

Associate errors with users:

```typescript
// Set when user logs in
errorTracker.setUser({
  id: user.id,
  email: user.email,
  name: user.name,
  role: user.role,
});

// Clear on logout
errorTracker.setUser(null);
```

### Global Tags

Add tags to all error reports:

```typescript
errorTracker.setTags({
  environment: 'production',
  release: '1.2.3',
  region: 'us-west-2',
});
```

### Breadcrumbs

Track user actions leading to errors:

```typescript
// Automatically tracked:
// - Navigation events
// - Unhandled errors
// - Unhandled promise rejections

// Add custom breadcrumbs
errorTracker.addBreadcrumb({
  type: 'click',
  category: 'ui',
  message: 'Clicked submit button',
  data: { buttonId: 'checkout-submit' },
});

errorTracker.addBreadcrumb({
  type: 'http',
  category: 'api',
  message: 'POST /api/checkout',
  data: { status: 200, duration: 342 },
});
```

### React Error Boundary Integration

```tsx
import { captureReactError } from '@/lib/observability';

class ErrorBoundary extends React.Component {
  componentDidCatch(error: Error, errorInfo: React.ErrorInfo) {
    captureReactError(error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return <ErrorFallback />;
    }
    return this.props.children;
  }
}
```

### Wrap Functions

Automatically capture errors from functions:

```typescript
const safeFetch = errorTracker.wrap(
  async (url: string) => {
    const response = await fetch(url);
    return response.json();
  },
  { tags: { type: 'api-call' } }
);

// Errors automatically captured with context
await safeFetch('/api/data');
```

### External Reporter Integration

Connect to Sentry, Bugsnag, etc.:

```typescript
import { errorTracker, ErrorReporter, ErrorReport } from '@/lib/observability';
import * as Sentry from '@sentry/nextjs';

const sentryReporter: ErrorReporter = {
  name: 'sentry',
  report(report: ErrorReport) {
    Sentry.captureException(new Error(report.error.message), {
      tags: report.context.tags,
      extra: report.context.extra,
      user: report.context.user,
      fingerprint: report.context.fingerprint,
    });
  },
};

errorTracker.addReporter(sentryReporter);
```

### Configuration

```typescript
import { createErrorTracker } from '@/lib/observability';

const tracker = createErrorTracker({
  enabled: process.env.NODE_ENV === 'production',
  maxBreadcrumbs: 50,
  sampleRate: 1.0, // Capture 100% of errors
  ignorePatterns: [
    /ResizeObserver loop/i,  // Browser noise
    /Script error/i,          // Cross-origin errors
    /Loading chunk/i,         // Code splitting errors
  ],
  release: process.env.NEXT_PUBLIC_VERSION,
  environment: process.env.NODE_ENV,
});
```

---

## Performance Monitoring

Track Web Vitals and custom performance metrics.

### Web Vitals

Automatically track Core Web Vitals:

```typescript
import { performanceMonitor } from '@/lib/observability';

// Web Vitals are automatically collected:
// - LCP (Largest Contentful Paint)
// - FID (First Input Delay)
// - CLS (Cumulative Layout Shift)
// - FCP (First Contentful Paint)
// - TTFB (Time to First Byte)

// Add custom reporter
performanceMonitor.addReporter({
  name: 'analytics',
  report(metric) {
    analytics.track('web_vital', {
      name: metric.name,
      value: metric.value,
      rating: metric.rating,
    });
  },
});
```

### Custom Timers

Measure specific operations:

```typescript
// Simple timer
const endTimer = performanceMonitor.startTimer('api-call');
await fetchData();
endTimer(); // Logs duration

// Timer with metadata
const endTimer = performanceMonitor.startTimer('checkout-flow', {
  step: 'payment',
  provider: 'stripe',
});
await processPayment();
const duration = endTimer();
console.log(`Payment took ${duration}ms`);
```

### Mark and Measure

Use browser Performance API:

```typescript
// Mark start point
performanceMonitor.mark('render-start');

// ... do work ...

// Mark end and measure
performanceMonitor.mark('render-end');
performanceMonitor.measure('render-duration', 'render-start', 'render-end');
```

### Performance Budgets

Set thresholds and get alerts:

```typescript
performanceMonitor.configure({
  budgets: {
    LCP: 2500,    // Alert if LCP > 2.5s
    FID: 100,     // Alert if FID > 100ms
    CLS: 0.1,     // Alert if CLS > 0.1
  },
  onBudgetExceeded: (metric, budget) => {
    logger.warn(`Performance budget exceeded: ${metric.name}`, {
      value: metric.value,
      budget,
      exceeded: metric.value - budget,
    });
  },
});
```

---

## Analytics

Track user behavior and product usage.

### Basic Events

```typescript
import { analytics } from '@/lib/observability';

// Track events
analytics.track('button_clicked', {
  buttonId: 'submit',
  page: '/checkout',
});

analytics.track('form_submitted', {
  formName: 'registration',
  fields: 5,
  duration: 12500,
});
```

### User Identification

```typescript
// Identify user
analytics.identify(user.id, {
  email: user.email,
  name: user.name,
  plan: subscription.plan,
  createdAt: user.createdAt,
});

// Reset on logout
analytics.reset();
```

### Page Views

```typescript
// Track page views
analytics.page('Dashboard', {
  path: '/dashboard',
  referrer: document.referrer,
});

// With Next.js App Router
'use client';
import { usePathname } from 'next/navigation';
import { useEffect } from 'react';
import { analytics } from '@/lib/observability';

export function AnalyticsProvider({ children }) {
  const pathname = usePathname();

  useEffect(() => {
    analytics.page(pathname);
  }, [pathname]);

  return children;
}
```

### Standard Events

Use predefined event names for consistency:

```typescript
import { analytics, ANALYTICS_EVENTS } from '@/lib/observability';

// Authentication
analytics.track(ANALYTICS_EVENTS.SIGNUP_STARTED);
analytics.track(ANALYTICS_EVENTS.SIGNUP_COMPLETED, { method: 'email' });
analytics.track(ANALYTICS_EVENTS.LOGIN, { method: 'google' });
analytics.track(ANALYTICS_EVENTS.LOGOUT);

// Billing
analytics.track(ANALYTICS_EVENTS.PLAN_SELECTED, { plan: 'team' });
analytics.track(ANALYTICS_EVENTS.CHECKOUT_STARTED);
analytics.track(ANALYTICS_EVENTS.CHECKOUT_COMPLETED, { revenue: 299 });
analytics.track(ANALYTICS_EVENTS.SUBSCRIPTION_CANCELLED);

// Features
analytics.track(ANALYTICS_EVENTS.FEATURE_USED, { feature: 'ai-triage' });
```

### External Provider Integration

Connect to Segment, Mixpanel, etc.:

```typescript
import { analytics, AnalyticsProvider } from '@/lib/observability';
import mixpanel from 'mixpanel-browser';

const mixpanelProvider: AnalyticsProvider = {
  name: 'mixpanel',
  track(event, properties) {
    mixpanel.track(event, properties);
  },
  identify(userId, traits) {
    mixpanel.identify(userId);
    mixpanel.people.set(traits);
  },
  page(name, properties) {
    mixpanel.track('Page Viewed', { name, ...properties });
  },
  reset() {
    mixpanel.reset();
  },
};

analytics.addProvider(mixpanelProvider);
```

---

## Integration Examples

### Complete Setup

```typescript
// lib/observability/setup.ts
import {
  logger,
  errorTracker,
  performanceMonitor,
  analytics,
} from '@/lib/observability';

export function initializeObservability() {
  // Set global context
  logger.setGlobalContext({
    app: 'jiraflow-frontend',
    version: process.env.NEXT_PUBLIC_VERSION,
  });

  // Configure error tracking
  errorTracker.setTags({
    environment: process.env.NODE_ENV,
    release: process.env.NEXT_PUBLIC_VERSION,
  });

  // Set up performance budgets
  performanceMonitor.configure({
    budgets: {
      LCP: 2500,
      FID: 100,
      CLS: 0.1,
    },
  });

  // Connect analytics
  if (process.env.NODE_ENV === 'production') {
    // Add production providers
  }
}
```

### API Request Logging

```typescript
import { logger, errorTracker, performanceMonitor } from '@/lib/observability';

async function apiRequest<T>(url: string, options?: RequestInit): Promise<T> {
  const requestId = crypto.randomUUID();
  const endTimer = performanceMonitor.startTimer('api-request', { url });

  logger.debug('API request started', { requestId, url, method: options?.method });

  errorTracker.addBreadcrumb({
    type: 'http',
    category: 'api',
    message: `${options?.method || 'GET'} ${url}`,
  });

  try {
    const response = await fetch(url, options);
    const duration = endTimer();

    logger.info('API request completed', {
      requestId,
      url,
      status: response.status,
      duration,
    });

    if (!response.ok) {
      throw new ApiError(response.status, await response.text());
    }

    return response.json();
  } catch (error) {
    endTimer();
    logger.error('API request failed', error, { requestId, url });
    errorTracker.captureError(error as Error, {
      tags: { type: 'api-error' },
      extra: { url, requestId },
    });
    throw error;
  }
}
```

### User Session Tracking

```typescript
import { logger, errorTracker, analytics } from '@/lib/observability';

function onUserLogin(user: User) {
  // Set context everywhere
  logger.setGlobalContext({ userId: user.id });
  errorTracker.setUser({
    id: user.id,
    email: user.email,
    name: user.name,
  });
  analytics.identify(user.id, {
    email: user.email,
    plan: user.subscription?.plan,
  });

  // Track event
  analytics.track('login', { method: 'email' });
  logger.info('User logged in', { userId: user.id });
}

function onUserLogout() {
  logger.info('User logged out');
  analytics.track('logout');

  // Clear context
  logger.setGlobalContext({});
  errorTracker.setUser(null);
  analytics.reset();
}
```

---

## Production Setup

### Environment Variables

```env
# Observability
NEXT_PUBLIC_VERSION=1.0.0
NEXT_PUBLIC_SENTRY_DSN=https://xxx@sentry.io/123
NEXT_PUBLIC_MIXPANEL_TOKEN=xxx
DATADOG_API_KEY=xxx

# Feature flags
NEXT_PUBLIC_ENABLE_ANALYTICS=true
NEXT_PUBLIC_ENABLE_ERROR_TRACKING=true
```

### Next.js Integration

```typescript
// app/providers.tsx
'use client';

import { useEffect } from 'react';
import { initializeObservability } from '@/lib/observability/setup';

export function ObservabilityProvider({ children }: { children: React.ReactNode }) {
  useEffect(() => {
    initializeObservability();
  }, []);

  return <>{children}</>;
}
```

### Sentry Setup (Example)

```typescript
// sentry.client.config.ts
import * as Sentry from '@sentry/nextjs';
import { errorTracker } from '@/lib/observability';

Sentry.init({
  dsn: process.env.NEXT_PUBLIC_SENTRY_DSN,
  environment: process.env.NODE_ENV,
  release: process.env.NEXT_PUBLIC_VERSION,
});

// Connect to our error tracker
errorTracker.addReporter({
  name: 'sentry',
  report(report) {
    Sentry.captureException(new Error(report.error.message), {
      tags: report.context.tags,
      extra: { ...report.context.extra, breadcrumbs: report.breadcrumbs },
      user: report.context.user,
    });
  },
});
```

### Vercel Analytics (Example)

```typescript
// app/layout.tsx
import { Analytics } from '@vercel/analytics/react';
import { SpeedInsights } from '@vercel/speed-insights/next';

export default function RootLayout({ children }) {
  return (
    <html>
      <body>
        {children}
        <Analytics />
        <SpeedInsights />
      </body>
    </html>
  );
}
```

---

## Best Practices

### 1. Log Meaningful Context

```typescript
// Bad
logger.info('Error occurred');

// Good
logger.error('Payment processing failed', error, {
  userId: user.id,
  orderId: order.id,
  amount: order.total,
  provider: 'stripe',
});
```

### 2. Use Appropriate Log Levels

```typescript
// Debug: Development only, verbose
logger.debug('Component rendered', { props });

// Info: Normal operations
logger.info('User completed checkout', { orderId });

// Warn: Potential issues, not errors
logger.warn('API rate limit at 80%', { remaining: 200 });

// Error: Actual failures
logger.error('Database connection failed', error);
```

### 3. Add Breadcrumbs Before Risky Operations

```typescript
errorTracker.addBreadcrumb({
  type: 'custom',
  category: 'payment',
  message: 'Starting payment processing',
  data: { amount: 99.99 },
});

await processPayment(); // If this fails, we have context
```

### 4. Track Business Metrics

```typescript
// Track conversion funnel
analytics.track('funnel_step', {
  funnel: 'signup',
  step: 'email_verified',
  stepNumber: 2,
});

// Track feature usage
analytics.track('feature_used', {
  feature: 'ai_suggestions',
  count: suggestions.length,
});
```

### 5. Respect User Privacy

```typescript
// Don't log sensitive data
logger.info('User updated profile', {
  userId: user.id,
  fieldsUpdated: ['name', 'avatar'], // Not the actual values
});

// Mask PII in error reports
errorTracker.configure({
  beforeSend: (report) => {
    // Remove sensitive data
    delete report.context.extra?.creditCard;
    return report;
  },
});
```
