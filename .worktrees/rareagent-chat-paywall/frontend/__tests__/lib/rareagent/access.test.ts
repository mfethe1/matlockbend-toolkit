import { getRareAgentAccessState, hasActiveRareAgentSubscription } from '@/lib/rareagent/access';
import type { Subscription } from '@/lib/api';

const baseSubscription: Subscription = {
  id: 'sub_123',
  plan_id: 'pro',
  plan_name: 'Pro',
  status: 'active',
  current_period_start: '2026-03-01T00:00:00.000Z',
  current_period_end: '2026-04-01T00:00:00.000Z',
  cancel_at_period_end: false,
};

describe('rareAgent access helpers', () => {
  it('treats active and trialing subscriptions as entitled', () => {
    expect(hasActiveRareAgentSubscription(baseSubscription)).toBe(true);
    expect(
      hasActiveRareAgentSubscription({ ...baseSubscription, status: 'trialing' })
    ).toBe(true);
  });

  it('does not treat canceled or missing subscriptions as entitled', () => {
    expect(
      hasActiveRareAgentSubscription({ ...baseSubscription, status: 'canceled' })
    ).toBe(false);
    expect(hasActiveRareAgentSubscription(null)).toBe(false);
  });

  it('denies anonymous users by default', () => {
    expect(
      getRareAgentAccessState({ sessionStatus: 'unauthenticated', subscription: null })
    ).toBe('anonymous');
  });

  it('denies authenticated users without an active subscription', () => {
    expect(
      getRareAgentAccessState({
        sessionStatus: 'authenticated',
        subscription: { ...baseSubscription, status: 'past_due' },
      })
    ).toBe('authenticated-no-subscription');
  });

  it('allows authenticated users with an active subscription', () => {
    expect(
      getRareAgentAccessState({
        sessionStatus: 'authenticated',
        subscription: baseSubscription,
      })
    ).toBe('allowed');
  });
});
