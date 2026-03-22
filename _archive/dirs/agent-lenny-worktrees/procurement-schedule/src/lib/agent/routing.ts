import { NextResponse } from "next/server";

export interface RoutingContext {
  documentSize: number; // in bytes or estimated tokens
  inputType: 'text' | 'image' | 'pdf' | 'mixed';
  priority: 'speed' | 'reasoning' | 'context-window' | 'adversarial';
  trade?: 'civil' | 'electrical' | 'plumbing' | 'hvac' | 'general';
}

export function determineBestModel(ctx: RoutingContext) {
  const MB = 1024 * 1024;
  
  // 1. Extreme Context Window / Large Files (> 150k tokens / ~600KB text)
  if (ctx.documentSize > 0.6 * MB || ctx.priority === 'context-window') {
    return { provider: 'google', model: 'gemini-3.1-pro-preview-customtools' };
  }

  // 2. Adversarial / Multi-Agent Review-Generate-Critique
  // We use the top-tier models for high-friction peer reviews
  if (ctx.priority === 'adversarial') {
    return [
      { role: 'generator', provider: 'anthropic', model: 'claude-opus-4-6', persona: `Specialized ${ctx.trade || 'General'} Estimator` },
      { role: 'critic', provider: 'openai', model: 'gpt-5.4-codex', persona: `Adversarial ${ctx.trade || 'General'} Auditor` },
      { role: 'arbiter', provider: 'google', model: 'gemini-3.1-pro-preview-customtools', persona: 'Final Review Authority' }
    ];
  }

  // 3. High Reasoning / Complex Specs (Contracts, RFIs)
  if (ctx.priority === 'reasoning') {
    if (process.env.ANTHROPIC_API_KEY) {
      return { provider: 'anthropic', model: 'claude-opus-4-6' };
    }
  }

  // 4. Vision / Blueprint Parsing
  if (ctx.inputType === 'image' || ctx.inputType === 'pdf') {
    if (process.env.OPENAI_API_KEY) {
      return { provider: 'openai', model: 'gpt-5.4-codex' };
    }
  }

  // 5. Default
  return { provider: 'google', model: 'gemini-3.1-pro-preview-customtools' };
}
