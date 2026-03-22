'use client';

import { useEffect, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { useSession } from 'next-auth/react';
import { Loader2, CheckCircle2, XCircle } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { useToast } from '@/components/ui/use-toast';

type CallbackStatus = 'processing' | 'success' | 'error';

interface CallbackState {
  status: CallbackStatus;
  message: string;
}

export default function IntegrationsCallbackPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { data: session } = useSession();
  const { toast } = useToast();
  const [callbackState, setCallbackState] = useState<CallbackState>({
    status: 'processing',
    message: 'Processing GitHub installation...',
  });

  useEffect(() => {
    const processCallback = async () => {
      const installationId = searchParams.get('installation_id');
      const setupAction = searchParams.get('setup_action');
      const state = searchParams.get('state');

      if (!installationId || !setupAction || !state) {
        setCallbackState({
          status: 'error',
          message: 'Missing required parameters. Please try the installation again.',
        });
        toast({
          title: 'Installation Failed',
          description: 'Missing required parameters from GitHub.',
          variant: 'destructive',
        });
        setTimeout(() => {
          router.push('/dashboard/settings/integrations');
        }, 3000);
        return;
      }

      if (!state.startsWith('github:')) {
        setCallbackState({
          status: 'error',
          message: 'Invalid state parameter. Please try the installation again.',
        });
        toast({
          title: 'Installation Failed',
          description: 'Invalid state parameter received.',
          variant: 'destructive',
        });
        setTimeout(() => {
          router.push('/dashboard/settings/integrations');
        }, 3000);
        return;
      }

      try {
        const headers: HeadersInit = {
          'Content-Type': 'application/json',
        };
        if (session?.accessToken) {
          headers['Authorization'] = `Bearer ${session.accessToken}`;
        }

        const response = await fetch(
          `/api/v1/integrations/github/callback?installation_id=${installationId}&setup_action=${setupAction}&state=${encodeURIComponent(state)}`,
          {
            method: 'GET',
            headers,
          }
        );

        if (!response.ok) {
          const errorData = await response.json().catch(() => ({}));
          throw new Error(errorData.detail || errorData.message || 'Failed to complete GitHub installation');
        }

        const data = await response.json();

        setCallbackState({
          status: 'success',
          message: 'GitHub integration connected successfully!',
        });

        toast({
          title: 'GitHub Connected',
          description: 'Your GitHub App has been installed successfully.',
        });

        setTimeout(() => {
          router.push('/dashboard/settings/integrations');
        }, 2000);
      } catch (error) {
        const errorMessage = error instanceof Error ? error.message : 'An unexpected error occurred';
        
        setCallbackState({
          status: 'error',
          message: errorMessage,
        });

        toast({
          title: 'Installation Failed',
          description: errorMessage,
          variant: 'destructive',
        });

        setTimeout(() => {
          router.push('/dashboard/settings/integrations');
        }, 3000);
      }
    };

    processCallback();
  }, [searchParams, session, router, toast]);

  return (
    <div className="flex items-center justify-center min-h-[60vh]">
      <Card className="w-full max-w-md">
        <CardHeader className="text-center">
          <div className="flex justify-center mb-4">
            {callbackState.status === 'processing' && (
              <Loader2 className="h-12 w-12 animate-spin text-primary" />
            )}
            {callbackState.status === 'success' && (
              <CheckCircle2 className="h-12 w-12 text-green-500" />
            )}
            {callbackState.status === 'error' && (
              <XCircle className="h-12 w-12 text-destructive" />
            )}
          </div>
          <CardTitle>
            {callbackState.status === 'processing' && 'Processing Installation'}
            {callbackState.status === 'success' && 'Installation Complete'}
            {callbackState.status === 'error' && 'Installation Failed'}
          </CardTitle>
          <CardDescription>{callbackState.message}</CardDescription>
        </CardHeader>
        <CardContent className="text-center">
          {callbackState.status === 'processing' && (
            <p className="text-sm text-muted-foreground">
              Please wait while we complete your GitHub App installation...
            </p>
          )}
          {callbackState.status === 'success' && (
            <p className="text-sm text-muted-foreground">
              Redirecting you to the integrations page...
            </p>
          )}
          {callbackState.status === 'error' && (
            <div className="space-y-4">
              <p className="text-sm text-muted-foreground">
                Redirecting you to the integrations page...
              </p>
              <Button
                variant="outline"
                onClick={() => router.push('/dashboard/settings/integrations')}
              >
                Go to Integrations
              </Button>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
