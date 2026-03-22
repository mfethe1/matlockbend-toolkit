import { ApiError, authApi, billingApi, organizationsApi } from '@/lib/api';

// Mock fetch globally
const mockFetch = jest.fn();
global.fetch = mockFetch;

describe('ApiError', () => {
  it('creates error with status and message', () => {
    const error = new ApiError(404, 'Not Found');

    expect(error.status).toBe(404);
    expect(error.message).toBe('Not Found');
    expect(error.name).toBe('ApiError');
  });

  it('creates error with validation errors', () => {
    const validationErrors = {
      email: ['Invalid email format'],
      password: ['Too short', 'Missing uppercase'],
    };
    const error = new ApiError(422, 'Validation failed', validationErrors);

    expect(error.status).toBe(422);
    expect(error.errors).toEqual(validationErrors);
  });

  it('is instanceof Error', () => {
    const error = new ApiError(500, 'Internal error');
    expect(error instanceof Error).toBe(true);
  });
});

describe('API Error Handling', () => {
  beforeEach(() => {
    mockFetch.mockClear();
  });

  describe('Network Errors', () => {
    it('handles network failure gracefully', async () => {
      mockFetch.mockRejectedValueOnce(new TypeError('Failed to fetch'));

      await expect(authApi.getCurrentUser()).rejects.toThrow('Failed to fetch');
    });

    it('handles timeout errors', async () => {
      mockFetch.mockRejectedValueOnce(new DOMException('Aborted', 'AbortError'));

      await expect(billingApi.getPlans()).rejects.toThrow('Aborted');
    });

    it('handles DNS resolution failures', async () => {
      mockFetch.mockRejectedValueOnce(new TypeError('getaddrinfo ENOTFOUND'));

      await expect(authApi.login({ email: 'test@test.com', password: 'pass' }))
        .rejects.toThrow();
    });
  });

  describe('HTTP Error Responses', () => {
    it('handles 400 Bad Request', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: false,
        status: 400,
        json: () => Promise.resolve({ message: 'Invalid request body' }),
      });

      await expect(authApi.register({
        email: 'test@test.com',
        password: 'pass',
        full_name: 'Test',
      })).rejects.toMatchObject({
        status: 400,
        message: 'Invalid request body',
      });
    });

    it('handles 401 Unauthorized', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: false,
        status: 401,
        json: () => Promise.resolve({ message: 'Invalid credentials' }),
      });

      await expect(authApi.login({
        email: 'test@test.com',
        password: 'wrong',
      })).rejects.toMatchObject({
        status: 401,
        message: 'Invalid credentials',
      });
    });

    it('handles 403 Forbidden', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: false,
        status: 403,
        json: () => Promise.resolve({ message: 'Access denied' }),
      });

      await expect(organizationsApi.getCurrent()).rejects.toMatchObject({
        status: 403,
        message: 'Access denied',
      });
    });

    it('handles 404 Not Found', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: false,
        status: 404,
        json: () => Promise.resolve({ message: 'Resource not found' }),
      });

      await expect(billingApi.getCurrentSubscription()).rejects.toMatchObject({
        status: 404,
        message: 'Resource not found',
      });
    });

    it('handles 422 Validation Error with field errors', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: false,
        status: 422,
        json: () => Promise.resolve({
          message: 'Validation failed',
          errors: {
            email: ['Email already in use'],
            password: ['Password too weak'],
          },
        }),
      });

      try {
        await authApi.register({
          email: 'exists@test.com',
          password: 'weak',
          full_name: 'Test',
        });
        fail('Should have thrown');
      } catch (error) {
        expect(error).toBeInstanceOf(ApiError);
        expect((error as ApiError).status).toBe(422);
        expect((error as ApiError).errors).toEqual({
          email: ['Email already in use'],
          password: ['Password too weak'],
        });
      }
    });

    it('handles 429 Too Many Requests', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: false,
        status: 429,
        json: () => Promise.resolve({ message: 'Rate limit exceeded' }),
      });

      await expect(authApi.login({
        email: 'test@test.com',
        password: 'pass',
      })).rejects.toMatchObject({
        status: 429,
        message: 'Rate limit exceeded',
      });
    });

    it('handles 500 Internal Server Error', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: false,
        status: 500,
        json: () => Promise.resolve({ message: 'Internal server error' }),
      });

      await expect(billingApi.getPlans()).rejects.toMatchObject({
        status: 500,
        message: 'Internal server error',
      });
    });

    it('handles 502 Bad Gateway', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: false,
        status: 502,
        json: () => Promise.resolve({ message: 'Bad gateway' }),
      });

      await expect(billingApi.getUsage()).rejects.toMatchObject({
        status: 502,
      });
    });

    it('handles 503 Service Unavailable', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: false,
        status: 503,
        json: () => Promise.resolve({ message: 'Service temporarily unavailable' }),
      });

      await expect(authApi.getCurrentUser()).rejects.toMatchObject({
        status: 503,
      });
    });
  });

  describe('Response Parsing Errors', () => {
    it('handles non-JSON error response', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: false,
        status: 500,
        json: () => Promise.reject(new SyntaxError('Unexpected token')),
      });

      await expect(authApi.getCurrentUser()).rejects.toMatchObject({
        status: 500,
        message: 'An error occurred',
      });
    });

    it('handles empty error response body', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: false,
        status: 500,
        json: () => Promise.resolve({}),
      });

      await expect(authApi.getCurrentUser()).rejects.toMatchObject({
        status: 500,
        message: 'An error occurred',
      });
    });

    it('handles error response with detail field (FastAPI format)', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: false,
        status: 400,
        json: () => Promise.resolve({ detail: 'Invalid token' }),
      });

      await expect(authApi.verifyEmail('bad-token')).rejects.toMatchObject({
        status: 400,
        message: 'Invalid token',
      });
    });
  });

  describe('204 No Content Responses', () => {
    it('handles 204 response correctly', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: true,
        status: 204,
        json: () => Promise.reject(new Error('No content')),
      });

      const result = await authApi.logout();
      expect(result).toEqual({});
    });
  });

  describe('Request Parameter Handling', () => {
    it('omits undefined params from query string', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: () => Promise.resolve({ url: 'https://sso.example.com' }),
      });

      await authApi.initSSO('google', undefined);

      expect(mockFetch).toHaveBeenCalledWith(
        expect.stringContaining('/auth/sso/init'),
        expect.any(Object)
      );
      const calledUrl = mockFetch.mock.calls[0][0];
      expect(calledUrl).not.toContain('redirect_uri=undefined');
    });

    it('includes all defined params in query string', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: () => Promise.resolve({ url: 'https://sso.example.com' }),
      });

      await authApi.initSSO('google', 'https://app.example.com/callback');

      const calledUrl = mockFetch.mock.calls[0][0];
      expect(calledUrl).toContain('provider=google');
      expect(calledUrl).toContain('redirect_uri=');
    });
  });
});

