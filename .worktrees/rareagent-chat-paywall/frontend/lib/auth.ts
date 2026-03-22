/**
 * @fileoverview NextAuth Configuration
 *
 * Unified authentication configuration for JiraFlow.
 * Handles both login and registration through a single credentials provider,
 * plus SSO via Google and Microsoft.
 *
 * Architecture:
 * - Credentials provider handles email/password login AND registration
 * - SSO providers (Google, Microsoft) sync with backend on first login
 * - All auth flows create proper sessions through NextAuth
 *
 * @module lib/auth
 */

import { NextAuthOptions } from 'next-auth';
import CredentialsProvider from 'next-auth/providers/credentials';
import GoogleProvider from 'next-auth/providers/google';
import AzureADProvider from 'next-auth/providers/azure-ad';
import type {
  JiraFlowUser,
  JiraFlowJWT,
  SSOCallbackResponse,
  LoginResponse,
  RegisterResponse,
} from './auth/types';
import {
  apiConfig,
  authConfig,
  apiRoutes,
  getBackendApiUrl,
  isOAuthProviderConfigured,
  config,
} from './config';

// =============================================================================
// Constants
// =============================================================================

/**
 * Refresh the access token this many seconds before it expires.
 * This provides a buffer to prevent race conditions where a token
 * expires between check and use.
 */
const TOKEN_REFRESH_BUFFER_SECONDS = 60;
const BACKEND_REQUEST_TIMEOUT_MS = 12000;

// =============================================================================
// Helper Functions
// =============================================================================

/**
 * Make an authenticated request to the backend API
 */
async function backendRequest<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const url = getBackendApiUrl(endpoint);
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), BACKEND_REQUEST_TIMEOUT_MS);

  try {
    const response = await fetch(url, {
      ...options,
      signal: options.signal ?? controller.signal,
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
    });

    if (!response.ok) {
      const errorBody: unknown = await response
        .json()
        .catch((): { detail: string } => ({ detail: 'Request failed' }));

      const backendMessage =
        typeof errorBody === 'object' && errorBody !== null
          ? ('detail' in errorBody && typeof errorBody.detail === 'string'
              ? errorBody.detail
              : 'message' in errorBody && typeof errorBody.message === 'string'
                ? errorBody.message
                : 'Request failed')
          : 'Request failed';

      // Make transient failures user-friendly and actionable.
      if (response.status === 429) {
        const retryAfter = response.headers.get('Retry-After');
        const retryHint = retryAfter ? ` Please retry in ${retryAfter} seconds.` : ' Please retry in a moment.';
        throw new Error(`Too many login attempts.${retryHint}`);
      }

      if (response.status >= 500) {
        throw new Error('JiraFlow is temporarily unavailable. Please try again shortly.');
      }

      throw new Error(backendMessage);
    }

    return (await response.json()) as T;
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') {
      throw new Error('Request timed out. Please try again.');
    }
    if (error instanceof TypeError) {
      throw new Error('Network error. Check your connection and try again.');
    }
    throw error;
  } finally {
    clearTimeout(timeout);
  }
}

/**
 * Token refresh response from backend
 */
interface TokenRefreshResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  refresh_expires_in: number;
}

/**
 * Refresh the access token using the refresh token.
 * 
 * @param refreshToken - The current refresh token
 * @returns New token data or null if refresh failed
 */
async function refreshAccessToken(
  refreshToken: string
): Promise<{ accessToken: string; refreshToken: string; expiresIn: number } | null> {
  try {
    const data = await backendRequest<TokenRefreshResponse>(apiRoutes.auth.refresh, {
      method: 'POST',
      body: JSON.stringify({ refresh_token: refreshToken }),
    });

    if (config.isDev) {
      console.log('[auth] Token refreshed successfully');
    }

    return {
      accessToken: data.access_token,
      refreshToken: data.refresh_token,
      expiresIn: data.expires_in,
    };
  } catch (error) {
    console.error('[auth] Failed to refresh access token:', error);
    return null;
  }
}

/**
 * Authenticate user with email/password
 */
async function authenticateWithCredentials(
  email: string,
  password: string
): Promise<LoginResponse> {
  return backendRequest<LoginResponse>(apiRoutes.auth.login, {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  });
}

/**
 * Register a new user and return login response
 */
async function registerUser(
  email: string,
  password: string,
  fullName: string,
  organizationName: string
): Promise<RegisterResponse> {
  return backendRequest<RegisterResponse>(apiRoutes.auth.register, {
    method: 'POST',
    body: JSON.stringify({
      email,
      password,
      full_name: fullName,
      organization_name: organizationName,
    }),
  });
}

/**
 * Handle SSO callback with backend
 */
