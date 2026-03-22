/**
 * @fileoverview Tests for JWT token refresh mechanism
 * 
 * Tests the automatic token refresh functionality in NextAuth JWT callback:
 * - Token refresh triggered when access token expires
 * - New tokens stored after successful refresh
 * - RefreshAccessTokenError set when refresh fails
 * - Session includes error field for frontend handling
 */

import { authOptions } from '@/lib/auth';

// Mock fetch globally
const mockFetch = jest.fn();
global.fetch = mockFetch;

// Mock config
jest.mock('@/lib/config', () => ({
  apiConfig: {
    baseUrl: 'http://localhost:8000',
    version: 'v1',
  },
  authConfig: {
    providers: {
      google: { clientId: null, clientSecret: null },
      microsoft: { clientId: null, clientSecret: null },
    },
    pages: {
      signIn: '/login',
      signOut: '/logout',
      error: '/auth/error',
    },
    session: {
      strategy: 'jwt',
      maxAge: 30 * 24 * 60 * 60, // 30 days
    },
    jwt: {
      maxAge: 30 * 24 * 60 * 60, // 30 days
    },
  },
  apiRoutes: {
    auth: {
      login: '/auth/login',
      register: '/auth/register',
      refresh: '/auth/refresh',
      sso: {
        callback: '/auth/sso/callback',
      },
    },
  },
  getBackendApiUrl: (endpoint: string) => `http://localhost:8000/api/v1${endpoint}`,
  isOAuthProviderConfigured: () => false,
  config: {
    isDev: false,
    isProd: false,
  },
}));

