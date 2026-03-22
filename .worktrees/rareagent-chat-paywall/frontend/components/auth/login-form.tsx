/**
 * @fileoverview LoginForm Component
 *
 * Email/password login form with SSO options and password visibility toggle.
 * Handles authentication via NextAuth.js credentials provider.
 *
 * @module components/auth/login-form
 *
 * @example
 * // Basic usage
 * <LoginForm />
 *
 * @example
 * // The form supports:
 * // - Email/password authentication
 * // - SSO via Google and Microsoft
 * // - Password visibility toggle
 * // - "Forgot password" link
 * // - Redirect to callbackUrl after successful login
 */

'use client';

import { useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import Link from 'next/link';
import { signIn } from 'next-auth/react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { Loader2, Eye, EyeOff } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { useToast } from '@/components/ui/use-toast';
import { SSOButtons } from './sso-buttons';
import { Separator } from '@/components/ui/separator';
import { loginSchema, type LoginFormData } from '@/lib/validation';
import { getSafeRedirectUrl, getErrorMessage } from '@/lib/utils';
import { ERROR_MESSAGES } from '@/lib/constants';
import { authConfig } from '@/lib/config';

const AUTH_ERROR_MESSAGES: Record<string, string> = {
  CredentialsSignin: 'Invalid email or password. Please try again.',
  AccountLocked: 'Your account is temporarily locked. Please reset your password or contact support.',
  EmailNotVerified: 'Please verify your email before signing in.',
  OAuthSignin: 'Could not start SSO sign-in. Please try again.',
  OAuthCallback: 'SSO callback failed. Please try again.',
  AccessDenied: 'Access denied. Please contact your workspace admin.',
};

function getFriendlyAuthError(error: string | null | undefined): string {
  if (!error) return ERROR_MESSAGES.login;
  return AUTH_ERROR_MESSAGES[error] ?? error;
}

export function LoginForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const defaultCallback = authConfig.redirects.afterLogin;
  const callbackUrl = getSafeRedirectUrl(searchParams.get('callbackUrl'), defaultCallback);
  const { toast } = useToast();
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [authError, setAuthError] = useState<string | null>(null);
  const [capsLockOn, setCapsLockOn] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginFormData>({
    resolver: zodResolver(loginSchema),
  });

  const onSubmit = async (data: LoginFormData) => {
    setIsLoading(true);
    setAuthError(null);
    try {
      const result = await signIn('credentials', {
        redirect: false,
        action: 'login', // Explicit login action for consistency
        email: data.email,
        password: data.password,
      });

      if (result?.error) {
        const friendlyError = getFriendlyAuthError(result.error);
        setAuthError(friendlyError);
        toast({
          title: 'Login failed',
          description: friendlyError,
          variant: 'destructive',
        });
        return;
      }

      // Successful login - redirect and refresh to pick up the new session
      router.push(callbackUrl);
      router.refresh();
    } catch (err) {
      const message = getErrorMessage(err, ERROR_MESSAGES.generic);
      setAuthError(message);
      toast({
        title: 'Error',
        description: message,
        variant: 'destructive',
      });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="space-y-2 text-center">
        <h1 className="text-2xl font-bold tracking-tight">Welcome back</h1>
        <p className="text-sm text-muted-foreground">
          Sign in to your account to continue
        </p>
      </div>

      {/* SSO Section - SSOButtons handles its own loading/empty state */}
      <SSOButtons callbackUrl={callbackUrl} disabled={isLoading} showSeparator />

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
        <div className="space-y-2">
          <Label htmlFor="email">Email</Label>
          <Input
            id="email"
            type="email"
            placeholder="name@company.com"
            autoComplete="email"
            disabled={isLoading}
            aria-invalid={!!errors.email}
            aria-describedby={errors.email ? 'email-error' : undefined}
            {...register('email')}
          />
          {errors.email && (
            <p id="email-error" className="text-sm text-destructive" role="alert">{errors.email.message}</p>
          )}
        </div>

        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <Label htmlFor="password">Password</Label>
            <Link
              href="/forgot-password"
              className="text-sm text-primary hover:underline"
            >
              Forgot password?
            </Link>
          </div>
          <div className="relative">
            <Input
              id="password"
              type={showPassword ? 'text' : 'password'}
              placeholder="Enter your password"
              autoComplete="current-password"
              disabled={isLoading}
              aria-invalid={!!errors.password}
              aria-describedby={errors.password || capsLockOn ? 'password-error' : undefined}
              onKeyUp={(event) => {
                // Always derive from keyboard state to avoid stale toggles when
                // users switch focus or toggle CapsLock outside this field.
                setCapsLockOn(event.getModifierState('CapsLock'));
              }}
              onBlur={() => setCapsLockOn(false)}
              {...register('password')}
            />
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="absolute right-0 top-0 h-full px-3 hover:bg-transparent"
              onClick={() => setShowPassword(!showPassword)}
              tabIndex={-1}
              aria-label={showPassword ? 'Hide password' : 'Show password'}
            >
              {showPassword ? (
                <EyeOff className="h-4 w-4 text-muted-foreground" />
              ) : (
                <Eye className="h-4 w-4 text-muted-foreground" />
              )}
            </Button>
          </div>
          {errors.password && (
            <p id="password-error" className="text-sm text-destructive" role="alert">{errors.password.message}</p>
          )}
          {!errors.password && capsLockOn && (
            <p id="password-error" className="text-sm text-amber-600" role="status">Caps Lock is on</p>
          )}
        </div>

        {authError && (
          <p className="rounded-md border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive" role="alert">
            {authError}
          </p>
        )}

        <Button type="submit" className="w-full" disabled={isLoading}>
          {isLoading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
          Sign In
        </Button>
      </form>

      <p className="text-center text-sm text-muted-foreground">
        Don&apos;t have an account?{' '}
        <Link href="/register" className="text-primary hover:underline">
          Sign up
        </Link>
      </p>
    </div>
  );
}
