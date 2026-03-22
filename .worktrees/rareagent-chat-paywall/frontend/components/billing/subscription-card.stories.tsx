import type { Meta, StoryObj } from '@storybook/react';
import { SubscriptionCard } from './subscription-card';

const meta: Meta<typeof SubscriptionCard> = {
  title: 'Billing/SubscriptionCard',
  component: SubscriptionCard,
  parameters: {
    layout: 'centered',
    docs: {
      description: {
        component: 'Displays current subscription status with management options.',
      },
    },
  },
  tags: ['autodocs'],
  decorators: [
    (Story) => (
      <div className="w-[600px]">
        <Story />
      </div>
    ),
  ],
};

export default meta;
type Story = StoryObj<typeof SubscriptionCard>;

/**
 * Active subscription with usage data
 */
export const Active: Story = {
  args: {
    subscription: {
      id: 'sub_123',
      plan_id: 'team',
      plan_name: 'Team',
      status: 'active',
      current_period_start: new Date().toISOString(),
      current_period_end: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000).toISOString(),
      cancel_at_period_end: false,
    },
    usage: {
      tickets_this_month: 450,
      tickets_limit: 1000,
      repositories_count: 8,
      repositories_limit: 20,
      team_members_count: 12,
      team_members_limit: 50,
    },
  },
};

/**
 * Subscription in trial period
 */
export const Trial: Story = {
  args: {
    subscription: {
      id: 'sub_123',
      plan_id: 'team',
      plan_name: 'Team',
      status: 'trialing',
      current_period_start: new Date().toISOString(),
      current_period_end: new Date(Date.now() + 14 * 24 * 60 * 60 * 1000).toISOString(),
      cancel_at_period_end: false,
      trial_end: new Date(Date.now() + 14 * 24 * 60 * 60 * 1000).toISOString(),
    },
  },
};

/**
 * Subscription scheduled for cancellation
 */
export const Canceling: Story = {
  args: {
    subscription: {
      id: 'sub_123',
      plan_id: 'starter',
      plan_name: 'Starter',
      status: 'active',
      current_period_start: new Date().toISOString(),
      current_period_end: new Date(Date.now() + 15 * 24 * 60 * 60 * 1000).toISOString(),
      cancel_at_period_end: true,
    },
  },
};

/**
 * Free tier - no billing
 */
export const FreeTier: Story = {
  args: {
    subscription: {
      id: 'sub_123',
      plan_id: 'free',
      plan_name: 'Free',
      status: 'active',
      current_period_start: new Date().toISOString(),
      current_period_end: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000).toISOString(),
      cancel_at_period_end: false,
    },
    usage: {
      tickets_this_month: 8,
      tickets_limit: 10,
      repositories_count: 1,
      repositories_limit: 1,
      team_members_count: 1,
      team_members_limit: 1,
    },
  },
};

/**
 * High usage - approaching limits
 */
export const HighUsage: Story = {
  args: {
    subscription: {
      id: 'sub_123',
      plan_id: 'starter',
      plan_name: 'Starter',
      status: 'active',
      current_period_start: new Date().toISOString(),
      current_period_end: new Date(Date.now() + 5 * 24 * 60 * 60 * 1000).toISOString(),
      cancel_at_period_end: false,
    },
    usage: {
      tickets_this_month: 95,
      tickets_limit: 100,
      repositories_count: 5,
      repositories_limit: 5,
      team_members_count: 9,
      team_members_limit: 10,
    },
  },
};

/**
 * Past due - payment failed
 */
export const PastDue: Story = {
  args: {
    subscription: {
      id: 'sub_123',
      plan_id: 'team',
      plan_name: 'Team',
      status: 'past_due',
      current_period_start: new Date(Date.now() - 35 * 24 * 60 * 60 * 1000).toISOString(),
      current_period_end: new Date(Date.now() - 5 * 24 * 60 * 60 * 1000).toISOString(),
      cancel_at_period_end: false,
    },
  },
};

/**
 * Loading state
 */
export const Loading: Story = {
  args: {
    isLoading: true,
  },
};

/**
 * Error state
 */
export const Error: Story = {
  args: {
    error: 'Failed to load subscription data. Please try again.',
  },
};
