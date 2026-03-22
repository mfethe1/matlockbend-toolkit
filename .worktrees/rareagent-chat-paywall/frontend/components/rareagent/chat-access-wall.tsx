'use client';

import { useMemo } from 'react';
import Link from 'next/link';
import { useSession } from 'next-auth/react';
import { useQuery } from '@tanstack/react-query';
import { Lock, MessageSquare, Sparkles } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { billingApi, type Subscription } from '@/lib/api';
import { rareAgentConfig } from '@/lib/rareagent/config';
import { getRareAgentAccessState } from '@/lib/rareagent/access';
import { LeadCaptureForm } from './lead-capture-form';

const chatPreviewMessages = [
  {
    role: 'user',
    text: 'Summarize today\'s AI market signals and tell me what matters.',
  },
  {
    role: 'assistant',
    text: 'Paid RareAgent chat unlocks live analysis, follow-up questions, and private workflow recommendations. Free visitors still get the daily AI brief below.',
  },
];

export function ChatAccessWall() {
  const { data: session, status } = useSession();

  const { data: subscription } = useQuery<Subscription | null>({
    queryKey: ['subscription', 'rareagent-chat-access'],
    queryFn: async () => {
      try {
        return await billingApi.getCurrentSubscription();
      } catch {
        return null;
      }
    },
    enabled: status === 'authenticated' && rareAgentConfig.requireSubscription,
    staleTime: 5 * 60 * 1000,
    retry: false,
  });

  const accessState = getRareAgentAccessState({
    sessionStatus: status,
    subscription,
  });

  const callbackUrl = useMemo(() => encodeURIComponent('/#rareagent-chat'), []);

  return (
    <section id="rareagent-chat" className="py-24 md:py-32 border-t bg-muted/20">
      <div className="container grid gap-8 lg:grid-cols-[1.2fr_0.8fr] lg:items-start">
        <div className="space-y-6">
          <div className="space-y-3">
            <Badge variant="outline">RareAgent</Badge>
            <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
              Paid chat, public brief
            </h2>
            <p className="max-w-2xl text-lg text-muted-foreground">
              RareAgent chat is protected behind account + subscription access so anonymous traffic cannot burn model spend. The free daily AI brief stays public.
            </p>
          </div>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <MessageSquare className="h-5 w-5 text-primary" />
                RareAgent Chat
              </CardTitle>
              <CardDescription>
                Ask follow-up questions, get contextual answers, and keep the expensive path reserved for signed-in paying users.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-3 rounded-xl border bg-background p-4">
                {chatPreviewMessages.map((message) => (
                  <div
                    key={`${message.role}-${message.text}`}
                    className={`max-w-[90%] rounded-2xl px-4 py-3 text-sm ${
                      message.role === 'user'
                        ? 'ml-auto bg-primary text-primary-foreground'
                        : 'bg-muted text-foreground'
                    }`}
                  >
                    {message.text}
                  </div>
                ))}
              </div>

              {accessState === 'allowed' ? (
                <div className="rounded-xl border border-green-500/30 bg-green-500/5 p-4">
                  <p className="text-sm font-medium text-green-700 dark:text-green-400">
                    Access unlocked
                  </p>
                  <p className="mt-1 text-sm text-muted-foreground">
                    Signed-in subscribers can proceed to the authenticated dashboard/chat surface.
                  </p>
                  <Button className="mt-4" asChild>
                    <Link href="/dashboard">Open dashboard</Link>
                  </Button>
                </div>
              ) : accessState === 'loading' ? (
                <div className="rounded-xl border p-4 text-sm text-muted-foreground">
                  Checking access…
                </div>
              ) : (
                <div className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-4">
                  <div className="flex items-start gap-3">
                    <Lock className="mt-0.5 h-5 w-5 text-amber-600" />
                    <div>
                      <p className="font-medium">
                        {accessState === 'anonymous'
                          ? 'Chat requires an account and paid access.'
                          : accessState === 'authenticated-no-subscription'
                          ? 'Your account needs an active plan to use chat.'
                          : 'Chat is currently disabled.'}
                      </p>
                      <p className="mt-1 text-sm text-muted-foreground">
                        Free visitors can still read the daily AI brief. Chat stays locked until login + billing checks pass.
                      </p>
                      <div className="mt-4 flex flex-wrap gap-3">
                        {accessState === 'anonymous' && (
                          <>
                            <Button asChild>
                              <Link href={`/login?callbackUrl=${callbackUrl}`}>Sign in</Link>
                            </Button>
                            <Button variant="outline" asChild>
                              <Link href={`/register?callbackUrl=${callbackUrl}&source=rareagent`}>Create account</Link>
                            </Button>
                          </>
                        )}
                        {accessState === 'authenticated-no-subscription' && (
                          <Button asChild>
                            <Link href="/dashboard/billing">Upgrade to unlock chat</Link>
                          </Button>
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Sparkles className="h-5 w-5 text-primary" />
                Daily AI Brief
              </CardTitle>
              <CardDescription>
                This remains public so visitors can sample value without opening the paid chat funnel.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4 text-sm text-muted-foreground">
              <div className="rounded-xl border bg-background p-4">
                <p className="font-medium text-foreground">Today’s brief</p>
                <ul className="mt-3 space-y-2 list-disc pl-5">
                  <li>Frontier labs are pushing cost per useful token down, but reasoning-heavy usage is still expensive enough to gate.</li>
                  <li>Teams buying AI tooling want operational recommendations, not raw model output.</li>
                  <li>A public brief works as top-of-funnel; interactive chat should stay in the paid product.</li>
                </ul>
              </div>
              <p>
                Keep this section indexable and shareable. Route deeper intent into account creation and paid plan conversion.
              </p>
            </CardContent>
          </Card>

          {rareAgentConfig.leadCaptureEnabled && <LeadCaptureForm defaultEmail={session?.user?.email ?? ''} />}
        </div>
      </div>
    </section>
  );
}
