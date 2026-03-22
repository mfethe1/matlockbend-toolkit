import Stripe from "stripe";

// Lazy-init to avoid crashing the build when STRIPE_SECRET_KEY is not yet set
let _stripe: Stripe | null = null;

export function getStripe(): Stripe {
  if (!_stripe) {
    const key = process.env.STRIPE_SECRET_KEY;
    if (!key || key.includes("placeholder")) {
      throw new Error("STRIPE_SECRET_KEY is not configured. Set it in your environment variables.");
    }
    _stripe = new Stripe(key, { apiVersion: "2026-01-28.clover" });
  }
  return _stripe;
}

// Keep backward compat — but lazy
export const stripe = new Proxy({} as Stripe, {
  get(_, prop) {
    return (getStripe() as any)[prop];
  },
});

// ─── One-time credit packs (top-ups / overage) ───
export const CREDIT_PACKS = [
  {
    id: "pack-5",
    name: "5 Estimates",
    credits: 5,
    priceInCents: 5900,
    description: "5 estimates — quick top-up.",
  },
  {
    id: "pack-20",
    name: "20 Estimates",
    credits: 20,
    priceInCents: 19900,
    description: "20 estimates — best for active bidding.",
    popular: true,
  },
  {
    id: "pack-50",
    name: "50 Estimates",
    credits: 50,
    priceInCents: 44900,
    description: "50 estimates — volume discount.",
  },
] as const;

export type CreditPack = (typeof CREDIT_PACKS)[number];

// ─── Monthly subscription tiers ───
// First-month 30% discount applied via Stripe coupon (LAUNCH30)
export const FIRST_MONTH_DISCOUNT_PERCENT = 30;

export const SUBSCRIPTION_TIERS = [
  {
    id: "free",
    name: "Free",
    credits: 1,
    priceInCents: 0,
    description: "Try BuildBid with 1 free estimate.",
    features: [
      "1 AI estimate",
      "Blueprint analysis",
      "Cost breakdown",
    ],
  },
  {
    id: "starter",
    name: "Starter",
    credits: 15,
    priceInCents: 14900,
    description: "For solo contractors.",
    features: [
      "15 estimates/month",
      "Blueprint analysis",
      "3D model generation",
      "Cost breakdown & export",
      "Email support",
    ],
  },
  {
    id: "pro",
    name: "Pro",
    credits: 50,
    priceInCents: 34900,
    description: "For active general contractors.",
    popular: true,
    features: [
      "50 estimates/month",
      "Everything in Starter",
      "Spec conflict detection",
      "QuickBooks integration",
      "Priority support",
    ],
  },
  {
    id: "enterprise",
    name: "Enterprise",
    credits: 200,
    priceInCents: 79900,
    description: "Volume pricing for large firms.",
    features: [
      "200 estimates/month",
      "Everything in Pro",
      "API access",
      "Team seats (up to 10)",
      "Custom markup templates",
      "Dedicated account manager",
    ],
  },
] as const;

export type SubscriptionTier = (typeof SUBSCRIPTION_TIERS)[number];
