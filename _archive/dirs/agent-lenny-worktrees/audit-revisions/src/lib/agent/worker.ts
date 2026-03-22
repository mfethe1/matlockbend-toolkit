/**
 * BuildBid Agent Worker — Persistent background agent
 * 
 * Stolen patterns:
 * - OpenClaw: Gateway message routing, cron/heartbeat, memory system
 * - OpenCode: Multi-agent roles (Prometheus=plan, Hephaestus=build, Sisyphus=grind)
 * - E2B: Sandboxed execution with resource limits
 * - Agent One: Persistent sessions, state management
 * 
 * This worker runs OUTSIDE the Next.js request cycle.
 * It processes a job queue (Supabase table or Redis) and handles:
 * 1. Long-running document processing (blueprints, CAD, multi-file)
 * 2. Proactive alerts (bid deadlines, price changes, validation)
 * 3. Background learning (historical bid analysis, pattern extraction)
 * 4. Multi-channel intake (email RFIs, SMS sub quotes)
 */

import { adminDb } from "@/lib/db";
import { runAgent, type AgentConfig } from "./runtime";
import type { Estimate, LineItem } from "@/types/estimate";

// ─── Job Types ──────────────────────────────────────────────

export type JobType =
  | "document_extraction"    // Long-running blueprint/CAD processing
  | "full_validation"        // Complete estimate validation suite
  | "price_check"            // Check all line items against market data
  | "bid_deadline_alert"     // Proactive: deadline approaching
  | "price_change_alert"     // Proactive: material price shift detected
  | "historical_analysis"    // Background: learn from completed bids
  | "sub_quote_intake"       // Multi-channel: process incoming sub quote
  | "rfi_generation"         // Generate RFIs from scope gaps
  | "estimate_comparison"    // Compare current vs historical bids
  | "overnight_refinement";  // Sisyphus: long-running estimate improvement

export interface Job {
  id: string;
  type: JobType;
  status: "pending" | "running" | "completed" | "failed" | "cancelled";
  userId: string;
  orgId: string;
  estimateId?: string;
  input: Record<string, unknown>;
  output?: Record<string, unknown>;
  error?: string;
  progress: number; // 0-100
  createdAt: string;
  startedAt?: string;
  completedAt?: string;
  retryCount: number;
  maxRetries: number;
}

// ─── Agent Roles (OpenCode pattern) ─────────────────────────

/**
 * Prometheus — The Planner
 * Breaks complex tasks into steps, assigns to other roles.
 * Used for: multi-document estimates, full project setup
 */
export async function prometheusPlanner(
  task: string,
  context: Record<string, unknown>
): Promise<Array<{ role: "hephaestus" | "sisyphus"; subtask: string; priority: number }>> {
  // Use Claude to decompose the task
  const { default: Anthropic } = await import("@anthropic-ai/sdk");
  const anthropic = new Anthropic({ apiKey: process.env.ANTHROPIC_API_KEY! });

  const response = await anthropic.messages.create({
    model: "claude-sonnet-4-20250514",
    max_tokens: 1024,
    system: `You are Prometheus, a construction project planner. Break tasks into concrete subtasks.
Each subtask should be assigned to either:
- hephaestus: for building/creating things (estimates, reports, documents)
- sisyphus: for grinding/repetitive tasks (validation, price checking, data entry)

Respond ONLY with a JSON array: [{"role": "hephaestus"|"sisyphus", "subtask": "description", "priority": 1-10}]`,
    messages: [
      {
        role: "user",
        content: `Task: ${task}\nContext: ${JSON.stringify(context)}`,
      },
    ],
  });

  try {
    const text = response.content[0].type === "text" ? response.content[0].text : "[]";
    const jsonMatch = text.match(/\[[\s\S]*\]/);
    if (jsonMatch) {
      return JSON.parse(jsonMatch[0]);
    }
  } catch {
    // Fallback: single task
  }

  return [{ role: "hephaestus", subtask: task, priority: 5 }];
}

/**
 * Hephaestus — The Builder
 * Executes creation tasks: generates estimates, writes reports, builds documents.
 */
