/**
 * @fileoverview API Client for JiraFlow Frontend
 *
 * This module provides a type-safe API client for communicating with the JiraFlow backend.
 * It includes authentication, billing, and organization management APIs.
 *
 * Features:
 * - Automatic retry on transient failures (5xx errors, network issues)
 * - Request cancellation via AbortController
 * - Configurable timeouts
 * - Rate limit handling with exponential backoff
 * - Type-safe request/response handling
 *
 * @module lib/api
 * @see {@link https://jiraflow.dev/docs/api} API Documentation
 *
 * @example
 * // Authentication
 * import { authApi } from '@/lib/api';
 * const { user, access_token } = await authApi.login({ email, password });
 *
 * @example
 * // Billing
 * import { billingApi } from '@/lib/api';
 * const subscription = await billingApi.getCurrentSubscription();
 *
 * @example
 * // With cancellation
 * const controller = new AbortController();
 * const subscription = await billingApi.getCurrentSubscription({ signal: controller.signal });
 * // Later: controller.abort();
 */

import { z } from 'zod';
import {
  API_BASE_URL,
  API_TIMEOUT as DEFAULT_TIMEOUT,
  MAX_API_RETRIES as MAX_RETRIES,
  RETRY_BASE_DELAY,
  RETRYABLE_STATUS_CODES,
} from './constants';

/**
 * Base error class for API-related errors
 */
export class ApiError extends Error {
  /**
   * Creates an ApiError instance
   * @param status - HTTP status code
   * @param message - Error message
   * @param errors - Optional field-level validation errors
   * @param code - Optional error code for programmatic handling
   */
  constructor(
    public status: number,
    message: string,
    public errors?: Record<string, string[]>,
    public code?: string
  ) {
    super(message);
    this.name = 'ApiError';
  }

  /** Whether this error is a client error (4xx) */
  get isClientError(): boolean {
    return this.status >= 400 && this.status < 500;
  }

  /** Whether this error is a server error (5xx) */
  get isServerError(): boolean {
    return this.status >= 500;
  }

  /** Whether this error indicates the user is not authenticated */
  get isAuthError(): boolean {
    return this.status === 401;
  }

  /** Whether this error indicates the user lacks permission */
  get isForbidden(): boolean {
    return this.status === 403;
  }

  /** Whether this error indicates the resource was not found */
  get isNotFound(): boolean {
    return this.status === 404;
  }

  /** Whether this error indicates rate limiting */
  get isRateLimited(): boolean {
    return this.status === 429;
  }

  /** Whether this error is worth retrying */
  get isRetryable(): boolean {
    return (RETRYABLE_STATUS_CODES as readonly number[]).includes(this.status);
  }
}

/**
 * Error thrown when a network request fails
 */
export class NetworkError extends Error {
  constructor(message = 'Network request failed') {
    super(message);
    this.name = 'NetworkError';
  }
}

/**
 * Error thrown when a request times out
 */
export class TimeoutError extends Error {
  constructor(message = 'Request timed out') {
    super(message);
    this.name = 'TimeoutError';
  }
}

/**
 * Error thrown when a request is cancelled
 */
export class CancelledError extends Error {
  constructor(message = 'Request was cancelled') {
    super(message);
    this.name = 'CancelledError';
  }
}

/**
 * Extended fetch options with query parameter support and retry configuration
 */
interface RequestOptions extends Omit<RequestInit, 'signal'> {
  /** Query parameters to append to the URL */
  params?: Record<string, string | number | boolean | undefined>;
  /** Request timeout in milliseconds (default: 30000) */
  timeout?: number;
  /** Maximum number of retry attempts (default: 3 for GET, 0 for mutations) */
  maxRetries?: number;
  /** AbortSignal for request cancellation */
  signal?: AbortSignal;
  /** Whether to skip retry logic entirely */
  skipRetry?: boolean;
}

/**
 * Sleep for a specified number of milliseconds
 */
function sleep(ms: number): Promise<void> {
  return new Promise(resolve => setTimeout(resolve, ms));
}

/**
 * Calculate exponential backoff delay with jitter
 */
