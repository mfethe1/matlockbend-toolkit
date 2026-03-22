import type { Metadata } from "next";
import Link from "next/link";
import SiteFooter from "@/components/SiteFooter";

export const metadata: Metadata = {
  title: "FAQ",
  description: "Frequently asked questions about BuildBid, including workflows, document support, reviews, and team fit.",
};

const faqs = [
  {
    question: "What does BuildBid actually do?",
    answer:
      "BuildBid turns uploaded project documents into a draft estimating workflow: extracted inputs, line items, review signals, and outputs you can refine, export, or share.",
  },
  {
    question: "Can I send a bid without checking the estimate?",
    answer:
      "You should not. BuildBid is intended to accelerate first-pass work and review, not remove estimator accountability.",
  },
  {
    question: "What file types are supported?",
    answer:
      "The current upload flow accepts PDFs, DWG/DXF files, and common image formats, including multi-file submissions for plan sets.",
  },
  {
    question: "Is this better for GCs or subcontractors?",
    answer:
      "Both can use it, but the value is different. GCs benefit from faster package review and cleaner proposal output. Subs benefit from starting with draft quantities and line items instead of rebuilding every quote from scratch.",
  },
  {
    question: "Does BuildBid include customer-facing output?",
    answer:
      "Yes. The product includes share and export flows that support contractor-facing and customer-facing views of an estimate.",
  },
  {
    question: "What if my legal or IT team needs more detail?",
    answer:
      "Start with the privacy, security, and terms pages on the site. If your team needs more than that, ask for the current operating details directly rather than relying on assumptions from marketing copy.",
  },
];

export default function FaqPage() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-50">
      <main className="mx-auto max-w-4xl px-6 py-16">
        <div className="rounded-3xl border border-white/5 bg-slate-900/70 p-8 shadow-xl sm:p-10">
          <p className="text-sm font-bold uppercase tracking-[0.24em] text-blue-400">FAQ</p>
          <h1 className="mt-4 text-4xl font-bold tracking-tight text-white">Questions buyers usually ask first</h1>
          <p className="mt-4 max-w-3xl leading-7 text-slate-300">
            Short answers, no marketing theater. If something is still unclear after this page, the right next step is to inspect the demo or run a real upload.
          </p>

          <div className="mt-10 space-y-4">
            {faqs.map((item) => (
              <details key={item.question} className="group rounded-2xl border border-white/5 bg-white/[0.03] p-5 open:bg-white/[0.05]">
                <summary className="cursor-pointer list-none text-lg font-semibold text-white">
                  <span className="flex items-center justify-between gap-4">
                    {item.question}
                    <span className="text-slate-500 transition group-open:rotate-45">+</span>
                  </span>
                </summary>
                <p className="mt-4 leading-7 text-slate-300">{item.answer}</p>
              </details>
            ))}
          </div>

          <div className="mt-10 flex flex-wrap gap-5 text-sm font-semibold">
            <Link href="/upload" className="text-blue-400 hover:text-blue-300">
              Start an estimate →
            </Link>
            <Link href="/for-general-contractors" className="text-blue-400 hover:text-blue-300">
              See GC workflow →
            </Link>
            <Link href="/for-subcontractors" className="text-blue-400 hover:text-blue-300">
              See subcontractor workflow →
            </Link>
          </div>
        </div>
      </main>
      <SiteFooter />
    </div>
  );
}
