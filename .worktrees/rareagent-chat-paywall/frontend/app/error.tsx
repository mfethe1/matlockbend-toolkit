'use client';

import { useEffect, useMemo, useRef, useState } from 'react';

import { AlertCircle, Copy, RefreshCw, WifiOff } from 'lucide-react';

import { Button } from '@/components/ui/button';

const AUTO_RETRY_SECONDS = 10;

export default function Error({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  const [copied, setCopied] = useState(false);
  const [isOffline, setIsOffline] = useState(false);
  const [retryIn, setRetryIn] = useState(AUTO_RETRY_SECONDS);
  const wasOfflineRef = useRef(false);

  useEffect(() => {
    void import('@/lib/observability/error-tracking').then(({ errorTracker }) => {
      errorTracker.captureError(error, {
        tags: { type: 'page-error', digest: error.digest ?? 'unknown' },
        extra: { errorDigest: error.digest },
      });
    });

    if (process.env.NODE_ENV === 'development') {
      // eslint-disable-next-line no-console
      console.error('Application error:', error);
    }
  }, [error]);

  useEffect(() => {
    if (typeof window === 'undefined') return;

    const updateOffline = () => setIsOffline(!window.navigator.onLine);
    updateOffline();

    window.addEventListener('online', updateOffline);
    window.addEventListener('offline', updateOffline);

    return () => {
      window.removeEventListener('online', updateOffline);
      window.removeEventListener('offline', updateOffline);
    };
  }, []);

  useEffect(() => {
    if (isOffline) {
      wasOfflineRef.current = true;
      return;
    }

    if (wasOfflineRef.current) {
      wasOfflineRef.current = false;
      setRetryIn(AUTO_RETRY_SECONDS);
      reset();
    }

    const timer = window.setInterval(() => {
      setRetryIn((prev) => {
        if (prev <= 1) {
          reset();
          return AUTO_RETRY_SECONDS;
        }
        return prev - 1;
      });
    }, 1000);

    return () => window.clearInterval(timer);
  }, [isOffline, reset]);

  const handleCopyErrorId = async () => {
    if (!error.digest) return;

    try {
      await navigator.clipboard.writeText(error.digest);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  };

  const supportHref = useMemo(() => {
    const context = [
      'Hi team, I hit an error in JiraFlow.',
      '',
      `Error ID: ${error.digest ?? 'not provided'}`,
      `Page: ${typeof window !== 'undefined' ? window.location.href : 'unknown'}`,
      `Time: ${new Date().toISOString()}`,
      `Network: ${typeof window !== 'undefined' && !window.navigator.onLine ? 'offline' : 'online'}`,
      '',
      'What I was doing:',
    ].join('\n');

    const subject = error.digest ? `JiraFlow Error ${error.digest}` : 'JiraFlow Support Request';

    return `mailto:support@jiraflow.ai?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(context)}`;
  }, [error.digest]);

  return (
    <div className="flex min-h-screen items-center justify-center p-4">
      <div className="text-center max-w-md">
        <div className="mx-auto h-16 w-16 rounded-full bg-destructive/10 flex items-center justify-center mb-6">
          {isOffline ? (
            <WifiOff className="h-8 w-8 text-destructive" />
          ) : (
            <AlertCircle className="h-8 w-8 text-destructive" />
          )}
        </div>
        <h2 className="text-2xl font-bold tracking-tight mb-2">
          {isOffline ? 'You appear to be offline' : 'Something went wrong'}
        </h2>
        <p className="text-muted-foreground mb-6">
          {isOffline
            ? 'Please check your connection. We’ll retry automatically as soon as you reconnect.'
            : 'We apologize for the inconvenience. An unexpected error occurred.'}
        </p>
        {!isOffline ? (
          <p className="mb-4 text-xs text-muted-foreground">Auto-retrying in {retryIn}s…</p>
        ) : null}
        <div className="flex flex-wrap gap-3 justify-center">
          <Button onClick={reset}>
            <RefreshCw className="mr-2 h-4 w-4" />
            Try Again
          </Button>
          <Button
            variant="outline"
            onClick={() => {
              if (window.history.length > 1) {
                window.history.back();
                return;
              }
              window.location.href = '/';
            }}
          >
            Go Back
          </Button>
          <Button variant="ghost" onClick={() => window.location.reload()}>
            Reload Page
          </Button>
        </div>
        <div className="mt-4 space-y-3">
          {error.digest ? <p className="text-xs text-muted-foreground">Error ID: {error.digest}</p> : null}
          <div className="flex items-center justify-center gap-2">
            {error.digest ? (
              <Button size="sm" variant="secondary" onClick={handleCopyErrorId}>
                <Copy className="mr-2 h-3.5 w-3.5" />
                {copied ? 'Copied' : 'Copy Error ID'}
              </Button>
            ) : null}
            <Button asChild size="sm" variant="ghost">
              <a href={supportHref}>Contact Support</a>
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
