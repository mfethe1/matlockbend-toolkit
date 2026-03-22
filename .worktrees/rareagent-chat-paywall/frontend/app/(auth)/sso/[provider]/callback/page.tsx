import { Suspense } from 'react';
import SSOCallbackClient from './SSOCallbackClient';

// Generate static params for supported SSO providers
export function generateStaticParams() {
  return [
    { provider: 'google' },
    { provider: 'github' },
    { provider: 'microsoft' },
  ];
}

interface SSOCallbackPageProps {
  params: { provider: string };
}

export default function SSOCallbackPage({ params }: SSOCallbackPageProps) {
  return (
    <Suspense fallback={<div className="p-6 text-center">Loading...</div>}>
      <SSOCallbackClient provider={params.provider} />
    </Suspense>
  );
}