function getBackoffDelay(attempt: number, baseDelay: number = RETRY_BASE_DELAY): number {
  const exponentialDelay = baseDelay * Math.pow(2, attempt);
  const jitter = Math.random() * 0.3 * exponentialDelay; // 0-30% jitter
  return Math.min(exponentialDelay + jitter, 30000); // Cap at 30 seconds
}

/**
 * Internal fetch wrapper with error handling, retries, and JSON parsing
 *
 * @template T - Expected response type
 * @param endpoint - API endpoint (without base URL)
 * @param options - Fetch options with optional query params, timeout, and retry config
 * @returns Promise resolving to the response data
 * @throws {ApiError} When the response is not ok after all retries
 * @throws {NetworkError} When network request fails
 * @throws {TimeoutError} When request times out
 * @throws {CancelledError} When request is cancelled
 *
 * @internal
 */
async function request<T>(
  endpoint: string,
  options: RequestOptions = {}
): Promise<T> {
  const {
    params,
    timeout = DEFAULT_TIMEOUT,
    maxRetries: customMaxRetries,
    signal: externalSignal,
    skipRetry = false,
    ...fetchOptions
  } = options;

  // Determine max retries: custom value, or 3 for GET/0 for mutations
  const isIdempotent = !fetchOptions.method || fetchOptions.method === 'GET' || fetchOptions.method === 'HEAD';
  const maxRetries = skipRetry ? 0 : (customMaxRetries ?? (isIdempotent ? MAX_RETRIES : 0));

  let url = `${API_BASE_URL}${endpoint}`;

  if (params) {
    const searchParams = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined) {
        searchParams.append(key, String(value));
      }
    });
    const queryString = searchParams.toString();
    if (queryString) {
      url += `?${queryString}`;
    }
  }

  let lastError: Error | undefined;

  for (let attempt = 0; attempt <= maxRetries; attempt++) {
    // Create abort controller for timeout
    const timeoutController = new AbortController();
    const timeoutId = setTimeout(() => timeoutController.abort(), timeout);

    // Combine external signal with timeout signal
    const combinedSignal = externalSignal
      ? createCombinedSignal(externalSignal, timeoutController.signal)
      : timeoutController.signal;

    try {
      const response = await fetch(url, {
        ...fetchOptions,
        headers: {
          'Content-Type': 'application/json',
          ...fetchOptions.headers,
        },
        credentials: 'include',
        signal: combinedSignal,
      });

      clearTimeout(timeoutId);

      if (!response.ok) {
        const errorData = await parseErrorResponse(response);
        const error = new ApiError(
          response.status,
          errorData.message ?? errorData.detail ?? 'An error occurred',
          errorData.errors,
          errorData.code
        );

        // Retry on retryable errors if we have attempts left
        if (error.isRetryable && attempt < maxRetries) {
          lastError = error;
          const delay = error.isRateLimited
            ? getRetryAfterDelay(response) || getBackoffDelay(attempt)
            : getBackoffDelay(attempt);
          await sleep(delay);
          continue;
        }

        throw error;
      }

      if (response.status === 204) {
        return {} as T;
      }

      return await response.json() as T;
    } catch (error) {
      clearTimeout(timeoutId);

      // Handle cancellation
      if (error instanceof Error && error.name === 'AbortError') {
        if (externalSignal?.aborted) {
          throw new CancelledError();
        }
        throw new TimeoutError();
      }

      // Handle network errors (browser fetch failures, DNS, offline)
      if (error instanceof TypeError) {
        const offline = typeof navigator !== 'undefined' && navigator.onLine === false;
        const message = offline
          ? 'You appear to be offline. Check your internet connection and try again.'
          : 'Unable to reach JiraFlow. Please try again in a moment.';

        if (attempt < maxRetries) {
          lastError = new NetworkError(message);
          await sleep(getBackoffDelay(attempt));
          continue;
        }
        throw new NetworkError(message);
      }

      // Re-throw API errors and other errors
      throw error;
    }
  }

  // Should not reach here, but throw last error if we do
  throw lastError || new Error('Request failed');
}

