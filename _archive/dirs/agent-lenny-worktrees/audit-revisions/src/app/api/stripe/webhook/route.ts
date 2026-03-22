import { NextRequest, NextResponse } from "next/server";
import { stripe } from "@/lib/stripe";
import { adminDb } from "@/lib/db";
import Stripe from "stripe";

export async function POST(request: NextRequest) {
  const body = await request.text();
  const sig = request.headers.get("stripe-signature")!;

  let event: Stripe.Event;

  try {
    event = stripe.webhooks.constructEvent(
      body,
      sig,
      process.env.STRIPE_WEBHOOK_SECRET!
    );
  } catch (err: unknown) {
    const message = err instanceof Error ? err.message : "Unknown error";
    console.error("[Stripe Webhook] Signature verification failed:", message);
    return NextResponse.json({ error: "Invalid signature" }, { status: 400 });
  }

  try {
    switch (event.type) {
      // ─── One-time credit pack purchase ───
      case "checkout.session.completed": {
        const session = event.data.object as Stripe.Checkout.Session;

        // Only handle one-time payments here (subscriptions handled below)
        if (session.mode === "subscription") {
          // Subscription activation — set user tier and refill credits
          const userId = session.metadata?.userId;
          const tierId = session.metadata?.tierId;
          const credits = parseInt(session.metadata?.credits || "0", 10);
          const subscriptionId =
            typeof session.subscription === "string"
              ? session.subscription
              : session.subscription?.id;

          if (userId && tierId && credits > 0) {
            await adminDb.rpc("refill_subscription_credits", {
              p_user_id: userId,
              p_tier: tierId,
              p_stripe_event_id: event.id,
            });

            // Store subscription details on profile
            await adminDb
              .from("profiles")
              .update({
                subscription_status: "active",
                subscription_tier: tierId,
                stripe_subscription_id: subscriptionId || null,
                stripe_customer_id: typeof session.customer === "string" ? session.customer : session.customer?.id || null,
                updated_at: new Date().toISOString(),
              })
              .eq("id", userId);

            console.log(
              `[Stripe Webhook] Subscription activated: ${tierId} for user ${userId} (${credits} credits)`
            );
          }
          break;
        }

        // One-time credit pack purchase
        const userId = session.metadata?.userId;
        const credits = parseInt(session.metadata?.credits || "0", 10);

        if (userId && credits > 0) {
          try {
            const { data, error } = await adminDb.rpc(
              "increment_user_credits",
              {
                p_user_id: userId,
                p_credits: credits,
                p_event_id: event.id,
                p_event_type: event.type,
              }
            );

            if (error) {
              throw new Error(`RPC error: ${error.message}`);
            }

            if (data?.status === "already_processed") {
              console.log(
                `[Stripe Webhook] Event ${event.id} already processed. Skipping.`
              );
            } else if (data?.status === "success") {
              console.log(
                `[Stripe Webhook] Added ${credits} credits to user ${userId} (new balance: ${data.new_balance})`
              );
            } else {
              console.error(
                `[Stripe Webhook] Unexpected RPC status:`,
                data
              );
            }
          } catch (dbErr) {
            console.error("[Stripe Webhook] DB error:", dbErr);
          }
        }
        break;
      }

      // ─── Subscription renewed (monthly auto-charge) ───
      case "invoice.paid": {
        const invoice = event.data.object as Stripe.Invoice;
        const invoiceSubscription = (invoice as unknown as Record<string, unknown>).subscription as string | { id: string } | null;

        // Only handle subscription invoices (not the initial one — that's checkout.session.completed)
        if (
          invoice.billing_reason === "subscription_cycle" &&
          invoiceSubscription
        ) {
          const subscriptionId =
            typeof invoiceSubscription === "string"
              ? invoiceSubscription
              : invoiceSubscription.id;

          // Look up user by subscription ID
          const { data: profile } = await adminDb
            .from("profiles")
            .select("id, subscription_tier")
            .eq("stripe_subscription_id", subscriptionId)
            .single();

          if (profile) {
            await adminDb.rpc("refill_subscription_credits", {
              p_user_id: profile.id,
              p_tier: profile.subscription_tier,
              p_stripe_event_id: event.id,
            });

            console.log(
              `[Stripe Webhook] Subscription renewed: refilled credits for user ${profile.id} (${profile.subscription_tier})`
            );
          }
        }
        break;
      }

      // ─── Subscription canceled ───
      case "customer.subscription.deleted": {
        const subscription = event.data.object as Stripe.Subscription;
        const userId = subscription.metadata?.userId;

        if (userId) {
          await adminDb
            .from("profiles")
            .update({
              subscription_status: "canceled",
              subscription_tier: "free",
              monthly_credit_limit: 3,
              stripe_subscription_id: null,
              updated_at: new Date().toISOString(),
            })
            .eq("id", userId);

          // Log cancelation
          await adminDb.from("subscription_events").insert({
            user_id: userId,
            event_type: "canceled",
            stripe_event_id: event.id,
            tier: "free",
            metadata: { reason: "subscription_deleted" },
          });

          console.log(
            `[Stripe Webhook] Subscription canceled for user ${userId}`
          );
        }
        break;
      }

      // ─── Payment failed (subscription at risk) ───
      case "invoice.payment_failed": {
        const invoice = event.data.object as Stripe.Invoice;
        const failedInvoiceSub = (invoice as unknown as Record<string, unknown>).subscription as string | { id: string } | null;
        const subscriptionId =
          typeof failedInvoiceSub === "string"
            ? failedInvoiceSub
            : failedInvoiceSub?.id;

        if (subscriptionId) {
          const { data: profile } = await adminDb
            .from("profiles")
            .select("id")
            .eq("stripe_subscription_id", subscriptionId)
            .single();

          if (profile) {
            await adminDb
              .from("profiles")
              .update({
                subscription_status: "past_due",
                updated_at: new Date().toISOString(),
              })
              .eq("id", profile.id);

            console.log(
              `[Stripe Webhook] Payment failed for user ${profile.id} — marked past_due`
            );
          }
        }
        break;
      }

      default:
        // Unhandled event type — that's fine
        break;
    }
  } catch (handlerErr) {
    console.error(
      `[Stripe Webhook] Error handling ${event.type}:`,
      handlerErr
    );
    // Don't return error — Stripe will retry
  }

  return NextResponse.json({ received: true });
}
