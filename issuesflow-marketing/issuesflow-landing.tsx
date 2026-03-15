import React from 'react';
import {
  ArrowRight,
  Bot,
  BookOpen,
  CheckCircle2,
  GitBranch,
  Gauge,
  Layers,
  Shield,
  Terminal,
  Users,
  Zap,
} from 'lucide-react';

const pillars = [
  {
    title: 'Battle-tested Framework Library',
    description:
      'Reusable agentic playbooks with explicit guardrails, rollout strategy, rollback plans, and verification gates.',
    icon: BookOpen,
  },
  {
    title: 'Verification-First Execution',
    description:
      'Every workflow ships with evidence steps: tests, logs, CI checks, and quality scorecards before merge.',
    icon: CheckCircle2,
  },
  {
    title: 'Git-Native Multi-Agent Ops',
    description:
      'Branch-per-agent, PR-based promotion, ownership boundaries, and autonomous handoff patterns.',
    icon: GitBranch,
  },
];

const resources = [
  {
    title: 'Agent Setup Blueprints',
    subtitle: 'Prompt templates + operating contracts',
    audience: 'For teams starting from zero to production in <7 days',
    icon: Layers,
  },
  {
    title: 'Playbooks & Runbooks',
    subtitle: 'Incident response, QA loops, cron reliability, release QA',
    audience: 'For teams that want reliability, not vibes',
    icon: Shield,
  },
  {
    title: 'Human + Agent Academy',
    subtitle: 'Guides written for both humans and autonomous agents',
    audience: 'For anyone implementing repeatable agentic systems',
    icon: Users,
  },
  {
    title: 'Benchmark Dashboard',
    subtitle: 'Lead indicators: cycle time, failure rate, token efficiency',
    audience: 'For operators who want measurable improvements',
    icon: Gauge,
  },
];

