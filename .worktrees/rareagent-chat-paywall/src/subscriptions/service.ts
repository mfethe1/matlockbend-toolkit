import Stripe from 'stripe';

function requireEnv(name: string): string {
  const val = process.env[name];
  if (!val) {
    // Fail fast with a clear message instead of silently initializing Stripe with an empty key.
    throw new Error(`[Subscriptions] Missing required environment variable: ${name}`);
  }
  return val;
}

let _stripe: Stripe | null = null;
function getStripe(): Stripe {
  if (_stripe) return _stripe;
  _stripe = new Stripe(requireEnv('STRIPE_SECRET_KEY'), {
    apiVersion: '2023-10-16', // Use a recent API version
  });
  return _stripe;
}

// Database interfaces (Mocking the DB layer as explicit ORM wasn't provided)
export interface Subscription {
  id: string;
  stripeSubscriptionId: string;
  userId: string;
  planId: string;
  status: 'active' | 'canceled' | 'past_due' | 'trialing';
  currentPeriodEnd: Date;
}

export interface ISubscriptionRepository {
  findById(id: string): Promise<Subscription | null>;
  findByStripeId(stripeId: string): Promise<Subscription | null>;
  updateStatus(id: string, status: Subscription['status']): Promise<void>;
  updatePlan(id: string, planId: string): Promise<void>;
}

// In-memory mock repository for demonstration if no real DB is injected
class MockSubscriptionRepository implements ISubscriptionRepository {
  private subscriptions: Map<string, Subscription> = new Map();

  async findById(id: string): Promise<Subscription | null> {
    return this.subscriptions.get(id) || null;
  }

  async findByStripeId(stripeId: string): Promise<Subscription | null> {
    for (const sub of this.subscriptions.values()) {
      if (sub.stripeSubscriptionId === stripeId) return sub;
    }
    return null;
  }

  async updateStatus(id: string, status: Subscription['status']): Promise<void> {
    const sub = this.subscriptions.get(id);
    if (sub) {
      sub.status = status;
      this.subscriptions.set(id, sub);
    }
  }

  async updatePlan(id: string, planId: string): Promise<void> {
    const sub = this.subscriptions.get(id);
    if (sub) {
      sub.planId = planId;
      this.subscriptions.set(id, sub);
    }
  }
  
  // Helper for tests
  save(sub: Subscription) {
    this.subscriptions.set(sub.id, sub);
  }
}

export const subscriptionRepo = new MockSubscriptionRepository();

/**
 * Service to handle subscription management logic
 */
export class SubscriptionService {
  constructor(private repo: ISubscriptionRepository = subscriptionRepo) {}

  /**
   * Cancel a subscription immediately
   * Updates Stripe and the local database
   */
  async cancelSubscription(subscriptionId: string): Promise<Subscription> {
    const subscription = await this.repo.findById(subscriptionId);
    if (!subscription) {
      throw new Error('Subscription not found');
    }

    try {
      // 1. Cancel in Stripe
      // We use delete() (api v < 2024) or cancel() depending on SDK version. 
      // Assuming 'cancel' for immediate cancellation.
      const stripeSub = await getStripe().subscriptions.cancel(subscription.stripeSubscriptionId);

      // 2. Update Database
      if (stripeSub.status === 'canceled') {
        await this.repo.updateStatus(subscriptionId, 'canceled');
        subscription.status = 'canceled';
      }

      return subscription;
    } catch (error: any) {
      console.error('Failed to cancel subscription:', error);
      throw new Error(`Cancellation failed: ${error.message}`);
    }
  }

  /**
   * Upgrade (or downgrade) a subscription to a new plan
   * Handles proration automatically via Stripe
   */
  async upgradeSubscription(subscriptionId: string, newPriceId: string, newPlanId: string): Promise<Subscription> {
    const subscription = await this.repo.findById(subscriptionId);
    if (!subscription) {
      throw new Error('Subscription not found');
    }

    try {
      // 1. Retrieve current subscription from Stripe to get items
      const currentStripeSub = await getStripe().subscriptions.retrieve(subscription.stripeSubscriptionId);
      const itemId = currentStripeSub.items.data[0].id;

      // 2. Update Subscription in Stripe
      // Proration is 'create_prorations' (default) or 'always_invoice'.
      // For immediate upgrades with payment, 'always_invoice' is often preferred to charge immediately.
      const updatedStripeSub = await getStripe().subscriptions.update(subscription.stripeSubscriptionId, {
        items: [{
          id: itemId,
          price: newPriceId,
        }],
        proration_behavior: 'always_invoice', // Charge for upgrade immediately
      });

      // 3. Update Database
      await this.repo.updatePlan(subscriptionId, newPlanId);
      // Status might remain active, but let's sync it just in case
      await this.repo.updateStatus(subscriptionId, updatedStripeSub.status as Subscription['status']);
      
      subscription.planId = newPlanId;
      subscription.status = updatedStripeSub.status as Subscription['status'];

      return subscription;
    } catch (error: any) {
      console.error('Failed to upgrade subscription:', error);
      throw new Error(`Upgrade failed: ${error.message}`);
    }
  }
}

export const subscriptionService = new SubscriptionService();
