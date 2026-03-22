import { Suspense } from 'react';

import { AuthPageSkeleton } from '@/components/auth/auth-page-skeleton';
import { RegisterWizard } from '@/components/auth/register-wizard';

export const metadata = {
  title: 'Create Account - JiraFlow',
  description: 'Create your JiraFlow account and start your free trial',
};

export default function RegisterPage() {
  return (
    <Suspense fallback={<AuthPageSkeleton />}>
      <RegisterWizard />
    </Suspense>
  );
}
