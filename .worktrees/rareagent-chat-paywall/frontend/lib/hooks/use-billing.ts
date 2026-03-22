/**
 * @fileoverview Billing React Query Hooks
 *
 * Custom hooks for billing-related data fetching and mutations.
 * Uses React Query for caching and state management.
 *
 * @module lib/hooks/use-billing
 *
 * @example
 * // Fetch subscription data
 * function BillingPage() {
 *   const { data: subscription, isLoading, error } = useSubscription();
 *   if (isLoading) return <Spinner />;
 *   if (error) return <Error message={error.message} />;
 *   return <SubscriptionCard subscription={subscription} />;
 * }
 */

'use client';

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { billingApi, type Plan, type Subscription, type UsageStats, type Invoice } from '@/lib/api';
import { useBillingStore } from '@/lib/store';

/**
 * Fetches available subscription plans
 *
 * @returns React Query result with Plan[] data
 *
 * @example
 * const { data: plans, isLoading } = usePlans();
 * plans?.map(plan => <PlanCard key={plan.id} plan={plan} />);
 */
export function usePlans() {
  const { setPlans } = useBillingStore();

  return useQuery({
    queryKey: ['plans'],
    queryFn: async () => {
      const plans = await billingApi.getPlans();
      setPlans(plans);
      return plans;
    },
    staleTime: 60 * 60 * 1000, // 1 hour - plans don't change often
  });
}

/**
 * Fetches the current user's subscription
 *
 * @returns React Query result with Subscription data
 *
 * @example
 * const { data: subscription } = useSubscription();
 * console.log(`Current plan: ${subscription?.plan_name}`);
 */
export function useSubscription() {
  const { setSubscription } = useBillingStore();

  return useQuery({
    queryKey: ['subscription'],
    queryFn: async () => {
      const subscription = await billingApi.getCurrentSubscription();
      setSubscription(subscription);
      return subscription;
    },
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

/**
 * Fetches current usage statistics
 *
 * @returns React Query result with UsageStats data
 *
 * @example
 * const { data: usage } = useUsage();
 * const ticketPercentage = (usage.tickets_this_month / usage.tickets_limit) * 100;
 */
export function useUsage() {
  const { setUsage } = useBillingStore();

  return useQuery({
    queryKey: ['usage'],
    queryFn: async () => {
      const usage = await billingApi.getUsage();
      setUsage(usage);
      return usage;
    },
    staleTime: 60 * 1000, // 1 minute - usage can change frequently
  });
}

/**
 * Fetches invoice history
 *
 * @returns React Query result with Invoice[] data
 *
 * @example
 * const { data: invoices } = useInvoices();
 * invoices?.map(inv => <InvoiceRow key={inv.id} invoice={inv} />);
 */
export function useInvoices() {
  return useQuery({
    queryKey: ['invoices'],
    queryFn: billingApi.getInvoices,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

/**
 * Creates a Stripe checkout session for subscription upgrades
 *
 * @returns Mutation hook for creating checkout sessions
 *
 * @example
 * const createCheckout = useCreateCheckoutSession();
 * const handleUpgrade = async (priceId: string) => {
 *   const { url } = await createCheckout.mutateAsync({
 *     priceId,
 *     successUrl: window.location.origin + '/billing?success=true',
 *     cancelUrl: window.location.origin + '/billing?canceled=true'
 *   });
 *   window.location.href = url;
 * };
 */
export function useCreateCheckoutSession() {
  return useMutation({
    mutationFn: ({
      planType,
      billingInterval,
      quantity = 1,
      successUrl,
      cancelUrl,
    }: {
      planType: string;
      billingInterval: 'monthly' | 'annual';
      quantity?: number;
      successUrl?: string;
      cancelUrl?: string;
    }) =>
      billingApi.createCheckoutSession({
        planType,
        billingInterval,
        quantity,
        successUrl,
        cancelUrl,
      }),
  });
}

/**
 * Creates a Stripe billing portal session
 *
 * @returns Mutation hook for creating portal sessions
 *
 * @example
 * const createPortal = useCreatePortalSession();
 * const openBillingPortal = async () => {
 *   const { url } = await createPortal.mutateAsync();
 *   window.location.href = url;
 * };
 */
export function useCreatePortalSession() {
  return useMutation({
    mutationFn: billingApi.createPortalSession,
  });
}

/**
 * Cancels the current subscription at period end
 *
 * @returns Mutation hook for canceling subscription
 *
 * @example
 * const cancelSub = useCancelSubscription();
 * const handleCancel = async () => {
 *   await cancelSub.mutateAsync();
 *   toast({ title: 'Subscription will cancel at period end' });
 * };
 */
export function useCancelSubscription() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: billingApi.cancelSubscription,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['subscription'] });
    },
  });
}

/**
 * Resumes a canceled subscription before period end
 *
 * @returns Mutation hook for resuming subscription
 *
 * @example
 * const resumeSub = useResumeSubscription();
 * const handleResume = async () => {
 *   await resumeSub.mutateAsync();
 *   toast({ title: 'Subscription resumed!' });
 * };
 */
export function useResumeSubscription() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: billingApi.resumeSubscription,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['subscription'] });
    },
  });
}
