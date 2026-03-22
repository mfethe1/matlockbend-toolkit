import React from 'react';
import Link from 'next/link';

export default function PreviewHomePage() {
  return (
    <div className="min-h-screen bg-neutral-950 text-white font-sans selection:bg-blue-500/30">
      {/* Navigation */}
      <nav className="flex items-center justify-between px-6 py-4 border-b border-white/10 bg-black/50 backdrop-blur-md sticky top-0 z-50">
        <div className="flex items-center gap-2">
          {/* Logo Placeholder */}
          <div className="w-8 h-8 rounded bg-gradient-to-br from-blue-500 to-indigo-600 flex items-center justify-center font-bold text-sm shadow-[0_0_15px_rgba(59,130,246,0.5)]">
            B
          </div>
          <span className="font-bold text-xl tracking-tight">BuildBid</span>
        </div>
        <div className="flex gap-6 items-center">
          <Link href="#network" className="hidden md:block text-sm text-neutral-400 hover:text-white transition-colors">The Agent Network</Link>
          <Link href="#capabilities" className="hidden md:block text-sm text-neutral-400 hover:text-white transition-colors">Capabilities</Link>
          <Link href="/login" className="px-4 py-2 rounded-md bg-white text-black text-sm font-semibold hover:bg-neutral-200 transition-colors">
            Sign In
          </Link>
        </div>
      </nav>

      {/* Hero Section */}
      <section className="relative px-6 pt-32 pb-40 overflow-hidden flex flex-col items-center text-center">
        {/* Glow effect */}
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[800px] h-[500px] bg-blue-600/20 blur-[120px] rounded-full pointer-events-none" />
        
        <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-white/5 border border-white/10 text-xs font-medium text-blue-400 mb-8 backdrop-blur-sm">
          <span className="w-2 h-2 rounded-full bg-blue-500 animate-pulse" />
          The future of construction is here
        </div>
        
        <h1 className="text-5xl md:text-7xl lg:text-8xl font-bold tracking-tighter mb-6 max-w-5xl text-transparent bg-clip-text bg-gradient-to-b from-white to-white/60">
          Orchestrating construction with intelligent agents.
        </h1>
        
        <p className="text-lg md:text-xl text-neutral-400 max-w-2xl mb-10 leading-relaxed">
          BuildBid introduces an autonomous pre-construction framework. A collaborative network of specialized agents that extract, estimate, and communicate—streamlining every phase of the building lifecycle.
        </p>
        
        <div className="flex flex-col sm:flex-row gap-4 relative z-10">
          <Link href="/login" className="px-8 py-4 rounded-lg bg-blue-600 text-white font-semibold hover:bg-blue-500 transition-all shadow-[0_0_30px_rgba(37,99,235,0.4)]">
            Enter the Network
          </Link>
          <Link href="#capabilities" className="px-8 py-4 rounded-lg bg-white/5 border border-white/10 text-white font-semibold hover:bg-white/10 transition-colors backdrop-blur-sm">
            Explore Capabilities
          </Link>
        </div>
      </section>

      {/* Agent Network Story */}
      <section id="network" className="px-6 py-24 border-t border-white/5 bg-neutral-950">
        <div className="max-w-6xl mx-auto">
          <div className="grid md:grid-cols-2 gap-16 items-center">
            <div>
              <h2 className="text-3xl md:text-4xl font-bold mb-6 tracking-tight">A Communication Protocol for the Built Environment.</h2>
              <p className="text-neutral-400 text-lg mb-6 leading-relaxed">
                Construction is fundamentally a coordination problem. The traditional approach relies entirely on manual handoffs, endless email chains, and disjointed dashboards. 
              </p>
              <p className="text-neutral-400 text-lg leading-relaxed">
                We are building a new standard. An interconnected system where specialized agents manage feasibility, apply commercial cost logic, and enforce structural compliance autonomously. It's not just software; it's a scalable digital workforce.
              </p>
            </div>
            <div className="relative">
              <div className="absolute inset-0 bg-gradient-to-tr from-blue-500/20 to-indigo-500/20 rounded-2xl blur-3xl" />
              <div className="relative p-8 rounded-2xl bg-neutral-900 border border-white/10 shadow-2xl space-y-4">
                {/* Mock UI Terminal / Log */}
                <div className="flex items-center gap-2 mb-4 border-b border-white/10 pb-4">
                  <div className="w-3 h-3 rounded-full bg-red-500/80" />
                  <div className="w-3 h-3 rounded-full bg-yellow-500/80" />
                  <div className="w-3 h-3 rounded-full bg-green-500/80" />
                  <span className="ml-2 text-xs font-mono text-neutral-500 uppercase tracking-widest">Agentic Orchestration Log</span>
                </div>
                <div className="font-mono text-sm space-y-4">
                  <div className="flex justify-between items-center text-neutral-400">
                    <div><span className="text-blue-400">Agent_Vision</span>: Extracting 3D geometry from civil site plan</div>
                    <span className="text-green-400">[Done]</span>
                  </div>
                  <div className="flex justify-between items-center text-neutral-400">
                    <div><span className="text-indigo-400">Agent_Compliance</span>: Validating local zoning ordinances</div>
                    <span className="text-green-400">[Verified]</span>
                  </div>
                  <div className="flex justify-between items-center text-neutral-400">
                    <div><span className="text-purple-400">Agent_Estimator</span>: Mapping extraction to commercial cost database</div>
                    <span className="text-green-400">[Mapped]</span>
                  </div>
                  <div className="flex justify-between items-center text-neutral-400">
                    <div><span className="text-orange-400">Agent_Comms</span>: Dispatching bid packages to selected trades</div>
                    <span className="text-blue-400">[In Progress]</span>
                  </div>
                  <div className="text-white pt-3 border-t border-white/10">» Ready for deployment review.</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Features Grid */}
      <section id="capabilities" className="px-6 py-32 bg-black/50 border-t border-white/5">
        <div className="max-w-6xl mx-auto">
          <div className="text-center mb-20">
            <h2 className="text-3xl md:text-5xl font-bold mb-6 tracking-tight">Built for scale. Designed for precision.</h2>
            <p className="text-neutral-400 text-lg max-w-2xl mx-auto leading-relaxed">
              Our framework partitions the massive complexity of commercial construction into discrete, intelligent operations handled by specialized agents.
            </p>
          </div>
          
          <div className="grid md:grid-cols-3 gap-6">
            {/* Card 1 */}
            <div className="p-8 rounded-2xl bg-neutral-900 border border-white/10 hover:border-blue-500/50 hover:bg-neutral-800/80 transition-all duration-300">
              <div className="w-14 h-14 rounded-xl bg-blue-500/10 border border-blue-500/20 text-blue-400 flex items-center justify-center mb-6">
                <svg className="w-7 h-7" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 20l-5.447-2.724A1 1 0 013 16.382V5.618a1 1 0 011.447-.894L9 7m0 13l6-3m-6 3V7m6 10l4.553 2.276A1 1 0 0021 18.382V7.618a1 1 0 00-.553-.894L15 4m0 13V4m0 0L9 7" /></svg>
              </div>
              <h3 className="text-xl font-bold mb-4">Spatial & Zoning Analysis</h3>
              <p className="text-neutral-400 leading-relaxed text-sm">
                Automated ingestion of local municipal codes and architectural drawings to verify feasibility and compliance before ground is ever broken.
              </p>
            </div>

            {/* Card 2 */}
            <div className="p-8 rounded-2xl bg-neutral-900 border border-white/10 hover:border-purple-500/50 hover:bg-neutral-800/80 transition-all duration-300">
              <div className="w-14 h-14 rounded-xl bg-purple-500/10 border border-purple-500/20 text-purple-400 flex items-center justify-center mb-6">
                <svg className="w-7 h-7" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M4 7v10c0 2.21 3.582 4 8 4s8-1.79 8-4V7M4 7c0 2.21 3.582 4 8 4s8-1.79 8-4M4 7c0-2.21 3.582-4 8-4s8 1.79 8 4m0 5c0 2.21-3.582 4-8 4s-8-1.79-8-4" /></svg>
              </div>
              <h3 className="text-xl font-bold mb-4">Commercial Cost Mapping</h3>
              <p className="text-neutral-400 leading-relaxed text-sm">
                Dynamic linking between extracted blueprint geometry and a centralized commercial cost database to produce generative, line-item estimates.
              </p>
            </div>

            {/* Card 3 */}
            <div className="p-8 rounded-2xl bg-neutral-900 border border-white/10 hover:border-green-500/50 hover:bg-neutral-800/80 transition-all duration-300">
              <div className="w-14 h-14 rounded-xl bg-green-500/10 border border-green-500/20 text-green-400 flex items-center justify-center mb-6">
                <svg className="w-7 h-7" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z" /></svg>
              </div>
              <h3 className="text-xl font-bold mb-4">Intelligent Trade Outreach</h3>
              <p className="text-neutral-400 leading-relaxed text-sm">
                Agents autonomously partition scopes, dispatch precise bid packages, and orchestrate inbox communications with trade partners in real time.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-white/10 py-12 text-center text-neutral-500 text-sm bg-neutral-950">
        <p>© {new Date().getFullYear()} BuildBid. The future of autonomous construction.</p>
      </footer>
    </div>
  );
}