describe('Token Refresh Mechanism', () => {
  // Get references to the callbacks
  const jwtCallback = authOptions.callbacks!.jwt!;
  const sessionCallback = authOptions.callbacks!.session!;

  // Store original Date.now
  const originalDateNow = Date.now;
  let mockNow: number;

  beforeEach(() => {
    jest.clearAllMocks();
    mockNow = 1700000000000; // Fixed timestamp for testing
    jest.spyOn(Date, 'now').mockImplementation(() => mockNow);
  });

  afterEach(() => {
    Date.now = originalDateNow;
  });

  describe('JWT Callback - Initial Sign In', () => {
    it('should store token data and calculate expiry on initial sign in', async () => {
      const user = {
        id: 'user-123',
        email: 'test@example.com',
        name: 'Test User',
        accessToken: 'initial-access-token',
        refreshToken: 'initial-refresh-token',
        accessTokenExpires: 900, // 15 minutes in seconds (from backend)
      };

      const token = {
        sub: 'user-123',
      };

      const result = await jwtCallback({
        token,
        user,
        account: { provider: 'credentials', type: 'credentials' },
        trigger: 'signIn',
      } as Parameters<typeof jwtCallback>[0]);

      expect(result.id).toBe('user-123');
      expect(result.accessToken).toBe('initial-access-token');
      expect(result.refreshToken).toBe('initial-refresh-token');
      // Token expires in 15 minutes (900 * 1000 ms from now)
      expect(result.accessTokenExpires).toBe(mockNow + 900 * 1000);
    });

    it('should use default 15 minute expiry if not specified', async () => {
      const user = {
        id: 'user-123',
        email: 'test@example.com',
        name: 'Test User',
        accessToken: 'initial-access-token',
        refreshToken: 'initial-refresh-token',
        // accessTokenExpires not provided
      };

      const token = {
        sub: 'user-123',
      };

      const result = await jwtCallback({
        token,
        user,
        account: { provider: 'credentials', type: 'credentials' },
        trigger: 'signIn',
      } as Parameters<typeof jwtCallback>[0]);

      // Default 15 minutes (900 seconds)
      expect(result.accessTokenExpires).toBe(mockNow + 900 * 1000);
    });
  });

  describe('JWT Callback - Token Still Valid', () => {
    it('should return token unchanged when access token is still valid', async () => {
      const token = {
        id: 'user-123',
        sub: 'user-123',
        accessToken: 'valid-access-token',
        refreshToken: 'valid-refresh-token',
        // Token expires in 10 minutes (well beyond the 60 second buffer)
        accessTokenExpires: mockNow + 10 * 60 * 1000,
      };

      const result = await jwtCallback({
        token,
        user: undefined,
        account: undefined,
        trigger: 'update',
      } as Parameters<typeof jwtCallback>[0]);

      // Token should be unchanged
      expect(result.accessToken).toBe('valid-access-token');
      expect(result.refreshToken).toBe('valid-refresh-token');
      expect(result.accessTokenExpires).toBe(token.accessTokenExpires);
      expect(result.error).toBeUndefined();

      // Fetch should not be called (no refresh needed)
      expect(mockFetch).not.toHaveBeenCalled();
    });
  });

  describe('JWT Callback - Token Expired', () => {
    it('should refresh token when access token is expired', async () => {
      const token = {
        id: 'user-123',
        sub: 'user-123',
        accessToken: 'expired-access-token',
        refreshToken: 'valid-refresh-token',
        // Token expired 5 minutes ago
        accessTokenExpires: mockNow - 5 * 60 * 1000,
      };

      // Mock successful refresh response
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({
          access_token: 'new-access-token',
          refresh_token: 'new-refresh-token',
          token_type: 'bearer',
          expires_in: 900, // 15 minutes
          refresh_expires_in: 604800, // 7 days
        }),
      });

      const result = await jwtCallback({
        token,
        user: undefined,
        account: undefined,
        trigger: 'update',
      } as Parameters<typeof jwtCallback>[0]);

      // Should have called refresh endpoint
      expect(mockFetch).toHaveBeenCalledWith(
        'http://localhost:8000/api/v1/auth/refresh',
        expect.objectContaining({
          method: 'POST',
          headers: expect.objectContaining({
            'Content-Type': 'application/json',
          }),
          body: JSON.stringify({ refresh_token: 'valid-refresh-token' }),
        })
      );

      // Token should be updated with new values
      expect(result.accessToken).toBe('new-access-token');
      expect(result.refreshToken).toBe('new-refresh-token');
      expect(result.accessTokenExpires).toBe(mockNow + 900 * 1000);
      expect(result.error).toBeUndefined();
    });

    it('should refresh token when access token is about to expire (within buffer)', async () => {
      const token = {
        id: 'user-123',
        sub: 'user-123',
        accessToken: 'expiring-access-token',
        refreshToken: 'valid-refresh-token',
        // Token expires in 30 seconds (within the 60 second buffer)
        accessTokenExpires: mockNow + 30 * 1000,
      };

      // Mock successful refresh response
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({
          access_token: 'new-access-token',
          refresh_token: 'new-refresh-token',
          token_type: 'bearer',
          expires_in: 900,
          refresh_expires_in: 604800,
        }),
      });

      const result = await jwtCallback({
        token,
        user: undefined,
        account: undefined,
        trigger: 'update',
      } as Parameters<typeof jwtCallback>[0]);

      // Should have attempted refresh
      expect(mockFetch).toHaveBeenCalled();

      // Token should be updated
      expect(result.accessToken).toBe('new-access-token');
      expect(result.refreshToken).toBe('new-refresh-token');
    });

    it('should set error when refresh fails', async () => {
      const token = {
        id: 'user-123',
        sub: 'user-123',
        accessToken: 'expired-access-token',
        refreshToken: 'invalid-refresh-token',
        // Token expired
        accessTokenExpires: mockNow - 5 * 60 * 1000,
      };

      // Mock failed refresh response (401 - invalid refresh token)
      mockFetch.mockResolvedValueOnce({
        ok: false,
        json: () => Promise.resolve({
          detail: 'Invalid or expired refresh token',
        }),
      });

      const result = await jwtCallback({
        token,
        user: undefined,
        account: undefined,
        trigger: 'update',
      } as Parameters<typeof jwtCallback>[0]);

      // Should have attempted refresh
      expect(mockFetch).toHaveBeenCalled();

      // Token should have error set, but keep existing tokens
      // (frontend will handle the error and redirect to login)
      expect(result.error).toBe('RefreshAccessTokenError');
    });

    it('should set error when refresh request throws', async () => {
      const token = {
        id: 'user-123',
        sub: 'user-123',
        accessToken: 'expired-access-token',
        refreshToken: 'valid-refresh-token',
        accessTokenExpires: mockNow - 5 * 60 * 1000,
      };

      // Mock network error
      mockFetch.mockRejectedValueOnce(new Error('Network error'));

      const result = await jwtCallback({
        token,
        user: undefined,
        account: undefined,
        trigger: 'update',
      } as Parameters<typeof jwtCallback>[0]);

      // Token should have error set
      expect(result.error).toBe('RefreshAccessTokenError');
    });
  });

  describe('JWT Callback - Edge Cases', () => {
    it('should return early if no access token exists', async () => {
      const token = {
        id: 'user-123',
        sub: 'user-123',
        // No accessToken or refreshToken
      };

      const result = await jwtCallback({
        token,
        user: undefined,
        account: undefined,
        trigger: 'update',
      } as Parameters<typeof jwtCallback>[0]);

      // Should return token unchanged without attempting refresh
      expect(mockFetch).not.toHaveBeenCalled();
      expect(result.error).toBeUndefined();
    });

    it('should return early if no refresh token exists', async () => {
      const token = {
        id: 'user-123',
        sub: 'user-123',
        accessToken: 'expired-access-token',
        // No refreshToken
        accessTokenExpires: mockNow - 5 * 60 * 1000,
      };

      const result = await jwtCallback({
        token,
        user: undefined,
        account: undefined,
        trigger: 'update',
      } as Parameters<typeof jwtCallback>[0]);

      // Should return token unchanged without attempting refresh
      expect(mockFetch).not.toHaveBeenCalled();
    });

    it('should use sub as fallback for id when not set', async () => {
      const token = {
        sub: 'fallback-user-id',
        accessToken: 'access-token',
        refreshToken: 'refresh-token',
        accessTokenExpires: mockNow + 10 * 60 * 1000,
      };

      const result = await jwtCallback({
        token,
        user: undefined,
        account: undefined,
        trigger: 'update',
      } as Parameters<typeof jwtCallback>[0]);

      expect(result.id).toBe('fallback-user-id');
    });

    it('should clear previous error on successful refresh', async () => {
      const token = {
        id: 'user-123',
        sub: 'user-123',
        accessToken: 'expired-access-token',
        refreshToken: 'valid-refresh-token',
        accessTokenExpires: mockNow - 5 * 60 * 1000,
        error: 'RefreshAccessTokenError' as const, // Previous error
      };

      // Mock successful refresh
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({
          access_token: 'new-access-token',
          refresh_token: 'new-refresh-token',
          token_type: 'bearer',
          expires_in: 900,
          refresh_expires_in: 604800,
        }),
      });

      const result = await jwtCallback({
        token,
        user: undefined,
        account: undefined,
        trigger: 'update',
      } as Parameters<typeof jwtCallback>[0]);

      // Error should be cleared
      expect(result.error).toBeUndefined();
    });
  });

  describe('Session Callback', () => {
    it('should pass through token error to session', () => {
      const session = {
        user: {
          id: '',
          email: 'test@example.com',
          name: 'Test User',
        },
        expires: new Date(mockNow + 24 * 60 * 60 * 1000).toISOString(),
      };

      const token = {
        id: 'user-123',
        sub: 'user-123',
        accessToken: 'access-token',
        refreshToken: 'refresh-token',
        error: 'RefreshAccessTokenError' as const,
      };

      const result = sessionCallback({
        session,
        token,
        user: undefined as never,
        newSession: undefined,
        trigger: 'update',
      });

      expect(result.error).toBe('RefreshAccessTokenError');
    });

    it('should not include error in session when no error', () => {
      const session = {
        user: {
          id: '',
          email: 'test@example.com',
          name: 'Test User',
        },
        expires: new Date(mockNow + 24 * 60 * 60 * 1000).toISOString(),
      };

      const token = {
        id: 'user-123',
        sub: 'user-123',
        accessToken: 'access-token',
        refreshToken: 'refresh-token',
        // No error
      };

      const result = sessionCallback({
        session,
        token,
        user: undefined as never,
        newSession: undefined,
        trigger: 'update',
      });

      expect(result.error).toBeUndefined();
    });

    it('should include accessToken and refreshToken in session', () => {
      const session = {
        user: {
          id: '',
          email: 'test@example.com',
          name: 'Test User',
        },
        expires: new Date(mockNow + 24 * 60 * 60 * 1000).toISOString(),
      };

      const token = {
        id: 'user-123',
        sub: 'user-123',
        accessToken: 'the-access-token',
        refreshToken: 'the-refresh-token',
        organization: { id: 'org-1', name: 'Test Org', slug: 'test-org' },
      };

      const result = sessionCallback({
        session,
        token,
        user: undefined as never,
        newSession: undefined,
        trigger: 'update',
      });

      expect(result.accessToken).toBe('the-access-token');
      expect(result.refreshToken).toBe('the-refresh-token');
      expect(result.organization).toEqual({ id: 'org-1', name: 'Test Org', slug: 'test-org' });
      expect(result.user.id).toBe('user-123');
    });
  });

  describe('SSO Sign In', () => {
    it('should store token expiry from SSO callback response', async () => {
      // Simulating what happens after SSO callback updates the user
      const user = {
        id: 'sso-user-123',
        email: 'sso@example.com',
        name: 'SSO User',
        accessToken: 'sso-access-token',
        refreshToken: 'sso-refresh-token',
        accessTokenExpires: 900, // Backend returns expires_in in seconds
      };

      const token = {
        sub: 'sso-user-123',
      };

      const result = await jwtCallback({
        token,
        user,
        account: { provider: 'google', type: 'oauth' },
        trigger: 'signIn',
      } as Parameters<typeof jwtCallback>[0]);

      expect(result.provider).toBe('google');
      expect(result.accessToken).toBe('sso-access-token');
      expect(result.refreshToken).toBe('sso-refresh-token');
      expect(result.accessTokenExpires).toBe(mockNow + 900 * 1000);
    });
  });
});

