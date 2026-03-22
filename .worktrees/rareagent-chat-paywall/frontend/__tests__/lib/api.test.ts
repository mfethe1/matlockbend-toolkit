/**
 * @fileoverview Integration Tests for API Client
 *
 * Tests the API client including error handling, retry logic,
 * timeout handling, and all API namespaces.
 *
 * @module __tests__/lib/api.test
 */

import {
  ApiError,
  NetworkError,
  TimeoutError,
  CancelledError,
  ValidationError,
  registerSchema,
  loginSchema,
  authApi,
  billingApi,
  organizationsApi,
  createApiClient,
  validatedRequest,
} from '@/lib/api';
import { z } from 'zod';
import {
  setupFetchMock,
  resetApiMocks,
  mockApiResponse,
  mockApiError,
  createMockUser,
  createMockOrganization,
  createMockSubscription,
  createMockPlans,
  createMockUsageStats,
  createMockInvoices,
  createMockAuthResponse,
} from '@/__tests__/utils';

describe('API Client', () => {
  beforeEach(() => {
    setupFetchMock();
    resetApiMocks();
  });

  afterEach(() => {
    jest.restoreAllMocks();
  });

  // ===========================================================================
  // Error Classes
  // ===========================================================================
  describe('ApiError', () => {
    it('creates an error with status and message', () => {
      const error = new ApiError(400, 'Bad Request');
      expect(error.status).toBe(400);
      expect(error.message).toBe('Bad Request');
      expect(error.name).toBe('ApiError');
    });

    it('includes validation errors', () => {
      const errors = { email: ['Invalid email'] };
      const error = new ApiError(422, 'Validation failed', errors);
      expect(error.errors).toEqual(errors);
    });

    it('includes error code when provided', () => {
      const error = new ApiError(400, 'Bad request', undefined, 'INVALID_INPUT');
      expect(error.code).toBe('INVALID_INPUT');
    });

    describe('error type checks', () => {
      it('identifies client errors (4xx)', () => {
        expect(new ApiError(400, 'Bad request').isClientError).toBe(true);
        expect(new ApiError(404, 'Not found').isClientError).toBe(true);
        expect(new ApiError(500, 'Server error').isClientError).toBe(false);
      });

      it('identifies server errors (5xx)', () => {
        expect(new ApiError(500, 'Server error').isServerError).toBe(true);
        expect(new ApiError(503, 'Unavailable').isServerError).toBe(true);
        expect(new ApiError(400, 'Bad request').isServerError).toBe(false);
      });

      it('identifies auth errors (401)', () => {
        expect(new ApiError(401, 'Unauthorized').isAuthError).toBe(true);
        expect(new ApiError(403, 'Forbidden').isAuthError).toBe(false);
      });

      it('identifies forbidden errors (403)', () => {
        expect(new ApiError(403, 'Forbidden').isForbidden).toBe(true);
        expect(new ApiError(401, 'Unauthorized').isForbidden).toBe(false);
      });

      it('identifies not found errors (404)', () => {
        expect(new ApiError(404, 'Not found').isNotFound).toBe(true);
        expect(new ApiError(400, 'Bad request').isNotFound).toBe(false);
      });

      it('identifies rate limit errors (429)', () => {
        expect(new ApiError(429, 'Rate limited').isRateLimited).toBe(true);
        expect(new ApiError(400, 'Bad request').isRateLimited).toBe(false);
      });

      it('identifies retryable errors', () => {
        expect(new ApiError(429, 'Rate limited').isRetryable).toBe(true);
        expect(new ApiError(500, 'Server error').isRetryable).toBe(true);
        expect(new ApiError(502, 'Bad gateway').isRetryable).toBe(true);
        expect(new ApiError(503, 'Unavailable').isRetryable).toBe(true);
        expect(new ApiError(400, 'Bad request').isRetryable).toBe(false);
      });
    });
  });

  describe('NetworkError', () => {
    it('creates error with default message', () => {
      const error = new NetworkError();
      expect(error.message).toBe('Network request failed');
      expect(error.name).toBe('NetworkError');
    });

    it('creates error with custom message', () => {
      const error = new NetworkError('Connection refused');
      expect(error.message).toBe('Connection refused');
    });
  });

  describe('TimeoutError', () => {
    it('creates error with default message', () => {
      const error = new TimeoutError();
      expect(error.message).toBe('Request timed out');
      expect(error.name).toBe('TimeoutError');
    });

    it('creates error with custom message', () => {
      const error = new TimeoutError('Request took too long');
      expect(error.message).toBe('Request took too long');
    });
  });

  describe('CancelledError', () => {
    it('creates error with default message', () => {
      const error = new CancelledError();
      expect(error.message).toBe('Request was cancelled');
      expect(error.name).toBe('CancelledError');
    });

    it('creates error with custom message', () => {
      const error = new CancelledError('User cancelled');
      expect(error.message).toBe('User cancelled');
    });
  });

  describe('ValidationError', () => {
    it('creates error with issues', () => {
      const issues: z.ZodIssue[] = [
        { code: 'invalid_type', expected: 'string', received: 'number', path: ['email'], message: 'Expected string' },
      ];
      const error = new ValidationError('Validation failed', issues);
      expect(error.message).toBe('Validation failed');
      expect(error.name).toBe('ValidationError');
      expect(error.issues).toEqual(issues);
    });
  });

  describe('Validation Schemas', () => {
    describe('registerSchema', () => {
      it('validates a valid registration', () => {
        const result = registerSchema.safeParse({
          email: 'test@example.com',
          password: 'Password123',
          full_name: 'John Doe',
        });
        expect(result.success).toBe(true);
      });

      it('rejects invalid email', () => {
        const result = registerSchema.safeParse({
          email: 'invalid',
          password: 'Password123',
          full_name: 'John Doe',
        });
        expect(result.success).toBe(false);
      });

      it('rejects password without uppercase', () => {
        const result = registerSchema.safeParse({
          email: 'test@example.com',
          password: 'password123',
          full_name: 'John Doe',
        });
        expect(result.success).toBe(false);
      });

      it('rejects password without lowercase', () => {
        const result = registerSchema.safeParse({
          email: 'test@example.com',
          password: 'PASSWORD123',
          full_name: 'John Doe',
        });
        expect(result.success).toBe(false);
      });

      it('rejects password without number', () => {
        const result = registerSchema.safeParse({
          email: 'test@example.com',
          password: 'PasswordABC',
          full_name: 'John Doe',
        });
        expect(result.success).toBe(false);
      });

      it('rejects short password', () => {
        const result = registerSchema.safeParse({
          email: 'test@example.com',
          password: 'Pass1',
          full_name: 'John Doe',
        });
        expect(result.success).toBe(false);
      });

      it('rejects short name', () => {
        const result = registerSchema.safeParse({
          email: 'test@example.com',
          password: 'Password123',
          full_name: 'J',
        });
        expect(result.success).toBe(false);
      });

      it('allows optional organization_name', () => {
        const result = registerSchema.safeParse({
          email: 'test@example.com',
          password: 'Password123',
          full_name: 'John Doe',
          organization_name: 'Acme Inc',
        });
        expect(result.success).toBe(true);
      });
    });

    describe('loginSchema', () => {
      it('validates a valid login', () => {
        const result = loginSchema.safeParse({
          email: 'test@example.com',
          password: 'anypassword',
        });
        expect(result.success).toBe(true);
      });

      it('rejects invalid email', () => {
        const result = loginSchema.safeParse({
          email: 'invalid',
          password: 'password',
        });
        expect(result.success).toBe(false);
      });

      it('rejects empty password', () => {
        const result = loginSchema.safeParse({
          email: 'test@example.com',
          password: '',
        });
        expect(result.success).toBe(false);
      });
    });
  });

  // ===========================================================================
  // Auth API
  // ===========================================================================
  describe('authApi', () => {
    it('has all required methods', () => {
      expect(authApi.register).toBeDefined();
      expect(authApi.login).toBeDefined();
      expect(authApi.logout).toBeDefined();
      expect(authApi.forgotPassword).toBeDefined();
      expect(authApi.resetPassword).toBeDefined();
      expect(authApi.verifyEmail).toBeDefined();
      expect(authApi.getCurrentUser).toBeDefined();
      expect(authApi.initSSO).toBeDefined();
      expect(authApi.completeSSO).toBeDefined();
    });

    describe('register', () => {
      it('registers a new user', async () => {
        const mockResponse = createMockAuthResponse();
        mockApiResponse('/auth/register', mockResponse, { method: 'POST' });

        const result = await authApi.register({
          email: 'new@example.com',
          password: 'SecurePass123!',
          full_name: 'New User',
          organization_name: 'Test Org',
        });

        expect(result.user).toBeDefined();
        expect(result.access_token).toBeDefined();
      });

      it('handles validation errors', async () => {
        mockApiError('/auth/register', 422, 'Validation failed', {
          method: 'POST',
          errors: { email: ['Email already exists'] },
        });

        await expect(
          authApi.register({
            email: 'existing@example.com',
            password: 'SecurePass123!',
            full_name: 'User',
          })
        ).rejects.toThrow(ApiError);
      });
    });

    describe('login', () => {
      it('logs in with valid credentials', async () => {
        const mockResponse = createMockAuthResponse();
        mockApiResponse('/auth/login', mockResponse, { method: 'POST' });

        const result = await authApi.login({
          email: 'user@example.com',
          password: 'password123',
        });

        expect(result.user).toBeDefined();
        expect(result.access_token).toBeDefined();
      });

      it('rejects invalid credentials', async () => {
        mockApiError('/auth/login', 401, 'Invalid credentials', { method: 'POST' });

        await expect(
          authApi.login({
            email: 'user@example.com',
            password: 'wrongpassword',
          })
        ).rejects.toThrow(ApiError);
      });
    });

    describe('logout', () => {
      it('logs out successfully', async () => {
        mockApiResponse('/auth/logout', {}, { method: 'POST' });

        await expect(authApi.logout()).resolves.not.toThrow();
      });
    });

    describe('forgotPassword', () => {
      it('sends password reset email', async () => {
        mockApiResponse('/auth/forgot-password', { message: 'Email sent' }, { method: 'POST' });

        const result = await authApi.forgotPassword('user@example.com');
        expect(result.message).toBe('Email sent');
      });
    });

    describe('resetPassword', () => {
      it('resets password with valid token', async () => {
        mockApiResponse('/auth/reset-password', { message: 'Password reset' }, { method: 'POST' });

        const result = await authApi.resetPassword('valid-token', 'NewPass123!');
        expect(result.message).toBe('Password reset');
      });

      it('rejects invalid token', async () => {
        mockApiError('/auth/reset-password', 400, 'Invalid or expired token', { method: 'POST' });

        await expect(authApi.resetPassword('invalid-token', 'NewPass123!')).rejects.toThrow(ApiError);
      });
    });

    describe('getCurrentUser', () => {
      it('returns current user', async () => {
        const mockUser = createMockUser();
        mockApiResponse('/auth/me', mockUser);

        const result = await authApi.getCurrentUser();
        expect(result.id).toBe(mockUser.id);
        expect(result.email).toBe(mockUser.email);
      });

      it('throws on unauthenticated request', async () => {
        mockApiError('/auth/me', 401, 'Not authenticated');

        await expect(authApi.getCurrentUser()).rejects.toThrow(ApiError);
      });
    });

    describe('initSSO', () => {
      it('returns SSO redirect URL', async () => {
        mockApiResponse('/auth/sso/init', { url: 'https://accounts.google.com/oauth' });

        const result = await authApi.initSSO('google');
        expect(result.url).toContain('google.com');
      });
    });

    describe('completeSSO', () => {
      it('completes SSO flow', async () => {
        const mockResponse = createMockAuthResponse();
        mockApiResponse('/auth/sso/callback', mockResponse, { method: 'POST' });

        const result = await authApi.completeSSO('google', 'auth-code', 'state-token');
        expect(result.user).toBeDefined();
        expect(result.access_token).toBeDefined();
      });
    });
  });

  // ===========================================================================
  // Billing API
  // ===========================================================================
  describe('billingApi', () => {
    it('has all required methods', () => {
      expect(billingApi.getPlans).toBeDefined();
      expect(billingApi.getCurrentSubscription).toBeDefined();
      expect(billingApi.getUsage).toBeDefined();
      expect(billingApi.createCheckoutSession).toBeDefined();
      expect(billingApi.createPortalSession).toBeDefined();
      expect(billingApi.getInvoices).toBeDefined();
      expect(billingApi.cancelSubscription).toBeDefined();
      expect(billingApi.resumeSubscription).toBeDefined();
    });

    describe('getPlans', () => {
      it('returns all plans', async () => {
        const mockPlans = createMockPlans();
        mockApiResponse('/billing/plans', mockPlans);

        const result = await billingApi.getPlans();
        expect(result).toHaveLength(4);
        expect(result.map((p) => p.id)).toContain('free');
        expect(result.map((p) => p.id)).toContain('team');
      });
    });

    describe('getCurrentSubscription', () => {
      it('returns current subscription', async () => {
        const mockSub = createMockSubscription();
        mockApiResponse('/billing/subscription', mockSub);

        const result = await billingApi.getCurrentSubscription();
        expect(result.status).toBe('active');
        expect(result.plan_id).toBeDefined();
      });
    });

    describe('getUsage', () => {
      it('returns usage stats', async () => {
        const mockUsage = createMockUsageStats();
        mockApiResponse('/billing/usage', mockUsage);

        const result = await billingApi.getUsage();
        expect(result.tickets_this_month).toBeDefined();
        expect(result.tickets_limit).toBeDefined();
      });
    });

    describe('createCheckoutSession', () => {
      it('creates checkout session', async () => {
        mockApiResponse(
          '/billing/checkout',
          { sessionId: 'cs_test_123', url: 'https://checkout.stripe.com/pay/cs_test_123' },
          { method: 'POST' }
        );

        const result = await billingApi.createCheckoutSession('price_team_monthly');
        expect(result.sessionId).toBe('cs_test_123');
        expect(result.url).toContain('stripe.com');
      });
    });

    describe('createPortalSession', () => {
      it('creates portal session', async () => {
        mockApiResponse('/billing/portal', { url: 'https://billing.stripe.com/session' }, { method: 'POST' });

        const result = await billingApi.createPortalSession();
        expect(result.url).toContain('stripe.com');
      });
    });

    describe('getInvoices', () => {
      it('returns invoices', async () => {
        const mockInvoices = createMockInvoices();
        mockApiResponse('/billing/invoices', mockInvoices);

        const result = await billingApi.getInvoices();
        expect(result).toHaveLength(3);
        expect(result[0].status).toBe('paid');
      });
    });

    describe('cancelSubscription', () => {
      it('cancels subscription', async () => {
        const mockSub = createMockSubscription({ cancel_at_period_end: true });
        mockApiResponse('/billing/subscription/cancel', mockSub, { method: 'POST' });

        const result = await billingApi.cancelSubscription();
        expect(result.cancel_at_period_end).toBe(true);
      });
    });

    describe('resumeSubscription', () => {
      it('resumes subscription', async () => {
        const mockSub = createMockSubscription({ cancel_at_period_end: false });
        mockApiResponse('/billing/subscription/resume', mockSub, { method: 'POST' });

        const result = await billingApi.resumeSubscription();
        expect(result.cancel_at_period_end).toBe(false);
      });
    });
  });

  // ===========================================================================
  // Organizations API
  // ===========================================================================
  describe('organizationsApi', () => {
    describe('getCurrent', () => {
      it('returns current organization', async () => {
        const mockOrg = createMockOrganization();
        mockApiResponse('/organizations/current', mockOrg);

        const result = await organizationsApi.getCurrent();
        expect(result.id).toBe(mockOrg.id);
        expect(result.name).toBe(mockOrg.name);
      });
    });

    describe('update', () => {
      it('updates organization', async () => {
        const mockOrg = createMockOrganization({ name: 'Updated Org' });
        mockApiResponse('/organizations/current', mockOrg, { method: 'PATCH' });

        const result = await organizationsApi.update({ name: 'Updated Org' });
        expect(result.name).toBe('Updated Org');
      });
    });

    describe('getMembers', () => {
      it('returns organization members', async () => {
        mockApiResponse('/organizations/current/members', [
          { id: '1', email: 'admin@example.com', role: 'admin' },
          { id: '2', email: 'member@example.com', role: 'member' },
        ]);

        const result = await organizationsApi.getMembers();
        expect(result).toHaveLength(2);
      });
    });

    describe('inviteMember', () => {
      it('invites a new member', async () => {
        mockApiResponse(
          '/organizations/current/members',
          { id: '3', email: 'new@example.com', role: 'member' },
          { method: 'POST' }
        );

        const result = await organizationsApi.inviteMember('new@example.com', 'member');
        expect(result.email).toBe('new@example.com');
        expect(result.role).toBe('member');
      });
    });

    describe('removeMember', () => {
      it('removes a member', async () => {
        mockApiResponse('/organizations/current/members/member-123', {}, { method: 'DELETE' });

        await expect(organizationsApi.removeMember('member-123')).resolves.not.toThrow();
      });
    });

    describe('updateMemberRole', () => {
      it('updates member role', async () => {
        mockApiResponse(
          '/organizations/current/members/member-123',
          { id: 'member-123', role: 'admin' },
          { method: 'PATCH' }
        );

        const result = await organizationsApi.updateMemberRole('member-123', 'admin');
        expect(result.role).toBe('admin');
      });
    });
  });

  // ===========================================================================
  // createApiClient
  // ===========================================================================
  describe('createApiClient', () => {
    it('creates client with default options', () => {
      const client = createApiClient();
      expect(client.get).toBeDefined();
      expect(client.post).toBeDefined();
      expect(client.put).toBeDefined();
      expect(client.patch).toBeDefined();
      expect(client.delete).toBeDefined();
    });

    it('makes GET requests', async () => {
      mockApiResponse('/test', { data: 'test' });
      const client = createApiClient();

      const result = await client.get<{ data: string }>('/test');
      expect(result.data).toBe('test');
    });

    it('makes POST requests with body', async () => {
      mockApiResponse('/test', { id: 1 }, { method: 'POST' });
      const client = createApiClient();

      const result = await client.post<{ id: number }>('/test', { name: 'test' });
      expect(result.id).toBe(1);
    });

    it('makes PUT requests with body', async () => {
      mockApiResponse('/test/1', { id: 1, name: 'updated' }, { method: 'PUT' });
      const client = createApiClient();

      const result = await client.put<{ id: number; name: string }>('/test/1', { name: 'updated' });
      expect(result.name).toBe('updated');
    });

    it('makes PATCH requests with body', async () => {
      mockApiResponse('/test/1', { id: 1, status: 'active' }, { method: 'PATCH' });
      const client = createApiClient();

      const result = await client.patch<{ id: number; status: string }>('/test/1', { status: 'active' });
      expect(result.status).toBe('active');
    });

    it('makes DELETE requests', async () => {
      mockApiResponse('/test/1', {}, { method: 'DELETE' });
      const client = createApiClient();

      await expect(client.delete('/test/1')).resolves.not.toThrow();
    });
  });

  // ===========================================================================
  // validatedRequest
  // ===========================================================================
  describe('validatedRequest', () => {
    const userSchema = z.object({
      id: z.string(),
      email: z.string().email(),
      name: z.string(),
    });

    it('validates successful response', async () => {
      mockApiResponse('/users/me', { id: '123', email: 'test@example.com', name: 'Test' });

      const getUser = validatedRequest(userSchema);
      const result = await getUser('/users/me');

      expect(result.id).toBe('123');
      expect(result.email).toBe('test@example.com');
    });

    it('throws ValidationError on invalid response', async () => {
      mockApiResponse('/users/me', { id: 123, email: 'invalid', name: null });

      const getUser = validatedRequest(userSchema);

      await expect(getUser('/users/me')).rejects.toThrow(ValidationError);
    });

    it('includes validation issues in error', async () => {
      mockApiResponse('/users/me', { id: 123, email: 'invalid' });

      const getUser = validatedRequest(userSchema);

      try {
        await getUser('/users/me');
        fail('Should have thrown');
      } catch (error) {
        expect(error).toBeInstanceOf(ValidationError);
        expect((error as ValidationError).issues.length).toBeGreaterThan(0);
      }
    });
  });

  // ===========================================================================
  // Error Handling Edge Cases
  // ===========================================================================
  describe('Error handling edge cases', () => {
    it('handles empty error response body', async () => {
      (global.fetch as jest.Mock).mockResolvedValueOnce(
        new Response('', {
          status: 500,
          headers: { 'Content-Type': 'application/json' },
        })
      );

      await expect(authApi.getCurrentUser()).rejects.toThrow(ApiError);
    });

    it('handles non-JSON error response', async () => {
      (global.fetch as jest.Mock).mockResolvedValueOnce(
        new Response('Internal Server Error', {
          status: 400,
          headers: { 'Content-Type': 'text/plain' },
        })
      );

      await expect(authApi.getCurrentUser()).rejects.toMatchObject({
        name: 'ApiError',
        message: 'Internal Server Error',
      });
    });

    it('sanitizes HTML error responses to a user-safe message', async () => {
      (global.fetch as jest.Mock).mockResolvedValueOnce(
        new Response('<html><body>bad gateway</body></html>', {
          status: 400,
          headers: { 'Content-Type': 'text/html' },
        })
      );

      await expect(authApi.getCurrentUser()).rejects.toMatchObject({
        name: 'ApiError',
        message: 'Server returned an unexpected HTML response.',
      });
    });

    it('returns a clearer offline network error message', async () => {
      Object.defineProperty(global.navigator, 'onLine', {
        configurable: true,
        get: () => false,
      });

      (global.fetch as jest.Mock).mockImplementation(() => {
        throw new TypeError('Failed to fetch');
      });

      const noRetryClient = createApiClient({ maxRetries: 0 });
      await expect(noRetryClient.get('/auth/me')).rejects.toMatchObject({
        name: 'NetworkError',
        message: 'You appear to be offline. Check your internet connection and try again.',
      });

      Object.defineProperty(global.navigator, 'onLine', {
        configurable: true,
        get: () => true,
      });
    });

    it('handles 204 No Content response', async () => {
      (global.fetch as jest.Mock).mockResolvedValueOnce(
        new Response(null, {
          status: 204,
          headers: {},
        })
      );

      const result = await authApi.logout();
      expect(result).toEqual({});
    });
  });
});
