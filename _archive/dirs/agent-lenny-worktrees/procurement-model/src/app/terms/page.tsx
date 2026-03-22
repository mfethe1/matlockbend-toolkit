import type { Metadata } from "next";
import Link from "next/link";
import SiteFooter from "@/components/SiteFooter";

export const metadata: Metadata = {
  title: "Terms of Use",
  description: "Terms of use for BuildBid, including acceptable use, user responsibilities, and product limitations.",
};

const terms = [
  {
    title: "Use at your own professional judgment",
    body:
      "BuildBid generates draft estimating outputs. You remain responsible for reviewing quantities, pricing, exclusions, contract scope, specifications, and all final submissions.",
  },
  {
    title: "No guarantee of bid accuracy or project outcome",
    body:
      "BuildBid does not guarantee that an estimate is complete, accurate, code-compliant, or suitable for submission without human review. Construction pricing and scope remain dynamic and job-specific.",
  },
  {
    title: "Acceptable use",
    body:
      "Do not upload content you do not have the right to use, attempt to disrupt the service, reverse engineer protected systems, or use the platform for unlawful activity.",
  },
  {
    title: "Customer responsibility for exports and shared links",
    body:
      "If you export estimates, share proposal links, or send customer-facing materials, you are responsible for confirming the contents are appropriate for the recipient and current revision state.",
  },
  {
    title: "Third-party services",
    body:
      "BuildBid relies on external infrastructure providers and may integrate with additional systems. Availability and performance can depend in part on those services.",
  },
  {
    title: "Beta and evolving features",
    body:
      "Some product areas may still be beta, pilot, or under active development. Features may change, move, or be removed as the system matures.",
  },
];

export default function TermsPage() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-50">
      <main className="mx-auto max-w-4xl px-6 py-16">
        <div className="rounded-3xl border border-white/5 bg-slate-900/70 p-8 shadow-xl sm:p-10">
          <p className="text-sm font-bold uppercase tracking-[0.24em] text-blue-400">Terms</p>
          <h1 className="mt-4 text-4xl font-bold tracking-tight text-white">BuildBid terms of use</h1>
          <p className="mt-4 max-w-3xl leading-7 text-slate-300">
            These terms are written to make the operating boundary clear: BuildBid can accelerate estimating work, but it does not replace estimator accountability or contract review.
          </p>

          <div className="mt-10 space-y-6">
            {terms.map((term) => (
              <section key={term.title} className="rounded-2xl border border-white/5 bg-white/[0.03] p-6">
                <h2 className="text-2xl font-semibold text-white">{term.title}</h2>
                <p className="mt-3 leading-7 text-slate-300">{term.body}</p>
              </section>
            ))}
          </div>

          <div className="mt-10 rounded-2xl border border-red-500/20 bg-red-500/10 p-5 text-sm leading-7 text-red-100">
            Do not treat BuildBid output as stamped engineering, binding pricing from trade partners, legal interpretation of contract language, or a substitute for the final estimator sign-off your process requires.
          </div>

          <div className="mt-8 flex flex-wrap gap-5 text-sm font-semibold">
            <Link href="/privacy" className="text-blue-400 hover:text-blue-300">
              Read privacy policy →
            </Link>
            <Link href="/faq" className="text-blue-400 hover:text-blue-300">
              Read FAQ →
            </Link>
          </div>
        </div>
      </main>
      <SiteFooter />
    </div>
  );
}
