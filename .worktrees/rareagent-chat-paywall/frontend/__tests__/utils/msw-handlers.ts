/**
 * @fileoverview MSW Request Handlers
 *
 * Mock Service Worker handlers for network-level API mocking.
 * Provides realistic API responses for testing without network requests.
 *
 * @module __tests__/utils/msw-handlers
 *
 * @example
 * import { handlers, authHandlers, billingHandlers } from '@/__tests__/utils/msw-handlers';
 * import { setupServer } from 'msw/node';
 *
 * const server = setupServer(...handlers);
 * beforeAll(() => server.listen());
 * afterEach(() => server.resetHandlers());
 * afterAll(() => server.close());
 */

import { http, HttpResponse, delay } from 'msw';
import {
  createMockUser,
  createMockOrganization,
  createMockPlan,
  createMockSubscription,
  createMockUsage,
  createMockInvoice,
  createMockTicket,
} from './mock-factories';

// =============================================================================
// Types
// =============================================================================

export interface MockServerConfig {
  /** Base URL for API requests */
  baseUrl?: string;
  /** Default delay for responses (ms) */
  delay?: number;
  /** Whether to simulate errors for specific endpoints */
  errorEndpoints?: string[];
}

// =============================================================================
// Configuration
// =============================================================================

const DEFAULT_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
const DEFAULT_DELAY = 0;

let config: MockServerConfig = {
  baseUrl: DEFAULT_BASE_URL,
  delay: DEFAULT_DELAY,
  errorEndpoints: [],
};

/**
 * Configure MSW handlers
 */
export function configureMSW(newConfig: Partial<MockServerConfig>): void {
  config = { ...config, ...newConfig };
}

/**
 * Reset MSW configuration to defaults
 */
export function resetMSWConfig(): void {
  config = {
    baseUrl: DEFAULT_BASE_URL,
    delay: DEFAULT_DELAY,
    errorEndpoints: [],
  };
}

// =============================================================================
// Helper Functions
// =============================================================================

function apiUrl(path: string): string {
  return `${config.baseUrl}/api/v1${path}`;
}

function shouldError(path: string): boolean {
  return config.errorEndpoints?.some((ep) => path.includes(ep)) ?? false;
}

async function maybeDelay(): Promise<void> {
  if (config.delay && config.delay > 0) {
    await delay(config.delay);
  }
}

// =============================================================================
// Auth Handlers
// =============================================================================

export const authHandlers = [
  // Login
  http.post(apiUrl('/auth/login'), async ({ request }) => {
    await maybeDelay();

    if (shouldError('/auth/login')) {
      return HttpResponse.json(
        { detail: 'Invalid credentials' },
        { status: 401 }
      );
    }

    const body = await request.json() as { email: string; password: string };
    const user = createMockUser({ email: body.email });

    return HttpResponse.json({
      access_token: 'mock-access-token',
      refresh_token: 'mock-refresh-token',
      token_type: 'bearer',
      user,
    });
  }),

  // Register
  http.post(apiUrl('/auth/register'), async ({ request }) => {
    await maybeDelay();

    if (shouldError('/auth/register')) {
      return HttpResponse.json(
        { detail: 'Email already registered' },
        { status: 400 }
      );
    }

    const body = await request.json() as { email: string; password: string; name: string };
    const user = createMockUser({ email: body.email, name: body.name });
    const organization = createMockOrganization();

    return HttpResponse.json({
      user,
      organization,
      access_token: 'mock-access-token',
      refresh_token: 'mock-refresh-token',
    });
  }),

  // Refresh token
  http.post(apiUrl('/auth/refresh'), async () => {
    await maybeDelay();

    return HttpResponse.json({
      access_token: 'mock-refreshed-access-token',
      refresh_token: 'mock-refreshed-refresh-token',
      token_type: 'bearer',
    });
  }),

  // Logout
  http.post(apiUrl('/auth/logout'), async () => {
    await maybeDelay();
    return HttpResponse.json({ success: true });
  }),

  // Current user
  http.get(apiUrl('/auth/me'), async () => {
    await maybeDelay();

    if (shouldError('/auth/me')) {
      return HttpResponse.json(
        { detail: 'Not authenticated' },
        { status: 401 }
      );
    }

    return HttpResponse.json(createMockUser());
  }),

  // SSO init
  http.get(apiUrl('/auth/sso/init'), async ({ request }) => {
    await maybeDelay();
    const url = new URL(request.url);
    const provider = url.searchParams.get('provider');

    return HttpResponse.json({
      redirect_url: `https://${provider}.example.com/oauth/authorize?state=mock-state`,
    });
  }),

  // SSO callback
  http.post(apiUrl('/auth/sso/callback'), async () => {
    await maybeDelay();

    return HttpResponse.json({
      access_token: 'mock-sso-access-token',
      refresh_token: 'mock-sso-refresh-token',
      token_type: 'bearer',
      user: createMockUser(),
    });
  }),

  // Password reset request
  http.post(apiUrl('/auth/password-reset'), async () => {
    await maybeDelay();
    return HttpResponse.json({ message: 'Password reset email sent' });
  }),

  // Password reset confirm
  http.post(apiUrl('/auth/password-reset/confirm'), async () => {
    await maybeDelay();
    return HttpResponse.json({ message: 'Password reset successful' });
  }),
];

