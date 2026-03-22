'use client';

import { useEffect, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { LoadingSpinner } from '@/components/ui/loading';
import { AlertCircle } from 'lucide-react';
import { Button } from '@/components/ui/button';
import Link from 'next/link';

interface SSOCallbackClientProps {
  provider: string;
}

export default function SSOCallbackClient({ provider }: SSOCallbackClientProps) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [error, setError] = useState<string | null>(null);
  const [_isProcessing, setIsProcessing] = useState(true);

  const errorParam = searchParams.get('error');
  const errorDescription = searchParams.get('error_description');

  useEffect(() => {
    async function handleCallback() {
      if (errorParam) {
        setError(errorDescription || `Authentication failed: ${errorParam}`);
        setIsProcessing(false);
        return;
      }

      router.push('/dashboard');
    }

    void handleCallback();
  }, [provider, errorParam, errorDescription, router]);

  if (error) {
    return (
      <div className="space-y-6 text-center">
        <div className="mx-auto h-16 w-16 rounded-full bg-destructive/10 flex items-center justify-center">
          <AlertCircle className="h-8 w-8 text-destructive" />
        </div>
        <div className="space-y-2">
          <h1 className="text-2xl font-bold tracking-tight">Authentication Failed</h1>
          <p className="text-sm text-muted-foreground max-w-sm mx-auto">
            {error}
          </p>
        </div>
        <div className="flex gap-4 justify-center">
          <Button asChild>
            <Link href="/login">Try Again</Link>
          </Button>
          <Button variant="outline" asChild>
            <Link href="/">Go Home</Link>
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 text-center">
      <LoadingSpinner size="lg" className="mx-auto" />
      <div className="space-y-2">
        <h1 className="text-2xl font-bold tracking-tight">Completing Sign In</h1>
        <p className="text-sm text-muted-foreground">
          Please wait while we complete your {provider} authentication...
        </p>
      </div>
    </div>
  );
}