describe('Token Refresh Buffer', () => {
  const jwtCallback = authOptions.callbacks!.jwt!;

  // Store original Date.now
  const originalDateNow = Date.now;
  let mockNow: number;

  beforeEach(() => {
    jest.clearAllMocks();
    mockNow = 1700000000000;
    jest.spyOn(Date, 'now').mockImplementation(() => mockNow);
  });

  afterEach(() => {
    Date.now = originalDateNow;
  });

  it('should NOT refresh when token expires in exactly 61 seconds', async () => {
    const token = {
      id: 'user-123',
      sub: 'user-123',
      accessToken: 'access-token',
      refreshToken: 'refresh-token',
      // Token expires in 61 seconds (just outside the 60 second buffer)
      accessTokenExpires: mockNow + 61 * 1000,
    };

    await jwtCallback({
      token,
      user: undefined,
      account: undefined,
      trigger: 'update',
    } as Parameters<typeof jwtCallback>[0]);

    // Should NOT attempt refresh
    expect(mockFetch).not.toHaveBeenCalled();
  });

  it('should refresh when token expires in exactly 60 seconds', async () => {
    const token = {
      id: 'user-123',
      sub: 'user-123',
      accessToken: 'access-token',
      refreshToken: 'refresh-token',
      // Token expires in exactly 60 seconds (at the buffer boundary)
      accessTokenExpires: mockNow + 60 * 1000,
    };

    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve({
        access_token: 'new-access-token',
        refresh_token: 'new-refresh-token',
        token_type: 'bearer',
        expires_in: 900,
        refresh_expires_in: 604800,
      }),
    });

    await jwtCallback({
      token,
      user: undefined,
      account: undefined,
      trigger: 'update',
    } as Parameters<typeof jwtCallback>[0]);

    // Should attempt refresh
    expect(mockFetch).toHaveBeenCalled();
  });

  it('should refresh when token expires in exactly 59 seconds', async () => {
    const token = {
      id: 'user-123',
      sub: 'user-123',
      accessToken: 'access-token',
      refreshToken: 'refresh-token',
      // Token expires in 59 seconds (within the buffer)
      accessTokenExpires: mockNow + 59 * 1000,
    };

    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve({
        access_token: 'new-access-token',
        refresh_token: 'new-refresh-token',
        token_type: 'bearer',
        expires_in: 900,
        refresh_expires_in: 604800,
      }),
    });

    await jwtCallback({
      token,
      user: undefined,
      account: undefined,
      trigger: 'update',
    } as Parameters<typeof jwtCallback>[0]);

    // Should attempt refresh
    expect(mockFetch).toHaveBeenCalled();
  });
});
