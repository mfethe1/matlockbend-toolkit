# Reliability Guide

Patterns and utilities for building a resilient frontend application.

## Table of Contents

- [Overview](#overview)
- [Network Status Detection](#network-status-detection)
- [Retry Logic](#retry-logic)
- [Circuit Breaker](#circuit-breaker)
- [Request Caching](#request-caching)
- [Graceful Degradation](#graceful-degradation)
- [Error Recovery](#error-recovery)
- [Monitoring](#monitoring)

---

## Overview

The reliability module (`lib/reliability/`) provides four core utilities:

| Utility | Purpose | When to Use |
|---------|---------|-------------|
| Network Status | Detect online/offline state | Show offline banners, queue actions |
| Retry Logic | Retry failed requests | Transient failures, network issues |
| Circuit Breaker | Stop requests to failing services | Cascading failure prevention |
| Request Cache | Cache and deduplicate requests | Reduce redundant API calls |

### Import

```typescript
import {
  // Network status
  useNetworkStatus,
  OfflineBanner,

  // Retry logic
  retry,
  withRetry,
  createRetryableFetch,

  // Circuit breaker
  CircuitBreaker,
  withCircuitBreaker,
  circuitBreakerRegistry,

  // Request caching
  RequestCache,
  withCache,
  withDedupe,
} from '@/lib/reliability';
```

---

## Network Status Detection

Detect when users go offline and handle connectivity issues gracefully.

### Basic Usage

```tsx
import { useNetworkStatus, OfflineBanner } from '@/lib/reliability';

function App() {
  const { isOnline, isConnected, checkConnectivity } = useNetworkStatus();

  return (
    <>
      <OfflineBanner />

      {!isConnected && (
        <button onClick={checkConnectivity}>
          Check Connection
        </button>
      )}

      <MainContent />
    </>
  );
}
```

### Network Status Object

```typescript
interface NetworkStatus {
  isOnline: boolean;      // Browser online/offline event
  isConnected: boolean;   // Actual API connectivity
  lastConnectedAt: Date | null;
  disconnectedFor: number; // Milliseconds
}
```

### Health Check Configuration

```typescript
import { getNetworkStatusManager } from '@/lib/reliability';

// Set custom health check endpoint
const manager = getNetworkStatusManager();
manager.setHealthCheckUrl('/api/v1/health');
```

### Handling Offline State

```tsx
function SubmitButton({ onSubmit }) {
  const { isOnline } = useNetworkStatus();

  if (!isOnline) {
    return (
      <Button disabled title="You're offline">
        Submit (Offline)
      </Button>
    );
  }

  return <Button onClick={onSubmit}>Submit</Button>;
}
```

---

## Retry Logic

Automatically retry failed operations with exponential backoff.

### Basic Retry

```typescript
import { retry } from '@/lib/reliability';

// Retry up to 3 times with exponential backoff
const data = await retry(() => fetchData('/api/data'));
```

### Custom Configuration

```typescript
const data = await retry(
  () => fetchData('/api/data'),
  {
    maxAttempts: 5,        // Try 5 times
    baseDelay: 1000,       // Start with 1 second
    maxDelay: 30000,       // Cap at 30 seconds
    backoffMultiplier: 2,  // Double each time
    jitter: true,          // Add randomness
    onRetry: (error, attempt, delay) => {
      console.log(`Retry ${attempt} in ${delay}ms:`, error.message);
    },
  }
);
```

### Retry Patterns

```typescript
// Linear backoff (fixed delay)
import { retryLinear } from '@/lib/reliability';

const data = await retryLinear(
  () => fetchData('/api/data'),
  { maxAttempts: 3, delay: 1000 }
);

// Only retry network errors
import { retryOnNetworkError } from '@/lib/reliability';

const data = await retryOnNetworkError(() => fetchData('/api/data'));
```

### Wrap Functions with Retry

```typescript
import { withRetry } from '@/lib/reliability';

// Create a retryable version of any async function
const fetchWithRetry = withRetry(fetchData, { maxAttempts: 3 });

// Use it like the original
const data = await fetchWithRetry('/api/data');
```

### Retryable Fetch

```typescript
import { createRetryableFetch } from '@/lib/reliability';

// Create a fetch with built-in retry
const fetchWithRetry = createRetryableFetch({ maxAttempts: 3 });

// Use like regular fetch
const response = await fetchWithRetry('/api/data');
```

### Abort Retries

```typescript
const controller = new AbortController();

// Start retry operation
const promise = retry(
  () => fetchData('/api/data'),
  { signal: controller.signal }
);

// Cancel after 5 seconds
setTimeout(() => controller.abort(), 5000);
```

### Custom Retry Logic

```typescript
const data = await retry(
  () => fetchData('/api/data'),
  {
    isRetryable: (error, attempt) => {
      // Don't retry authentication errors
      if (error.message.includes('401')) return false;

      // Only retry first 2 attempts for rate limits
      if (error.message.includes('429') && attempt > 2) return false;

      // Retry everything else
      return true;
    },
  }
);
```

---

## Circuit Breaker

Prevent cascading failures by stopping requests to failing services.

### Concept

```
States:
┌──────────────────────────────────────────────────────┐
│                                                      │
│   CLOSED ──(failures)──> OPEN ──(timeout)──> HALF_OPEN
│      ^                                          │
│      └─────────(success)────────────────────────┘
│                                                      │
└──────────────────────────────────────────────────────┘

CLOSED: Normal operation, requests flow through
OPEN: Service failing, reject requests immediately
HALF_OPEN: Testing if service recovered
```

### Basic Usage

```typescript
import { CircuitBreaker } from '@/lib/reliability';

const breaker = new CircuitBreaker('payment-api', {
  failureThreshold: 5,    // Open after 5 failures
  recoveryTimeout: 30000, // Try again after 30s
  successThreshold: 2,    // Close after 2 successes
});

async function processPayment(data) {
  return breaker.execute(() => paymentApi.charge(data));
}
```

### Using the Registry

```typescript
import { circuitBreakerRegistry } from '@/lib/reliability';

// Get or create circuit breakers by name
const authBreaker = circuitBreakerRegistry.get('auth-api');
const billingBreaker = circuitBreakerRegistry.get('billing-api');

// View all circuit breaker states
const stats = circuitBreakerRegistry.getAllStats();
console.log(stats);
// {
//   'auth-api': { state: 'CLOSED', failureCount: 0, ... },
//   'billing-api': { state: 'OPEN', failureCount: 5, retryAfter: 25000, ... }
// }
```

### Function Wrapper

```typescript
import { withCircuitBreaker } from '@/lib/reliability';

// Wrap any async function
const fetchBilling = withCircuitBreaker(
  'billing-api',
  async (userId: string) => {
    const response = await fetch(`/api/billing/${userId}`);
    return response.json();
  }
);

// Use it normally
const billing = await fetchBilling('user-123');
```

### Handle Circuit Open

```typescript
import { CircuitOpenError } from '@/lib/reliability';

try {
  await breaker.execute(() => fetchData());
} catch (error) {
  if (error instanceof CircuitOpenError) {
    // Show user-friendly message
    toast.error(`Service temporarily unavailable. Retry in ${Math.ceil(error.retryAfter / 1000)}s`);

    // Use cached data or fallback
    return getCachedData();
  }
  throw error;
}
```

### Monitor State Changes

```typescript
const breaker = new CircuitBreaker('api', {
  onStateChange: (from, to, serviceName) => {
    console.log(`Circuit ${serviceName}: ${from} -> ${to}`);

    if (to === 'OPEN') {
      // Alert operations team
      alertOps(`Circuit breaker opened for ${serviceName}`);
    }
  },
});
```

---

## Request Caching

Cache responses and deduplicate concurrent requests.

### Response Caching

```typescript
import { withCache } from '@/lib/reliability';

// Cache responses for 5 minutes
const fetchUser = withCache(
  async (userId: string) => {
    const response = await fetch(`/api/users/${userId}`);
    return response.json();
  },
  {
    ttl: 5 * 60 * 1000, // 5 minutes
    keyGenerator: (userId) => `user:${userId}`,
  }
);

// First call: fetches from API
const user1 = await fetchUser('123');

// Second call: returns cached response
const user2 = await fetchUser('123');
```

### Request Deduplication

```typescript
import { withDedupe } from '@/lib/reliability';

// Deduplicate concurrent requests
const fetchProfile = withDedupe(
  async () => {
    const response = await fetch('/api/profile');
    return response.json();
  }
);

// These all make ONE request
const [a, b, c] = await Promise.all([
  fetchProfile(),
  fetchProfile(),
  fetchProfile(),
]);
```

### Cache Invalidation

```typescript
import { requestCache } from '@/lib/reliability';

// Invalidate specific key
requestCache.invalidate('user:123');

// Invalidate by pattern
requestCache.invalidateMatching(/^user:/);

// Clear all cache
requestCache.clear();
```

---

## Graceful Degradation

Strategies for handling failures gracefully.

### Fallback Data

```tsx
function UserProfile({ userId }) {
  const { data, error, isLoading } = useQuery({
    queryKey: ['user', userId],
    queryFn: () => fetchUser(userId),
    // Use stale data while revalidating
    staleTime: 5 * 60 * 1000,
    // Keep previous data on error
    placeholderData: keepPreviousData,
  });

  if (error && !data) {
    return <FallbackProfile />;
  }

  return <Profile data={data} isStale={error && data} />;
}
```

### Feature Degradation

```tsx
function Dashboard() {
  const { isConnected } = useNetworkStatus();
  const circuitState = circuitBreakerRegistry.get('analytics-api').getState();

  return (
    <div>
      {/* Always show core features */}
      <TicketList />
      <CreateTicket />

      {/* Gracefully degrade non-critical features */}
      {isConnected && circuitState !== 'OPEN' ? (
        <AnalyticsDashboard />
      ) : (
        <AnalyticsUnavailable />
      )}
    </div>
  );
}
```

### Offline-First Patterns

```tsx
import { useNetworkStatus } from '@/lib/reliability';

function CreateTicketForm() {
  const { isOnline } = useNetworkStatus();
  const [pendingTickets, setPendingTickets] = useState<Ticket[]>([]);

  const handleSubmit = async (data: TicketData) => {
    if (!isOnline) {
      // Queue for later
      setPendingTickets(prev => [...prev, { ...data, pending: true }]);
      toast.info('Ticket will be created when you\'re back online');
      return;
    }

    await createTicket(data);
  };

  // Sync when back online
  useEffect(() => {
    if (isOnline && pendingTickets.length > 0) {
      syncPendingTickets(pendingTickets);
      setPendingTickets([]);
    }
  }, [isOnline, pendingTickets]);

  return <Form onSubmit={handleSubmit} />;
}
```

---

## Error Recovery

Patterns for recovering from errors.

### Auto-Recovery

```typescript
import { retry, CircuitBreaker } from '@/lib/reliability';

const breaker = new CircuitBreaker('api');

async function fetchWithRecovery<T>(url: string): Promise<T> {
  return retry(
    () => breaker.execute(() => fetch(url).then(r => r.json())),
    {
      maxAttempts: 3,
      isRetryable: (error) => {
        // Don't retry if circuit is open
        if (error.name === 'CircuitOpenError') return false;
        return true;
      },
    }
  );
}
```

### User-Initiated Recovery

```tsx
function DataSection() {
  const { data, error, refetch, isRefetching } = useQuery({
    queryKey: ['data'],
    queryFn: fetchData,
    retry: false, // We'll handle retry UI
  });

  if (error) {
    return (
      <ErrorCard>
        <p>Failed to load data</p>
        <Button
          onClick={() => refetch()}
          disabled={isRefetching}
        >
          {isRefetching ? 'Retrying...' : 'Try Again'}
        </Button>
      </ErrorCard>
    );
  }

  return <DataDisplay data={data} />;
}
```

---

## Monitoring

Track reliability metrics for observability.

### Circuit Breaker Monitoring

```typescript
import { circuitBreakerRegistry } from '@/lib/reliability';
import { analytics } from '@/lib/observability';

// Set up monitoring for all circuit breakers
circuitBreakerRegistry.setDefaultConfig({
  onStateChange: (from, to, serviceName) => {
    analytics.track('circuit_breaker_state_change', {
      service: serviceName,
      fromState: from,
      toState: to,
      timestamp: Date.now(),
    });

    if (to === 'OPEN') {
      // Log to error tracking
      errorTracking.captureMessage(`Circuit breaker opened: ${serviceName}`, {
        level: 'warning',
        tags: { service: serviceName },
      });
    }
  },
});
```

### Retry Monitoring

```typescript
import { retry } from '@/lib/reliability';
import { analytics } from '@/lib/observability';

const data = await retry(
  () => fetchData('/api/data'),
  {
    onRetry: (error, attempt, delay) => {
      analytics.track('api_retry', {
        endpoint: '/api/data',
        attempt,
        delay,
        error: error.message,
      });
    },
  }
);
```

### Health Dashboard

```tsx
import { circuitBreakerRegistry, useNetworkStatus } from '@/lib/reliability';

function HealthDashboard() {
  const { isOnline, isConnected } = useNetworkStatus();
  const [stats, setStats] = useState({});

  useEffect(() => {
    const interval = setInterval(() => {
      setStats(circuitBreakerRegistry.getAllStats());
    }, 5000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div>
      <h2>System Health</h2>

      <StatusIndicator
        label="Network"
        status={isOnline ? 'healthy' : 'offline'}
      />
      <StatusIndicator
        label="API Connection"
        status={isConnected ? 'healthy' : 'degraded'}
      />

      <h3>Service Status</h3>
      {Object.entries(stats).map(([service, stat]) => (
        <StatusIndicator
          key={service}
          label={service}
          status={stat.state === 'CLOSED' ? 'healthy' : 'degraded'}
          detail={stat.state}
        />
      ))}
    </div>
  );
}
```

---

## Best Practices

### 1. Layer Your Defenses

```typescript
// Combine retry, circuit breaker, and caching
const fetchData = withCache(
  withRetry(
    withCircuitBreaker('api', async (url: string) => {
      const response = await fetch(url);
      return response.json();
    }),
    { maxAttempts: 3 }
  ),
  { ttl: 60000 }
);
```

### 2. Configure Per-Service

```typescript
// Critical services: aggressive retry, tight circuit breaker
const authBreaker = circuitBreakerRegistry.get('auth', {
  failureThreshold: 3,
  recoveryTimeout: 10000,
});

// Non-critical services: fewer retries, longer recovery
const analyticsBreaker = circuitBreakerRegistry.get('analytics', {
  failureThreshold: 10,
  recoveryTimeout: 60000,
});
```

### 3. Always Provide Fallbacks

```tsx
function Component() {
  try {
    return <PrimaryFeature />;
  } catch {
    return <FallbackFeature />;
  }
}
```

### 4. Test Failure Scenarios

```typescript
// In tests, simulate failures
const breaker = circuitBreakerRegistry.get('test-service');
breaker.forceOpen();

// Verify graceful handling
expect(await fetchData()).toBe(fallbackValue);
```
