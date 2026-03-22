import { NextRequest, NextResponse } from "next/server";
import { stripe, SUBSCRIPTION_TIERS, FIRST_MONTH_DISCOUNT_PERCENT } from "@/lib/stripe";
import { createClient } from "@supabase/supabase-js";
import { adminDb } from "@/lib/db";

// Lazy-create a Stripe coupon for the launch discount
let _couponId: string | null = null;
async function getOrCreateLaunchCoupon(): Promise<string> {
  if (_couponId) return _couponId;

  const couponName = `LAUNCH${FIRST_MONTH_DISCOUNT_PERCENT}`;
  // Check if coupon already exists
  try {
    const existing = await stripe.coupons.retrieve(couponName);
    _couponId = existing.id;
    return _couponId;
  } catch {
    // Doesn't exist — create it
  }

  const coupon = await stripe.coupons.create({
    id: couponName,
    percent_off: FIRST_MONTH_DISCOUNT_PERCENT,
    duration: "once", // Only applies to first invoice
    name: `Launch Special — ${FIRST_MONTH_DISCOUNT_PERCENT}% Off First Month`,
  });
  _couponId = coupon.id;
  return _couponId;
}

export async function POST(request: NextRequest) {
  try {
    const supabase = createClient(
      process.env.NEXT_PUBLIC_SUPABASE_URL!,
      process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!
    );

    const authHeader = request.headers.get("Authorization");
    const token = authHeader?.split(" ")[1];
    if (!token) {
      return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
    }

    const {
      data: { user },
      error: authError,
    } = await supabase.auth.getUser(token);
    if (authError || !user) {
      return NextResponse.json({ error: "Invalid session" }, { status: 401 });
    }

    const { tierId } = await request.json();
    const tier = SUBSCRIPTION_TIERS.find((t) => t.id === tierId);
    if (!tier || tier.id === "free") {
      return NextResponse.json({ error: "Invalid tier" }, { status: 400 });
    }

    const appUrl = process.env.NEXT_PUBLIC_APP_URL || "https://buildbid.app";

    // Check if user already has a Stripe customer ID
    let stripeCustomerId: string | undefined;
    if (adminDb) {
      const { data: profile } = await adminDb
        .from("profiles")
        .select("stripe_customer_id")
        .eq("id", user.id)
        .single();
      stripeCustomerId = profile?.stripe_customer_id || undefined;
    }

    // Create or reuse Stripe customer
    if (!stripeCustomerId) {
      const customer = await stripe.customers.create({
        email: user.email,
        metadata: { userId: user.id },
      });
      stripeCustomerId = customer.id;

      // Save customer ID to profile
      if (adminDb) {
        await adminDb
          .from("profiles")
          .update({ stripe_customer_id: stripeCustomerId })
          .eq("id", user.id);
      }
    }

    // Get or create launch discount coupon
    const couponId = await getOrCreateLaunchCoupon();

    const session = await stripe.checkout.sessions.create({
      customer: stripeCustomerId,
      payment_method_types: ["card"],
      line_items: [
        {
          price_data: {
            currency: "usd",
            product_data: {
              name: `BuildBid ${tier.name}`,
              description: `${tier.credits} estimates per month`,
            },
            unit_amount: tier.priceInCents,
            recurring: { interval: "month" },
          },
          quantity: 1,
        },
      ],
      mode: "subscription",
      discounts: [{ coupon: couponId }],
      success_url: `${appUrl}/billing?subscribed=true&tier=${tier.id}`,
      cancel_url: `${appUrl}/billing?canceled=true`,
      metadata: {
        userId: user.id,
        tierId: tier.id,
        credits: tier.credits.toString(),
      },
      subscription_data: {
        metadata: {
          userId: user.id,
          tierId: tier.id,
          credits: tier.credits.toString(),
        },
      },
    });

    return NextResponse.json({ url: session.url });
  } catch (error: unknown) {
    const message = error instanceof Error ? error.message : "Subscription checkout failed";
    console.error("[Stripe Subscribe]", error);
    return NextResponse.json({ error: message }, { status: 500 });
  }
}
