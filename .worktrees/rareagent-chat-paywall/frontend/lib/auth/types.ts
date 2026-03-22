/**
 * @fileoverview Authentication Types
 *
 * Centralized type definitions for authentication, extending
 * next-auth types with application-specific fields.
 *
 * @module lib/auth/types
 */

import type { DefaultSession, DefaultUser } from 'next-auth';
import type { DefaultJWT } from 'next-auth/jwt';

/**
 * Organization data returned from auth endpoints
 */
export interface AuthOrganization {
  id: string;
  name: string;
  slug: string;
}

/**
 * Extended user type with JiraFlow-specific fields
 */
export interface JiraFlowUser extends DefaultUser {
  id: string;
  email: string;
  name: string;
  image?: string;
  /** Backend API access token */
  accessToken?: string;
  /** Backend API refresh token */
  refreshToken?: string;
  /** Access token expiration time in seconds (from backend) */
  accessTokenExpires?: number;
  /** Organization data */
  organization?: AuthOrganization;
  /** Organization ID the user belongs to */
  organizationId?: string;
  /** User's role in the organization */
  role?: 'owner' | 'admin' | 'member';
}

/**
 * Extended session type with JiraFlow-specific fields
 */
export interface JiraFlowSession extends DefaultSession {
  user: JiraFlowUser;
  /** Backend API access token */
  accessToken?: string;
  /** Token expiration timestamp */
  expiresAt?: number;
}

/**
 * Extended JWT type with JiraFlow-specific fields
 */
export interface JiraFlowJWT extends DefaultJWT {
  /** User ID from backend */
  id?: string;
  /** Backend API access token */
  accessToken?: string;
  /** Backend API refresh token */
  refreshToken?: string;
  /** Timestamp when the access token expires (in milliseconds) */
  accessTokenExpires?: number;
  /** SSO provider used (if any) */
  provider?: string;
  /** Organization data */
  organization?: AuthOrganization;
  /** Organization ID */
  organizationId?: string;
  /** User role */
  role?: 'owner' | 'admin' | 'member';
  /** Error during token refresh - signals need for re-authentication */
  error?: 'RefreshAccessTokenError';
}

/**
 * SSO callback data from backend
 */
export interface SSOCallbackResponse {
  tokens: {
    access_token: string;
    refresh_token: string;
    token_type: string;
    expires_in: number;
    refresh_expires_in: number;
  };
  user: {
    id: string;
    email: string;
    full_name: string;
    avatar_url?: string;
    organization_id?: string;
    role?: string;
  };
  organization?: AuthOrganization;
}

/**
 * Login response from backend
 */
export interface LoginResponse {
  tokens: {
    access_token: string;
    refresh_token: string;
    token_type: string;
    expires_in: number;
    refresh_expires_in: number;
  };
  user: {
    id: string;
    email: string;
    full_name: string;
    avatar_url?: string;
    email_verified?: boolean;
  };
}

/**
 * Registration request to backend
 */
export interface RegisterRequest {
  email: string;
  password: string;
  full_name: string;
  organization_name: string;
}

/**
 * Registration response from backend (extends LoginResponse with organization)
 */
export interface RegisterResponse extends LoginResponse {
  organization: AuthOrganization;
}

/**
 * Auth provider configuration
 */
export interface AuthProviderConfig {
  /** Provider ID (google, azure-ad, okta, etc.) */
  id: string;
  /** Display name */
  name: string;
  /** Whether this provider is enabled */
  enabled: boolean;
  /** Client ID (from environment) */
  clientId?: string;
  /** Additional provider-specific options */
  options?: Record<string, unknown>;
}

/**
 * Get enabled auth providers
 */
export function getEnabledAuthProviders(): AuthProviderConfig[] {
  const providers: AuthProviderConfig[] = [
    {
      id: 'credentials',
      name: 'Email & Password',
      enabled: true,
    },
    {
      id: 'google',
      name: 'Google',
      enabled: !!process.env.GOOGLE_CLIENT_ID,
      clientId: process.env.GOOGLE_CLIENT_ID,
    },
    {
      id: 'azure-ad',
      name: 'Microsoft',
      enabled: !!process.env.MICROSOFT_CLIENT_ID,
      clientId: process.env.MICROSOFT_CLIENT_ID,
    },
  ];

  // Future: Add Okta when feature flag is enabled
  // if (isFeatureEnabled('sso-okta')) {
  //   providers.push({
  //     id: 'okta',
  //     name: 'Okta',
  //     enabled: !!process.env.OKTA_CLIENT_ID,
  //     clientId: process.env.OKTA_CLIENT_ID,
  //   });
  // }

  return providers.filter((p) => p.enabled);
}
