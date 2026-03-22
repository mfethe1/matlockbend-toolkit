import { loadStripe, Stripe } from '@stripe/stripe-js';

let stripePromise: Promise<Stripe | null>;

export const getStripe = () => {
  if (!stripePromise) {
    stripePromise = loadStripe(
      process.env.NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY!
    );
  }
  return stripePromise;
};

export const redirectToCheckout = async (sessionId: string) => {
  const stripe = await getStripe();
  if (!stripe) {
    throw new Error('Stripe failed to initialize');
  }

  const { error } = await stripe.redirectToCheckout({ sessionId });
  if (error) {
    throw error;
  }
};

export const formatPrice = (
  amount: number,
  currency = 'usd',
  interval?: 'month' | 'year'
): string => {
  const formatted = new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: currency.toUpperCase(),
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(amount / 100);

  if (interval) {
    return `${formatted}/${interval === 'month' ? 'mo' : 'yr'}`;
  }
  return formatted;
};

export const calculateSavings = (monthly: number, yearly: number): number => {
  const monthlyTotal = monthly * 12;
  return Math.round(((monthlyTotal - yearly) / monthlyTotal) * 100);
};