// =============================================================================
// Organization Handlers
// =============================================================================

export const organizationHandlers = [
  // Get organization
  http.get(apiUrl('/organizations/current'), async () => {
    await maybeDelay();

    if (shouldError('/organizations')) {
      return HttpResponse.json(
        { detail: 'Organization not found' },
        { status: 404 }
      );
    }

    return HttpResponse.json(createMockOrganization());
  }),

  // Update organization
  http.patch(apiUrl('/organizations/current'), async ({ request }) => {
    await maybeDelay();
    const body = await request.json() as Record<string, unknown>;
    return HttpResponse.json(createMockOrganization(body));
  }),

  // List organization members
  http.get(apiUrl('/organizations/current/members'), async () => {
    await maybeDelay();

    return HttpResponse.json({
      items: [
        createMockUser({ role: 'admin' }),
        createMockUser({ role: 'member' }),
        createMockUser({ role: 'viewer' }),
      ],
      total: 3,
      page: 1,
      page_size: 20,
    });
  }),

  // Invite member
  http.post(apiUrl('/organizations/current/members'), async () => {
    await maybeDelay();
    return HttpResponse.json({ message: 'Invitation sent' });
  }),

  // Remove member
  http.delete(apiUrl('/organizations/current/members/:memberId'), async () => {
    await maybeDelay();
    return HttpResponse.json({ success: true });
  }),
];

// =============================================================================
// Billing Handlers
// =============================================================================

