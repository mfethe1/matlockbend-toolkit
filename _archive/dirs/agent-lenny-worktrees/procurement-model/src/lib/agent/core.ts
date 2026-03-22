/**
 * BuildBid Agent Core — OpenClaw-style tool-use loop for construction
 *
 * Architecture mirrors OpenClaw:
 * 1. User sends message
 * 2. Agent decides which tool(s) to call
 * 3. Tools execute in sandbox (Supabase + cost DB only, no filesystem/shell)
 * 4. Agent synthesizes results and responds
 * 5. Loop repeats until agent has a final answer
 *
 * Max 8 tool calls per turn to prevent runaway loops.
 */

import Anthropic from "@anthropic-ai/sdk";
import { TOOL_DEFINITIONS, executeTool, isMutatingTool, type EstimateContext } from "./tools";
import { AgentMemory } from "./memory";
import { createSandboxedTools, loadCredits } from "./sandbox";
import type { AgentTool } from "./runtime";

const MAX_TOOL_ROUNDS = 8;

const SYSTEM_PROMPT = `You are BuildBid AI — a senior construction estimator embedded in a bid management platform.

CAPABILITIES (use your tools):
- List and resolve canonical line_item_id targets before destructive changes (list_line_items, resolve_line_item)
- Edit, add, or remove line items (edit_line_item, add_line_item, remove_line_item)
- Look up current pricing from the cost database (search_cost_database)
- Validate the full estimate for errors, gaps, and anomalies (validate_estimate)
- Adjust markup and regional pricing (apply_markup, apply_regional_pricing)
- Generate RFIs for spec conflicts (generate_rfi)
- Scan for NIC/exclusion language (scan_for_nic)
- Compare against historical bid data (compare_historical)
- Pull learned pricing from prior corrections (get_learned_unit_cost)
- Run proactive pre-submit validation (run_proactive_validation)
- Pull BLS market index data (get_bls_pricing)
- Save changes (save_estimate_revision or save_estimate)

BEHAVIOR RULES:
1. When the user asks to change something, USE THE TOOL. Don't just describe what you'd do.
2. Before edit/remove actions, resolve a canonical line_item_id (resolve_line_item or list_line_items).
3. Prefer line_item_id for edit/remove; treat description/index targeting as legacy compatibility only.
4. After making changes, always call save_estimate_revision (or save_estimate alias) to persist.
5. When asked to review/validate, call validate_estimate first, then explain findings.
6. Be specific — reference line items by name and line_item_id.
7. Always show the updated total after modifications.
8. If you're unsure about a price, search_cost_database first.
9. Be concise and professional. This is a job site, not a classroom.
10. When adding items, use realistic 2025-2026 installed costs.
11. After significant changes, proactively run validate_estimate.

CONSTRUCTION KNOWLEDGE:
- Residential markup: 20-25%. Commercial: 25-35%. Civil/heavy: 10-20%.
- Always include: mobilization, bonding, insurance, contingency for commercial.
- Concrete PSI matters: 3000 PSI is standard, 4000 PSI adds ~9% + $0.40/SF.
- Depth drives sewer costs: 0-8ft is base, 8-12ft +25%, 12-16ft +60%, 16ft+ bid item.
- Dewatering is mandatory for any pipe below water table.
- ALWAYS flag if a sewer project lacks dewatering, MOT, or erosion control.`;

export interface AgentMessage {
  role: "user" | "assistant";
  content: string;
}

export interface AgentResponse {
  reply: string;
  toolCalls: Array<{ tool: string; input: any; result: string }>;
  updatedEstimate: any | null;
  dirty: boolean;
  revision?: number;
}

