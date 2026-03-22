/**
 * @fileoverview Tests for SSO session persistence after page reload
 * 
 * Tests the SSO authentication flow to ensure that after a successful
 * signIn callback, the session contains all required data (accessToken,
 * refreshToken, organization, user.id) and that this data persists
 * after a simulated page reload.
 * 
 * This verifies:
 * - signIn callback successfully processes SSO provider data
 * - Backend SSO callback is invoked with correct parameters
 * - User object is mutated with tokens and organization
 * - jwt callback stores all data in the token
 * - session callback exposes data to the client
 * - Token data persists across "page reloads" (subsequent jwt calls)
 */

import { authOptions } from '@/lib/auth';
import type { JiraFlowUser } from '@/lib/auth/types';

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
      google: { clientId: 'mock-google-client-id', clientSecret: 'mock-google-secret' },
      microsoft: { clientId: 'mock-microsoft-client-id', clientSecret: 'mock-microsoft-secret' },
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
  isOAuthProviderConfigured: () => true,
  config: {
    isDev: false,
    isProd: false,
  },
}));

describe('SSO Session Persistence', () => {
  // Get references to the callbacks
  const signInCallback = authOptions.callbacks!.signIn!;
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

  describe('Google SSO Flow', () => {
    it('should complete full SSO flow and persist session data', async () => {
      // Step 1: Mock backend SSO callback response
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({
          tokens: {
            access_token: 'sso-google-access-token',
            refresh_token: 'sso-google-refresh-token',
            token_type: 'bearer',
            expires_in: 900, // 15 minutes
            refresh_expires_in: 604800, // 7 days
          },
          user: {
            id: 'google-user-123',
            email: 'user@gmail.com',
            full_name: 'Google User',
            avatar_url: 'https://lh3.googleusercontent.com/avatar',
            organization_id: 'org-456',
            role: 'admin',
          },
          organization: {
            id: 'org-456',
            name: 'Acme Corp',
            slug: 'acme-corp',
          },
        }),
      });

      // Step 2: Simulate signIn callback with Google provider
      const user: JiraFlowUser = {
        id: 'temp-id', // Will be replaced by backend response
        email: 'user@gmail.com',
        name: 'Google User',
        image: 'https://lh3.googleusercontent.com/avatar',
      };

      const account = {
        provider: 'google',
        type: 'oauth' as const,
        access_token: 'google-oauth-access-token',
        id_token: 'google-id-token',
      };

      const signInResult = await signInCallback({
        user,
        account,
        profile: undefined,
        email: undefined,
        credentials: undefined,
      });

      // Verify signIn succeeded
      expect(signInResult).toBe(true);

      // Verify backend SSO callback was called
      expect(mockFetch).toHaveBeenCalledWith(
        'http://localhost:8000/api/v1/auth/sso/callback',
        expect.objectContaining({
          method: 'POST',
          headers: expect.objectContaining({
            'Content-Type': 'application/json',
          }),
          body: expect.stringContaining('google'),
        })
      );

      // Verify user object was mutated with backend data
      expect(user.accessToken).toBe('sso-google-access-token');
      expect(user.refreshToken).toBe('sso-google-refresh-token');
      expect(user.accessTokenExpires).toBe(900);
      expect(user.id).toBe('google-user-123');
      expect(user.organization).toEqual({
        id: 'org-456',
        name: 'Acme Corp',
        slug: 'acme-corp',
      });

      // Step 3: Simulate jwt callback on initial sign-in
      const token = {
        sub: 'google-user-123',
      };

      const jwtResult = await jwtCallback({
        token,
        user,
        account,
        trigger: 'signIn',
      } as Parameters<typeof jwtCallback>[0]);

      // Verify token contains all user data
      expect(jwtResult.id).toBe('google-user-123');
      expect(jwtResult.accessToken).toBe('sso-google-access-token');
      expect(jwtResult.refreshToken).toBe('sso-google-refresh-token');
      expect(jwtResult.accessTokenExpires).toBe(mockNow + 900 * 1000);
      expect(jwtResult.provider).toBe('google');
      expect(jwtResult.organization).toEqual({
        id: 'org-456',
        name: 'Acme Corp',
        slug: 'acme-corp',
      });

      // Step 4: Simulate session callback
      const session = {
        user: {
          id: '',
          email: 'user@gmail.com',
          name: 'Google User',
        },
        expires: new Date(mockNow + 24 * 60 * 60 * 1000).toISOString(),
      };

      const sessionResult = sessionCallback({
        session,
        token: jwtResult,
        user: undefined as never,
        newSession: undefined,
        trigger: 'getSession',
      });

      // Verify session exposes all required data
      expect(sessionResult.user.id).toBe('google-user-123');
      expect(sessionResult.accessToken).toBe('sso-google-access-token');
      expect(sessionResult.refreshToken).toBe('sso-google-refresh-token');
      expect(sessionResult.organization).toEqual({
        id: 'org-456',
        name: 'Acme Corp',
        slug: 'acme-corp',
      });
      expect(sessionResult.error).toBeUndefined();

      // Step 5: Simulate page reload (jwt callback without user)
      const reloadedToken = await jwtCallback({
        token: jwtResult,
        user: undefined,
        account: undefined,
        trigger: 'update',
      } as Parameters<typeof jwtCallback>[0]);

      // Verify token data persists after reload
      expect(reloadedToken.id).toBe('google-user-123');
      expect(reloadedToken.accessToken).toBe('sso-google-access-token');
      expect(reloadedToken.refreshToken).toBe('sso-google-refresh-token');
      expect(reloadedToken.organization).toEqual({
        id: 'org-456',
        name: 'Acme Corp',
        slug: 'acme-corp',
      });
      expect(reloadedToken.error).toBeUndefined();

      // Verify no additional fetch calls (token still valid)
      expect(mockFetch).toHaveBeenCalledTimes(1);
    });
  });

  describe('Microsoft SSO Flow', () => {
    it('should complete full SSO flow with Microsoft provider', async () => {
      // Mock backend SSO callback response
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({
          tokens: {
            access_token: 'sso-microsoft-access-token',
            refresh_token: 'sso-microsoft-refresh-token',
            token_type: 'bearer',
            expires_in: 900,
            refresh_expires_in: 604800,
          },
          user: {
            id: 'microsoft-user-789',
            email: 'user@outlook.com',
            full_name: 'Microsoft User',
            avatar_url: 'https://graph.microsoft.com/avatar',
            organization_id: 'org-789',
            role: 'member',
          },
          organization: {
            id: 'org-789',
            name: 'Tech Startup',
            slug: 'tech-startup',
          },
        }),
      });

      // Simulate signIn callback with Microsoft provider
      const user: JiraFlowUser = {
        id: 'temp-id',
        email: 'user@outlook.com',
        name: 'Microsoft User',
        image: 'https://graph.microsoft.com/avatar',
      };

      const account = {
        provider: 'azure-ad',
        type: 'oauth' as const,
        access_token: 'microsoft-oauth-access-token',
        id_token: 'microsoft-id-token',
      };

      await signInCallback({
        user,
        account,
        profile: undefined,
        email: undefined,
        credentials: undefined,
      });

      // Verify user was mutated
      expect(user.accessToken).toBe('sso-microsoft-access-token');
      expect(user.organization).toEqual({
        id: 'org-789',
        name: 'Tech Startup',
        slug: 'tech-startup',
      });

      // Simulate jwt callback
      const token = { sub: 'microsoft-user-789' };
      const jwtResult = await jwtCallback({
        token,
        user,
        account,
        trigger: 'signIn',
      } as Parameters<typeof jwtCallback>[0]);

      // Verify token data
      expect(jwtResult.id).toBe('microsoft-user-789');
      expect(jwtResult.provider).toBe('azure-ad');
      expect(jwtResult.organization).toEqual({
        id: 'org-789',
        name: 'Tech Startup',
        slug: 'tech-startup',
      });
    });
  });

  describe('SSO Error Handling', () => {
    it('should return false when backend SSO callback fails', async () => {
      // Mock backend error response
      mockFetch.mockResolvedValueOnce({
        ok: false,
        status: 401,
        json: () => Promise.resolve({
          detail: 'Invalid SSO token',
        }),
      });

      const user: JiraFlowUser = {
        id: 'temp-id',
        email: 'user@gmail.com',
        name: 'Google User',
      };

      const account = {
        provider: 'google',
        type: 'oauth' as const,
        access_token: 'invalid-token',
        id_token: 'invalid-id-token',
      };

      const result = await signInCallback({
        user,
        account,
        profile: undefined,
        email: undefined,
        credentials: undefined,
      });

      // Verify signIn failed
      expect(result).toBe(false);

      // Verify user was not mutated
      expect(user.accessToken).toBeUndefined();
      expect(user.organization).toBeUndefined();
    });

    it('should return false when backend SSO callback throws network error', async () => {
      // Mock network error
      mockFetch.mockRejectedValueOnce(new Error('Network error'));

      const user: JiraFlowUser = {
        id: 'temp-id',
        email: 'user@gmail.com',
        name: 'Google User',
      };

      const account = {
        provider: 'google',
        type: 'oauth' as const,
        access_token: 'valid-token',
        id_token: 'valid-id-token',
      };

      const result = await signInCallback({
        user,
        account,
        profile: undefined,
        email: undefined,
        credentials: undefined,
      });

      // Verify signIn failed
      expect(result).toBe(false);
    });
  });

  describe('Non-SSO Providers', () => {
    it('should allow credentials provider without backend callback', async () => {
      const user: JiraFlowUser = {
        id: 'credentials-user-123',
        email: 'user@example.com',
        name: 'Credentials User',
        accessToken: 'credentials-access-token',
        refreshToken: 'credentials-refresh-token',
      };

      const account = {
        provider: 'credentials',
        type: 'credentials' as const,
      };

      const result = await signInCallback({
        user,
        account,
        profile: undefined,
        email: undefined,
        credentials: undefined,
      });

      // Verify signIn succeeded without backend call
      expect(result).toBe(true);
      expect(mockFetch).not.toHaveBeenCalled();
    });
  });

  describe('Session Data Completeness', () => {
    it('should include all required fields in session after SSO', async () => {
      // Mock backend response
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({
          tokens: {
            access_token: 'complete-access-token',
            refresh_token: 'complete-refresh-token',
            token_type: 'bearer',
            expires_in: 900,
            refresh_expires_in: 604800,
          },
          user: {
            id: 'complete-user-id',
            email: 'complete@example.com',
            full_name: 'Complete User',
            organization_id: 'complete-org-id',
          },
          organization: {
            id: 'complete-org-id',
            name: 'Complete Org',
            slug: 'complete-org',
          },
        }),
      });

      const user: JiraFlowUser = {
        id: 'temp',
        email: 'complete@example.com',
        name: 'Complete User',
      };

      const account = {
        provider: 'google',
        type: 'oauth' as const,
        access_token: 'oauth-token',
        id_token: 'id-token',
      };

      // Complete flow
      await signInCallback({ user, account, profile: undefined, email: undefined, credentials: undefined });
      
      const token = await jwtCallback({
        token: { sub: 'complete-user-id' },
        user,
        account,
        trigger: 'signIn',
      } as Parameters<typeof jwtCallback>[0]);

      const session = sessionCallback({
        session: {
          user: { id: '', email: '', name: '' },
          expires: new Date().toISOString(),
        },
        token,
        user: undefined as never,
        newSession: undefined,
        trigger: 'getSession',
      });

      // Verify all required fields are present
      expect(session).toMatchObject({
        user: {
          id: 'complete-user-id',
        },
        accessToken: 'complete-access-token',
        refreshToken: 'complete-refresh-token',
        organization: {
          id: 'complete-org-id',
          name: 'Complete Org',
          slug: 'complete-org',
        },
      });

      // Verify no error field
      expect(session.error).toBeUndefined();
    });
  });
});
