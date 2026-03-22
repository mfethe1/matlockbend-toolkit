/**
 * @fileoverview API Mocking Utilities
 *
 * Provides utilities for mocking API responses in tests.
 * Can be used with fetch mocks or MSW.
 *
 * @module __tests__/utils/api-mocks
 *
 * @example
 * import { mockApiResponse, mockApiError, setupFetchMock } from '@/__tests__/utils/api-mocks';
 *
 * beforeEach(() => {
 *   setupFetchMock();
 * });
 *
 * test('handles API response', async () => {
 *   mockApiResponse('/api/v1/auth/me', { user: mockUser });
 *   // ... test code
 * });
 */

import {
  createMockUser,
  createMockOrganization,
  createMockSubscription,
  createMockPlans,
  createMockUsageStats,
  createMockInvoices,
  createMockAuthResponse,
} from './mock-factories';

/**
 * API base URL for mocking
 */
const API_BASE = '/api/v1';

/**
 * Stored mock responses
 */
const mockResponses = new Map<string, MockResponse>();

/**
 * Mock response configuration
 */
interface MockResponse {
  status: number;
  data?: unknown;
  delay?: number;
  headers?: Record<string, string>;
}

/**
 * Setup fetch mock
 */
export function setupFetchMock(): void {
  global.fetch = jest.fn(mockFetch) as jest.Mock;
}

/**
 * Reset all mocks
 */
export function resetApiMocks(): void {
  mockResponses.clear();
}

/**
 * Mock fetch implementation
 */
async function mockFetch(
  input: RequestInfo | URL,
  init?: RequestInit
): Promise<Response> {
  const url = typeof input === 'string' ? input : input.toString();
  const method = init?.method || 'GET';
  const key = `${method}:${url}`;

  // Check for exact match first
  let mockResponse = mockResponses.get(key);

  // Check for path match without query params
  if (!mockResponse) {
    const urlWithoutQuery = url.split('?')[0];
    mockResponse = mockResponses.get(`${method}:${urlWithoutQuery}`);
  }

  // Check for pattern match
  if (!mockResponse) {
    for (const [pattern, response] of mockResponses.entries()) {
      const [patternMethod, patternUrl] = pattern.split(':');
      if (patternMethod === method && url.includes(patternUrl)) {
        mockResponse = response;
        break;
      }
    }
  }

  if (!mockResponse) {
    console.warn(`No mock found for ${method} ${url}`);
    return new Response(JSON.stringify({ error: 'Not mocked' }), {
      status: 404,
      headers: { 'Content-Type': 'application/json' },
    });
  }

  // Simulate delay
  if (mockResponse.delay) {
    await new Promise((resolve) => setTimeout(resolve, mockResponse.delay));
  }

  return new Response(JSON.stringify(mockResponse.data), {
    status: mockResponse.status,
    headers: {
      'Content-Type': 'application/json',
      ...mockResponse.headers,
    },
  });
}

/**
 * Mock a successful API response
 */
export function mockApiResponse(
  endpoint: string,
  data: unknown,
  options: { method?: string; status?: number; delay?: number } = {}
): void {
  const { method = 'GET', status = 200, delay } = options;
  const url = endpoint.startsWith('/api') ? endpoint : `${API_BASE}${endpoint}`;
  mockResponses.set(`${method}:${url}`, { status, data, delay });
}

/**
 * Mock an API error response
 */
export function mockApiError(
  endpoint: string,
  status: number,
  message: string,
  options: { method?: string; errors?: Record<string, string[]>; delay?: number } = {}
): void {
  const { method = 'GET', errors, delay } = options;
  const url = endpoint.startsWith('/api') ? endpoint : `${API_BASE}${endpoint}`;
  mockResponses.set(`${method}:${url}`, {
    status,
    data: { message, errors },
    delay,
  });
}

/**
 * Mock a network error for a specific endpoint
 */
export function mockNetworkError(endpoint: string, method = 'GET'): void {
  const url = endpoint.startsWith('/api') ? endpoint : `${API_BASE}${endpoint}`;
  const originalFetch = global.fetch as jest.Mock;

  originalFetch.mockImplementationOnce(() => {
    throw new TypeError('Failed to fetch');
  });
}

// ============================================================================
// Convenience Functions (matching documentation)
// ============================================================================

/**
 * Setup fetch mock for a single response (one-time mock)
 *
 * @example
 * setupFetchMockOnce('/api/v1/user', createMockUser({ name: 'Test' }));
 */
export function setupFetchMockOnce(
  endpoint: string,
  data: unknown,
  options: { method?: string; status?: number } = {}
): void {
  const { method = 'GET', status = 200 } = options;
  const url = endpoint.startsWith('/api') ? endpoint : `${API_BASE}${endpoint}`;
  const originalFetch = global.fetch as jest.Mock;

  originalFetch.mockImplementationOnce(async (input: string, init?: RequestInit) => {
    const requestUrl = typeof input === 'string' ? input : input.toString();
    const requestMethod = init?.method || 'GET';

    if (requestUrl.includes(url) && requestMethod === method) {
      return new Response(JSON.stringify(data), {
        status,
        headers: { 'Content-Type': 'application/json' },
      });
    }

    return mockFetch(input, init);
  });
}

