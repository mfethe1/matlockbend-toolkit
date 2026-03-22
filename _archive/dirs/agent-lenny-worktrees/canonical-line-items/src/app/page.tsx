"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import SiteFooter from "@/components/SiteFooter";
import VoiceEstimator from "@/components/VoiceEstimator";

const outcomes = [
  {
    title: "Start from a draft instead of a blank sheet",
    body: "Upload plan sets, specs, photos, or DWGs and generate a first-pass estimate your team can review and refine.",
  },
  {
    title: "Catch conflicts before bid day",
    body: "Surface spec contradictions, scope gaps, and review flags while the job is still being priced.",
  },
  {
    title: "Share cleaner proposals faster",
    body: "Move from internal estimate to customer-facing exports and share links without rebuilding the package manually.",
  },
];

const proofPoints = [
  "PDF, DWG, DXF, image, and multi-file upload support",
  "Contractor and customer share views for the same estimate",
  "CSV/PDF export flows and draft proposal generation",
  "QuickBooks, Outlook, and Procore connector groundwork in product",
];

const audiences = [
  {
    eyebrow: "For general contractors",
    title: "Tighten preconstruction handoffs",
    body: "Use BuildBid to turn incoming bid packages into reviewable drafts, package trade scope, and share polished owner-facing outputs faster.",
    href: "/for-general-contractors",
    cta: "See the GC workflow",
  },
  {
    eyebrow: "For subcontractors",
    title: "Quote more work without rebuilding every bid from scratch",
    body: "Start from extracted quantities and line items, then adjust pricing, exclusions, and markup before you send your number.",
    href: "/for-subcontractors",
    cta: "See the subcontractor workflow",
  },
];

const steps = [
  {
    step: "01",
    title: "Upload the bid package",
    body: "Bring in plans, specs, addenda, photos, or CAD files from the jobs you are pricing.",
  },
  {
    step: "02",
    title: "Review the draft estimate",
    body: "Check extracted quantities, line items, confidence signals, and flagged conflicts before anything goes out.",
  },
  {
    step: "03",
    title: "Share, export, and move the bid forward",
    body: "Send a customer-ready view, export supporting files, or continue refining the estimate inside your workflow.",
  },
];

const faqs = [
  {
    question: "Is BuildBid fully autonomous?",
    answer:
      "No. BuildBid is best used as a review-first estimating assistant. It generates a draft quickly, but a contractor or estimator should verify quantities, scope, exclusions, and pricing before submitting a bid.",
  },
  {
    question: "What can I upload?",
    answer:
      "The current product supports PDFs, DWG/DXF files, and common image formats, including multi-file uploads for plan sets and supporting documents.",
  },
  {
    question: "Who is it built for?",
    answer:
      "BuildBid is aimed at general contractors, subcontractors, and preconstruction teams that want to speed up first-pass estimating and produce cleaner bid packages.",
  },
  {
    question: "How do you handle documents and customer data?",
    answer:
      "BuildBid stores files and estimate records so the product can process uploads, maintain account history, and support exports or sharing. The privacy and security pages explain the current handling model in plain language.",
  },
];