export const billingHandlers = [
  // List plans
  http.get(apiUrl('/billing/plans'), async () => {
    await maybeDelay();

    return HttpResponse.json({
      plans: [
        createMockPlan({ tier: 'free' }),
        createMockPlan({ tier: 'starter' }),
        createMockPlan({ tier: 'team' }),
        createMockPlan({ tier: 'enterprise' }),
      ],
    });
  }),

  // Get subscription
  http.get(apiUrl('/billing/subscription'), async () => {
    await maybeDelay();

    if (shouldError('/billing/subscription')) {
      return HttpResponse.json(
        { detail: 'No subscription found' },
        { status: 404 }
      );
    }

    return HttpResponse.json(createMockSubscription());
  }),

  // Create checkout session
  http.post(apiUrl('/billing/checkout'), async () => {
    await maybeDelay();

    return HttpResponse.json({
      checkout_url: 'https://checkout.stripe.com/mock-session',
      session_id: 'cs_mock_session_id',
    });
  }),

  // Create portal session
  http.post(apiUrl('/billing/portal'), async () => {
    await maybeDelay();

    return HttpResponse.json({
      portal_url: 'https://billing.stripe.com/mock-portal',
    });
  }),

  // Update subscription
  http.patch(apiUrl('/billing/subscription'), async ({ request }) => {
    await maybeDelay();
    const body = await request.json() as Record<string, unknown>;
    return HttpResponse.json(createMockSubscription(body));
  }),

  // Cancel subscription
  http.delete(apiUrl('/billing/subscription'), async () => {
    await maybeDelay();
    return HttpResponse.json({ message: 'Subscription cancelled' });
  }),

  // Get usage
  http.get(apiUrl('/billing/usage'), async () => {
    await maybeDelay();
    return HttpResponse.json(createMockUsage());
  }),

  // List invoices
  http.get(apiUrl('/billing/invoices'), async () => {
    await maybeDelay();

    return HttpResponse.json({
      invoices: [
        createMockInvoice(),
        createMockInvoice({ status: 'paid' }),
        createMockInvoice({ status: 'paid' }),
      ],
      total: 3,
    });
  }),

  // Get invoice
  http.get(apiUrl('/billing/invoices/:invoiceId'), async () => {
    await maybeDelay();
    return HttpResponse.json(createMockInvoice());
  }),

  // Update payment method
  http.post(apiUrl('/billing/payment-method'), async () => {
    await maybeDelay();
    return HttpResponse.json({ message: 'Payment method updated' });
  }),
];

// =============================================================================
// Ticket Handlers
// =============================================================================

export const ticketHandlers = [
  // List tickets
  http.get(apiUrl('/tickets'), async ({ request }) => {
    await maybeDelay();

    const url = new URL(request.url);
    const pageSize = parseInt(url.searchParams.get('page_size') || '10');

    return HttpResponse.json({
      items: Array.from({ length: pageSize }, () => createMockTicket()),
      total: 100,
      page: 1,
      page_size: pageSize,
    });
  }),

  // Get ticket
  http.get(apiUrl('/tickets/:ticketId'), async ({ params }) => {
    await maybeDelay();

    if (shouldError('/tickets/')) {
      return HttpResponse.json(
        { detail: 'Ticket not found' },
        { status: 404 }
      );
    }

    return HttpResponse.json(createMockTicket({ id: params.ticketId as string }));
  }),

  // Create ticket
  http.post(apiUrl('/tickets'), async ({ request }) => {
    await maybeDelay();
    const body = await request.json() as Record<string, unknown>;
    return HttpResponse.json(createMockTicket(body), { status: 201 });
  }),

  // Update ticket
  http.patch(apiUrl('/tickets/:ticketId'), async ({ request, params }) => {
    await maybeDelay();
    const body = await request.json() as Record<string, unknown>;
    return HttpResponse.json(createMockTicket({ id: params.ticketId as string, ...body }));
  }),

  // Delete ticket
  http.delete(apiUrl('/tickets/:ticketId'), async () => {
    await maybeDelay();
    return new HttpResponse(null, { status: 204 });
  }),

  // Generate ticket from requirements
  http.post(apiUrl('/tickets/generate'), async () => {
    await maybeDelay();

    return HttpResponse.json({
      tickets: [
        createMockTicket({ title: 'Generated: User Authentication' }),
        createMockTicket({ title: 'Generated: API Integration' }),
        createMockTicket({ title: 'Generated: Database Schema' }),
      ],
    });
  }),
];

// =============================================================================
// Triage Handlers
// =============================================================================

export const triageHandlers = [
  // Get triage suggestions
  http.get(apiUrl('/triage/:ticketId'), async ({ params }) => {
    await maybeDelay();

    return HttpResponse.json({
      ticket_id: params.ticketId,
      priority: 'high',
      assignee_suggestions: [
        { user_id: 'user-1', confidence: 0.92, reason: 'Domain expertise' },
        { user_id: 'user-2', confidence: 0.85, reason: 'Availability' },
      ],
      label_suggestions: ['bug', 'urgent', 'backend'],
      estimated_effort: 8,
      similar_tickets: ['TICKET-123', 'TICKET-456'],
    });
  }),

  // Apply triage
  http.post(apiUrl('/triage/:ticketId/apply'), async () => {
    await maybeDelay();
    return HttpResponse.json({ message: 'Triage applied successfully' });
  }),
];