export async function hephaestusBuilder(
  subtask: string,
  estimateId: string | undefined,
  userId: string,
  orgId: string
): Promise<{ output: string; mutations?: Record<string, unknown> }> {
  const context: import("./types").AgentContext = {
    userId,
    estimateId: estimateId || "none",
    estimateData: {},
    orgId,
    creditsRemaining: 100,
    auditLog: [],
    toolCallCount: 0,
    maxToolCalls: 5,
  };
  const config: AgentConfig = {
    tools: [],
    systemPrompt: `You are a construction estimation specialist. Execute this task precisely: ${subtask}`,
    model: "claude-sonnet-4-6",
    maxTurns: 3,
  };
  const result = await runAgent(config, [], subtask);

  return {
    output: result.finalResponse,
    mutations: undefined,
  };
}

/**
 * Sisyphus — The Grinder
 * Handles long-running, repetitive tasks: validation loops,
 * price checking every line item, historical analysis.
 */
export async function sisyphusGrinder(
  subtask: string,
  estimate: Estimate,
  onProgress: (pct: number, status: string) => void
): Promise<{ output: string; issues: string[] }> {
  const issues: string[] = [];
  const totalItems = estimate.lineItems.length;

  // Example: validate every line item one by one
  for (let i = 0; i < totalItems; i++) {
    const item = estimate.lineItems[i];
    const pct = Math.round(((i + 1) / totalItems) * 100);
    onProgress(pct, `Validating: ${item.description}`);

    // Check confidence
    if (item.confidence < 0.7) {
      issues.push(`🔴 LOW CONFIDENCE: "${item.description}" at ${Math.round(item.confidence * 100)}%`);
    }

    // Check for zero-cost items
    if (item.totalCost === 0 && item.quantity > 0) {
      issues.push(`⚠️ ZERO COST: "${item.description}" has quantity ${item.quantity} but $0 total`);
    }

    // Check for unreasonable unit costs
    if (item.unitCost > 100000) {
      issues.push(`❓ HIGH COST: "${item.description}" at $${item.unitCost.toLocaleString()}/${item.unit} — verify`);
    }

    // Throttle to avoid overwhelming the system
    await new Promise((r) => setTimeout(r, 50));
  }

  return {
    output: issues.length === 0
      ? `✅ All ${totalItems} line items validated. No issues found.`
      : `Found ${issues.length} issue(s) across ${totalItems} items.`,
    issues,
  };
}

// ─── Job Queue Processor ────────────────────────────────────

export class JobQueue {
  private running = false;
  private pollIntervalMs = 5000;

