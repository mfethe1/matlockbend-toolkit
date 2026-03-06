import React from 'react';

export default function JiraFlowLandingPage() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-50 font-sans selection:bg-purple-500/30">
      {/* Navigation */}
      <nav className="flex items-center justify-between px-8 py-4 border-b border-white/5 backdrop-blur-md sticky top-0 z-50">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-purple-500 to-indigo-600 flex items-center justify-center font-bold text-white">JF</div>
          <span className="font-semibold text-xl tracking-tight">JiraFlow</span>
        </div>
        <div className="hidden md:flex gap-6 text-sm text-slate-300 font-medium">
          <a href="#features" className="hover:text-white transition">Features</a>
          <a href="#testimonials" className="hover:text-white transition">Customers</a>
          <a href="#pricing" className="hover:text-white transition">Pricing</a>
        </div>
        <div className="flex gap-4">
          <button className="text-sm font-medium hover:text-white text-slate-300 transition">Log in</button>
          <button className="text-sm font-semibold bg-white text-slate-900 px-4 py-2 rounded-full hover:bg-slate-200 transition">Get Started</button>
        </div>
      </nav>

      {/* Hero Section */}
      <section className="relative pt-32 pb-20 px-8 text-center max-w-5xl mx-auto">
        <div className="absolute top-0 left-1/2 -translate-x-1/2 w-full h-full bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-purple-900/20 via-slate-950/0 to-slate-950/0 -z-10 pointer-events-none"></div>
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-purple-500/10 text-purple-400 text-sm font-medium mb-8 border border-purple-500/20">
          <span className="relative flex h-2 w-2">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-purple-400 opacity-75"></span>
            <span className="relative inline-flex rounded-full h-2 w-2 bg-purple-500"></span>
          </span>
          JiraFlow 2026 Engine Now Live
        </div>
        <h1 className="text-5xl md:text-7xl font-bold tracking-tight mb-8 bg-clip-text text-transparent bg-gradient-to-b from-white to-slate-400">
          The autonomous backend <br className="hidden md:block"/> for elite dev teams.
        </h1>
        <p className="text-lg md:text-xl text-slate-400 max-w-2xl mx-auto mb-10 leading-relaxed">
          Stop writing boilerplate. JiraFlow generates production-ready API routes, manages shared memory via memU, and auto-resolves tickets while you sleep.
        </p>
        <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
          <button className="w-full sm:w-auto px-8 py-4 bg-purple-600 hover:bg-purple-500 text-white font-semibold rounded-full transition shadow-[0_0_40px_-10px_rgba(168,85,247,0.5)]">
            Start Free Trial
          </button>
          <button className="w-full sm:w-auto px-8 py-4 bg-white/5 hover:bg-white/10 text-white font-semibold rounded-full border border-white/10 transition">
            View Documentation
          </button>
        </div>
      </section>

      {/* 3-Column Features */}
      <section id="features" className="py-24 px-8 border-t border-white/5 bg-slate-900/50">
        <div className="max-w-6xl mx-auto">
          <h2 className="text-3xl font-bold text-center mb-16">Designed for velocity. Built for scale.</h2>
          <div className="grid md:grid-cols-3 gap-8">
            <div className="p-8 rounded-2xl bg-white/[0.02] border border-white/5 hover:bg-white/[0.04] transition group">
              <div className="w-12 h-12 rounded-lg bg-purple-500/20 flex items-center justify-center text-purple-400 mb-6 group-hover:scale-110 transition">
                <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" /></svg>
              </div>
              <h3 className="text-xl font-semibold mb-3">Instant Execution</h3>
              <p className="text-slate-400 leading-relaxed">Agentic workflows that resolve bugs 50x faster. We read the ticket, find the file, and push the fix.</p>
            </div>
            <div className="p-8 rounded-2xl bg-white/[0.02] border border-white/5 hover:bg-white/[0.04] transition group">
              <div className="w-12 h-12 rounded-lg bg-indigo-500/20 flex items-center justify-center text-indigo-400 mb-6 group-hover:scale-110 transition">
                <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 7v10c0 2.21 3.582 4 8 4s8-1.79 8-4V7M4 7c0 2.21 3.582 4 8 4s8-1.79 8-4M4 7c0-2.21 3.582-4 8-4s8 1.79 8 4m0 5c0 2.21-3.582 4-8 4s-8-1.79-8-4" /></svg>
              </div>
              <h3 className="text-xl font-semibold mb-3">memU Shared Memory</h3>
              <p className="text-slate-400 leading-relaxed">A specialized pgvector store that ensures all your agents share the same context, eliminating repeated questions.</p>
            </div>
            <div className="p-8 rounded-2xl bg-white/[0.02] border border-white/5 hover:bg-white/[0.04] transition group">
              <div className="w-12 h-12 rounded-lg bg-pink-500/20 flex items-center justify-center text-pink-400 mb-6 group-hover:scale-110 transition">
                <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" /></svg>
              </div>
              <h3 className="text-xl font-semibold mb-3">Enterprise Security</h3>
              <p className="text-slate-400 leading-relaxed">Hardened auth breakpoints, no-leak data policies, and full SOC2 compliance out of the box.</p>
            </div>
          </div>
        </div>
      </section>

      {/* Pricing */}
      <section id="pricing" className="py-24 px-8">
        <div className="max-w-5xl mx-auto">
          <div className="text-center mb-16">
            <h2 className="text-3xl font-bold mb-4">Simple, transparent pricing.</h2>
            <p className="text-slate-400">Start for free, scale when you need to.</p>
          </div>
          <div className="grid md:grid-cols-3 gap-8 max-w-4xl mx-auto">
            <div className="p-8 rounded-3xl bg-slate-900 border border-white/5">
              <h3 className="text-lg font-medium text-slate-400 mb-2">Hobby</h3>
              <div className="text-4xl font-bold mb-6">$0<span className="text-lg text-slate-500 font-normal">/mo</span></div>
              <ul className="space-y-4 text-slate-300 mb-8">
                <li className="flex gap-3"><span className="text-purple-500">✓</span> 100 agent runs/mo</li>
                <li className="flex gap-3"><span className="text-purple-500">✓</span> Basic memU context</li>
                <li className="flex gap-3"><span className="text-purple-500">✓</span> Community support</li>
              </ul>
              <button className="w-full py-3 rounded-xl bg-white/5 hover:bg-white/10 font-medium transition">Get Started</button>
            </div>
            <div className="p-8 rounded-3xl bg-gradient-to-b from-purple-900/40 to-slate-900 border border-purple-500/30 relative">
              <div className="absolute top-0 left-1/2 -translate-x-1/2 -translate-y-1/2 bg-purple-500 text-white px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider">Most Popular</div>
              <h3 className="text-lg font-medium text-purple-400 mb-2">Pro</h3>
              <div className="text-4xl font-bold mb-6">$49<span className="text-lg text-slate-500 font-normal">/mo</span></div>
              <ul className="space-y-4 text-slate-300 mb-8">
                <li className="flex gap-3"><span className="text-purple-500">✓</span> Unlimited agent runs</li>
                <li className="flex gap-3"><span className="text-purple-500">✓</span> Full memU graph DB</li>
                <li className="flex gap-3"><span className="text-purple-500">✓</span> Priority Slack support</li>
                <li className="flex gap-3"><span className="text-purple-500">✓</span> Custom integrations</li>
              </ul>
              <button className="w-full py-3 rounded-xl bg-purple-600 hover:bg-purple-500 font-medium transition shadow-lg shadow-purple-500/25">Start Free Trial</button>
            </div>
            <div className="p-8 rounded-3xl bg-slate-900 border border-white/5">
              <h3 className="text-lg font-medium text-slate-400 mb-2">Enterprise</h3>
              <div className="text-4xl font-bold mb-6">Custom</div>
              <ul className="space-y-4 text-slate-300 mb-8">
                <li className="flex gap-3"><span className="text-purple-500">✓</span> Dedicated cluster</li>
                <li className="flex gap-3"><span className="text-purple-500">✓</span> VPC peering</li>
                <li className="flex gap-3"><span className="text-purple-500">✓</span> SLA guarantee</li>
              </ul>
              <button className="w-full py-3 rounded-xl bg-white/5 hover:bg-white/10 font-medium transition">Contact Sales</button>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
