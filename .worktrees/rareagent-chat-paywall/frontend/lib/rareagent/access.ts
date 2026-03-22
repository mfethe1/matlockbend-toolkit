import type { Subscription } from '@/lib/api';
import { rareAgentConfig } from './config';

export type RareAgentAccessState =
  | 'disabled'
  | 'loading'
  | 'anonymous'
  | 'authenticated-no-subscription'
  | 'allowed';

export interface RareAgentAccessInput {
  sessionStatus: 'loading' | 'authenticated' | 'unauthenticated';
  subscription?: Subscription | null;
}

export function hasActiveRareAgentSubscription(subscription?: Subscription | null): boolean {
  if (!subscription) return false;
  return subscription.status === 'active' || subscription.status === 'trialing';
}

export function getRareAgentAccessState({
  sessionStatus,
  subscription,
}: RareAgentAccessInput): RareAgentAccessState {
  if (!rareAgentConfig.chatEnabled) return 'disabled';
  if (sessionStatus === 'loading') return 'loading';

  if (rareAgentConfig.requireAuth && sessionStatus !== 'authenticated') {
    return 'anonymous';
  }

  if (rareAgentConfig.requireSubscription && !hasActiveRareAgentSubscription(subscription)) {
    return 'authenticated-no-subscription';
  }

  return 'allowed';
}
