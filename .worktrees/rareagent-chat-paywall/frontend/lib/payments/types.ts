/**
 * @fileoverview Payment Provider Types
 *
 * Abstract interfaces for payment processing that allow swapping
 * payment providers (e.g., Stripe, PayPal, Paddle) without changing
 * consuming code.
 *
 * @module lib/payments/types
 */

/**
 * Checkout session configuration
 */
export interface CheckoutConfig {
  /** Price ID or product identifier */
  priceId: string;
  /** URL to redirect on successful payment */
  successUrl: string;
  /** URL to redirect on cancelled payment */
  cancelUrl: string;
  /** Optional customer email for prefilling */
  customerEmail?: string;
  /** Optional metadata to attach to the session */
  metadata?: Record<string, string>;
}

/**
 * Result of creating a checkout session
 */
export interface CheckoutSession {
  /** Unique session identifier */
  sessionId: string;
  /** URL to redirect the user to for payment */
  url: string;
}

/**
 * Billing portal session result
 */
export interface PortalSession {
  /** URL to the billing portal */
  url: string;
}

/**
 * Payment provider interface
 *
 * Implementations should handle all payment-related operations
 * while abstracting away provider-specific details.
 *
 * @example
 * // Current implementation uses Stripe
 * const provider = new StripePaymentProvider();
 *
 * // Future: Could be swapped for another provider
 * const provider = new PaddlePaymentProvider();
 *
 * // Usage remains the same
 * const session = await provider.createCheckoutSession(config);
 * await provider.redirectToCheckout(session.sessionId);
 */
export interface PaymentProvider {
  /** Provider name for logging and debugging */
  readonly name: string;

  /**
   * Initialize the payment provider
   * Called once on app startup
   */
  initialize(): Promise<void>;

  /**
   * Create a checkout session for payment
   */
  createCheckoutSession(config: CheckoutConfig): Promise<CheckoutSession>;

  /**
   * Redirect user to checkout
   */
  redirectToCheckout(sessionId: string): Promise<void>;

  /**
   * Create a billing portal session for subscription management
   */
  createPortalSession(): Promise<PortalSession>;

  /**
   * Check if the provider is properly configured
   */
  isConfigured(): boolean;
}

/**
 * Payment provider factory type
 */
export type PaymentProviderFactory = () => PaymentProvider;

/**
 * Price formatting options
 */
export interface PriceFormatOptions {
  /** Currency code (default: 'usd') */
  currency?: string;
  /** Billing interval for display */
  interval?: 'month' | 'year';
  /** Whether amount is in cents (default: true for Stripe compatibility) */
  amountInCents?: boolean;
}
