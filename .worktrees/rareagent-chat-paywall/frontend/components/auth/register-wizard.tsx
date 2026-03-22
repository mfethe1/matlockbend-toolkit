'use client';

/**
 * @fileoverview RegisterWizard Component
 *
 * Multi-step registration wizard for new user signup.
 * Collects user credentials, organization details, and creates account.
 *
 * @module components/auth/register-wizard
 *
 * @example
 * // Basic usage
 * <RegisterWizard />
 *
 * @description
 * The wizard consists of 3 steps:
 * 1. Account - Email, password, full name
 * 2. Organization - Organization name, team size
 * 3. Complete - Success message (brief, then auto-redirect to dashboard)
 *
 * Features:
 * - Password strength requirements (8+ chars, uppercase, lowercase, number)
 * - SSO registration option (Google, Microsoft)
 * - Form validation with Zod
 * - Automatic session creation via NextAuth
 * - Automatic redirect to dashboard after successful registration
 */

'use client';

import { useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import Link from 'next/link';
import { signIn } from 'next-auth/react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { Loader2, Eye, EyeOff, ArrowRight, ArrowLeft, Check } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { useToast } from '@/components/ui/use-toast';
import { SSOButtons } from './sso-buttons';
import { Separator } from '@/components/ui/separator';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { cn, getErrorMessage } from '@/lib/utils';
import {
  registrationStep1Schema,
  registrationStep2Schema,
  type RegistrationStep1Data,
  type RegistrationStep2Data,
} from '@/lib/validation';
import {
  TEAM_SIZES,
  REGISTRATION_STEPS,
  ERROR_MESSAGES,
  SUCCESS_MESSAGES,
} from '@/lib/constants';
import { authConfig } from '@/lib/config';

export function RegisterWizard() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const plan = searchParams.get('plan') || 'free';
  const callbackUrl = searchParams.get('callbackUrl') || authConfig.redirects.afterRegister;
  const { toast } = useToast();
  const [step, setStep] = useState(1);
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [formData, setFormData] = useState<Partial<RegistrationStep1Data & RegistrationStep2Data>>({
    email: searchParams.get('email') || '',
  });

  const step1Form = useForm<RegistrationStep1Data>({
    resolver: zodResolver(registrationStep1Schema),
    defaultValues: formData,
  });

  const step2Form = useForm<RegistrationStep2Data>({
    resolver: zodResolver(registrationStep2Schema),
    defaultValues: formData,
  });

  const handleStep1Submit = (data: RegistrationStep1Data) => {
    setFormData({ ...formData, ...data });
    setStep(2);
  };

  const handleStep2Submit = async (data: RegistrationStep2Data) => {
    const allData = { ...formData, ...data };
    setFormData(allData);
    setIsLoading(true);

    try {
      // Use NextAuth signIn with action='register' to handle registration
      // This creates both the account AND the session in one flow
      const result = await signIn('credentials', {
        redirect: false,
        action: 'register',
        email: allData.email,
        password: allData.password,
        fullName: allData.full_name,
        organizationName: allData.organization_name,
      });

      if (result?.error) {
        // Registration failed
        toast({
          title: 'Registration failed',
          description: result.error,
          variant: 'destructive',
        });
        return;
      }

      // Registration successful - show success step briefly
      setStep(3);
      toast({
        title: SUCCESS_MESSAGES.registration.title,
        description: 'Welcome to JiraFlow! Redirecting to your dashboard...',
        variant: 'default',
      });

      // Redirect to dashboard after a brief moment
      // Session is already created by NextAuth, no need to login again
      setTimeout(() => {
        router.push(callbackUrl);
        router.refresh(); // Refresh to ensure session is picked up
      }, 1500);
    } catch (err) {
      toast({
        title: 'Registration failed',
        description: getErrorMessage(err, ERROR_MESSAGES.registration),
        variant: 'destructive',
      });
    } finally {
      setIsLoading(false);
    }
  };

  const handleBack = () => {
    if (step > 1) setStep(step - 1);
  };

  return (
    <div className="space-y-6">
      {/* Progress Steps */}
      <div className="flex justify-center">
        <div className="flex items-center gap-2">
          {REGISTRATION_STEPS.map((s, index) => (
            <div key={s.number} className="flex items-center">
              <div
                className={cn(
                  'flex h-8 w-8 items-center justify-center rounded-full text-sm font-medium',
                  step > s.number
                    ? 'bg-primary text-primary-foreground'
                    : step === s.number
                    ? 'bg-primary text-primary-foreground'
                    : 'bg-muted text-muted-foreground'
                )}
              >
                {step > s.number ? <Check className="h-4 w-4" /> : s.number}
              </div>
              {index < REGISTRATION_STEPS.length - 1 && (
                <div
                  className={cn(
                    'h-0.5 w-8',
                    step > s.number ? 'bg-primary' : 'bg-muted'
                  )}
                />
              )}
            </div>
          ))}
        </div>
      </div>

      {step === 1 && (
        <>
          <div className="space-y-2 text-center">
            <h1 className="text-2xl font-bold tracking-tight">Create your account</h1>
            <p className="text-sm text-muted-foreground">
              Start your 14-day free trial
            </p>
          </div>

          {/* SSO Section - SSOButtons handles its own loading/empty state */}
          <SSOButtons callbackUrl={callbackUrl} disabled={isLoading} showSeparator />

          <form onSubmit={step1Form.handleSubmit(handleStep1Submit)} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="full_name">Full Name</Label>
              <Input
                id="full_name"
                placeholder="John Doe"
                autoComplete="name"
                disabled={isLoading}
                aria-invalid={!!step1Form.formState.errors.full_name}
                aria-describedby={step1Form.formState.errors.full_name ? 'full_name-error' : undefined}
                {...step1Form.register('full_name')}
              />
              {step1Form.formState.errors.full_name && (
                <p id="full_name-error" className="text-sm text-destructive" role="alert">
                  {step1Form.formState.errors.full_name.message}
                </p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="email">Email</Label>
              <Input
                id="email"
                type="email"
                placeholder="name@company.com"
                autoComplete="email"
                disabled={isLoading}
                aria-invalid={!!step1Form.formState.errors.email}
                aria-describedby={step1Form.formState.errors.email ? 'register-email-error' : undefined}
                {...step1Form.register('email')}
              />
              {step1Form.formState.errors.email && (
                <p id="register-email-error" className="text-sm text-destructive" role="alert">
                  {step1Form.formState.errors.email.message}
                </p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="password">Password</Label>
              <div className="relative">
                <Input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  placeholder="Create a password"
                  autoComplete="new-password"
                  disabled={isLoading}
                  aria-invalid={!!step1Form.formState.errors.password}
                  aria-describedby={step1Form.formState.errors.password ? 'register-password-error' : 'password-hint'}
                  {...step1Form.register('password')}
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
              {step1Form.formState.errors.password && (
                <p id="register-password-error" className="text-sm text-destructive" role="alert">
                  {step1Form.formState.errors.password.message}
                </p>
              )}
              <p id="password-hint" className="text-xs text-muted-foreground">
                Must be 12+ characters with uppercase, lowercase, and number
              </p>
            </div>

            <Button type="submit" className="w-full" disabled={isLoading}>
              Continue
              <ArrowRight className="ml-2 h-4 w-4" />
            </Button>
          </form>

          <p className="text-center text-sm text-muted-foreground">
            Already have an account?{' '}
            <Link href="/login" className="text-primary hover:underline">
              Sign in
            </Link>
          </p>
        </>
      )}

      {step === 2 && (
        <>
          <div className="space-y-2 text-center">
            <h1 className="text-2xl font-bold tracking-tight">Tell us about your team</h1>
            <p className="text-sm text-muted-foreground">
              This helps us customize your experience
            </p>
          </div>

          <form onSubmit={step2Form.handleSubmit(handleStep2Submit)} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="organization_name">Organization Name</Label>
              <Input
                id="organization_name"
                placeholder="Acme Inc"
                disabled={isLoading}
                aria-invalid={!!step2Form.formState.errors.organization_name}
                aria-describedby={step2Form.formState.errors.organization_name ? 'org-name-error' : undefined}
                {...step2Form.register('organization_name')}
              />
              {step2Form.formState.errors.organization_name && (
                <p id="org-name-error" className="text-sm text-destructive" role="alert">
                  {step2Form.formState.errors.organization_name.message}
                </p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="team_size">Team Size</Label>
              <Select
                disabled={isLoading}
                onValueChange={(value) => step2Form.setValue('team_size', value)}
              >
                <SelectTrigger
                  id="team_size"
                  aria-invalid={!!step2Form.formState.errors.team_size}
                  aria-describedby={step2Form.formState.errors.team_size ? 'team-size-error' : undefined}
                >
                  <SelectValue placeholder="Select team size" />
                </SelectTrigger>
                <SelectContent>
                  {TEAM_SIZES.map((size) => (
                    <SelectItem key={size.value} value={size.value}>
                      {size.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              {step2Form.formState.errors.team_size && (
                <p id="team-size-error" className="text-sm text-destructive" role="alert">
                  {step2Form.formState.errors.team_size.message}
                </p>
              )}
            </div>

            <div className="flex gap-3">
              <Button
                type="button"
                variant="outline"
                className="flex-1"
                onClick={handleBack}
                disabled={isLoading}
              >
                <ArrowLeft className="mr-2 h-4 w-4" />
                Back
              </Button>
              <Button type="submit" className="flex-1" disabled={isLoading}>
                {isLoading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                Create Account
              </Button>
            </div>
          </form>
        </>
      )}

      {step === 3 && (
        <div className="space-y-6 text-center">
          <div className="mx-auto h-16 w-16 rounded-full bg-green-100 flex items-center justify-center">
            <Check className="h-8 w-8 text-green-600" />
          </div>
          <div className="space-y-2">
            <h1 className="text-2xl font-bold tracking-tight">Welcome to JiraFlow!</h1>
            <p className="text-sm text-muted-foreground">
              Your account has been created successfully.
              <br />
              Redirecting you to your dashboard...
            </p>
          </div>
          <div className="flex items-center justify-center">
            <Loader2 className="h-6 w-6 animate-spin text-primary" />
          </div>
        </div>
      )}

      {step < 3 && (
        <p className="text-center text-xs text-muted-foreground">
          By creating an account, you agree to our{' '}
          <Link href="/terms" className="underline hover:text-primary">
            Terms of Service
          </Link>{' '}
          and{' '}
          <Link href="/privacy" className="underline hover:text-primary">
            Privacy Policy
          </Link>
        </p>
      )}
    </div>
  );
}
