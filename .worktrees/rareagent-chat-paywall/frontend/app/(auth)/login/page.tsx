import { Suspense } from 'react';

import { AuthPageSkeleton } from '@/components/auth/auth-page-skeleton';
import { LoginForm } from '@/components/auth/login-form';

export const metadata = {
  title: 'Sign In - JiraFlow',
  description: 'Sign in to your JiraFlow account',
};

export default function LoginPage() {
  return (
    <Suspense fallback={<AuthPageSkeleton />}>
      <LoginForm />
    </Suspense>
  );
}
