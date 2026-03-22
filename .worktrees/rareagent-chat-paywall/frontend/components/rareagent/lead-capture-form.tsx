'use client';

import { useMemo, useState } from 'react';
import { useRouter } from 'next/navigation';
import { ArrowRight, Mail } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';

interface LeadCaptureFormProps {
  title?: string;
  description?: string;
  defaultEmail?: string;
  ctaLabel?: string;
}

export function LeadCaptureForm({
  title = 'Get the free daily AI brief',
  description = 'Join the RareAgent list for daily AI briefings, launch updates, and early access to paid chat.',
  defaultEmail = '',
  ctaLabel = 'Join the list',
}: LeadCaptureFormProps) {
  const router = useRouter();
  const [email, setEmail] = useState(defaultEmail);
  const [error, setError] = useState<string | null>(null);

  const registerHref = useMemo(() => {
    const params = new URLSearchParams({
      callbackUrl: '/dashboard',
      source: 'rareagent',
      intent: 'newsletter',
    });

    if (email.trim()) {
      params.set('email', email.trim());
    }

    return `/register?${params.toString()}`;
  }, [email]);

  const handleSubmit = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    if (!email.trim()) {
      setError('Enter your email to join the RareAgent list.');
      return;
    }

    const valid = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
    if (!valid) {
      setError('Enter a valid email address.');
      return;
    }

    setError(null);
    router.push(registerHref);
  };

  return (
    <div className="rounded-2xl border bg-card p-6 shadow-sm">
      <div className="space-y-2">
        <div className="inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium text-muted-foreground">
          <Mail className="h-3.5 w-3.5" />
          Newsletter + launch updates
        </div>
        <h3 className="text-xl font-semibold">{title}</h3>
        <p className="text-sm text-muted-foreground">{description}</p>
      </div>

      <form className="mt-5 space-y-3" onSubmit={handleSubmit}>
        <div className="space-y-2">
          <Label htmlFor="rareagent-email">Email</Label>
          <Input
            id="rareagent-email"
            type="email"
            autoComplete="email"
            placeholder="you@company.com"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            aria-invalid={!!error}
            aria-describedby={error ? 'rareagent-email-error' : 'rareagent-email-hint'}
          />
          {error ? (
            <p id="rareagent-email-error" className="text-sm text-destructive" role="alert">
              {error}
            </p>
          ) : (
            <p id="rareagent-email-hint" className="text-xs text-muted-foreground">
              We use this to send the public daily brief and invite you when chat unlocks.
            </p>
          )}
        </div>

        <Button type="submit" className="w-full sm:w-auto">
          {ctaLabel}
          <ArrowRight className="ml-2 h-4 w-4" />
        </Button>
      </form>
    </div>
  );
}