const quickStart = [
  'Clone a proven starter stack',
  'Select your operating model (solo, squad, workflow orchestration)',
  'Install guardrails (idempotency + quality gates + rollback)',
  'Run verification and ship your first agent-backed release',
];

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
            Get Implementation Kit
          </button>
        </div>
      </nav>

      <main className="max-w-7xl mx-auto px-6 pt-28 pb-24">
        <section className="text-center">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-indigo-500/10 text-indigo-300 text-sm font-medium mb-8 border border-indigo-500/20">
            <span className="flex h-2 w-2 rounded-full bg-indigo-500 animate-pulse"></span>
            Agentic frameworks for builders, operators, and autonomous agents
          </div>

          <h1 className="text-5xl md:text-7xl font-extrabold tracking-tight mb-8 leading-tight">
            The operating system for
            <br className="hidden md:block" />
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-indigo-400 to-cyan-400">
              agentic execution
            </span>
          </h1>

          <p className="text-xl text-slate-400 mb-10 max-w-3xl mx-auto">
            Make your site the place people and agents come to deploy proven workflows, improve reliability,
            and scale outcomes. No hype. Just frameworks, guardrails, and measurable wins.
          </p>

          <div className="flex flex-col sm:flex-row justify-center gap-4 mb-16">
            <button className="bg-indigo-600 hover:bg-indigo-700 text-white px-8 py-4 rounded-xl font-semibold flex items-center justify-center gap-2 transition-all hover:scale-105 active:scale-95 shadow-lg shadow-indigo-500/25">
              Start Free Trial <ArrowRight className="w-4 h-4" />
            </button>
            <button className="bg-slate-800 hover:bg-slate-700 text-white px-8 py-4 rounded-xl font-semibold flex items-center justify-center gap-2 transition-colors border border-slate-700">
              <Terminal className="w-4 h-4" /> View Docs + Playbooks
            </button>
          </div>
        </section>

        <section className="grid md:grid-cols-3 gap-8 text-left mb-24">
          {pillars.map((pillar) => {
            const Icon = pillar.icon;
            return (
              <div key={pillar.title} className="p-6 rounded-2xl bg-white/5 border border-white/10 hover:border-indigo-500/30 transition-colors">
                <Icon className="w-10 h-10 text-indigo-400 mb-4" />
                <h3 className="text-xl font-bold mb-2">{pillar.title}</h3>
                <p className="text-slate-400">{pillar.description}</p>
              </div>
            );
          })}
        </section>

        <section className="relative mb-24">
          <div className="absolute -inset-1 rounded-xl bg-gradient-to-r from-indigo-500/25 to-cyan-500/25 blur-lg"></div>
          <div className="relative bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-2xl flex flex-col md:flex-row">
            <div className="md:w-1/3 bg-slate-900/60 border-r border-slate-800 p-5">
              <div className="flex items-center gap-2 mb-4 text-sm font-medium text-slate-200">
                <Bot className="w-4 h-4 text-indigo-400" />
                Agent Workflow Preview
              </div>
              <div className="space-y-3 text-sm">
                <div className="bg-slate-800/50 rounded-lg p-3 border border-slate-700/50 text-slate-300">
                  Objective: improve onboarding conversion and reduce setup failures.
                </div>
                <div className="bg-indigo-500/10 rounded-lg p-3 border border-indigo-500/20 text-indigo-200">
                  Selected playbook: "Launch in 7 Days" + "Verification-first QA".
                </div>
                <div className="bg-slate-800/50 rounded-lg p-3 border border-slate-700/50 text-slate-300">
                  Outcome forecast: +22% activation, -35% setup errors.
                </div>
              </div>
            </div>

            <div className="md:w-2/3 bg-slate-950 p-5 font-mono text-sm overflow-x-auto">
              <div className="flex gap-4 mb-4 text-xs text-slate-500 border-b border-slate-800 pb-2">
                <span>playbook.yaml</span>
                <span className="text-indigo-400">validated</span>
              </div>
              <div className="text-slate-400">workflow: launch-agentic-foundation</div>
              <div className="text-slate-400">mode: git-native</div>
              <div className="bg-green-500/10 text-green-300 py-1 px-2 border-l-2 border-green-500 my-1">
                + require evidence: tests, logs, typecheck, lint
              </div>
              <div className="bg-green-500/10 text-green-300 py-1 px-2 border-l-2 border-green-500 my-1">
                + enforce branch isolation per agent
              </div>
              <div className="bg-green-500/10 text-green-300 py-1 px-2 border-l-2 border-green-500 my-1">
                + auto-generate implementation checklist + owner mapping
              </div>
              <div className="text-slate-400">status: ready-to-run</div>
            </div>
          </div>
        </section>

        <section className="mb-24">
          <h2 className="text-3xl md:text-4xl font-bold mb-8 text-center">What makes this a category leader</h2>
          <div className="grid md:grid-cols-2 gap-6">
            {resources.map((resource) => {
              const Icon = resource.icon;
              return (
                <div key={resource.title} className="p-6 rounded-2xl bg-white/5 border border-white/10 hover:border-cyan-500/30 transition-colors">
                  <Icon className="w-8 h-8 text-cyan-400 mb-3" />
                  <h3 className="text-xl font-semibold mb-1">{resource.title}</h3>
                  <p className="text-slate-300 mb-1">{resource.subtitle}</p>
                  <p className="text-slate-400 text-sm">{resource.audience}</p>
                </div>
              );
            })}
          </div>
        </section>

        <section className="grid lg:grid-cols-2 gap-8 items-start mb-24">
          <div className="p-6 rounded-2xl bg-white/5 border border-white/10">
            <h3 className="text-2xl font-bold mb-4">Implement in 30 minutes</h3>
            <ul className="space-y-3">
              {quickStart.map((step, index) => (
                <li key={step} className="flex gap-3 text-slate-300">
                  <span className="text-indigo-300 font-semibold">{index + 1}.</span>
                  <span>{step}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="p-6 rounded-2xl bg-indigo-500/10 border border-indigo-500/30">
            <h3 className="text-2xl font-bold mb-3">North-Star Promise</h3>
            <p className="text-slate-200 mb-4">
              If a team follows the framework, they should launch a working, verified agentic workflow in under one week.
            </p>
            <p className="text-slate-300 text-sm">
              This page now positions IssuesFlow as a source of execution frameworks, not just another AI product page.
            </p>
          </div>
        </section>

        <footer className="pt-10 border-t border-white/10 text-center text-slate-400 text-sm">
          Built for teams and agents who care about reliability, speed, and measurable outcomes.
        </footer>
      </main>
    </div>
  );
}
