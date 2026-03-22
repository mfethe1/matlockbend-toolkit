/**
 * BuildBid Agent Sandbox
 * 
 * Permission boundary that wraps every tool call:
 * - Enforces org-scoped data access
 * - Gates expensive operations on credit balance
 * - Logs every tool invocation for audit
 * - Rate limits per-session
 */

import { adminDb } from "@/lib/db";
import type { AgentTool, ToolCallRecord } from "./runtime";

// ─── Types ───

export interface SandboxContext {
  userId: string;
  orgId: string;
  estimateId?: string;
  creditsAvailable: number;
  sessionId: string;
}

export interface SandboxOptions {
  /** Max tool calls per session (default: 20) */
  maxToolCalls?: number;
  /** Max credits per session (default: 10) */
  maxCreditsPerSession?: number;
}

interface AuditLogEntry {
  session_id: string;
  user_id: string;
  org_id: string;
  tool_name: string;
  input_summary: string;
  output_summary: string;
  credits_used: number;
  duration_ms: number;
  success: boolean;
  error?: string;
  created_at: string;
}

// ─── Sandbox ───

export function createSandboxedTools(
  tools: AgentTool[],
  context: SandboxContext,
  options: SandboxOptions = {}
): AgentTool[] {
  const maxToolCalls = options.maxToolCalls ?? 20;
  const maxCreditsPerSession = options.maxCreditsPerSession ?? 10;

  let toolCallCount = 0;
  let creditsConsumed = 0;

  return tools.map((tool) => ({
    ...tool,
    handler: async (input: Record<string, unknown>) => {
      // ── Rate limit check ──
      toolCallCount++;
      if (toolCallCount > maxToolCalls) {
        throw new Error(
          `Tool call limit reached (${maxToolCalls}). Please start a new conversation.`
        );
      }

      // ── Credit check ──
      const creditCost = tool.creditCost || 0;
      if (creditCost > 0) {
        if (creditsConsumed + creditCost > maxCreditsPerSession) {
          throw new Error(
            `Session credit limit reached. Used ${creditsConsumed}/${maxCreditsPerSession} credits.`
          );
        }
        if (context.creditsAvailable - creditsConsumed < creditCost) {
          throw new Error(
            `Insufficient credits. Need ${creditCost}, have ${context.creditsAvailable - creditsConsumed}. Purchase more at /billing.`
          );
        }
      }

      // ── Inject org context into input ──
      const sandboxedInput = {
        ...input,
        _sandbox: {
          userId: context.userId,
          orgId: context.orgId,
          estimateId: context.estimateId,
        },
      };

      const startMs = Date.now();
      let output: unknown;
      let success = true;
      let error: string | undefined;

      try {
        output = await tool.handler(sandboxedInput);
        creditsConsumed += creditCost;
      } catch (err) {
        success = false;
        error = err instanceof Error ? err.message : String(err);
        throw err;
      } finally {
        const durationMs = Date.now() - startMs;

        // ── Audit log (fire and forget) ──
        logToolCall({
          session_id: context.sessionId,
          user_id: context.userId,
          org_id: context.orgId,
          tool_name: tool.name,
          input_summary: summarizeForLog(input, 500),
          output_summary: summarizeForLog(output, 500),
          credits_used: success ? creditCost : 0,
          duration_ms: durationMs,
          success,
          error,
          created_at: new Date().toISOString(),
        }).catch((logErr) => {
          console.error("[sandbox] Audit log failed:", logErr);
        });
      }

      return output;
    },
  }));
}

// ─── Audit Logging ───

async function logToolCall(entry: AuditLogEntry): Promise<void> {
  if (!adminDb) {
    console.log("[sandbox] Audit (no db):", entry.tool_name, entry.success ? "OK" : "ERR");
    return;
  }

  try {
    await adminDb.from("ai_calculation_logs").insert({
      session_id: entry.session_id,
      user_id: entry.user_id,
      org_id: entry.org_id,
      tool_name: entry.tool_name,
      input_summary: entry.input_summary,
      output_summary: entry.output_summary,
      credits_used: entry.credits_used,
      duration_ms: entry.duration_ms,
      success: entry.success,
      error: entry.error || null,
      created_at: entry.created_at,
    });
  } catch (err) {
    console.error("[sandbox] Failed to write audit log:", err);
  }
}

// ─── Helpers ───

function summarizeForLog(value: unknown, maxLength: number): string {
  if (value === undefined || value === null) return "";
  const str = typeof value === "string" ? value : JSON.stringify(value);
  if (str.length <= maxLength) return str;
  return str.slice(0, maxLength - 3) + "...";
}

/**
 * Load the current credit balance for a user.
 */
export async function loadCredits(userId: string): Promise<number> {
  if (!adminDb) return 999; // Dev mode — unlimited
  try {
    const { data, error } = await adminDb
      .from("profiles")
      .select("credits")
      .eq("id", userId)
      .single();
    if (error || !data) return 0;
    return data.credits || 0;
  } catch {
    return 0;
  }
}

/**
 * Deduct credits after a successful agent run.
 */
export async function deductSessionCredits(
  userId: string,
  amount: number,
  sessionId: string
): Promise<boolean> {
  if (!adminDb || amount <= 0) return true;
  try {
    const { data } = await adminDb
      .from("profiles")
      .select("credits")
      .eq("id", userId)
      .single();

    if (!data || (data.credits || 0) < amount) return false;

    await adminDb
      .from("profiles")
      .update({ credits: (data.credits || 0) - amount })
      .eq("id", userId);

    await adminDb.from("credit_transactions").insert({
      user_id: userId,
      amount: -amount,
      reason: `agent_session:${sessionId}`,
      created_at: new Date().toISOString(),
    });

    return true;
  } catch {
    return false;
  }
}
