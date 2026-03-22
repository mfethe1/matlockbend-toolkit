import type { Metadata } from "next";
import Link from "next/link";
import SiteFooter from "@/components/SiteFooter";

export const metadata: Metadata = {
  title: "For General Contractors",
  description: "How BuildBid helps general contractors move faster from incoming bid package to reviewable estimate and customer-ready output.",
};

const gcPoints = [
  "Upload plan sets, specs, addenda, and supporting files in one estimating flow.",
  "Generate a draft estimate your precon team can review before numbers go out.",
  "Spot scope contradictions and low-confidence items earlier in the process.",
  "Move toward customer-facing exports and proposal views without rebuilding the estimate package manually.",
];

export default function GeneralContractorsPage() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-50">
      <main className="mx-auto max-w-5xl px-6 py-16">
        <section className="rounded-[2rem] border border-white/5 bg-slate-900/70 p-8 shadow-xl sm:p-10">
          <p className="text-sm font-bold uppercase tracking-[0.24em] text-blue-400">For general contractors</p>
          <h1 className="mt-4 max-w-3xl text-4xl font-bold tracking-tight text-white sm:text-5xl">
            Shorten the gap between bid package intake and a reviewed first-pass estimate.
          </h1>
          <p className="mt-5 max-w-3xl leading-8 text-slate-300">
            BuildBid is a fit for GC and preconstruction teams that want less manual re-entry, faster early reviews, and cleaner handoffs from internal draft to customer-facing output.
          </p>

          <div className="mt-8 flex flex-wrap gap-4">
            <Link href="/upload" className="rounded-xl bg-blue-600 px-6 py-3 font-bold text-white hover:bg-blue-700">
              Start an estimate
            </Link>
            <Link href="/demo-enterprise" className="rounded-xl border border-white/10 bg-white/5 px-6 py-3 font-bold text-white hover:bg-white/10">
              View enterprise demo
            </Link>
          </div>
        </section>

        <section className="mt-10 grid gap-6 lg:grid-cols-[1.1fr_0.9fr]">
          <div className="rounded-3xl border border-white/5 bg-slate-900/70 p-8 shadow-xl">
            <h2 className="text-2xl font-semibold text-white">Where it helps most</h2>
            <ul className="mt-5 space-y-4 text-slate-300">
              {gcPoints.map((point) => (
                <li key={point} className="flex gap-3 leading-7">
                  <span className="mt-2 h-2 w-2 rounded-full bg-blue-400" />
                  <span>{point}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="rounded-3xl border border-white/5 bg-slate-900/70 p-8 shadow-xl">
            <h2 className="text-2xl font-semibold text-white">What to expect</h2>
            <div className="mt-5 space-y-4 text-sm leading-7 text-slate-300">
              <p>
                BuildBid should reduce blank-sheet work. It should not replace your estimator, PM, or trade review process.
              </p>
              <p>
                The strongest fit is for teams that want a faster draft plus a clearer review trail, not teams expecting zero-touch bid submission.
              </p>
              <p>
                If owner-facing trust matters, the legal and security pages are available directly on the site so procurement questions do not get stuck behind a vague footer.
              </p>
            </div>
          </div>
        </section>
      </main>
      <SiteFooter />
    </div>
  );
}