describe('Billing API Edge Cases', () => {
  beforeEach(() => {
    mockFetch.mockClear();
  });

  it('handles subscription not found for new user', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: false,
      status: 404,
      json: () => Promise.resolve({ message: 'No active subscription' }),
    });

    await expect(billingApi.getCurrentSubscription()).rejects.toMatchObject({
      status: 404,
    });
  });

  it('handles payment declined during checkout', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: false,
      status: 400,
      json: () => Promise.resolve({ message: 'Payment method declined' }),
    });

    await expect(billingApi.createCheckoutSession('price_123')).rejects.toMatchObject({
      status: 400,
      message: 'Payment method declined',
    });
  });

  it('handles subscription already canceled', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: false,
      status: 400,
      json: () => Promise.resolve({ message: 'Subscription already canceled' }),
    });

    await expect(billingApi.cancelSubscription()).rejects.toMatchObject({
      status: 400,
    });
  });

  it('handles cannot resume non-canceled subscription', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: false,
      status: 400,
      json: () => Promise.resolve({ message: 'Subscription is not scheduled for cancellation' }),
    });

    await expect(billingApi.resumeSubscription()).rejects.toMatchObject({
      status: 400,
    });
  });

  it('handles empty invoices list', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: () => Promise.resolve([]),
    });

    const invoices = await billingApi.getInvoices();
    expect(invoices).toEqual([]);
  });
});

describe('Organization API Edge Cases', () => {
  beforeEach(() => {
    mockFetch.mockClear();
  });

  it('handles member already exists', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: false,
      status: 400,
      json: () => Promise.resolve({ message: 'User is already a member' }),
    });

    await expect(organizationsApi.inviteMember('existing@test.com', 'member'))
      .rejects.toMatchObject({
        status: 400,
        message: 'User is already a member',
      });
  });

  it('handles cannot remove last admin', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: false,
      status: 400,
      json: () => Promise.resolve({ message: 'Cannot remove the last admin' }),
    });

    await expect(organizationsApi.removeMember('member-123'))
      .rejects.toMatchObject({
        status: 400,
      });
  });

  it('handles cannot demote last admin', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: false,
      status: 400,
      json: () => Promise.resolve({ message: 'Cannot demote the last admin' }),
    });

    await expect(organizationsApi.updateMemberRole('member-123', 'member'))
      .rejects.toMatchObject({
        status: 400,
      });
  });

  it('handles empty members list', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: () => Promise.resolve([]),
    });

    const members = await organizationsApi.getMembers();
    expect(members).toEqual([]);
  });
});
