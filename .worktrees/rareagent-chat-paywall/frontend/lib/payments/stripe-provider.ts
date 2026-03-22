/**
 * @fileoverview Stripe Payment Provider
 *
 * Implementation of PaymentProvider interface using Stripe.
 * This abstraction allows swapping payment providers without
 * changing consuming code.
 *
 * @module lib/payments/stripe-provider
 */

import { loadStripe, Stripe } from '@stripe/stripe-js';
import type {
  PaymentProvider,
  CheckoutConfig,
  CheckoutSession,
  PortalSession,
} from './types';
import { billingApi } from '../api';

/**
 * Stripe payment provider implementation
 *
 * @example
 * const provider = new StripePaymentProvider();
 * await provider.initialize();
 *
 * const session = await provider.createCheckoutSession({
 *   priceId: 'price_team_monthly',
 *   successUrl: '/billing?success=true',
 *   cancelUrl: '/billing?canceled=true',
 * });
 *
 * await provider.redirectToCheckout(session.sessionId);
 */
export class StripePaymentProvider implements PaymentProvider {
  readonly name = 'stripe';
  private stripe: Stripe | null = null;
  private stripePromise: Promise<Stripe | null> | null = null;

  /**
   * Check if Stripe is properly configured
   */
  isConfigured(): boolean {
    return !!process.env.NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY;
  }

  /**
   * Initialize Stripe SDK
   */
  async initialize(): Promise<void> {
    if (!this.isConfigured()) {
      console.warn(
        '[StripePaymentProvider] Missing NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY. ' +
        'Payment features will be disabled.'
      );
      return;
    }

    if (!this.stripePromise) {
      this.stripePromise = loadStripe(
        process.env.NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY!
      );
    }

    this.stripe = await this.stripePromise;
  }

  /**
   * Get initialized Stripe instance
   * @throws Error if Stripe failed to initialize
   */
  private async getStripe(): Promise<Stripe> {
    if (!this.stripe) {
      await this.initialize();
    }

    if (!this.stripe) {
      throw new Error(
        'Stripe failed to initialize. Check your publishable key configuration.'
      );
    }

    return this.stripe;
  }

  /**
   * Create a checkout session via the backend API
   */
  async createCheckoutSession(config: CheckoutConfig): Promise<CheckoutSession> {
    const response = await billingApi.createCheckoutSession(
      config.priceId,
      config.successUrl,
      config.cancelUrl
    );

    return {
      sessionId: response.sessionId,
      url: response.url,
    };
  }

  /**
   * Redirect user to Stripe Checkout
   */
  async redirectToCheckout(sessionId: string): Promise<void> {
    const stripe = await this.getStripe();
    const { error } = await stripe.redirectToCheckout({ sessionId });

    if (error) {
      throw new Error(error.message || 'Failed to redirect to checkout');
    }
  }

  /**
   * Create a billing portal session via the backend API
   */
  async createPortalSession(): Promise<PortalSession> {
    const response = await billingApi.createPortalSession();
    return { url: response.url };
  }
}

/**
 * Singleton instance for convenience
 *
 * @deprecated Use dependency injection or createPaymentProvider() instead
 * for better testability.
 */
export const stripeProvider = new StripePaymentProvider();
