"use client";

import Image from "next/image";
import Link from "next/link";
import { useState, useEffect, useRef } from "react";

/* ─────────────────── tiny animation hook ─────────────────── */
function useInView(threshold = 0.15) {
  const ref = useRef<HTMLDivElement>(null);
  const [visible, setVisible] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const obs = new IntersectionObserver(
      ([e]) => { if (e.isIntersecting) setVisible(true); },
      { threshold }
    );
    obs.observe(el);
    return () => obs.disconnect();
  }, [threshold]);
  return { ref, visible };
}

function FadeIn({ children, className = "", delay = 0 }: { children: React.ReactNode; className?: string; delay?: number }) {
  const { ref, visible } = useInView();
  return (
    <div
      ref={ref}
      className={`transition-all duration-700 ${visible ? "opacity-100 translate-y-0" : "opacity-0 translate-y-8"} ${className}`}
      style={{ transitionDelay: `${delay}ms` }}
    >
      {children}
    </div>
  );
}

/* ─────────────────── Agent Card ─────────────────── */
function AgentCard({ icon, title, desc, delay }: { icon: string; title: string; desc: string; delay: number }) {
  return (
    <FadeIn delay={delay}>
      <div className="relative group">
        <div className="absolute -inset-0.5 bg-gradient-to-r from-blue-600 to-indigo-600 rounded-2xl blur opacity-0 group-hover:opacity-20 transition duration-500" />
        <div className="relative bg-slate-900/80 backdrop-blur border border-white/5 rounded-2xl p-8 h-full">
          <div className="w-14 h-14 bg-blue-600/15 border border-blue-500/20 rounded-xl flex items-center justify-center text-2xl mb-5">
            {icon}
          </div>
          <h3 className="text-lg font-bold mb-3">{title}</h3>
          <p className="text-slate-400 text-sm leading-relaxed">{desc}</p>
        </div>
      </div>
    </FadeIn>
  );
}

/* ─────────────────── Timeline Step ─────────────────── */
function TimelineStep({ num, title, desc, delay }: { num: number; title: string; desc: string; delay: number }) {
  return (
    <FadeIn delay={delay} className="flex gap-6">
      <div className="flex flex-col items-center">
        <div className="w-10 h-10 rounded-full bg-blue-600 text-white flex items-center justify-center font-bold text-sm shrink-0">
          {num}
        </div>
        <div className="w-px flex-1 bg-blue-600/20 mt-2" />
      </div>
      <div className="pb-12">
        <h4 className="font-bold text-lg mb-1">{title}</h4>
        <p className="text-slate-400 text-sm leading-relaxed max-w-md">{desc}</p>
      </div>
    </FadeIn>
  );
}