async function handleSSOCallback(
  provider: string,
  accessToken: string | undefined,
  idToken: string | undefined,
  email: string | null | undefined,
  name: string | null | undefined,
  image: string | null | undefined
): Promise<SSOCallbackResponse> {
  return backendRequest<SSOCallbackResponse>(apiRoutes.auth.sso.callback, {
    method: 'POST',
    body: JSON.stringify({
      provider,
      access_token: accessToken,
      id_token: idToken,
      email,
      name,
      image,
    }),
  });
}

// =============================================================================
// Provider Configuration
// =============================================================================

/**
 * Build the list of authentication providers based on configuration
 */
function buildProviders() {
  const providers = [];

  // Debug logging for provider configuration
  if (config.isDev) {
    console.log('[auth] Building providers...');
    console.log('[auth] Google configured:', isOAuthProviderConfigured('google'));
    console.log('[auth] Google clientId exists:', !!authConfig.providers.google.clientId);
    console.log('[auth] Google clientSecret exists:', !!authConfig.providers.google.clientSecret);
    console.log('[auth] Microsoft configured:', isOAuthProviderConfigured('microsoft'));
    console.log('[auth] Microsoft clientId exists:', !!authConfig.providers.microsoft.clientId);
    console.log('[auth] Microsoft clientSecret exists:', !!authConfig.providers.microsoft.clientSecret);
  }

  // Credentials provider (email/password + registration)
  providers.push(
    CredentialsProvider({
      id: 'credentials',
      name: 'credentials',
      credentials: {
        email: { label: 'Email', type: 'email' },
        password: { label: 'Password', type: 'password' },
        // Registration fields (optional - only used for registration)
        action: { label: 'Action', type: 'text' }, // 'login' or 'register'
        fullName: { label: 'Full Name', type: 'text' },
        organizationName: { label: 'Organization', type: 'text' },
      },
      async authorize(credentials) {
        if (!credentials?.email || !credentials?.password) {
          throw new Error('Email and password are required');
        }

        try {
          // Determine if this is a registration or login
          const isRegistration = credentials.action === 'register';

          let data: LoginResponse | RegisterResponse;

          if (isRegistration) {
            // Validate registration fields
            if (!credentials.fullName) {
              throw new Error('Full name is required for registration');
            }
            if (!credentials.organizationName) {
              throw new Error('Organization name is required for registration');
            }

            // Register the user
            data = await registerUser(
              credentials.email,
              credentials.password,
              credentials.fullName,
              credentials.organizationName
            );
          } else {
            // Login the user
            data = await authenticateWithCredentials(
              credentials.email,
              credentials.password
            );
          }

          // Return user object for session
          return {
            id: data.user.id,
            email: data.user.email,
            name: data.user.full_name,
            image: data.user.avatar_url,
            accessToken: data.tokens.access_token,
            refreshToken: data.tokens.refresh_token,
            accessTokenExpires: data.tokens.expires_in,
            organization: 'organization' in data ? data.organization : undefined,
          };
        } catch (error) {
          if (error instanceof Error) {
            throw error;
          }
          throw new Error('Authentication failed');
        }
      },
    })
  );

  // Google provider (if configured)
  if (isOAuthProviderConfigured('google')) {
    providers.push(
      GoogleProvider({
        clientId: authConfig.providers.google.clientId!,
        clientSecret: authConfig.providers.google.clientSecret!,
        authorization: {
          params: {
            prompt: 'consent',
            access_type: 'offline',
            response_type: 'code',
          },
        },
      })
    );
  }

  // Microsoft provider (if configured)
  if (isOAuthProviderConfigured('microsoft')) {
    providers.push(
      AzureADProvider({
        clientId: authConfig.providers.microsoft.clientId!,
        clientSecret: authConfig.providers.microsoft.clientSecret!,
        tenantId: 'common',
      })
    );
  }

  return providers;
}

// =============================================================================
// NextAuth Configuration
// =============================================================================

