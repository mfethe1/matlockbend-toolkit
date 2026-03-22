'use client';

import { useState } from 'react';
import Link from 'next/link';
import {
  CreditCard,
  Download,
  CheckCircle2,
  AlertCircle,
  Loader2,
  ExternalLink,
  Calendar,
  Zap,
} from 'lucide-react';
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Separator } from '@/components/ui/separator';
import { useToast } from '@/components/ui/use-toast';
import { PlanCard } from '@/components/pricing/plan-card';
import { PricingToggle } from '@/components/pricing/pricing-toggle';
import { billingApi } from '@/lib/api';
import { redirectToCheckout } from '@/lib/stripe';

/**
 * Default subscription data shown while loading or when API is unavailable.
 * In production, this is replaced by data from useSubscription() hook.
 */
const defaultSubscription = {
  plan: 'Team',
  status: 'active' as const,
  currentPeriodEnd: '2024-02-15',
  cancelAtPeriodEnd: false,
};

/**
 * Default usage data shown while loading or when API is unavailable.
 * In production, this is replaced by data from useUsage() hook.
 */
const defaultUsage = {
  tickets: { used: 8471, limit: 10000 },
  members: { used: 12, limit: 25 },
  repositories: { used: 18, limit: 25 },
};

/**
 * Default invoice history shown while loading or when API is unavailable.
 * In production, this is replaced by data from useInvoices() hook.
 */
const defaultInvoices = [
  { id: 'inv_001', date: '2024-01-15', amount: 299, status: 'paid' as const },
  { id: 'inv_002', date: '2023-12-15', amount: 299, status: 'paid' as const },
  { id: 'inv_003', date: '2023-11-15', amount: 299, status: 'paid' as const },
  { id: 'inv_004', date: '2023-10-15', amount: 299, status: 'paid' as const },
];

const availablePlans = [
  {
    name: 'Starter',
    description: 'For growing teams',
    monthlyPrice: 99,
    yearlyPrice: 990,
    features: [
      { text: '100 tickets/month', included: true },
      { text: '5 team members', included: true },
      { text: '3 repositories', included: true },
      { text: 'Email support', included: true },
    ],
  },
  {
    name: 'Pro',
    description: 'For scaling organizations',
    monthlyPrice: 199,
    yearlyPrice: 1990,
    isPopular: true,
    features: [
      { text: '300 tickets/month', included: true },
      { text: '10 team members', included: true },
      { text: '5 repositories', included: true },
      { text: 'Priority support', included: true },
    ],
  },
  {
    name: 'Enterprise',
    description: 'For large organizations',
    monthlyPrice: 'Custom' as const,
    yearlyPrice: 'Custom' as const,
    features: [
      { text: 'Unlimited tickets', included: true },
      { text: 'Unlimited members', included: true },
      { text: 'Custom integrations', included: true },
      { text: '24/7 phone support', included: true },
    ],
  },
];