/**
 * Create a combined abort signal from multiple signals
 */
function createCombinedSignal(signal1: AbortSignal, signal2: AbortSignal): AbortSignal {
  const controller = new AbortController();

  const onAbort = () => controller.abort();

  if (signal1.aborted || signal2.aborted) {
    controller.abort();
    return controller.signal;
  }

  signal1.addEventListener('abort', onAbort);
  signal2.addEventListener('abort', onAbort);

  return controller.signal;
}

/**
 * Extract Retry-After header value in milliseconds
 */
function getRetryAfterDelay(response: Response): number | null {
  const retryAfter = response.headers.get('Retry-After');
  if (!retryAfter) return null;

  // If it's a number, it's seconds
  const seconds = parseInt(retryAfter, 10);
  if (!isNaN(seconds)) {
    return seconds * 1000;
  }

  // If it's a date string
  const date = new Date(retryAfter);
  if (!isNaN(date.getTime())) {
    return Math.max(0, date.getTime() - Date.now());
  }

  return null;
}

interface ApiErrorPayload {
  message?: string;
  detail?: string;
  errors?: Record<string, string[]>;
  code?: string;
}

async function parseErrorResponse(response: Response): Promise<ApiErrorPayload> {
  const contentType = response.headers.get('Content-Type') || '';

  if (contentType.includes('application/json')) {
    return await response.json().catch(() => ({}));
  }

  const text = (await response.text().catch(() => '')).trim();
  if (!text) {
    return {};
  }

  // Avoid surfacing giant HTML error documents in UI toasts/forms.
  const sanitizedText = contentType.includes('text/html')
    ? 'Server returned an unexpected HTML response.'
    : text.slice(0, 240);

  return { message: sanitizedText };
}

/**
 * Error thrown when API response validation fails
 */
export class ValidationError extends Error {
  constructor(
    message: string,
    public issues: z.ZodIssue[]
  ) {
    super(message);
    this.name = 'ValidationError';
  }
}

/**
 * Create a type-safe request function that validates responses against a Zod schema
 *
 * @template T - The Zod schema type
 * @param schema - Zod schema to validate response against
 * @returns A request function that returns validated data
 *
 * @example
 * const userSchema = z.object({
 *   id: z.string(),
 *   email: z.string().email(),
 *   name: z.string()
 * });
 *
 * const getUser = validatedRequest(userSchema);
 * const user = await getUser('/users/me');
 * // user is typed as { id: string; email: string; name: string }
 */
export function validatedRequest<T extends z.ZodType>(schema: T) {
  return async (endpoint: string, options?: RequestOptions): Promise<z.infer<T>> => {
    const data = await request<unknown>(endpoint, options);
    const result = schema.safeParse(data);

    if (!result.success) {
      throw new ValidationError(
        `API response validation failed: ${result.error.message}`,
        result.error.issues
      );
    }

    // eslint-disable-next-line @typescript-eslint/no-unsafe-return
    return result.data;
  };
}

/**
 * Create an API client with consistent error handling and request configuration
 *
 * @example
 * const api = createApiClient({
 *   timeout: 10000,
 *   maxRetries: 2,
 * });
 *
 * const data = await api.get('/users/me');
 */
export function createApiClient(defaultOptions: Partial<RequestOptions> = {}) {
  return {
    get: <T>(endpoint: string, options?: RequestOptions) =>
      request<T>(endpoint, { ...defaultOptions, ...options, method: 'GET' }),

    post: <T>(endpoint: string, body?: unknown, options?: RequestOptions) =>
      request<T>(endpoint, {
        ...defaultOptions,
        ...options,
        method: 'POST',
        body: body ? JSON.stringify(body) : undefined,
      }),

    put: <T>(endpoint: string, body?: unknown, options?: RequestOptions) =>
      request<T>(endpoint, {
        ...defaultOptions,
        ...options,
        method: 'PUT',
        body: body ? JSON.stringify(body) : undefined,
      }),

    patch: <T>(endpoint: string, body?: unknown, options?: RequestOptions) =>
      request<T>(endpoint, {
        ...defaultOptions,
        ...options,
        method: 'PATCH',
        body: body ? JSON.stringify(body) : undefined,
      }),

    delete: <T>(endpoint: string, options?: RequestOptions) =>
      request<T>(endpoint, { ...defaultOptions, ...options, method: 'DELETE' }),
  };
}