export default function LandingPage() {
  const router = useRouter();
  const [demoLoading, setDemoLoading] = useState(false);

  async function handleTryDemo() {
    setDemoLoading(true);
    try {
      const response = await fetch("/api/demo", {
        method: "POST",
      });

      if (!response.ok) {
        throw new Error("Failed to create demo");
      }

      const data = await response.json();
      router.push(`/estimate/${data.estimateId}`);
    } catch (error) {
      console.error("Demo error:", error);
      alert("Failed to create demo estimate. Please try again.");
      setDemoLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-50 selection:bg-blue-500/30">
      <div className="pointer-events-none fixed inset-0 bg-[url('https://grainy-gradients.vercel.app/noise.svg')] opacity-20" />
      <div className="pointer-events-none fixed left-1/2 top-0 h-[500px] w-full -translate-x-1/2 rounded-full bg-blue-600/10 blur-[120px]" />

      <section className="relative overflow-hidden pt-20">
        <div className="mx-auto grid max-w-7xl gap-14 px-6 pb-20 pt-10 lg:grid-cols-[1.1fr_0.9fr] lg:items-center">
          <div className="relative z-10">
            <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-emerald-500/20 bg-emerald-500/10 px-3 py-1 text-xs font-bold uppercase tracking-[0.24em] text-emerald-300">
              Review-first estimating workflow
            </div>
            <h1 className="max-w-4xl text-5xl font-bold leading-tight tracking-tight sm:text-6xl lg:text-7xl">
              Turn plan packages into <span className="text-blue-500">review-ready estimates</span> faster.
            </h1>
            <p className="mt-6 max-w-2xl text-lg leading-8 text-slate-300 sm:text-xl">
              BuildBid helps construction teams upload plans, generate draft line items, flag scope issues, and move toward a cleaner bid package without starting from zero.
            </p>

            <div className="mt-8 flex flex-wrap gap-4">
              <Link
                href="/upload"
                className="rounded-xl bg-blue-600 px-7 py-4 text-base font-bold text-white shadow-[0_0_30px_rgba(37,99,235,0.3)] transition-all hover:scale-[1.02] hover:bg-blue-700"
              >
                Start an estimate
              </Link>
              <button
                onClick={handleTryDemo}
                disabled={demoLoading}
                className="rounded-xl border border-slate-700 bg-slate-900 px-7 py-4 text-base font-bold text-white transition-all hover:bg-slate-800 disabled:opacity-50"
              >
                {demoLoading ? "Loading demo…" : "Open interactive demo"}
              </button>
              <Link
                href="/for-general-contractors"
                className="rounded-xl border border-transparent px-3 py-4 text-base font-semibold text-slate-300 transition-colors hover:text-white"
              >
                See who it is for →
              </Link>
            </div>

            <div className="mt-8 grid gap-3 text-sm text-slate-300 sm:grid-cols-2">
              {proofPoints.map((item) => (
                <div key={item} className="flex items-start gap-3 rounded-2xl border border-white/5 bg-white/[0.03] px-4 py-4">
                  <span className="mt-0.5 text-blue-400">✓</span>
                  <span>{item}</span>
                </div>
              ))}
            </div>

            <div className="mt-8 max-w-md rounded-3xl border border-white/5 bg-slate-900/70 p-5 shadow-2xl backdrop-blur">
              <p className="mb-3 text-xs font-bold uppercase tracking-[0.24em] text-slate-500">Voice-to-estimate beta</p>
              <VoiceEstimator />
            </div>
          </div>

          <div className="relative">
            <div className="absolute -inset-1 rounded-3xl bg-gradient-to-r from-blue-600 to-indigo-600 opacity-20 blur" />
            <div className="relative overflow-hidden rounded-3xl border border-white/10 bg-slate-900/90 p-6 shadow-2xl">
              <div className="flex items-center justify-between border-b border-white/5 pb-4">
                <div>
                  <p className="text-xs font-bold uppercase tracking-[0.24em] text-slate-500">Estimate workflow snapshot</p>
                  <h2 className="mt-2 text-2xl font-semibold text-white">From upload to shareable draft</h2>
                </div>
                <span className="rounded-full border border-amber-500/20 bg-amber-500/10 px-3 py-1 text-xs font-semibold text-amber-300">
                  Human review recommended
                </span>
              </div>

              <div className="mt-6 space-y-4">
                {[
                  ["Input", "Plans, specs, photos, addenda, DWG/DXF"],
                  ["Draft output", "Line items, quantities, markup-ready estimate"],
                  ["Checks", "Conflict flags, confidence signals, scope review"],
                  ["Next action", "Export, share, revise, or package the bid"],
                ].map(([label, value]) => (
                  <div key={label} className="rounded-2xl border border-white/5 bg-white/[0.03] p-4">
                    <p className="text-xs font-bold uppercase tracking-[0.2em] text-slate-500">{label}</p>
                    <p className="mt-2 text-base text-slate-100">{value}</p>
                  </div>
                ))}
              </div>

              <div className="mt-6 grid gap-4 sm:grid-cols-3">
                <div className="rounded-2xl border border-white/5 bg-slate-950/70 p-4">
                  <p className="text-xs font-bold uppercase tracking-[0.2em] text-slate-500">Upload support</p>
                  <p className="mt-2 text-2xl font-bold text-white">25 files</p>
                  <p className="mt-1 text-sm text-slate-400">per estimate flow</p>
                </div>
                <div className="rounded-2xl border border-white/5 bg-slate-950/70 p-4">
                  <p className="text-xs font-bold uppercase tracking-[0.2em] text-slate-500">Share modes</p>
                  <p className="mt-2 text-2xl font-bold text-white">2 views</p>
                  <p className="mt-1 text-sm text-slate-400">contractor + customer</p>
                </div>
                <div className="rounded-2xl border border-white/5 bg-slate-950/70 p-4">
                  <p className="text-xs font-bold uppercase tracking-[0.2em] text-slate-500">Exports</p>
                  <p className="mt-2 text-2xl font-bold text-white">CSV / PDF</p>
                  <p className="mt-1 text-sm text-slate-400">built into the workflow</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="border-y border-white/5 bg-white/[0.03] py-16">
        <div className="mx-auto max-w-7xl px-6">
          <div className="max-w-2xl">
            <p className="text-sm font-bold uppercase tracking-[0.24em] text-blue-400">Why teams look at BuildBid</p>
            <h2 className="mt-4 text-3xl font-bold tracking-tight text-white sm:text-4xl">
              Faster estimating is only useful if the draft is easier to trust and easier to review.
            </h2>
          </div>

          <div className="mt-10 grid gap-6 md:grid-cols-3">
            {outcomes.map((item) => (
              <div key={item.title} className="rounded-3xl border border-white/5 bg-slate-900/70 p-6 shadow-xl">
                <h3 className="text-xl font-semibold text-white">{item.title}</h3>
                <p className="mt-3 leading-7 text-slate-300">{item.body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="py-20">
        <div className="mx-auto max-w-7xl px-6">
          <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
            <div className="max-w-2xl">
              <p className="text-sm font-bold uppercase tracking-[0.24em] text-blue-400">Built for distinct workflows</p>
              <h2 className="mt-3 text-3xl font-bold tracking-tight text-white sm:text-4xl">
                Different teams need different reasons to care.
              </h2>
            </div>
            <Link href="/faq" className="text-sm font-semibold text-slate-300 transition-colors hover:text-white">
              Read common questions →
            </Link>
          </div>

          <div className="mt-10 grid gap-6 lg:grid-cols-2">
            {audiences.map((item) => (
              <div key={item.href} className="rounded-3xl border border-white/5 bg-slate-900/70 p-8 shadow-xl">
                <p className="text-xs font-bold uppercase tracking-[0.24em] text-slate-500">{item.eyebrow}</p>
                <h3 className="mt-3 text-2xl font-semibold text-white">{item.title}</h3>
                <p className="mt-4 leading-7 text-slate-300">{item.body}</p>
                <Link href={item.href} className="mt-6 inline-flex text-base font-semibold text-blue-400 transition-colors hover:text-blue-300">
                  {item.cta} →
                </Link>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="border-y border-white/5 bg-slate-900/60 py-20">
        <div className="mx-auto max-w-7xl px-6">
          <div className="max-w-2xl">
            <p className="text-sm font-bold uppercase tracking-[0.24em] text-blue-400">How it works</p>
            <h2 className="mt-3 text-3xl font-bold tracking-tight text-white sm:text-4xl">
              A simple path from incoming documents to a bid package your team can stand behind.
            </h2>
          </div>

          <div className="mt-10 grid gap-6 lg:grid-cols-3">
            {steps.map((item) => (
              <div key={item.step} className="rounded-3xl border border-white/5 bg-slate-950/80 p-6">
                <p className="text-sm font-bold text-blue-400">{item.step}</p>
                <h3 className="mt-4 text-2xl font-semibold text-white">{item.title}</h3>
                <p className="mt-3 leading-7 text-slate-300">{item.body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="py-20">
        <div className="mx-auto grid max-w-7xl gap-10 px-6 lg:grid-cols-[0.95fr_1.05fr]">
          <div className="rounded-3xl border border-white/5 bg-slate-900/70 p-8 shadow-xl">
            <p className="text-sm font-bold uppercase tracking-[0.24em] text-blue-400">Trust and transparency</p>
            <h2 className="mt-3 text-3xl font-bold tracking-tight text-white">Say less. Document more.</h2>
            <p className="mt-4 leading-7 text-slate-300">
              The fastest way to lose trust in estimating software is to overclaim. BuildBid should be treated as a drafting and review tool, not a replacement for estimator judgment.
            </p>
            <div className="mt-6 grid gap-4">
              {[
                ["Security", "See the current product controls, account model, and operational limitations."],
                ["Privacy", "Read what data is collected, why it is used, and where manual review still applies."],
                ["Terms", "Review the usage terms, acceptable use, and responsibility boundaries."],
              ].map(([label, body]) => (
                <div key={label} className="rounded-2xl border border-white/5 bg-white/[0.03] p-4">
                  <p className="font-semibold text-white">{label}</p>
                  <p className="mt-1 text-sm leading-6 text-slate-400">{body}</p>
                </div>
              ))}
            </div>
            <div className="mt-6 flex flex-wrap gap-4">
              <Link href="/security" className="text-sm font-semibold text-blue-400 hover:text-blue-300">
                Read security details →
              </Link>
              <Link href="/privacy" className="text-sm font-semibold text-blue-400 hover:text-blue-300">
                Read privacy details →
              </Link>
            </div>
          </div>

          <div className="rounded-3xl border border-white/5 bg-slate-900/70 p-8 shadow-xl">
            <div className="flex items-center justify-between gap-4">
              <div>
                <p className="text-sm font-bold uppercase tracking-[0.24em] text-blue-400">FAQ</p>
                <h2 className="mt-3 text-3xl font-bold tracking-tight text-white">Common questions before you commit time</h2>
              </div>
              <Link href="/faq" className="hidden text-sm font-semibold text-slate-300 hover:text-white sm:block">
                Full FAQ →
              </Link>
            </div>

            <div className="mt-8 space-y-4">
              {faqs.map((item) => (
                <details key={item.question} className="group rounded-2xl border border-white/5 bg-white/[0.03] p-5 open:bg-white/[0.05]">
                  <summary className="cursor-pointer list-none text-base font-semibold text-white">
                    <span className="flex items-center justify-between gap-4">
                      {item.question}
                      <span className="text-slate-500 transition group-open:rotate-45">+</span>
                    </span>
                  </summary>
                  <p className="mt-4 leading-7 text-slate-300">{item.answer}</p>
                </details>
              ))}
            </div>
          </div>
        </div>
      </section>

      <section className="pb-20">
        <div className="mx-auto max-w-6xl px-6">
          <div className="rounded-[2rem] border border-blue-500/20 bg-gradient-to-br from-blue-600/15 via-slate-900 to-slate-900 p-8 shadow-2xl sm:p-12">
            <p className="text-sm font-bold uppercase tracking-[0.24em] text-blue-300">Ready to test the workflow?</p>
            <h2 className="mt-4 max-w-3xl text-3xl font-bold tracking-tight text-white sm:text-4xl">
              Start with a real upload, or open the demo first if you want to see the review flow before bringing your own files.
            </h2>
            <p className="mt-4 max-w-2xl leading-7 text-slate-300">
              Primary CTA: start an estimate. Secondary CTA: inspect the demo. Trust pages are one click away if legal or IT needs the details first.
            </p>
            <div className="mt-8 flex flex-wrap gap-4">
              <Link
                href="/upload"
                className="rounded-xl bg-blue-600 px-7 py-4 text-base font-bold text-white transition-colors hover:bg-blue-700"
              >
                Upload documents
              </Link>
              <button
                onClick={handleTryDemo}
                disabled={demoLoading}
                className="rounded-xl border border-white/10 bg-white/5 px-7 py-4 text-base font-bold text-white transition-colors hover:bg-white/10 disabled:opacity-50"
              >
                {demoLoading ? "Opening demo…" : "View demo estimate"}
              </button>
              <Link href="/security" className="rounded-xl px-2 py-4 text-base font-semibold text-slate-300 hover:text-white">
                Review security →
              </Link>
            </div>
          </div>
        </div>
      </section>

      <SiteFooter />
    </div>
  );
}