// =============================================================================
// Settings Handlers
// =============================================================================

export const settingsHandlers = [
  // Get user settings
  http.get(apiUrl('/settings'), async () => {
    await maybeDelay();

    return HttpResponse.json({
      notifications: {
        email: true,
        push: true,
        slack: false,
      },
      preferences: {
        theme: 'system',
        language: 'en',
        timezone: 'America/New_York',
      },
    });
  }),

  // Update user settings
  http.patch(apiUrl('/settings'), async ({ request }) => {
    await maybeDelay();
    const body = await request.json();
    return HttpResponse.json(body);
  }),

  // Get organization settings
  http.get(apiUrl('/organizations/current/settings'), async () => {
    await maybeDelay();

    return HttpResponse.json({
      jira_integration: {
        enabled: true,
        base_url: 'https://company.atlassian.net',
        project_key: 'PROJ',
      },
      github_integration: {
        enabled: false,
      },
      sso: {
        enabled: false,
        provider: null,
      },
    });
  }),
];

// =============================================================================
// Integration Handlers
// =============================================================================

export const integrationHandlers = [
  // List integrations
  http.get(apiUrl('/integrations'), async () => {
    await maybeDelay();

    return HttpResponse.json({
      integrations: [
        { type: 'jira', status: 'connected', connectedAt: '2024-01-01T00:00:00Z' },
        { type: 'github', status: 'disconnected', connectedAt: null },
        { type: 'slack', status: 'disconnected', connectedAt: null },
      ],
    });
  }),

  // Connect integration
  http.post(apiUrl('/integrations/:type/connect'), async ({ params }) => {
    await maybeDelay();

    return HttpResponse.json({
      type: params.type,
      status: 'connected',
      connectedAt: new Date().toISOString(),
    });
  }),

  // Disconnect integration
  http.delete(apiUrl('/integrations/:type'), async () => {
    await maybeDelay();
    return HttpResponse.json({ success: true });
  }),

  // Test integration
  http.post(apiUrl('/integrations/:type/test'), async () => {
    await maybeDelay();
    return HttpResponse.json({ success: true, message: 'Connection successful' });
  }),
];

// =============================================================================
// All Handlers Combined
// =============================================================================

export const handlers = [
  ...authHandlers,
  ...organizationHandlers,
  ...billingHandlers,
  ...ticketHandlers,
  ...triageHandlers,
  ...settingsHandlers,
  ...integrationHandlers,
];

// =============================================================================
// Server Setup Utilities
// =============================================================================

/**
 * Create handlers with custom delay
 */
export function createDelayedHandlers(delayMs: number) {
  configureMSW({ delay: delayMs });
  return handlers;
}

/**
 * Create handlers that return errors for specific endpoints
 */
export function createErrorHandlers(endpoints: string[]) {
  configureMSW({ errorEndpoints: endpoints });
  return handlers;
}

/**
 * Create a handler that returns a specific response once, then resets
 */
export function oneTimeHandler<T>(
  method: 'get' | 'post' | 'put' | 'patch' | 'delete',
  path: string,
  response: T,
  status = 200
) {
  let called = false;

  return http[method](path, () => {
    if (called) {
      return HttpResponse.json({ detail: 'Already called' }, { status: 500 });
    }
    called = true;
    return HttpResponse.json(response, { status });
  });
}

/**
 * Create a handler that fails N times then succeeds
 */
export function failNTimesHandler<T>(
  method: 'get' | 'post' | 'put' | 'patch' | 'delete',
  path: string,
  failCount: number,
  successResponse: T,
  errorResponse: { detail: string } = { detail: 'Server error' }
) {
  let attempts = 0;

  return http[method](path, () => {
    attempts++;
    if (attempts <= failCount) {
      return HttpResponse.json(errorResponse, { status: 500 });
    }
    return HttpResponse.json(successResponse);
  });
}
