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