export const authOptions: NextAuthOptions = {
  providers: buildProviders(),

  callbacks: {
    /**
     * Handle sign-in - sync SSO users with backend
     */
    async signIn({ user, account }) {
      // SSO providers need to sync with backend
      if (account?.provider === 'google' || account?.provider === 'azure-ad') {
        try {
          const data = await handleSSOCallback(
            account.provider,
            account.access_token,
            account.id_token,
            user.email,
            user.name,
            user.image
          );

          // Update user with backend data
          const jiraFlowUser = user as JiraFlowUser;
          jiraFlowUser.accessToken = data.tokens.access_token;
          jiraFlowUser.refreshToken = data.tokens.refresh_token;
          jiraFlowUser.accessTokenExpires = data.tokens.expires_in;
          jiraFlowUser.id = data.user.id;
          
          // Store organization from SSO callback
          if (data.organization) {
            jiraFlowUser.organization = {
              id: data.organization.id,
              name: data.organization.name,
              slug: data.organization.slug,
            };
          }

          return true;
        } catch (error) {
          console.error('[auth] SSO callback failed:', error);
          return false;
        }
      }

      return true;
    },

    /**
     * Persist user data in JWT token and handle token refresh
     */
    async jwt({ token, user, account }) {
      // Initial sign in - store user data and calculate token expiry
      if (user) {
        const jiraFlowUser = user as JiraFlowUser;
        token.id = jiraFlowUser.id;
        token.accessToken = jiraFlowUser.accessToken;
        token.refreshToken = jiraFlowUser.refreshToken;
        token.organization = jiraFlowUser.organization;
        
        // Calculate when the access token expires
        // Default to 15 minutes (900 seconds) if not specified
        // The backend returns expires_in in seconds
        const expiresInMs = (jiraFlowUser.accessTokenExpires ?? 900) * 1000;
        token.accessTokenExpires = Date.now() + expiresInMs;
        
        if (config.isDev) {
          console.log('[auth] Initial sign in, token expires at:', new Date(token.accessTokenExpires).toISOString());
        }
      }

      if (account) {
        token.provider = account.provider;
      }

      // Ensure id is always set (use sub as fallback)
      if (!token.id && token.sub) {
        token.id = token.sub;
      }

      // Return early if no access token (shouldn't happen, but be safe)
      if (!token.accessToken || !token.refreshToken) {
        return token;
      }

      // Check if the access token is still valid (with buffer)
      const bufferMs = TOKEN_REFRESH_BUFFER_SECONDS * 1000;
      const shouldRefresh = token.accessTokenExpires 
        ? Date.now() + bufferMs >= token.accessTokenExpires
        : false;

      if (!shouldRefresh) {
        // Token is still valid, return as-is
        return token;
      }

      // Token is expired or about to expire - attempt refresh
      if (config.isDev) {
        console.log('[auth] Access token expired or expiring soon, refreshing...');
      }

      const refreshedTokens = await refreshAccessToken(token.refreshToken);

      if (refreshedTokens) {
        // Successfully refreshed - update token data
        token.accessToken = refreshedTokens.accessToken;
        token.refreshToken = refreshedTokens.refreshToken;
        token.accessTokenExpires = Date.now() + (refreshedTokens.expiresIn * 1000);
        // Clear any previous error
        token.error = undefined;
        
        if (config.isDev) {
          console.log('[auth] Token refreshed, new expiry:', new Date(token.accessTokenExpires).toISOString());
        }
      } else {
        // Refresh failed - mark token with error
        // The frontend should detect this and redirect to login
        token.error = 'RefreshAccessTokenError';
        console.error('[auth] Token refresh failed, user needs to re-authenticate');
      }

      return token;
    },

    /**
     * Expose user data in session
     */
    session({ session, token }) {
      if (session.user) {
        session.user.id = token.id ?? token.sub ?? '';
        session.accessToken = token.accessToken;
        session.refreshToken = token.refreshToken;
        session.organization = token.organization;
      }

      // Pass through any token refresh errors
      // The frontend can check this and redirect to login if needed
      if (token.error) {
        session.error = token.error;
      }

      return session;
    },

    /**
     * Control redirect behavior
     */
    redirect({ url, baseUrl }) {
      // Allows relative callback URLs
      if (url.startsWith('/')) return `${baseUrl}${url}`;
      // Allows callback URLs on the same origin
      else if (new URL(url).origin === baseUrl) return url;
      return baseUrl;
    },
  },

  pages: authConfig.pages,

  session: {
    strategy: authConfig.session.strategy,
    maxAge: authConfig.session.maxAge,
  },

  jwt: {
    maxAge: authConfig.jwt.maxAge,
  },

  cookies: {
    sessionToken: {
      name: config.isProd
        ? '__Secure-next-auth.session-token'
        : 'next-auth.session-token',
      options: {
        httpOnly: true,
        sameSite: 'lax',
        path: '/',
        secure: config.isProd,
      },
    },
  },

  debug: config.isDev,
};

// =============================================================================
// Type Augmentation
// =============================================================================

declare module 'next-auth' {
  interface Session {
    accessToken?: string;
    refreshToken?: string;
    organization?: {
      id: string;
      name: string;
      slug: string;
    };
    user: {
      id: string;
      email: string;
      name: string;
      image?: string;
    };
    /** Error during token refresh - indicates need for re-authentication */
    error?: 'RefreshAccessTokenError';
  }

  interface User {
    id: string;
    accessToken?: string;
    refreshToken?: string;
    accessTokenExpires?: number;
    organization?: {
      id: string;
      name: string;
      slug: string;
    };
  }
}

declare module 'next-auth/jwt' {
  interface JWT {
    id: string;
    accessToken?: string;
    refreshToken?: string;
    accessTokenExpires?: number;
    provider?: string;
    organization?: {
      id: string;
      name: string;
      slug: string;
    };
    /** Error during token refresh - indicates need for re-authentication */
    error?: 'RefreshAccessTokenError';
  }
}
