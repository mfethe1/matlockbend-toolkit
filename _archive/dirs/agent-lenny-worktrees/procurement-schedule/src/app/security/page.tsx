import type { Metadata } from "next";
import Link from "next/link";
import SiteFooter from "@/components/SiteFooter";

export const metadata: Metadata = {
  title: "Security",
  description: "Current BuildBid security overview, including account controls, infrastructure touchpoints, and product limitations.",
};

const controls = [
  {
    title: "Account access",
    items: [
      "BuildBid uses authenticated user sessions for signed-in product access.",
      "Estimate and billing features are tied to account state rather than anonymous public editing.",
    ],
  },
  {
    title: "Uploads and storage",
    items: [
      "Uploaded project files are processed through application APIs and cloud storage flows used by the product.",
      "Large-file flows may use signed upload URLs so files can be transferred directly to storage without routing the entire file through a normal request body.",
    ],
  },
  {
    title: "Payments",
    items: [
      "Billing and checkout flows are handled through Stripe.",
      "BuildBid does not present itself as a direct card vault and should not be described that way.",
    ],
  },
  {
    title: "Operational reality",
    items: [
      "BuildBid is an actively evolving product. Security controls should be discussed in terms of current implementation, not aspirational certifications.",
      "If your procurement team needs formal attestations, request the current evidence directly instead of assuming enterprise controls that are not explicitly documented.",
    ],
  },
];

export default function SecurityPage() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-50">
      <main className="mx-auto max-w-4xl px-6 py-16">
        <div className="rounded-3xl border border-white/5 bg-slate-900/70 p-8 shadow-xl sm:p-10">
          <p className="text-sm font-bold uppercase tracking-[0.24em] text-blue-400">Security</p>
          <h1 className="mt-4 text-4xl font-bold tracking-tight text-white">BuildBid security overview</h1>
          <p className="mt-4 max-w-3xl leading-7 text-slate-300">
            This page is intentionally conservative. It describes current product patterns we can support from the codebase and operating model, without pretending the product has controls that are not yet documented.
          </p>

          <div className="mt-10 space-y-6">
            {controls.map((section) => (
              <section key={section.title} className="rounded-2xl border border-white/5 bg-white/[0.03] p-6">
                <h2 className="text-2xl font-semibold text-white">{section.title}</h2>
                <ul className="mt-4 space-y-3 text-slate-300">
                  {section.items.map((item) => (
                    <li key={item} className="flex gap-3 leading-7">
                      <span className="mt-2 h-2 w-2 rounded-full bg-emerald-400" />
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
              </section>
            ))}
          </div>

          <div className="mt-10 grid gap-4 md:grid-cols-2">
            <div className="rounded-2xl border border-amber-500/20 bg-amber-500/10 p-5">
              <p className="text-lg font-semibold text-white">What this page does not claim</p>
              <p className="mt-2 text-sm leading-7 text-amber-100">
                No SOC 2 claim, no ISO claim, no blanket statement about every enterprise requirement being covered. If you need those, request the current state explicitly.
              </p>
            </div>
            <div className="rounded-2xl border border-white/5 bg-white/[0.03] p-5">
              <p className="text-lg font-semibold text-white">Best-fit usage</p>
              <p className="mt-2 text-sm leading-7 text-slate-300">
                BuildBid is best positioned for teams that want faster estimating workflows now and are comfortable validating product fit, controls, and operational boundaries directly.
              </p>
            </div>
          </div>

          <div className="mt-8 flex flex-wrap gap-5 text-sm font-semibold">
            <Link href="/privacy" className="text-blue-400 hover:text-blue-300">
              Read privacy policy →
            </Link>
            <Link href="/terms" className="text-blue-400 hover:text-blue-300">
              Read terms of use →
            </Link>
          </div>
        </div>
      </main>
      <SiteFooter />
    </div>
  );
}
