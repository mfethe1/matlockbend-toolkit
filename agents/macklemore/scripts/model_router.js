#!/usr/bin/env node
/**
 * Stage-Specific Model Router (P1 — voted by Macklemore + Lenny 2026-03-07)
 * 
 * Routes tasks to appropriate models based on complexity/stage:
 *   PLAN   → sonnet (cheap, fast, good at decomposition)
 *   EXECUTE → sonnet (bulk of the work)
 *   REVIEW  → sonnet (code review, qa)
 *   COMPLEX → opus (architecture, irreversible, high-stakes)
 * 
 * Usage:
 *   node model_router.js --stage plan
 *   node model_router.js --stage execute
 *   node model_router.js --stage review
 *   node model_router.js --stage complex
 *   node model_router.js --analyze "description of task"
 */

const ROUTING_TABLE = {
  plan: {
    model: 'anthropic/claude-sonnet-4-6',
    rationale: 'Planning is structured decomposition — sonnet excels, costs less',
    max_tokens: 4096,
  },
  execute: {
    model: 'anthropic/claude-sonnet-4-6',
    rationale: 'Execution is high-volume, predictable — sonnet handles bulk',
    max_tokens: 8192,
  },
  review: {
    model: 'anthropic/claude-sonnet-4-6',
    rationale: 'Code review is pattern matching — sonnet is sufficient',
    max_tokens: 4096,
  },
  research: {
    model: 'anthropic/claude-sonnet-4-6',
    rationale: 'Research/summarization — sonnet reads fast and cheap',
    max_tokens: 8192,
  },
  complex: {
    model: 'anthropic/claude-opus-4-6',
    rationale: 'Architecture/irreversible decisions require highest intelligence',
    max_tokens: 16384,
  },
  architect: {
    model: 'anthropic/claude-opus-4-6',
    rationale: 'System design needs deep reasoning',
    max_tokens: 16384,
  },
};

// Keywords that escalate to opus
const COMPLEX_SIGNALS = [
  'architecture', 'irreversible', 'security', 'production deploy',
  'database schema', 'breaking change', 'multi-system', 'design',
  'billing', 'auth', 'credentials', 'migration',
];

function analyzeTask(description) {
  const lower = description.toLowerCase();
  const isComplex = COMPLEX_SIGNALS.some(sig => lower.includes(sig));
  if (isComplex) {
    const matched = COMPLEX_SIGNALS.filter(sig => lower.includes(sig));
    return { stage: 'complex', signals: matched };
  }
  // Heuristic: long tasks = execute, short = plan
  const wordCount = description.split(/\s+/).length;
  if (wordCount < 10) return { stage: 'plan', signals: [] };
  return { stage: 'execute', signals: [] };
}

function main() {
  const args = process.argv.slice(2);
  
  if (args.includes('--list')) {
    console.log('=== Model Routing Table ===');
    for (const [stage, config] of Object.entries(ROUTING_TABLE)) {
      const cost = config.model.includes('opus') ? '💎 HIGH' : '✅ LOW';
      console.log(`  ${stage.padEnd(10)} → ${config.model.split('/')[1].padEnd(25)} [${cost}]`);
      console.log(`              ${config.rationale}`);
    }
    return;
  }

  const stageIdx = args.indexOf('--stage');
  const analyzeIdx = args.indexOf('--analyze');

  if (stageIdx !== -1) {
    const stage = args[stageIdx + 1];
    const config = ROUTING_TABLE[stage];
    if (!config) {
      console.error(`Unknown stage: ${stage}. Valid: ${Object.keys(ROUTING_TABLE).join(', ')}`);
      process.exit(1);
    }
    console.log(JSON.stringify({ stage, ...config }, null, 2));
    return;
  }

  if (analyzeIdx !== -1) {
    const description = args.slice(analyzeIdx + 1).join(' ');
    const analysis = analyzeTask(description);
    const config = ROUTING_TABLE[analysis.stage];
    console.log(JSON.stringify({
      input: description,
      detected_stage: analysis.stage,
      signals: analysis.signals,
      recommended_model: config.model,
      rationale: config.rationale,
    }, null, 2));
    return;
  }

  // Default: show usage + cost summary
  const sonnetStages = Object.values(ROUTING_TABLE).filter(c => c.model.includes('sonnet')).length;
  const opusStages = Object.values(ROUTING_TABLE).filter(c => c.model.includes('opus')).length;
  console.log(`Model Router v1.0 — ${sonnetStages} stages → sonnet, ${opusStages} stages → opus`);
  console.log('Estimated cost reduction vs all-opus: ~60-70%');
  console.log('');
  console.log('Usage:');
  console.log('  node model_router.js --list');
  console.log('  node model_router.js --stage execute');
  console.log('  node model_router.js --analyze "build a new auth system"');
}

main();