/**
 * Setup fetch mock for error response
 *
 * @example
 * setupFetchMockError('/api/v1/data', 500, 'Internal Server Error');
 */
export function setupFetchMockError(
  endpoint: string,
  status: number,
  message: string,
  options: { method?: string; errors?: Record<string, string[]> } = {}
): void {
  mockApiError(endpoint, status, message, options);
}

/**
 * Setup global network error (simulates offline or network failure)
 *
 * @example
 * setupNetworkError();
 * render(<DataComponent />);
 * // All fetch calls will throw network error
 */
export function setupNetworkError(): void {
  const originalFetch = global.fetch as jest.Mock;

  originalFetch.mockImplementation(() => {
    throw new TypeError('Failed to fetch');
  });
}

/**
 * Reset global network error (restore normal mock behavior)
 */
export function clearNetworkError(): void {
  setupFetchMock();
}

// ============================================================================
// Pre-configured API Mocks
// ============================================================================

/**
 * Setup auth API mocks
 */
export function setupAuthMocks(user = createMockUser()): void {
  // GET /auth/me
  mockApiResponse('/auth/me', user);

  // POST /auth/login
  mockApiResponse('/auth/login', createMockAuthResponse({ user }), { method: 'POST' });

  // POST /auth/register
  mockApiResponse('/auth/register', createMockAuthResponse({ user }), { method: 'POST' });

  // POST /auth/logout
  mockApiResponse('/auth/logout', { message: 'Logged out' }, { method: 'POST' });

  // POST /auth/forgot-password
  mockApiResponse(
    '/auth/forgot-password',
    { message: 'Password reset email sent' },
    { method: 'POST' }
  );

  // POST /auth/reset-password
  mockApiResponse(
    '/auth/reset-password',
    { message: 'Password reset successful' },
    { method: 'POST' }
  );

  // GET /auth/sso/init
  mockApiResponse('/auth/sso/init', {
    url: 'https://accounts.google.com/oauth?state=test',
  });
}

/**
 * Setup billing API mocks
 */
export function setupBillingMocks(
  subscription = createMockSubscription(),
  usage = createMockUsageStats()
): void {
  // GET /billing/plans
  mockApiResponse('/billing/plans', createMockPlans());

  // GET /billing/subscription
  mockApiResponse('/billing/subscription', subscription);

  // GET /billing/usage
  mockApiResponse('/billing/usage', usage);

  // GET /billing/invoices
  mockApiResponse('/billing/invoices', createMockInvoices());

  // POST /billing/checkout
  mockApiResponse(
    '/billing/checkout',
    {
      sessionId: 'cs_test_123',
      url: 'https://checkout.stripe.com/pay/cs_test_123',
    },
    { method: 'POST' }
  );

  // POST /billing/portal
  mockApiResponse(
    '/billing/portal',
    { url: 'https://billing.stripe.com/session/test' },
    { method: 'POST' }
  );

  // POST /billing/subscription/cancel
  mockApiResponse(
    '/billing/subscription/cancel',
    { ...subscription, cancel_at_period_end: true },
    { method: 'POST' }
  );
}

/**
 * Setup organization API mocks
 */
export function setupOrganizationMocks(org = createMockOrganization()): void {
  // GET /organizations/current
  mockApiResponse('/organizations/current', org);

  // PATCH /organizations/current
  mockApiResponse('/organizations/current', org, { method: 'PATCH' });

  // GET /organizations/current/members
  mockApiResponse('/organizations/current/members', []);

  // POST /organizations/current/members
  mockApiResponse('/organizations/current/members', {}, { method: 'POST' });
}

/**
 * Setup all API mocks with defaults
 */
export function setupAllApiMocks(): void {
  setupFetchMock();
  setupAuthMocks();
  setupBillingMocks();
  setupOrganizationMocks();
}

/**
 * Create a mock for testing loading states
 */
export function mockWithDelay(
  endpoint: string,
  data: unknown,
  delayMs: number,
  options: { method?: string } = {}
): void {
  mockApiResponse(endpoint, data, { ...options, delay: delayMs });
}

/**
 * Create a mock that fails then succeeds (for retry testing)
 */
export function mockRetryableEndpoint(
  endpoint: string,
  failCount: number,
  successData: unknown,
  options: { method?: string } = {}
): void {
  const { method = 'GET' } = options;
  let callCount = 0;

  const url = endpoint.startsWith('/api') ? endpoint : `${API_BASE}${endpoint}`;
  const originalFetch = global.fetch as jest.Mock;

  originalFetch.mockImplementation(async (input: string, init?: RequestInit) => {
    const requestUrl = typeof input === 'string' ? input : input.toString();
    const requestMethod = init?.method || 'GET';

    if (requestUrl.includes(url) && requestMethod === method) {
      callCount++;
      if (callCount <= failCount) {
        return new Response(JSON.stringify({ message: 'Server error' }), {
          status: 500,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      return new Response(JSON.stringify(successData), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      });
    }

    return mockFetch(input, init);
  });
}
