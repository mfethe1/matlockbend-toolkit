import type { PlanFeature } from '@/components/pricing/plan-card';

export interface PlanConfig {
  name: string;
  description: string;
  monthlyPrice: number | 'Custom';
  yearlyPrice: number | 'Custom';
  features: PlanFeature[];
  isPopular?: boolean;
  ctaText: string;
  ctaLink: string;
}

export const PLANS: Record<string, PlanConfig> = {
  FREE: {
    name: 'Free',
    description: 'For individuals and small projects',
    monthlyPrice: 0,
    yearlyPrice: 0,
    features: [
      { text: '100 tickets per month', included: true },
      { text: '1 team member', included: true },
      { text: '1 repository', included: true },
      { text: 'Basic AI triage', included: true },
      { text: '2 integrations', included: true },
      { text: 'Community support', included: true },
      { text: 'Auto-assignment', included: false },
      { text: 'Custom workflows', included: false },
    ],
    ctaText: 'Get Started Free',
    ctaLink: '/register',
  },
  STARTER: {
    name: 'Starter',
    description: 'For growing teams',
    monthlyPrice: 99,
    yearlyPrice: 948,
    features: [
      { text: '1,000 tickets per month', included: true },
      { text: '5 team members', included: true },
      { text: '5 repositories', included: true },
      { text: 'Advanced AI triage', included: true },
      { text: 'Auto-assignment', included: true },
      { text: '5 custom workflows', included: true },
      { text: '10 integrations', included: true },
      { text: 'Email support', included: true },
    ],
    ctaText: 'Start Free Trial',
    ctaLink: '/register?plan=starter',
  },
  TEAM: {
    name: 'Team',
    description: 'For scaling organizations',
    monthlyPrice: 299,
    yearlyPrice: 2868,
    isPopular: true,
    features: [
      { text: '10,000 tickets per month', included: true },
      { text: '25 team members', included: true },
      { text: '25 repositories', included: true },
      { text: 'Advanced AI + custom training', included: true },
      { text: 'Unlimited custom workflows', included: true },
      { text: 'All integrations', included: true },
      { text: 'SSO / SAML authentication', included: true },
      { text: 'Priority chat support', included: true },
    ],
    ctaText: 'Start Free Trial',
    ctaLink: '/register?plan=team',
  },
  ENTERPRISE: {
    name: 'Enterprise',
    description: 'For large organizations',
    monthlyPrice: 'Custom' as const,
    yearlyPrice: 'Custom' as const,
    features: [
      { text: 'Unlimited tickets', included: true },
      { text: 'Unlimited team members', included: true },
      { text: 'Unlimited repositories', included: true },
      { text: 'Custom AI model training', included: true },
      { text: 'Custom integrations', included: true },
      { text: 'Dedicated account manager', included: true },
      { text: '99.99% SLA guarantee', included: true },
      { text: '24/7 phone support', included: true },
    ],
    ctaText: 'Contact Sales',
    ctaLink: '/contact',
  },
};

export const PLAN_LIST = Object.values(PLANS);
export const ANNUAL_SAVINGS_PERCENT = 20;
