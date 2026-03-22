'use client';

/**
 * @fileoverview SubscriptionCard Component
 *
 * Displays the current subscription status with management actions.
 * Includes cancel/resume functionality and billing portal access.
 *
 * @module components/billing/subscription-card
 *
 * @example
 * // Basic usage - fetches subscription data automatically
 * <SubscriptionCard />
 *
 * @example
 * // The component handles all subscription management internally:
 * // - Displays current plan and status
 * // - Shows renewal/cancellation date
 * // - Provides cancel/resume subscription buttons
 * // - Links to Stripe billing portal
 */

'use client';

import { useState } from 'react';
import { Zap, CheckCircle2, AlertCircle, Loader2, ExternalLink } from 'lucide-react';
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { useToast } from '@/components/ui/use-toast';
import { useSubscription, useCancelSubscription, useResumeSubscription, useCreatePortalSession } from '@/lib/hooks';
import { getErrorMessage, formatDisplayDate } from '@/lib/utils';
import {
  SUBSCRIPTION_STATUS_COLORS,
  PLAN_FEATURES,
  ERROR_MESSAGES,
  SUCCESS_MESSAGES,
} from '@/lib/constants';
import type { Subscription } from '@/lib/api';

export function SubscriptionCard() {
  const { toast } = useToast();
  const { data: subscription, isLoading } = useSubscription();
  const cancelMutation = useCancelSubscription();
  const resumeMutation = useResumeSubscription();
  const portalMutation = useCreatePortalSession();
  const [showCancelDialog, setShowCancelDialog] = useState(false);

  const handleCancel = async () => {
    try {
      await cancelMutation.mutateAsync();
      toast({
        title: SUCCESS_MESSAGES.subscription.cancel.title,
        description: SUCCESS_MESSAGES.subscription.cancel.description,
      });
      setShowCancelDialog(false);
    } catch (err) {
      toast({
        title: 'Error',
        description: getErrorMessage(err, ERROR_MESSAGES.subscription.cancel),
        variant: 'destructive',
      });
    }
  };

  const handleResume = async () => {
    try {
      await resumeMutation.mutateAsync();
      toast({
        title: SUCCESS_MESSAGES.subscription.resume.title,
        description: SUCCESS_MESSAGES.subscription.resume.description,
      });
    } catch (err) {
      toast({
        title: 'Error',
        description: getErrorMessage(err, ERROR_MESSAGES.subscription.resume),
        variant: 'destructive',
      });
    }
  };

  const handleManageBilling = async () => {
    try {
      const { url } = await portalMutation.mutateAsync();
      window.location.href = url;
    } catch (err) {
      toast({
        title: 'Error',
        description: getErrorMessage(err, ERROR_MESSAGES.subscription.portal),
        variant: 'destructive',
      });
    }
  };

  if (isLoading) {
    return (
      <Card>
        <CardContent className="flex items-center justify-center py-12">
          <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
        </CardContent>
      </Card>
    );
  }

  if (!subscription) {
    return (
      <Card>
        <CardContent className="flex items-center justify-center py-12">
          <p className="text-muted-foreground">No active subscription</p>
        </CardContent>
      </Card>
    );
  }

  const features = PLAN_FEATURES[subscription.plan_name] || [];

  return (
    <>
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle>Current Plan</CardTitle>
            <Badge variant={SUBSCRIPTION_STATUS_COLORS[subscription.status]}>
              {subscription.status}
            </Badge>
          </div>
          <CardDescription>
            {subscription.cancel_at_period_end
              ? `Your subscription will end on ${formatDisplayDate(subscription.current_period_end)}`
              : `Renews on ${formatDisplayDate(subscription.current_period_end)}`}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center gap-4">
            <div className="h-12 w-12 rounded-lg bg-primary/10 flex items-center justify-center">
              <Zap className="h-6 w-6 text-primary" />
            </div>
            <div>
              <h3 className="text-2xl font-bold">{subscription.plan_name}</h3>
              {subscription.trial_end && new Date(subscription.trial_end) > new Date() && (
                <p className="text-sm text-muted-foreground">
                  Trial ends {formatDisplayDate(subscription.trial_end)}
                </p>
              )}
            </div>
          </div>

          <Separator />

          <div className="space-y-3">
            <h4 className="text-sm font-medium">Plan Features</h4>
            <ul className="space-y-2">
              {features.map((feature) => (
                <li key={feature} className="flex items-center gap-2 text-sm">
                  <CheckCircle2 className="h-4 w-4 text-green-500" />
                  {feature}
                </li>
              ))}
            </ul>
          </div>
        </CardContent>
        <CardFooter className="flex gap-3">
          <Button
            variant="outline"
            onClick={handleManageBilling}
            disabled={portalMutation.isPending}
          >
            {portalMutation.isPending && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
            Manage Billing
            <ExternalLink className="ml-2 h-4 w-4" />
          </Button>
          {subscription.cancel_at_period_end ? (
            <Button
              onClick={handleResume}
              disabled={resumeMutation.isPending}
            >
              {resumeMutation.isPending && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              Resume Subscription
            </Button>
          ) : (
            <Button
              variant="ghost"
              className="text-destructive hover:text-destructive"
              onClick={() => setShowCancelDialog(true)}
            >
              Cancel Subscription
            </Button>
          )}
        </CardFooter>
      </Card>

      <Dialog open={showCancelDialog} onOpenChange={setShowCancelDialog}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <AlertCircle className="h-5 w-5 text-destructive" />
              Cancel Subscription
            </DialogTitle>
            <DialogDescription>
              Are you sure you want to cancel? You&apos;ll lose access to:
            </DialogDescription>
          </DialogHeader>
          <ul className="space-y-2 py-4">
            {features.map((feature) => (
              <li key={feature} className="flex items-center gap-2 text-sm">
                <CheckCircle2 className="h-4 w-4 text-muted-foreground" />
                {feature}
              </li>
            ))}
          </ul>
          <p className="text-sm text-muted-foreground">
            Your subscription will remain active until {formatDisplayDate(subscription.current_period_end)}.
          </p>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowCancelDialog(false)}>
              Keep Subscription
            </Button>
            <Button
              variant="destructive"
              onClick={handleCancel}
              disabled={cancelMutation.isPending}
            >
              {cancelMutation.isPending && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              Cancel Subscription
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}