/**
 * Default API client instance for general use.
 *
 * @example
 * import { apiClient } from '@/lib/api';
 * const data = await apiClient.get('/api/v1/resource');
 */
export const apiClient = createApiClient();

/**
 * Authentication API
 *
 * Handles user registration, login, logout, password reset, and SSO flows.
 *
 * @example
 * // Register a new user
 * const { user, access_token } = await authApi.register({
 *   email: 'user@example.com',
 *   password: 'SecurePass123',
 *   full_name: 'John Doe',
 *   organization_name: 'Acme Inc'
 * });
 *
 * @example
 * // Login with credentials
 * const { user, access_token } = await authApi.login({
 *   email: 'user@example.com',
 *   password: 'SecurePass123'
 * });
 *
 * @example
 * // Initiate SSO flow
 * const { url } = await authApi.initSSO('google', window.location.origin + '/sso/callback');
 * window.location.href = url;
 */
export const authApi = {
  register: (data: RegisterInput) =>
    request<AuthResponse>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  login: (data: LoginInput) =>
    request<AuthResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  logout: () =>
    request<void>('/auth/logout', {
      method: 'POST',
    }),

  forgotPassword: (email: string) =>
    request<{ message: string }>('/auth/forgot-password', {
      method: 'POST',
      body: JSON.stringify({ email }),
    }),

  resetPassword: (token: string, password: string) =>
    request<{ message: string }>('/auth/reset-password', {
      method: 'POST',
      body: JSON.stringify({ token, password }),
    }),

  verifyEmail: (token: string) =>
    request<{ message: string }>('/auth/verify-email', {
      method: 'POST',
      body: JSON.stringify({ token }),
    }),

  getCurrentUser: () => request<User>('/auth/me'),

  initSSO: (provider: string, redirectUri?: string) =>
    request<{ url: string }>('/auth/sso/init', {
      params: { provider, redirect_uri: redirectUri },
    }),

  completeSSO: (provider: string, code: string, state: string) =>
    request<AuthResponse>('/auth/sso/callback', {
      method: 'POST',
      body: JSON.stringify({ provider, code, state }),
    }),
};

/**
 * Billing API
 *
 * Handles subscription management, usage tracking, and Stripe integration.
 *
 * @example
 * // Get current subscription
 * const subscription = await billingApi.getCurrentSubscription();
 * console.log(`Plan: ${subscription.plan_name}, Status: ${subscription.status}`);
 *
 * @example
 * // Create a checkout session for upgrading
 * const { sessionId, url } = await billingApi.createCheckoutSession(
 *   'price_team_monthly',
 *   window.location.origin + '/billing?success=true',
 *   window.location.origin + '/billing?canceled=true'
 * );
 *
 * @example
 * // Open the Stripe billing portal
 * const { url } = await billingApi.createPortalSession();
 * window.location.href = url;
 */
export const billingApi = {
  getPlans: () => request<Plan[]>('/billing/plans'),

  getCurrentSubscription: () => request<Subscription>('/billing/subscription'),

  getUsage: () => request<UsageStats>('/billing/usage'),

  createCheckoutSession: ({
    planType,
    billingInterval,
    quantity = 1,
    successUrl,
    cancelUrl,
  }: {
    planType: string;
    billingInterval: 'monthly' | 'annual';
    quantity?: number;
    successUrl?: string;
    cancelUrl?: string;
  }) =>
    request<{ sessionId: string; url: string }>('/billing/checkout', {
      method: 'POST',
      params: { tier: planType, interval: billingInterval },
      body: JSON.stringify({
        plan_type: planType,
        billing_interval: billingInterval,
        quantity,
        success_url: successUrl,
        cancel_url: cancelUrl,
      }),
    }),

  createPortalSession: () =>
    request<{ url: string }>('/billing/portal', {
      method: 'POST',
    }),

  getInvoices: () => request<Invoice[]>('/billing/invoices'),

  cancelSubscription: () =>
    request<Subscription>('/billing/subscription/cancel', {
      method: 'POST',
    }),

  resumeSubscription: () =>
    request<Subscription>('/billing/subscription/resume', {
      method: 'POST',
    }),
};

