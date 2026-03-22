import type { Metadata } from "next";
import Link from "next/link";
import SiteFooter from "@/components/SiteFooter";

export const metadata: Metadata = {
  title: "For Subcontractors",
  description: "How BuildBid helps subcontractors quote more jobs by starting from draft quantities and reviewable line items.",
};

const subPoints = [
  "Start from extracted quantities and draft line items instead of rebuilding every quote manually.",
  "Review scope flags, exclusions, and pricing assumptions before you send your number.",
  "Adjust markup and package the estimate into a cleaner customer-facing output.",
  "Handle more inbound bid opportunities without treating each package like a cold start.",
];

export default function SubcontractorsPage() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-50">
      <main className="mx-auto max-w-5xl px-6 py-16">
        <section className="rounded-[2rem] border border-white/5 bg-slate-900/70 p-8 shadow-xl sm:p-10">
          <p className="text-sm font-bold uppercase tracking-[0.24em] text-blue-400">For subcontractors</p>
          <h1 className="mt-4 max-w-3xl text-4xl font-bold tracking-tight text-white sm:text-5xl">
            Quote more work without rebuilding every estimate from scratch.
          </h1>
          <p className="mt-5 max-w-3xl leading-8 text-slate-300">
            BuildBid can help trade contractors move faster from incoming documents to a reviewed quote package, especially when the bottleneck is repetitive first-pass takeoff and estimate setup.
          </p>

          <div className="mt-8 flex flex-wrap gap-4">
            <Link href="/upload" className="rounded-xl bg-blue-600 px-6 py-3 font-bold text-white hover:bg-blue-700">
              Upload bid documents
            </Link>
            <Link href="/demo" className="rounded-xl border border-white/10 bg-white/5 px-6 py-3 font-bold text-white hover:bg-white/10">
              View product demo
            </Link>
          </div>
        </section>

        <section className="mt-10 grid gap-6 lg:grid-cols-[1.1fr_0.9fr]">
          <div className="rounded-3xl border border-white/5 bg-slate-900/70 p-8 shadow-xl">
            <h2 className="text-2xl font-semibold text-white">Where it helps most</h2>
            <ul className="mt-5 space-y-4 text-slate-300">
              {subPoints.map((point) => (
                <li key={point} className="flex gap-3 leading-7">
                  <span className="mt-2 h-2 w-2 rounded-full bg-blue-400" />
                  <span>{point}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="rounded-3xl border border-white/5 bg-slate-900/70 p-8 shadow-xl">
            <h2 className="text-2xl font-semibold text-white">Best-fit buyer</h2>
            <div className="mt-5 space-y-4 text-sm leading-7 text-slate-300">
              <p>
                BuildBid is strongest for trade teams that want to reduce repetitive estimating prep, not eliminate estimator review.
              </p>
              <p>
                If your process depends heavily on exclusions, alternates, or customer-specific markup presentation, the value is in getting to the draft faster and refining from there.
              </p>
              <p>
                The security, privacy, and FAQ pages are available up front so owners and office teams can evaluate fit without a back-and-forth scavenger hunt.
              </p>
            </div>
          </div>
        </section>
      </main>
      <SiteFooter />
    </div>
  );
}