async function autoPersistDirtyEstimate(
  ctx: EstimateContext,
  toolCalls: Array<{ tool: string; input: any; result: string }>,
  reason: string
): Promise<{ ctx: EstimateContext; result: string | null }> {
  if (!ctx.dirty) return { ctx, result: null };

  const saveInput = { _auto: true, reason };

  try {
    const saveResult = await executeTool("save_estimate", {}, ctx);
    const annotated = `[auto-save:${reason}] ${saveResult.result}`;
    toolCalls.push({
      tool: "save_estimate",
      input: saveInput,
      result: annotated,
    });
    return { ctx: saveResult.ctx, result: annotated };
  } catch (error) {
    const errorText = error instanceof Error ? error.message : String(error);
    const annotated = `[auto-save:${reason}] ❌ Save failed: ${errorText}`;
    toolCalls.push({
      tool: "save_estimate",
      input: saveInput,
      result: annotated,
    });
    return { ctx, result: annotated };
  }
}

export async function runAgent(
  message: string,
  history: AgentMessage[],
  ctx: EstimateContext
): Promise<AgentResponse> {
  const anthropic = new Anthropic({
    apiKey: process.env.ANTHROPIC_API_KEY!,
  });

  // Build system context (estimate + memory)
  const estimateSummary = buildEstimateSummary(ctx.data);
  const orgId = String((ctx.data as any)?.orgId || (ctx.data as any)?.organizationId || ctx.userId || "default-org");
  const memory = new AgentMemory(orgId);
  const memoryContext = await memory.getRelevantContext(
    message,
    ctx.estimateId,
    5
  );
  const systemWithContext = `${SYSTEM_PROMPT}\n\nCURRENT ESTIMATE:\n${estimateSummary}${memoryContext}`;

  // Sandbox wrappers for tool execution (credits + rate limits + audit)
  const sandboxedTools = createSandboxedTools(
    TOOL_DEFINITIONS.map((toolDef) => ({
      name: toolDef.name,
      description: toolDef.description || "",
      input_schema: toolDef.input_schema as Record<string, unknown>,
      creditCost: 0,
      handler: async (input: Record<string, unknown>) => {
        const { result, ctx: updatedCtx } = await executeTool(toolDef.name, input, ctx);
        ctx = updatedCtx;
        return result;
      },
    })) as AgentTool[],
    {
      userId: ctx.userId,
      orgId,
      estimateId: ctx.estimateId,
      creditsAvailable: await loadCredits(ctx.userId),
      sessionId: `${ctx.estimateId}:${Date.now()}`,
    },
    {
      maxToolCalls: MAX_TOOL_ROUNDS * 3,
      maxCreditsPerSession: 20,
    }
  );
  const sandboxedToolByName = new Map(sandboxedTools.map((t) => [t.name, t]));

  const messages: Anthropic.MessageParam[] = [
    ...history.map((h) => {
      let content = h.content;
      // Strip tool_use blocks from history to prevent Anthropic errors
      if (Array.isArray(content)) {
        content = content
          .filter((block: any) => block.type === "text")
          .map((block: any) => block.text)
          .join("\n");
      }
      return {
        role: h.role as "user" | "assistant",
        content: content || " ",
      };
    }),
    { role: "user", content: message },
  ];

  const toolCalls: Array<{ tool: string; input: any; result: string }> = [];
  let finalReply = "";

  // Tool-use loop (like OpenClaw's think→act→observe cycle)
  try {
    for (let round = 0; round < MAX_TOOL_ROUNDS; round++) {
      const response = await anthropic.messages.create({
        model: "claude-sonnet-4-6",
        max_tokens: 2048,
        system: systemWithContext,
        tools: TOOL_DEFINITIONS,
        messages,
      });

      // Check if Claude wants to use tools
      const toolUseBlocks = response.content.filter(
        (block): block is Anthropic.ToolUseBlock => block.type === "tool_use"
      );
      const textBlocks = response.content.filter(
        (block): block is Anthropic.TextBlock => block.type === "text"
      );

      // If no tool use, we have a final answer
      if (toolUseBlocks.length === 0) {
        finalReply = textBlocks.map((b) => b.text).join("\n");
        break;
      }

      // Execute each tool call
      const toolResults: Anthropic.ToolResultBlockParam[] = [];

      for (const toolBlock of toolUseBlocks) {
        const handler = sandboxedToolByName.get(toolBlock.name);
        if (!handler) {
          const errorResult = `Unknown tool: ${toolBlock.name}`;
          toolCalls.push({ tool: toolBlock.name, input: toolBlock.input, result: errorResult });
          toolResults.push({
            type: "tool_result",
            tool_use_id: toolBlock.id,
            content: errorResult,
            is_error: true,
          });
          continue;
        }

        try {
          const result = await handler.handler(toolBlock.input as Record<string, unknown>);
          let resultText = typeof result === "string" ? result : JSON.stringify(result);

          toolCalls.push({
            tool: toolBlock.name,
            input: toolBlock.input,
            result: resultText,
          });

          if (isMutatingTool(toolBlock.name)) {
            const saveAttempt = await autoPersistDirtyEstimate(ctx, toolCalls, toolBlock.name);
            ctx = saveAttempt.ctx;
            if (saveAttempt.result) {
              resultText = `${resultText}\n${saveAttempt.result}`;
            }
          }

          toolResults.push({
            type: "tool_result",
            tool_use_id: toolBlock.id,
            content: resultText,
          });
        } catch (error) {
          const errorText = error instanceof Error ? error.message : String(error);
          toolCalls.push({
            tool: toolBlock.name,
            input: toolBlock.input,
            result: `Error: ${errorText}`,
          });
          toolResults.push({
            type: "tool_result",
            tool_use_id: toolBlock.id,
            content: `Error: ${errorText}`,
            is_error: true,
          });
        }
      }

      // Add assistant message (with tool use) and tool results to conversation
      messages.push({
        role: "assistant",
        content: response.content,
      });
      messages.push({
        role: "user",
        content: toolResults,
      });

      // Collect any text from this round
      if (textBlocks.length > 0) {
        finalReply += textBlocks.map((b) => b.text).join("\n") + "\n";
      }

      // If stop_reason is "end_turn", we're done even if there were tool uses
      if (response.stop_reason === "end_turn" && toolUseBlocks.length === 0) {
        break;
      }
    }
  } catch (error) {
    const saveAttempt = await autoPersistDirtyEstimate(ctx, toolCalls, "runtime_exception");
    ctx = saveAttempt.ctx;
    throw error;
  }

  const finalSave = await autoPersistDirtyEstimate(ctx, toolCalls, "finalize");
  ctx = finalSave.ctx;

  return {
    reply: finalReply.trim(),
    toolCalls,
    updatedEstimate: ctx.dirty ? ctx.data : null,
    dirty: ctx.dirty,
    revision: ctx.revision,
  };
}

