'use client';

import { memo, useState, useCallback, useMemo, useEffect } from 'react';
import { signIn, getProviders, type ClientSafeProvider } from 'next-auth/react';
import { Button } from '@/components/ui/button';
import { Separator } from '@/components/ui/separator';
import { Loader2 } from 'lucide-react';
import { getSafeRedirectUrl } from '@/lib/utils';

interface SSOProviderConfig {
  id: string;
  name: string;
  icon: React.ReactNode;
  bgColor: string;
  textColor: string;
}

/**
 * Provider styling configuration - maps provider IDs to their visual appearance
 */
const providerConfigs: Record<string, Omit<SSOProviderConfig, 'id'>> = {
  google: {
    name: 'Google',
    icon: (
      <svg className="h-5 w-5" viewBox="0 0 24 24">
        <path
          fill="currentColor"
          d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
        />
        <path
          fill="currentColor"
          d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
        />
        <path
          fill="currentColor"
          d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"
        />
        <path
          fill="currentColor"
          d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"
        />
      </svg>
    ),
    bgColor: 'bg-white hover:bg-gray-50',
    textColor: 'text-gray-900',
  },
  'azure-ad': {
    name: 'Microsoft',
    icon: (
      <svg className="h-5 w-5" viewBox="0 0 24 24">
        <path fill="#f25022" d="M1 1h10v10H1z" />
        <path fill="#00a4ef" d="M1 13h10v10H1z" />
        <path fill="#7fba00" d="M13 1h10v10H13z" />
        <path fill="#ffb900" d="M13 13h10v10H13z" />
      </svg>
    ),
    bgColor: 'bg-[#2F2F2F] hover:bg-[#3F3F3F]',
    textColor: 'text-white',
  },
};

interface SSOButtonsProps {
  callbackUrl?: string;
  disabled?: boolean;
  /** Show "Or continue with email" separator after buttons */
  showSeparator?: boolean;
}

/**
 * SSO provider availability hook - can be used to conditionally render SSO sections
 */
export function useHasSSOProviders(): { hasProviders: boolean; isLoading: boolean } {
  const [hasProviders, setHasProviders] = useState(false);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    async function checkProviders() {
      try {
        const providers = await getProviders();
        if (providers) {
          const ssoProviders = Object.values(providers).filter(
            (p) => p.id !== 'credentials' && providerConfigs[p.id]
          );
          setHasProviders(ssoProviders.length > 0);
        }
      } catch {
        setHasProviders(false);
      } finally {
        setIsLoading(false);
      }
    }
    checkProviders();
  }, []);

  return { hasProviders, isLoading };
}

export const SSOButtons = memo(function SSOButtons({ callbackUrl = '/dashboard', disabled, showSeparator }: SSOButtonsProps) {
  const [loadingProvider, setLoadingProvider] = useState<string | null>(null);
  const [availableProviders, setAvailableProviders] = useState<ClientSafeProvider[]>([]);
  const [isLoadingProviders, setIsLoadingProviders] = useState(true);
  const safeCallbackUrl = useMemo(() => getSafeRedirectUrl(callbackUrl), [callbackUrl]);

  // Fetch available providers on mount
  useEffect(() => {
    async function fetchProviders() {
      try {
        const providers = await getProviders();
        if (providers) {
          // Filter to only SSO providers (exclude credentials)
          const ssoProviders = Object.values(providers).filter(
            (p) => p.id !== 'credentials' && providerConfigs[p.id]
          );
          setAvailableProviders(ssoProviders);
        }
      } catch (error) {
        console.error('Failed to fetch auth providers:', error);
      } finally {
        setIsLoadingProviders(false);
      }
    }
    fetchProviders();
  }, []);

  const handleSignIn = useCallback(async (providerId: string) => {
    setLoadingProvider(providerId);
    try {
      await signIn(providerId, { callbackUrl: safeCallbackUrl });
    } catch {
      // Sign-in failed or was cancelled - reset loading state
      setLoadingProvider(null);
    }
  }, [safeCallbackUrl]);

  // Show loading skeleton while fetching providers
  if (isLoadingProviders) {
    return (
      <div className="space-y-3">
        <div className="h-10 w-full animate-pulse rounded-md bg-muted" />
        <div className="h-10 w-full animate-pulse rounded-md bg-muted" />
      </div>
    );
  }

  // No SSO providers configured - return null to hide the section
  if (availableProviders.length === 0) {
    return null;
  }

  return (
    <>
      <div className="space-y-3">
        {availableProviders.map((provider) => {
          const config = providerConfigs[provider.id];
          if (!config) return null;

          return (
            <Button
              key={provider.id}
              variant="outline"
              className={`w-full ${config.bgColor} ${config.textColor} border`}
              onClick={() => handleSignIn(provider.id)}
              disabled={disabled || loadingProvider !== null}
            >
              {loadingProvider === provider.id ? (
                <Loader2 className="mr-2 h-5 w-5 animate-spin" />
              ) : (
                <span className="mr-2">{config.icon}</span>
              )}
              Continue with {config.name}
            </Button>
          );
        })}
      </div>

      {showSeparator && (
        <div className="relative">
          <div className="absolute inset-0 flex items-center">
            <Separator />
          </div>
          <div className="relative flex justify-center text-xs uppercase">
            <span className="bg-background px-2 text-muted-foreground">
              Or continue with email
            </span>
          </div>
        </div>
      )}
    </>
  );
});
