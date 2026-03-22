/**
 * @fileoverview MSW Server Setup
 *
 * Configures Mock Service Worker for network-level API mocking in tests.
 * Provides server setup, utilities, and lifecycle management.
 *
 * @module __tests__/utils/msw-server
 *
 * @example
 * // In your test file
 * import { server, resetServer, setServerError } from '@/__tests__/utils/msw-server';
 *
 * // MSW is already configured via jest.setup.js
 * // Just use the utilities as needed:
 *
 * test('handles API error', async () => {
 *   setServerError('/auth/login', 401, 'Invalid credentials');
 *   // ... test error handling
 * });
 */

import { setupServer, SetupServer } from 'msw/node';
import { http, HttpResponse, RequestHandler } from 'msw';
import {
  handlers,
  configureMSW,
  resetMSWConfig,
  authHandlers,
  billingHandlers,
  ticketHandlers,
  organizationHandlers,
} from './msw-handlers';

// =============================================================================
// Server Instance
// =============================================================================

/**
 * MSW server instance for Node.js (Jest) tests
 */
export const server: SetupServer = setupServer(...handlers);

// =============================================================================
// Server Lifecycle
// =============================================================================

/**
 * Start the MSW server
 * Call in beforeAll()
 */
export function startServer(): void {
  server.listen({
    onUnhandledRequest: 'warn',
  });
}

/**
 * Reset server handlers to defaults
 * Call in afterEach()
 */
export function resetServer(): void {
  server.resetHandlers();
  resetMSWConfig();
}

/**
 * Close the MSW server
 * Call in afterAll()
 */
export function closeServer(): void {
  server.close();
}

// =============================================================================
// Handler Utilities
// =============================================================================

/**
 * Add a custom handler to the server
 */
export function addHandler(handler: RequestHandler): void {
  server.use(handler);
}

/**
 * Add multiple handlers to the server
 */
export function addHandlers(...newHandlers: RequestHandler[]): void {
  server.use(...newHandlers);
}

/**
 * Replace all handlers with a new set
 */
export function setHandlers(...newHandlers: RequestHandler[]): void {
  server.resetHandlers(...newHandlers);
}

/**
 * Set server delay for all responses
 */
export function setServerDelay(delayMs: number): void {
  configureMSW({ delay: delayMs });
  // Reset with same handlers to apply delay
  server.resetHandlers(...handlers);
}

// =============================================================================
// Error Simulation Utilities
// =============================================================================

/**
 * Set a specific endpoint to return an error
 */
export function setServerError(
  path: string,
  status: number = 500,
  message: string = 'Internal Server Error'
): void {
  const baseUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
  const fullPath = path.startsWith('/api') ? `${baseUrl}${path}` : `${baseUrl}/api/v1${path}`;

  server.use(
    http.get(fullPath, () => {
      return HttpResponse.json({ detail: message }, { status });
    }),
    http.post(fullPath, () => {
      return HttpResponse.json({ detail: message }, { status });
    }),
    http.patch(fullPath, () => {
      return HttpResponse.json({ detail: message }, { status });
    }),
    http.delete(fullPath, () => {
      return HttpResponse.json({ detail: message }, { status });
    })
  );
}

/**
 * Make an endpoint timeout
 */
export function setServerTimeout(path: string, timeoutMs: number = 30000): void {
  const baseUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
  const fullPath = path.startsWith('/api') ? `${baseUrl}${path}` : `${baseUrl}/api/v1${path}`;

  server.use(
    http.get(fullPath, async () => {
      await new Promise((resolve) => setTimeout(resolve, timeoutMs));
      return HttpResponse.json({});
    }),
    http.post(fullPath, async () => {
      await new Promise((resolve) => setTimeout(resolve, timeoutMs));
      return HttpResponse.json({});
    })
  );
}

/**
 * Make an endpoint return network error
 */
export function setNetworkError(path: string): void {
  const baseUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
  const fullPath = path.startsWith('/api') ? `${baseUrl}${path}` : `${baseUrl}/api/v1${path}`;

  server.use(
    http.get(fullPath, () => {
      return HttpResponse.error();
    }),
    http.post(fullPath, () => {
      return HttpResponse.error();
    })
  );
}

// =============================================================================
// Response Override Utilities
// =============================================================================