/**
 * Organizations API
 *
 * Handles organization settings and team member management.
 *
 * @example
 * // Get current organization
 * const org = await organizationsApi.getCurrent();
 * console.log(`Organization: ${org.name} (${org.plan})`);
 *
 * @example
 * // Invite a new team member
 * const member = await organizationsApi.inviteMember('new@example.com', 'member');
 *
 * @example
 * // Update member role
 * await organizationsApi.updateMemberRole(memberId, 'admin');
 */
export const organizationsApi = {
  getCurrent: () => request<Organization>('/organizations/current'),

  update: (data: Partial<Organization>) =>
    request<Organization>('/organizations/current', {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),

  getMembers: () => request<OrganizationMember[]>('/organizations/current/members'),

  inviteMember: (email: string, role: string) =>
    request<OrganizationMember>('/organizations/current/members', {
      method: 'POST',
      body: JSON.stringify({ email, role }),
    }),

  removeMember: (memberId: string) =>
    request<void>(`/organizations/current/members/${memberId}`, {
      method: 'DELETE',
    }),

  updateMemberRole: (memberId: string, role: string) =>
    request<OrganizationMember>(`/organizations/current/members/${memberId}`, {
      method: 'PATCH',
      body: JSON.stringify({ role }),
    }),
};

// ============================================================================
// Types
// ============================================================================

/**
 * Input data for user registration
 */
export interface RegisterInput {
  email: string;
  password: string;
  full_name: string;
  organization_name?: string;
}

export interface LoginInput {
  email: string;
  password: string;
}

export interface AuthResponse {
  tokens: {
    access_token: string;
    refresh_token: string;
    token_type: string;
    expires_in: number;
    refresh_expires_in: number;
  };
  user: User;
  organization?: Organization;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  avatar_url?: string;
  is_active: boolean;
  email_verified: boolean;
  created_at: string;
  organization_id?: string;
}

export interface Organization {
  id: string;
  name: string;
  slug: string;
  plan: string;
  created_at: string;
}

export interface OrganizationMember {
  id: string;
  user_id: string;
  email: string;
  full_name: string;
  role: string;
  joined_at: string;
}

export interface Plan {
  id: string;
  name: string;
  description: string;
  price_monthly: number;
  price_yearly: number;
  stripe_price_id_monthly: string;
  stripe_price_id_yearly: string;
  features: string[];
  limits: {
    tickets_per_month: number;
    repositories: number;
    team_members: number;
    integrations: number;
  };
  is_popular?: boolean;
}

export interface Subscription {
  id: string;
  plan_id: string;
  plan_name: string;
  status: 'active' | 'canceled' | 'past_due' | 'trialing' | 'incomplete';
  current_period_start: string;
  current_period_end: string;
  cancel_at_period_end: boolean;
  trial_end?: string;
}

export interface UsageStats {
  tickets_this_month: number;
  tickets_limit: number;
  repositories_count: number;
  repositories_limit: number;
  team_members_count: number;
  team_members_limit: number;
  period_start: string;
  period_end: string;
}

export interface Invoice {
  id: string;
  number: string;
  amount: number;
  currency: string;
  status: 'paid' | 'open' | 'void' | 'uncollectible';
  created_at: string;
  pdf_url: string;
}

// Validation Schemas - Re-exported from validation module for backwards compatibility
// Import from '@/lib/validation' directly for new code
export {
  registerSchema,
  loginSchema,
  forgotPasswordSchema,
  resetPasswordSchema,
  type RegisterFormData,
  type LoginFormData,
  type ForgotPasswordFormData,
  type ResetPasswordFormData,
} from './validation';
