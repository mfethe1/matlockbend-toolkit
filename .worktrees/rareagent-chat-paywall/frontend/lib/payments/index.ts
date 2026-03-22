/**
 * @fileoverview Payment Module Exports
 *
 * @module lib/payments
 */

export * from './types';
export { StripePaymentProvider, stripeProvider } from './stripe-provider';

// Re-export legacy functions for backwards compatibility
// TODO: Remove in v2.0 - use PaymentProvider interface instead
export { getStripe, redirectToCheckout, formatPrice, calculateSavings } from '../stripe';