/**
 * Override a specific endpoint with a custom response
 */
export function overrideResponse<T>(
  method: 'get' | 'post' | 'patch' | 'put' | 'delete',
  path: string,
  response: T,
  status: number = 200
): void {
  const baseUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
  const fullPath = path.startsWith('/api') ? `${baseUrl}${path}` : `${baseUrl}/api/v1${path}`;

  server.use(
    http[method](fullPath, () => {
      return HttpResponse.json(response, { status });
    })
  );
}

/**
 * Override auth user response
 */
export function overrideUser(user: Record<string, unknown>): void {
  overrideResponse('get', '/auth/me', user);
}

/**
 * Override organization response
 */
export function overrideOrganization(org: Record<string, unknown>): void {
  overrideResponse('get', '/organizations/current', org);
}

/**
 * Override subscription response
 */
export function overrideSubscription(sub: Record<string, unknown>): void {
  overrideResponse('get', '/billing/subscription', sub);
}

// =============================================================================
// Request Tracking
// =============================================================================

interface TrackedRequest {
  method: string;
  url: string;
  body?: unknown;
  timestamp: number;
}

const trackedRequests: TrackedRequest[] = [];

/**
 * Enable request tracking for debugging
 */
export function enableRequestTracking(): void {
  server.events.on('request:start', ({ request }) => {
    request.clone().json().then((body) => {
      trackedRequests.push({
        method: request.method,
        url: request.url,
        body,
        timestamp: Date.now(),
      });
    }).catch(() => {
      // No body
      trackedRequests.push({
        method: request.method,
        url: request.url,
        timestamp: Date.now(),
      });
    });
  });
}

/**
 * Get tracked requests
 */
export function getTrackedRequests(): TrackedRequest[] {
  return [...trackedRequests];
}

/**
 * Clear tracked requests
 */
export function clearTrackedRequests(): void {
  trackedRequests.length = 0;
}

/**
 * Find requests matching a pattern
 */
export function findRequests(pattern: string | RegExp): TrackedRequest[] {
  return trackedRequests.filter((req) => {
    if (typeof pattern === 'string') {
      return req.url.includes(pattern);
    }
    return pattern.test(req.url);
  });
}

// =============================================================================
// Scenario Utilities
// =============================================================================

/**
 * Set up unauthenticated scenario
 */
export function setupUnauthenticated(): void {
  setServerError('/auth/me', 401, 'Not authenticated');
}

/**
 * Set up no subscription scenario
 */
export function setupNoSubscription(): void {
  setServerError('/billing/subscription', 404, 'No subscription found');
}

/**
 * Set up expired trial scenario
 */
export function setupExpiredTrial(): void {
  overrideResponse('get', '/billing/subscription', {
    id: 'sub_expired',
    plan_id: 'starter',
    status: 'past_due',
    trial_ends_at: new Date(Date.now() - 86400000).toISOString(),
    current_period_end: new Date(Date.now() - 86400000).toISOString(),
  });
}

/**
 * Set up usage limit exceeded scenario
 */
export function setupUsageLimitExceeded(): void {
  overrideResponse('get', '/billing/usage', {
    tickets_created: 1000,
    tickets_limit: 500,
    repos_connected: 10,
    repos_limit: 5,
    seats_used: 15,
    seats_limit: 10,
    period_start: new Date().toISOString(),
    period_end: new Date(Date.now() + 30 * 86400000).toISOString(),
  });
}

// =============================================================================
// Handler Subsets for Partial Mocking
// =============================================================================

export {
  authHandlers,
  billingHandlers,
  ticketHandlers,
  organizationHandlers,
};

// =============================================================================
// Default Export
// =============================================================================

export default {
  server,
  startServer,
  resetServer,
  closeServer,
  addHandler,
  addHandlers,
  setHandlers,
  setServerDelay,
  setServerError,
  setServerTimeout,
  setNetworkError,
  overrideResponse,
  overrideUser,
  overrideOrganization,
  overrideSubscription,
  enableRequestTracking,
  getTrackedRequests,
  clearTrackedRequests,
  findRequests,
  setupUnauthenticated,
  setupNoSubscription,
  setupExpiredTrial,
  setupUsageLimitExceeded,
};
