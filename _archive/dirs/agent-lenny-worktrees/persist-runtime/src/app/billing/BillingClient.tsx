"use client";

import { Suspense, useEffect, useState } from "react";
import { supabase } from "@/lib/supabase";
import { useRouter, useSearchParams } from "next/navigation";

const FIRST_MONTH_DISCOUNT = 30; // 30% off first month

const SUBSCRIPTION_TIERS = [
  {
    id: "free",
    name: "Free",
    credits: 1,
    price: 0,
    description: "Try BuildBid with 1 free estimate.",
    features: ["1 AI estimate", "Blueprint analysis", "Cost breakdown"],
  },
  {
    id: "starter",
    name: "Starter",
    credits: 15,
    price: 149,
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
    price: 349,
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
    price: 799,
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
];

const CREDIT_PACKS = [
  { id: "pack-5", name: "5 Estimates", credits: 5, price: 59 },
  { id: "pack-20", name: "20 Estimates", credits: 20, price: 199 },
  { id: "pack-50", name: "50 Estimates", credits: 50, price: 449 },
];

function BillingPageInner() {
  const [loading, setLoading] = useState<string | null>(null);
   
  const [user, setUser] = useState<any>(null);
  const [credits, setCredits] = useState<number | null>(null);
  const [currentTier, setCurrentTier] = useState<string>("free");
  const [subscriptionStatus, setSubscriptionStatus] = useState<string>("inactive");
  const router = useRouter();
  const searchParams = useSearchParams();
  const success = searchParams.get("success");
  const subscribed = searchParams.get("subscribed");
  const outOfCredits = searchParams.get("out_of_credits");
  const newCredits = searchParams.get("credits");
  const newTier = searchParams.get("tier");

  useEffect(() => {
    supabase.auth.getSession().then(({ data: { session } }) => {
      if (!session) {
        router.push("/login");
        return;
      }
      setUser(session?.user ?? null);
      supabase
        .from("profiles")
        .select("credits, subscription_tier, subscription_status")
        .eq("id", session.user.id)
        .single()
        .then(({ data }) => {
          if (data) {
            setCredits(data.credits);
            setCurrentTier(data.subscription_tier || "free");
            setSubscriptionStatus(data.subscription_status || "inactive");
          }
        });
    });
  }, [router]);

  const handleSubscribe = async (tierId: string) => {
    setLoading(tierId);
    try {
      const {
        data: { session },
      } = await supabase.auth.getSession();
      if (!session) {
        router.push("/login");
        return;
      }

      const res = await fetch("/api/stripe/subscribe", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${session.access_token}`,
        },
        body: JSON.stringify({ tierId }),
      });

      const data = await res.json();
      if (data.url) {
        window.location.href = data.url;
      } else {
        alert(data.error || "Subscription checkout failed");
      }
    } catch {
      alert("Something went wrong. Please try again.");
    } finally {
      setLoading(null);
    }
  };

  const handleBuyPack = async (packId: string) => {
    setLoading(packId);
    try {
      const {
        data: { session },
      } = await supabase.auth.getSession();
      if (!session) {
        router.push("/login");
        return;
      }

      const res = await fetch("/api/stripe/checkout", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${session.access_token}`,
        },
        body: JSON.stringify({ packId }),
      });

      const data = await res.json();
      if (data.url) {
        window.location.href = data.url;
      } else {
        alert(data.error || "Checkout failed");
      }
    } catch {
      alert("Something went wrong. Please try again.");
    } finally {
      setLoading(null);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-white selection:bg-blue-500/30 pb-20">
      <div className="absolute top-0 left-1/2 -translate-x-1/2 w-full h-[500px] bg-blue-600/5 blur-[120px] rounded-full pointer-events-none"></div>

      <div className="max-w-6xl mx-auto px-6 py-20 relative z-10">
        {/* Out of Credits Banner */}
        {outOfCredits && (
          <div className="mb-10 p-6 bg-amber-500/10 border border-amber-500/20 rounded-2xl text-center">
            <p className="text-amber-400 font-bold text-lg mb-2">
              ⚠️ You&apos;ve used all your estimation credits
            </p>
            <p className="text-slate-400 text-sm">
              Subscribe to a plan or buy a credit pack below to continue generating estimates.
            </p>
          </div>
        )}

        {/* Success Banners */}
        {success && (
          <div className="mb-10 p-6 bg-green-500/10 border border-green-500/20 rounded-2xl text-center">
            <p className="text-green-400 font-bold text-lg">
              ✅ Payment successful! {newCredits} credits added to your account.
            </p>
          </div>
        )}
        {subscribed && (
          <div className="mb-10 p-6 bg-green-500/10 border border-green-500/20 rounded-2xl text-center">
            <p className="text-green-400 font-bold text-lg">
              ✅ Subscription activated! You&apos;re now on the{" "}
              {newTier === "enterprise" ? "Enterprise" : "Pro"} plan.
            </p>
          </div>
        )}

        {/* Credit Balance */}
        <div className="text-center mb-6">
          {credits !== null && (
            <div className="inline-flex items-center gap-3 px-5 py-2.5 bg-blue-500/10 border border-blue-500/20 rounded-full mb-4">
              <span className="text-[10px] font-bold text-blue-400 uppercase tracking-widest">
                Current Balance
              </span>
              <span className="text-2xl font-black text-white">{credits}</span>
              <span className="text-xs text-blue-400 font-bold">credits</span>
            </div>
          )}
          {currentTier !== "free" && subscriptionStatus === "active" && (
            <div className="block mb-4">
              <span className="inline-flex items-center gap-2 px-4 py-1.5 bg-green-500/10 border border-green-500/20 rounded-full">
                <span className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></span>
                <span className="text-xs font-bold text-green-400 uppercase tracking-widest">
                  {currentTier} Plan Active
                </span>
              </span>
            </div>
          )}
          {subscriptionStatus === "past_due" && (
            <div className="block mb-4">
              <span className="inline-flex items-center gap-2 px-4 py-1.5 bg-red-500/10 border border-red-500/20 rounded-full">
                <span className="w-2 h-2 bg-red-500 rounded-full animate-pulse"></span>
                <span className="text-xs font-bold text-red-400 uppercase tracking-widest">
                  Payment Past Due
                </span>
              </span>
            </div>
          )}
        </div>

        {/* ─── Subscription Plans ─── */}
        <div className="mb-20">
          <h1 className="text-4xl font-bold tracking-tight text-center mb-3">
            Choose Your Plan
          </h1>
          <div className="text-center mb-4">
            <span className="inline-flex items-center gap-2 px-4 py-2 bg-amber-500/10 border border-amber-500/20 rounded-full">
              <span className="text-amber-400 font-black text-sm">🚀 LAUNCH SPECIAL — {FIRST_MONTH_DISCOUNT}% OFF YOUR FIRST MONTH</span>
            </span>
          </div>
          <p className="text-slate-400 text-center max-w-xl mx-auto text-lg leading-relaxed italic mb-12">
            Monthly plans that auto-refill your credits. Cancel anytime.
          </p>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {SUBSCRIPTION_TIERS.map((tier) => {
              const isCurrent = currentTier === tier.id && subscriptionStatus === "active";
              const isUpgrade =
                tier.id !== "free" &&
                !isCurrent &&
                (currentTier === "free" || (currentTier === "pro" && tier.id === "enterprise"));

              return (
                <div
                  key={tier.id}
                  className={`relative bg-slate-900 border ${
                    tier.popular
                      ? "border-blue-500 shadow-[0_0_40px_rgba(37,99,235,0.15)]"
                      : isCurrent
                      ? "border-green-500/50"
                      : "border-white/5"
                  } p-8 rounded-3xl flex flex-col`}
                >
                  {tier.popular && !isCurrent && (
                    <div className="absolute -top-4 left-1/2 -translate-x-1/2 bg-blue-600 text-white text-[10px] font-black uppercase tracking-[0.2em] px-4 py-1.5 rounded-full shadow-lg">
                      Most Popular
                    </div>
                  )}
                  {isCurrent && (
                    <div className="absolute -top-4 left-1/2 -translate-x-1/2 bg-green-600 text-white text-[10px] font-black uppercase tracking-[0.2em] px-4 py-1.5 rounded-full shadow-lg">
                      Current Plan
                    </div>
                  )}

                  <div className="mb-6">
                    <h3 className="text-xl font-bold text-white mb-2">{tier.name}</h3>
                    <p className="text-slate-500 text-sm leading-relaxed">{tier.description}</p>
                  </div>

                  <div className="mb-6">
                    {tier.price > 0 ? (
                      <>
                        <div className="flex items-baseline gap-2">
                          <span className="text-lg text-slate-600 line-through font-bold">
                            ${tier.price}
                          </span>
                          <span className="text-4xl font-black tracking-tighter text-green-400">
                            ${Math.round(tier.price * (1 - FIRST_MONTH_DISCOUNT / 100))}
                          </span>
                          <span className="text-slate-500 text-sm font-bold">/first mo</span>
                        </div>
                        <p className="text-xs text-slate-500 mt-1">
                          Then ${tier.price}/mo after first month
                        </p>
                      </>
                    ) : (
                      <div className="flex items-baseline gap-1">
                        <span className="text-4xl font-black tracking-tighter">Free</span>
                      </div>
                    )}
                    <div className="mt-3 flex items-center gap-2">
                      <div className="w-5 h-5 bg-blue-500/20 border border-blue-500/30 rounded flex items-center justify-center">
                        <div className="w-1.5 h-1.5 bg-blue-500 rounded-full"></div>
                      </div>
                      <span className="text-blue-400 font-bold">
                        {tier.credits} Estimate{tier.credits > 1 ? "s" : ""}{tier.price > 0 ? "/month" : ""}
                      </span>
                    </div>
                    {tier.price > 0 && (
                      <p className="text-xs text-slate-600 mt-2 font-mono">
                        ${(tier.price / tier.credits).toFixed(2)}/estimate
                      </p>
                    )}
                  </div>

                  {/* Features */}
                  <ul className="space-y-3 mb-8 flex-1">
                    {tier.features.map((feature) => (
                      <li key={feature} className="flex items-start gap-2.5 text-sm text-slate-400">
                        <svg
                          className="w-4 h-4 text-blue-500 mt-0.5 flex-shrink-0"
                          fill="none"
                          viewBox="0 0 24 24"
                          stroke="currentColor"
                          strokeWidth={2.5}
                        >
                          <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                        </svg>
                        {feature}
                      </li>
                    ))}
                  </ul>

                  {tier.id === "free" ? (
                    <div className="mt-auto w-full py-4 rounded-xl font-bold text-sm text-center bg-white/5 text-slate-500">
                      {isCurrent ? "Current Plan" : "Default"}
                    </div>
                  ) : (
                    <button
                      onClick={() => handleSubscribe(tier.id)}
                      disabled={loading !== null || isCurrent}
                      className={`mt-auto w-full py-4 rounded-xl font-bold text-sm transition-all disabled:opacity-50 ${
                        isCurrent
                          ? "bg-green-500/10 text-green-400 cursor-default"
                          : tier.popular
                          ? "bg-blue-600 hover:bg-blue-700 text-white shadow-lg"
                          : "bg-white/5 hover:bg-white/10 text-slate-300"
                      }`}
                    >
                      {isCurrent
                        ? "✓ Active"
                        : loading === tier.id
                        ? "Redirecting to Stripe..."
                        : isUpgrade
                        ? `Upgrade to ${tier.name}`
                        : `Subscribe to ${tier.name}`}
                    </button>
                  )}
                </div>
              );
            })}
          </div>
        </div>

        {/* ─── One-time Credit Packs ─── */}
        <div>
          <h2 className="text-2xl font-bold tracking-tight text-center mb-3">
            Need More? Buy Credit Packs
          </h2>
          <p className="text-slate-400 text-center max-w-md mx-auto text-sm mb-8">
            One-time purchases. Credits never expire and stack on top of your subscription.
          </p>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 max-w-3xl mx-auto">
            {CREDIT_PACKS.map((pack) => (
              <div
                key={pack.id}
                className="bg-slate-900/50 border border-white/5 p-6 rounded-2xl flex flex-col items-center text-center"
              >
                <h3 className="text-lg font-bold text-white mb-1">{pack.name}</h3>
                <p className="text-2xl font-black mb-1">${pack.price}</p>
                <p className="text-xs text-slate-500 mb-4 font-mono">
                  ${(pack.price / pack.credits).toFixed(2)}/estimate
                </p>
                <button
                  onClick={() => handleBuyPack(pack.id)}
                  disabled={loading !== null}
                  className="w-full py-3 rounded-xl font-bold text-sm bg-white/5 hover:bg-white/10 text-slate-300 transition-all disabled:opacity-50"
                >
                  {loading === pack.id ? "Redirecting..." : "Buy Now"}
                </button>
              </div>
            ))}
          </div>
        </div>

        {/* Enterprise contact */}
        <div className="mt-16 p-8 bg-blue-600/[0.03] border border-blue-500/10 rounded-3xl text-center">
          <h4 className="text-xs font-bold text-blue-500 uppercase tracking-[0.3em] mb-4">
            Enterprise Tiers
          </h4>
          <p className="text-slate-400 text-sm mb-6">
            Need 1,000+ estimates per month? Talk to our team.
          </p>
          <button className="text-white font-bold hover:text-blue-400 transition-colors">
            Contact Sales →
          </button>
        </div>
      </div>
    </div>
  );
}

export default function BillingPage() {
  return (
    <Suspense
      fallback={
        <div className="flex items-center justify-center min-h-screen">Loading...</div>
      }
    >
      <BillingPageInner />
    </Suspense>
  );
}
