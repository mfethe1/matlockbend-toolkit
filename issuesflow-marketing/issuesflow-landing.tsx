import React from 'react';
import { Terminal, Shield, Zap, ArrowRight } from 'lucide-react';

export default function IssuesFlowLanding() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-50 font-sans selection:bg-indigo-500/30">
      <nav className="border-b border-white/10 backdrop-blur-md sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          <div className="font-bold text-xl tracking-tight flex items-center gap-2">
            <Zap className="w-5 h-5 text-indigo-400" />
            IssuesFlow.ai
          </div>
          <button className="bg-white/10 hover:bg-white/20 px-4 py-2 rounded-lg text-sm font-medium transition-colors">
            Get Early Access
          </button>
        </div>
      </nav>

      <main className="max-w-7xl mx-auto px-6 pt-32 pb-24 text-center">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-indigo-500/10 text-indigo-300 text-sm font-medium mb-8 border border-indigo-500/20">
          <span className="flex h-2 w-2 rounded-full bg-indigo-500 animate-pulse"></span>
          Now shipping intelligent issue resolution
        </div>
        
        <h1 className="text-5xl md:text-7xl font-extrabold tracking-tight mb-8 leading-tight">
          Ship faster with <br className="hidden md:block"/>
          <span className="text-transparent bg-clip-text bg-gradient-to-r from-indigo-400 to-cyan-400">
            AI-driven issue resolution
          </span>
        </h1>
        
        <p className="text-xl text-slate-400 mb-10 max-w-2xl mx-auto">
          Stop digging through logs. IssuesFlow automatically detects, diagnoses, and generates pull requests for your production errors before your users even notice.
        </p>

        {/* Interactive Demo UI Pattern */}
        <div className="relative mt-16 max-w-4xl mx-auto text-left">
          <div className="absolute -inset-1 rounded-xl bg-gradient-to-r from-indigo-500/30 to-cyan-500/30 blur-lg"></div>
          <div className="relative bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-2xl flex flex-col md:flex-row">
            
            {/* Context/Chat Panel */}
            <div className="md:w-1/3 bg-slate-900/50 border-r border-slate-800 p-4 flex flex-col">
              <div className="flex items-center gap-2 mb-4 text-sm font-medium text-slate-300">
                <Shield className="w-4 h-4 text-indigo-400" />
                Issue #492: NullReference
              </div>
              <div className="space-y-4 flex-1">
                <div className="bg-slate-800/50 rounded-lg p-3 text-sm border border-slate-700/50">
                  <p className="text-slate-300">Detected crash in <code className="text-indigo-300">checkout.ts:42</code>.</p>
                  <p className="text-slate-400 text-xs mt-1">Context: User session missing payment token.</p>
                </div>
                <div className="bg-indigo-500/10 rounded-lg p-3 text-sm border border-indigo-500/20">
                  <p className="text-indigo-200">Generated fix: Added token validation and fallback redirect.</p>
                  <button className="mt-2 text-xs bg-indigo-500 text-white px-2 py-1 rounded hover:bg-indigo-600 transition">Review Diff</button>
                </div>
              </div>
            </div>

            {/* Code Diff Panel */}
            <div className="md:w-2/3 bg-slate-950 p-4 font-mono text-sm overflow-x-auto">
              <div className="flex gap-4 mb-4 text-xs text-slate-500 border-b border-slate-800 pb-2">
                <span>checkout.ts</span>
                <span className="text-indigo-400">Previewing Changes</span>
              </div>
              <div className="text-slate-400 opacity-50">39   const session = getSession(req);</div>
              <div className="text-slate-400 opacity-50">40   const cart = await loadCart(session.id);</div>
              <div className="bg-red-500/10 text-red-300 py-1 px-2 border-l-2 border-red-500 my-1">- 41   const token = req.body.payment.token;</div>
              <div className="bg-green-500/10 text-green-300 py-1 px-2 border-l-2 border-green-500 my-1">+ 41   const token = req.body?.payment?.token;</div>
              <div className="bg-green-500/10 text-green-300 py-1 px-2 border-l-2 border-green-500 my-1">+ 42   if (!token) return res.redirect('/checkout/error');</div>
              <div className="text-slate-400 opacity-50">43   await processPayment(token, cart);</div>
            </div>
            
          </div>
        </div>
        
        <p className="text-xl text-slate-400 max-w-2xl mx-auto mb-12">
          Stop triaging and start shipping. IssuesFlow.ai connects directly to your repos to analyze, assign, and auto-generate PRs for your backlog.
        </p>
        
        <div className="flex flex-col sm:flex-row justify-center gap-4">
          <button className="bg-indigo-600 hover:bg-indigo-700 text-white px-8 py-4 rounded-xl font-semibold flex items-center justify-center gap-2 transition-all hover:scale-105 active:scale-95 shadow-lg shadow-indigo-500/25">
            Start Free Trial <ArrowRight className="w-4 h-4" />
          </button>
          <button className="bg-slate-800 hover:bg-slate-700 text-white px-8 py-4 rounded-xl font-semibold flex items-center justify-center gap-2 transition-colors border border-slate-700">
            <Terminal className="w-4 h-4" /> View Documentation
          </button>
        </div>

        <div className="mt-32 grid md:grid-cols-3 gap-8 text-left">
          <div className="p-6 rounded-2xl bg-white/5 border border-white/10 hover:border-indigo-500/30 transition-colors">
            <Shield className="w-10 h-10 text-indigo-400 mb-4" />
            <h3 className="text-xl font-bold mb-2">Automated Triage</h3>
            <p className="text-slate-400">Issues are automatically tagged, scored, and routed to the right agent context.</p>
          </div>
          <div className="p-6 rounded-2xl bg-white/5 border border-white/10 hover:border-indigo-500/30 transition-colors">
            <Terminal className="w-10 h-10 text-cyan-400 mb-4" />
            <h3 className="text-xl font-bold mb-2">Context-Aware Fixes</h3>
            <p className="text-slate-400">Deep codebase integration ensures generated PRs respect your established patterns.</p>
          </div>
          <div className="p-6 rounded-2xl bg-white/5 border border-white/10 hover:border-indigo-500/30 transition-colors">
            <Zap className="w-10 h-10 text-indigo-400 mb-4" />
            <h3 className="text-xl font-bold mb-2">Instant CI/CD</h3>
            <p className="text-slate-400">Pre-validated fixes get pushed directly to your review queue.</p>
          </div>
        </div>
      </main>
    </div>
  );
}
