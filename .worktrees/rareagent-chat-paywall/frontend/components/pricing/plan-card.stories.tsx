import type { Meta, StoryObj } from '@storybook/react';
import { PlanCard } from './plan-card';

/**
 * The PlanCard component displays a pricing plan with features and CTA.
 *
 * Used on the pricing page to showcase different subscription tiers.
 */
const meta: Meta<typeof PlanCard> = {
  title: 'Pricing/PlanCard',
  component: PlanCard,
  parameters: {
    layout: 'centered',
    docs: {
      description: {
        component:
          'A pricing card component that displays plan details, features, and a call-to-action button. Supports highlighting popular plans and showing current plan status.',
      },
    },
  },
  tags: ['autodocs'],
  argTypes: {
    name: {
      control: 'text',
      description: 'Plan name displayed as the card title',
    },
    description: {
      control: 'text',
      description: 'Brief description of the plan',
    },
    price: {
      control: 'text',
      description: 'Price in dollars or "Custom" for enterprise',
    },
    interval: {
      control: 'radio',
      options: ['month', 'year'],
      description: 'Billing interval',
    },
    isPopular: {
      control: 'boolean',
      description: 'Highlights the card as the most popular option',
    },
    isCurrentPlan: {
      control: 'boolean',
      description: 'Shows that this is the user\'s current plan',
    },
    ctaText: {
      control: 'text',
      description: 'Text for the call-to-action button',
    },
  },
  decorators: [
    (Story) => (
      <div className="w-[340px]">
        <Story />
      </div>
    ),
  ],
};

export default meta;
type Story = StoryObj<typeof meta>;

const basicFeatures = [
  { text: '100 tickets/month', included: true },
  { text: '5 repositories', included: true },
  { text: 'Email support', included: true },
  { text: 'Priority support', included: false },
  { text: 'Custom integrations', included: false },
];

const teamFeatures = [
  { text: '1,000 tickets/month', included: true },
  { text: '20 repositories', included: true },
  { text: '10 team members', included: true },
  { text: 'Priority support', included: true },
  { text: 'Advanced analytics', included: true },
  { text: 'Custom integrations', included: false },
];

const enterpriseFeatures = [
  { text: 'Unlimited tickets', included: true },
  { text: 'Unlimited repositories', included: true },
  { text: 'Unlimited team members', included: true },
  { text: 'Dedicated support', included: true },
  { text: 'Custom integrations', included: true },
  { text: 'SSO & SAML', included: true },
  { text: 'SLA guarantee', included: true },
];

// Basic examples
export const Free: Story = {
  args: {
    name: 'Free',
    description: 'For individuals getting started',
    price: 0,
    interval: 'month',
    features: [
      { text: '10 tickets/month', included: true },
      { text: '1 repository', included: true },
      { text: 'Community support', included: true },
      { text: 'Basic analytics', included: false },
    ],
    ctaText: 'Start Free',
  },
};

export const Starter: Story = {
  args: {
    name: 'Starter',
    description: 'For small teams',
    price: 99,
    interval: 'month',
    features: basicFeatures,
    ctaText: 'Get Started',
  },
};

export const Team: Story = {
  args: {
    name: 'Team',
    description: 'For scaling organizations',
    price: 299,
    interval: 'month',
    features: teamFeatures,
    isPopular: true,
    ctaText: 'Start Free Trial',
  },
};

export const Enterprise: Story = {
  args: {
    name: 'Enterprise',
    description: 'For large organizations',
    price: 'Custom',
    interval: 'month',
    features: enterpriseFeatures,
    ctaText: 'Contact Sales',
    ctaLink: '/contact',
  },
};

// States
export const CurrentPlan: Story = {
  args: {
    name: 'Starter',
    description: 'For small teams',
    price: 99,
    interval: 'month',
    features: basicFeatures,
    isCurrentPlan: true,
  },
};

export const YearlyBilling: Story = {
  args: {
    name: 'Team',
    description: 'For scaling organizations',
    price: 2990,
    interval: 'year',
    features: teamFeatures,
    ctaText: 'Save 17%',
  },
};

// With click handler
export const WithOnSelect: Story = {
  args: {
    name: 'Starter',
    description: 'For small teams',
    price: 99,
    interval: 'month',
    features: basicFeatures,
    // eslint-disable-next-line no-alert
    onSelect: () => alert('Plan selected!'),
    ctaText: 'Select Plan',
  },
};

// Full pricing grid
export const PricingGrid: Story = {
  render: () => (
    <div className="grid grid-cols-1 md:grid-cols-4 gap-6 p-8">
      <PlanCard
        name="Free"
        description="For individuals"
        price={0}
        interval="month"
        features={[
          { text: '10 tickets/month', included: true },
          { text: '1 repository', included: true },
          { text: 'Community support', included: true },
        ]}
        ctaText="Start Free"
      />
      <PlanCard
        name="Starter"
        description="For small teams"
        price={99}
        interval="month"
        features={basicFeatures}
        ctaText="Get Started"
      />
      <PlanCard
        name="Team"
        description="For scaling orgs"
        price={299}
        interval="month"
        features={teamFeatures}
        isPopular
        ctaText="Start Trial"
      />
      <PlanCard
        name="Enterprise"
        description="For large orgs"
        price="Custom"
        interval="month"
        features={enterpriseFeatures}
        ctaText="Contact Sales"
      />
    </div>
  ),
  decorators: [], // Remove the width constraint for grid
  parameters: {
    layout: 'fullscreen',
  },
};