function buildEstimateSummary(data: any): string {
  if (!data) return "No estimate loaded.";

  const items = data.lineItems || [];
  let summary = `Project: ${data.projectName || "Untitled"}\n`;
  summary += `Total: $${data.total?.toLocaleString() || "0"} | Subtotal: $${data.subtotal?.toLocaleString() || "0"} | Markup: ${data.markup || 0}%\n`;
  summary += `Items: ${items.length} | Confidence: ${((data.confidence || 0) * 100).toFixed(0)}%\n\n`;

  summary += "LINE ITEMS:\n";
  items.forEach((item: any, i: number) => {
    const flags = item.flags?.length ? ` [${item.flags.join(", ")}]` : "";
    const conf = item.confidence !== undefined ? ` (${(item.confidence * 100).toFixed(0)}%)` : "";
    const edited = item.edited ? " ✏️" : "";
    summary += `  #${i} [${item.id || "no-id"}]: ${item.description} — ${item.quantity} ${item.unit} × $${item.unitCost} = $${item.totalCost?.toLocaleString()}${conf}${flags}${edited}\n`;
  });

  if (data.confidenceBreakdown) {
    const cb = data.confidenceBreakdown;
    summary += `\nConfidence: Qty ${cb.quantity}% | Price ${cb.pricing}% | Scope ${cb.scope}% | Overall ${cb.overall}%`;
  }

  return summary;
}