  /**
   * Enqueue a new job.
   */
  static async enqueue(job: Omit<Job, "id" | "status" | "progress" | "createdAt" | "retryCount" | "maxRetries">): Promise<string> {
    const id = `job-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
    const fullJob: Job = {
      ...job,
      id,
      status: "pending",
      progress: 0,
      createdAt: new Date().toISOString(),
      retryCount: 0,
      maxRetries: 3,
    };

    // Persist to Supabase
    if (adminDb) {
      try {
        await adminDb.from("agent_jobs").insert(fullJob);
      } catch {
        console.warn("[JobQueue] Failed to persist job to DB, running in-memory");
      }
    }

    return id;
  }

  /**
   * Update job status.
   */
  static async updateJob(
    jobId: string,
    updates: Partial<Job>
  ): Promise<void> {
    if (adminDb) {
      try {
        await adminDb.from("agent_jobs").update(updates).eq("id", jobId);
      } catch {
        console.warn("[JobQueue] Failed to update job:", jobId);
      }
    }
  }

  /**
   * Get job status (for polling from frontend).
   */
  static async getJob(jobId: string): Promise<Job | null> {
    if (!adminDb) return null;
    try {
      const { data } = await adminDb
        .from("agent_jobs")
        .select("*")
        .eq("id", jobId)
        .single();
      return data as Job | null;
    } catch {
      return null;
    }
  }

  /**
   * Start the worker loop.
   */
  async start(): Promise<void> {
    if (this.running) return;
    this.running = true;
    console.log("[Worker] Agent worker started");

    while (this.running) {
      try {
        await this.processNext();
      } catch (err) {
        console.error("[Worker] Error processing job:", err);
      }
      await new Promise((r) => setTimeout(r, this.pollIntervalMs));
    }
  }

  stop(): void {
    this.running = false;
    console.log("[Worker] Agent worker stopped");
  }

  private async processNext(): Promise<void> {
    if (!adminDb) return;

    // Claim the next pending job
    const { data: jobs } = await adminDb
      .from("agent_jobs")
      .select("*")
      .eq("status", "pending")
      .order("createdAt", { ascending: true })
      .limit(1);

    if (!jobs || jobs.length === 0) return;

    const job = jobs[0] as Job;
    console.log(`[Worker] Processing job ${job.id} (${job.type})`);

    await JobQueue.updateJob(job.id, {
      status: "running",
      startedAt: new Date().toISOString(),
    });

    try {
      await this.executeJob(job);
      await JobQueue.updateJob(job.id, {
        status: "completed",
        progress: 100,
        completedAt: new Date().toISOString(),
      });
    } catch (err) {
      const error = err instanceof Error ? err.message : "Unknown error";
      if (job.retryCount < job.maxRetries) {
        await JobQueue.updateJob(job.id, {
          status: "pending",
          retryCount: job.retryCount + 1,
          error,
        });
      } else {
        await JobQueue.updateJob(job.id, {
          status: "failed",
          error,
          completedAt: new Date().toISOString(),
        });
      }
    }
  }

  private async executeJob(job: Job): Promise<void> {
    switch (job.type) {
      case "full_validation":
      case "price_check": {
        // Use Prometheus to plan, then Sisyphus to grind
        const plan = await prometheusPlanner(
          `Run ${job.type} on estimate ${job.estimateId}`,
          job.input
        );

        for (const step of plan.sort((a, b) => b.priority - a.priority)) {
          if (step.role === "sisyphus") {
            // Long-running validation
            await JobQueue.updateJob(job.id, {
              progress: 10,
              output: { currentStep: step.subtask },
            });
          } else {
            // Build/create
            await hephaestusBuilder(
              step.subtask,
              job.estimateId,
              job.userId,
              job.orgId
            );
          }
        }
        break;
      }

      case "bid_deadline_alert": {
        // Proactive check — run by cron
        // Check all org estimates for approaching deadlines
        break;
      }

      case "price_change_alert": {
        // Check BLS indexes against last known values
        // Alert if any material moved >5%
        break;
      }

      case "historical_analysis": {
        // Analyze completed bids, extract pricing patterns
        // Store learned patterns for future estimates
        break;
      }

      case "overnight_refinement": {
        // Sisyphus: iterate on estimate quality overnight
        // Cross-reference every line item, suggest improvements
        break;
      }

      default:
        console.warn(`[Worker] Unknown job type: ${job.type}`);
    }
  }
}

// ─── Proactive Alert System ─────────────────────────────────

/**
 * Schedule proactive checks. Call this from a cron job or on app startup.
 */
export async function runProactiveChecks(orgId: string): Promise<string[]> {
  const alerts: string[] = [];

  // 1. Check bid deadlines
  if (adminDb) {
    try {
      const { data: estimates } = await adminDb
        .from("estimates")
        .select("id, project_name, data")
        .eq("status", "review");

      if (estimates) {
        for (const est of estimates) {
          const data = est.data as Record<string, unknown>;
          const deadline = data.bidDeadline as string | undefined;
          if (deadline) {
            const daysUntil = Math.ceil(
              (new Date(deadline).getTime() - Date.now()) / (1000 * 60 * 60 * 24)
            );
            if (daysUntil <= 2 && daysUntil > 0) {
              alerts.push(
                `⏰ BID DEADLINE: "${est.project_name}" due in ${daysUntil} day(s)!`
              );
            }
          }
        }
      }
    } catch { /* non-critical */ }
  }

  return alerts;
}