/* ═══════════════════ PAGE ═══════════════════ */
export default function AboutPage() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-50 selection:bg-blue-500/30 overflow-x-hidden">
      {/* Ambient glow */}
      <div className="fixed inset-0 pointer-events-none">
        <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[900px] h-[500px] bg-blue-600/8 blur-[140px] rounded-full" />
        <div className="absolute bottom-0 right-0 w-[600px] h-[400px] bg-indigo-600/6 blur-[120px] rounded-full" />
      </div>

      {/* ─── Nav ─── */}
      <nav className="relative z-50 border-b border-white/5 bg-slate-950/80 backdrop-blur-xl">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          <Link href="/" className="flex items-center gap-3">
            <Image src="/buildbid-logo.jpg" alt="BuildBid" width={36} height={36} className="rounded-lg" />
            <span className="text-xl font-bold tracking-tight">Build<span className="text-blue-500">Bid</span></span>
          </Link>
          <div className="flex items-center gap-4">
            <Link href="/login" className="text-sm text-slate-400 hover:text-white transition-colors">
              Sign In
            </Link>
            <Link
              href="/upload"
              className="px-5 py-2 bg-blue-600 text-white rounded-lg text-sm font-semibold hover:bg-blue-700 transition-all"
            >
              Get Started
            </Link>
          </div>
        </div>
      </nav>

      {/* ─── Hero ─── */}
      <section className="relative z-10 pt-24 pb-32 px-6">
        <div className="max-w-5xl mx-auto text-center">
          <FadeIn>
            <div className="inline-flex items-center gap-2 px-4 py-1.5 bg-blue-500/10 border border-blue-500/20 rounded-full text-blue-400 text-xs font-bold uppercase tracking-widest mb-8">
              <span className="relative flex h-2 w-2">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-blue-400 opacity-75" />
                <span className="relative inline-flex rounded-full h-2 w-2 bg-blue-500" />
              </span>
              The Future of Pre-Construction
            </div>
          </FadeIn>

          <FadeIn delay={100}>
            <h1 className="text-5xl md:text-7xl font-bold leading-[1.08] tracking-tight mb-8">
              An Intelligent Agent Network<br />
              <span className="text-blue-500">for the Built World</span>
            </h1>
          </FadeIn>

          <FadeIn delay={200}>
            <p className="text-xl md:text-2xl text-slate-400 font-light max-w-3xl mx-auto leading-relaxed mb-12">
              BuildBid is pioneering autonomous pre-construction — a coordinated system of AI agents that transforms
              unstructured plans into verified, bid-ready estimates without manual data entry.
            </p>
          </FadeIn>

          <FadeIn delay={300}>
            <div className="flex flex-wrap justify-center gap-4">
              <Link
                href="/upload"
                className="px-8 py-4 bg-blue-600 text-white rounded-xl font-bold text-lg hover:bg-blue-700 transition-all shadow-[0_0_40px_rgba(37,99,235,0.25)] hover:scale-[1.02]"
              >
                Start an Estimate →
              </Link>
              <Link
                href="/demo"
                className="px-8 py-4 bg-slate-900 border border-slate-700 text-white rounded-xl font-bold text-lg hover:bg-slate-800 transition-all"
              >
                View Live Demo
              </Link>
            </div>
          </FadeIn>
        </div>
      </section>

      {/* ─── The Problem ─── */}
      <section className="relative z-10 py-24 px-6 border-t border-white/5">
        <div className="max-w-5xl mx-auto">
          <FadeIn>
            <p className="text-blue-400 text-xs font-bold uppercase tracking-widest mb-4">The Problem</p>
            <h2 className="text-3xl md:text-4xl font-bold mb-6">
              Pre-construction is still a manual, fragmented process.
            </h2>
            <p className="text-slate-400 text-lg leading-relaxed max-w-3xl mb-12">
              General contractors spend weeks assembling feasibility studies, cross-referencing zoning codes, enforcing
              brand standards, and manually entering line items into spreadsheets. Bids get delayed. Scope gets missed.
              Money gets left on the table.
            </p>
          </FadeIn>

          <div className="grid md:grid-cols-3 gap-6">
            <FadeIn delay={0}>
              <div className="bg-red-500/5 border border-red-500/10 rounded-xl p-6">
                <p className="text-red-400 text-2xl font-bold mb-2">72 hrs+</p>
                <p className="text-slate-400 text-sm">Average time to produce a commercial feasibility report manually</p>
              </div>
            </FadeIn>
            <FadeIn delay={100}>
              <div className="bg-red-500/5 border border-red-500/10 rounded-xl p-6">
                <p className="text-red-400 text-2xl font-bold mb-2">23%</p>
                <p className="text-slate-400 text-sm">Of line items contain scope gaps or cost errors in traditional estimates</p>
              </div>
            </FadeIn>
            <FadeIn delay={200}>
              <div className="bg-red-500/5 border border-red-500/10 rounded-xl p-6">
                <p className="text-red-400 text-2xl font-bold mb-2">$4.2B</p>
                <p className="text-slate-400 text-sm">Annual industry losses from bid inaccuracies and missed scope</p>
              </div>
            </FadeIn>
          </div>
        </div>
      </section>

      {/* ─── The Agent Network ─── */}
      <section className="relative z-10 py-24 px-6 border-t border-white/5">
        <div className="max-w-5xl mx-auto">
          <FadeIn>
            <p className="text-blue-400 text-xs font-bold uppercase tracking-widest mb-4">Our Approach</p>
            <h2 className="text-3xl md:text-4xl font-bold mb-4">
              A coordinated agent network, purpose-built for construction.
            </h2>
            <p className="text-slate-400 text-lg leading-relaxed max-w-3xl mb-16">
              Instead of one monolithic tool, BuildBid deploys specialized AI agents that collaborate in real time —
              each handling a distinct domain of the pre-construction workflow, communicating through structured
              protocols, and validating each other&apos;s work.
            </p>
          </FadeIn>

          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            <AgentCard
              icon="🔍"
              title="Feasibility Agent"
              desc="Automatically verifies zoning compliance, parcel data, and site feasibility from an address and project type. Integrates with GIS and municipal code databases."
              delay={0}
            />
            <AgentCard
              icon="📐"
              title="Extraction Agent"
              desc="Reads unstructured PDFs, blueprints, and spec documents using computer vision. Identifies rooms, dimensions, assemblies, and material specifications."
              delay={100}
            />
            <AgentCard
              icon="💰"
              title="Estimating Agent"
              desc="Maps extracted data to a commercial cost database with 130+ items across 16 CSI MasterFormat divisions. Applies regional multipliers, markups, and contingencies."
              delay={200}
            />
            <AgentCard
              icon="✅"
              title="Validation Agent"
              desc="Runs 7-dimension quality checks: scope gaps, cost anomalies, dependency conflicts, and domain incompatibilities. Catches errors before they reach the bid."
              delay={300}
            />
            <AgentCard
              icon="🏗️"
              title="3D Modeling Agent"
              desc="Extrudes 2D floor plans into interactive 3D models. Generates volumetric earthwork calculations, lot-level cost allocations, and site visualizations."
              delay={400}
            />
            <AgentCard
              icon="📧"
              title="Communications Agent"
              desc="Manages bid package distribution, subcontractor outreach, and project correspondence. Tracks responses and automates follow-ups."
              delay={500}
            />
          </div>
        </div>
      </section>

      {/* ─── How It Works ─── */}
      <section className="relative z-10 py-24 px-6 border-t border-white/5">
        <div className="max-w-3xl mx-auto">
          <FadeIn>
            <p className="text-blue-400 text-xs font-bold uppercase tracking-widest mb-4">How It Works</p>
            <h2 className="text-3xl md:text-4xl font-bold mb-16">From plans to bid-ready in minutes.</h2>
          </FadeIn>

          <TimelineStep
            num={1}
            title="Upload Your Plans"
            desc="Drop in PDFs, blueprints, DWG files, or site plans. Our vision system handles the rest — no manual data entry required."
            delay={0}
          />
          <TimelineStep
            num={2}
            title="Agents Extract & Analyze"
            desc="Specialized agents read the documents simultaneously, extracting rooms, dimensions, materials, and specifications. They cross-validate each other's findings in real time."
            delay={100}
          />
          <TimelineStep
            num={3}
            title="Estimate Generated"
            desc="Line items are mapped to our commercial cost database, partitioned into trade packages by CSI division, and validated for scope completeness."
            delay={200}
          />
          <TimelineStep
            num={4}
            title="Review & Send"
            desc="Review the interactive 3D model, adjust markups, and distribute bid packages directly to subcontractors — all from one platform."
            delay={300}
          />
        </div>
      </section>

      {/* ─── What We're Building Toward ─── */}
      <section className="relative z-10 py-24 px-6 border-t border-white/5 bg-blue-600/3">
        <div className="max-w-5xl mx-auto text-center">
          <FadeIn>
            <p className="text-blue-400 text-xs font-bold uppercase tracking-widest mb-4">The Vision</p>
            <h2 className="text-3xl md:text-4xl font-bold mb-6">
              Making the future of construction, today.
            </h2>
            <p className="text-slate-400 text-lg leading-relaxed max-w-3xl mx-auto mb-16">
              We&apos;re building the communication protocols and coordination framework that will define how intelligent
              agents operate in the building and construction industry. A system where feasibility, compliance,
              estimating, and project delivery work together autonomously — so your team can focus on building.
            </p>
          </FadeIn>

          <div className="grid md:grid-cols-3 gap-8">
            <FadeIn delay={0}>
              <div className="text-center">
                <div className="text-4xl mb-4">🔗</div>
                <h4 className="font-bold mb-2">Agent Interoperability</h4>
                <p className="text-slate-400 text-sm">Standardized protocols for agents to share context, hand off tasks, and resolve conflicts across the entire pre-construction lifecycle.</p>
              </div>
            </FadeIn>
            <FadeIn delay={100}>
              <div className="text-center">
                <div className="text-4xl mb-4">🏢</div>
                <h4 className="font-bold mb-2">Commercial Scale</h4>
                <p className="text-slate-400 text-sm">Expanding from residential into commercial, hospitality, and franchise construction — with brand standard enforcement and zoning compliance built in.</p>
              </div>
            </FadeIn>
            <FadeIn delay={200}>
              <div className="text-center">
                <div className="text-4xl mb-4">⚡</div>
                <h4 className="font-bold mb-2">Zero-Touch Bidding</h4>
                <p className="text-slate-400 text-sm">The end state: upload plans, and a fully validated, trade-partitioned bid lands in your inbox — with subcontractor outreach already in flight.</p>
              </div>
            </FadeIn>
          </div>
        </div>
      </section>

      {/* ─── CTA ─── */}
      <section className="relative z-10 py-24 px-6 border-t border-white/5">
        <div className="max-w-3xl mx-auto text-center">
          <FadeIn>
            <h2 className="text-3xl md:text-4xl font-bold mb-6">Ready to see it in action?</h2>
            <p className="text-slate-400 text-lg mb-10">
              Upload a set of plans and watch the agents work. No credit card required.
            </p>
            <div className="flex flex-wrap justify-center gap-4">
              <Link
                href="/upload"
                className="px-8 py-4 bg-blue-600 text-white rounded-xl font-bold text-lg hover:bg-blue-700 transition-all shadow-[0_0_40px_rgba(37,99,235,0.25)] hover:scale-[1.02]"
              >
                Start Your First Estimate
              </Link>
              <Link
                href="/login"
                className="px-8 py-4 bg-slate-900 border border-slate-700 text-white rounded-xl font-bold text-lg hover:bg-slate-800 transition-all"
              >
                Sign In
              </Link>
            </div>
          </FadeIn>
        </div>
      </section>

      {/* ─── Footer ─── */}
      <footer className="relative z-10 py-16 border-t border-white/5">
        <div className="max-w-7xl mx-auto px-6 flex flex-col md:flex-row justify-between items-center gap-8 text-slate-500 text-sm">
          <div className="flex items-center gap-3">
            <Image src="/buildbid-logo.jpg" alt="BuildBid" width={28} height={28} className="rounded-lg" />
            <span className="font-bold text-slate-300">BuildBid</span>
          </div>
          <p>© 2026 BuildBid. Built for construction professionals.</p>
          <div className="flex gap-8">
            <a href="#" className="hover:text-white transition-colors">Privacy</a>
            <a href="#" className="hover:text-white transition-colors">Terms</a>
            <a href="#" className="hover:text-white transition-colors">Contact</a>
          </div>
        </div>
      </footer>
    </div>
  );
}