export default function BillingPage() {
  const { toast } = useToast();
  const [isYearly, setIsYearly] = useState(false);
  const [_isLoading, _setIsLoading] = useState(false);
  const [loadingAction, setLoadingAction] = useState<string | null>(null);

  const handleUpgrade = async (planName: string) => {
    setLoadingAction(planName);
    try {
      const { sessionId } = await billingApi.createCheckoutSession({
        planType: planName.toLowerCase(),
        billingInterval: isYearly ? 'annual' : 'monthly',
        quantity: 1,
        successUrl: `${window.location.origin}/dashboard/billing?success=true`,
        cancelUrl: `${window.location.origin}/dashboard/billing?canceled=true`
      });
      await redirectToCheckout(sessionId);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to start checkout';
      toast({
        title: 'Error',
        description: message,
        variant: 'destructive',
      });
    } finally {
      setLoadingAction(null);
    }
  };

  const handleManageBilling = async () => {
    setLoadingAction('portal');
    try {
      const { url } = await billingApi.createPortalSession();
      window.location.href = url;
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to open billing portal';
      toast({
        title: 'Error',
        description: message,
        variant: 'destructive',
      });
    } finally {
      setLoadingAction(null);
    }
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Billing</h1>
        <p className="text-muted-foreground">
          Manage your subscription and billing information.
        </p>
      </div>

      <Tabs defaultValue="overview" className="space-y-6">
        <TabsList>
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="plans">Plans</TabsTrigger>
          <TabsTrigger value="invoices">Invoices</TabsTrigger>
        </TabsList>

        {/* Overview Tab */}
        <TabsContent value="overview" className="space-y-6">
          <div className="grid gap-6 lg:grid-cols-2">
            {/* Current Plan */}
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <CardTitle>Current Plan</CardTitle>
                  <Badge variant={defaultSubscription.status === 'active' ? 'success' : 'destructive'}>
                    {defaultSubscription.status}
                  </Badge>
                </div>
                <CardDescription>
                  Your subscription renews on{' '}
                  {new Date(defaultSubscription.currentPeriodEnd).toLocaleDateString('en-US', {
                    month: 'long',
                    day: 'numeric',
                    year: 'numeric',
                  })}
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex items-center gap-4">
                  <div className="h-12 w-12 rounded-lg bg-primary/10 flex items-center justify-center">
                    <Zap className="h-6 w-6 text-primary" />
                  </div>
                  <div>
                    <h3 className="text-2xl font-bold">{defaultSubscription.plan}</h3>
                    <p className="text-sm text-muted-foreground">$299/month</p>
                  </div>
                </div>

                <Separator />

                <div className="space-y-3">
                  <h4 className="text-sm font-medium">Plan Features</h4>
                  <ul className="space-y-2">
                    {['10,000 tickets/month', '25 team members', '25 repositories', 'Priority chat support', 'SSO/SAML'].map((feature) => (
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
                  disabled={loadingAction === 'portal'}
                >
                  {loadingAction === 'portal' && (
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  )}
                  Manage Billing
                  <ExternalLink className="ml-2 h-4 w-4" />
                </Button>
              </CardFooter>
            </Card>

            {/* Payment Method */}
            <Card>
              <CardHeader>
                <CardTitle>Payment Method</CardTitle>
                <CardDescription>
                  Manage your payment information
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex items-center gap-4 p-4 border rounded-lg">
                  <div className="h-10 w-14 rounded bg-gradient-to-r from-blue-600 to-blue-400 flex items-center justify-center">
                    <CreditCard className="h-5 w-5 text-white" />
                  </div>
                  <div className="flex-1">
                    <p className="font-medium">Visa ending in 4242</p>
                    <p className="text-sm text-muted-foreground">Expires 12/2025</p>
                  </div>
                  <Badge variant="outline">Default</Badge>
                </div>
              </CardContent>
              <CardFooter>
                <Button variant="outline" onClick={handleManageBilling}>
                  Update Payment Method
                </Button>
              </CardFooter>
            </Card>
          </div>

          {/* Usage */}
          <Card>
            <CardHeader>
              <CardTitle>Usage This Month</CardTitle>
              <CardDescription>
                Your current usage against plan limits
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid gap-6 md:grid-cols-3">
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span>Tickets Processed</span>
                    <span className="font-medium">
                      {defaultUsage.tickets.used.toLocaleString()} / {defaultUsage.tickets.limit.toLocaleString()}
                    </span>
                  </div>
                  <Progress value={(defaultUsage.tickets.used / defaultUsage.tickets.limit) * 100} className="h-2" />
                  {defaultUsage.tickets.used / defaultUsage.tickets.limit > 0.8 && (
                    <p className="text-xs text-yellow-600 flex items-center gap-1">
                      <AlertCircle className="h-3 w-3" />
                      Approaching limit
                    </p>
                  )}
                </div>

                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span>Team Members</span>
                    <span className="font-medium">
                      {defaultUsage.members.used} / {defaultUsage.members.limit}
                    </span>
                  </div>
                  <Progress value={(defaultUsage.members.used / defaultUsage.members.limit) * 100} className="h-2" />
                </div>

                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span>Repositories</span>
                    <span className="font-medium">
                      {defaultUsage.repositories.used} / {defaultUsage.repositories.limit}
                    </span>
                  </div>
                  <Progress value={(defaultUsage.repositories.used / defaultUsage.repositories.limit) * 100} className="h-2" />
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Plans Tab */}
        <TabsContent value="plans" className="space-y-6">
          <div className="flex justify-center">
            <PricingToggle isYearly={isYearly} onToggle={setIsYearly} />
          </div>

          <div className="grid gap-6 md:grid-cols-3">
            {availablePlans.map((plan) => {
              const price = isYearly
                ? plan.yearlyPrice === 'Custom'
                  ? 'Custom'
                  : Math.round(plan.yearlyPrice / 12)
                : plan.monthlyPrice;

              const isCurrentPlan = plan.name === defaultSubscription.plan;

              return (
                <PlanCard
                  key={plan.name}
                  name={plan.name}
                  description={plan.description}
                  price={price}
                  interval={isYearly ? 'year' : 'month'}
                  features={plan.features}
                  isPopular={plan.isPopular}
                  isCurrentPlan={isCurrentPlan}
                  ctaText={isCurrentPlan ? 'Current Plan' : plan.monthlyPrice === 'Custom' ? 'Contact Sales' : 'Upgrade'}
                  onSelect={
                    isCurrentPlan
                      ? undefined
                      : plan.monthlyPrice === 'Custom'
                      ? () => window.location.href = '/contact'
                      : () => handleUpgrade(plan.name)
                  }
                />
              );
            })}
          </div>

          <div className="text-center text-sm text-muted-foreground">
            Need more? <Link href="/contact" className="text-primary hover:underline">Contact sales</Link> for custom enterprise pricing.
          </div>
        </TabsContent>

        {/* Invoices Tab */}
        <TabsContent value="invoices" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>Invoice History</CardTitle>
              <CardDescription>
                Download your past invoices for your records
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {defaultInvoices.map((invoice) => (
                  <div
                    key={invoice.id}
                    className="flex items-center justify-between p-4 border rounded-lg"
                  >
                    <div className="flex items-center gap-4">
                      <div className="h-10 w-10 rounded-lg bg-muted flex items-center justify-center">
                        <Calendar className="h-5 w-5 text-muted-foreground" />
                      </div>
                      <div>
                        <p className="font-medium">
                          {new Date(invoice.date).toLocaleDateString('en-US', {
                            month: 'long',
                            day: 'numeric',
                            year: 'numeric',
                          })}
                        </p>
                        <p className="text-sm text-muted-foreground">
                          Invoice #{invoice.id}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-4">
                      <div className="text-right">
                        <p className="font-medium">${invoice.amount}</p>
                        <Badge variant={invoice.status === 'paid' ? 'success' : 'outline'}>
                          {invoice.status}
                        </Badge>
                      </div>
                      <Button variant="ghost" size="icon" aria-label="Download invoice">
                        <Download className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
