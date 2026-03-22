/**
 * BuildBid Agent Runtime
 * 
 * A proper agent loop with Claude tool use for construction estimation.
 * Replaces the basic single-call chat pattern with an iterative
 * think → tool-call → respond loop.
 */

import Anthropic from "@anthropic-ai/sdk";

// ─── Types ───

export interface AgentTool {
  name: string;
  description: string;
  input_schema: Record<string, unknown>;
  /** Cost in credits per invocation (0 = free) */
  creditCost?: number;
  /** The actual handler function */
  handler: (input: Record<string, unknown>) => Promise<unknown>;
}

export interface AgentConfig {
  model?: string;
  maxTurns?: number;
  systemPrompt: string;
  tools: AgentTool[];
  temperature?: number;
}

export interface AgentMessage {
  role: "user" | "assistant";
  content: string;
}

export interface ToolCallRecord {
  name: string;
  input: Record<string, unknown>;
  output: unknown;
  creditsUsed: number;
  durationMs: number;
}

export interface AgentResult {
  finalResponse: string;
  toolCalls: ToolCallRecord[];
  totalCreditsUsed: number;
  turns: number;
  model: string;
}

// ─── Runtime ───

const DEFAULT_MODEL = "claude-sonnet-4-6";
const DEFAULT_MAX_TURNS = 5;

export async function runAgent(
  config: AgentConfig,
  history: AgentMessage[],
  userMessage: string
): Promise<AgentResult> {
  const anthropic = new Anthropic({
    apiKey: process.env.ANTHROPIC_API_KEY!,
  });

  const model = config.model || DEFAULT_MODEL;
  const maxTurns = config.maxTurns || DEFAULT_MAX_TURNS;

  // Convert our tools to Anthropic format
  const anthropicTools: Anthropic.Tool[] = config.tools.map((t) => ({
    name: t.name,
    description: t.description,
    input_schema: t.input_schema as Anthropic.Tool["input_schema"],
  }));

  // Build initial messages
  const messages: Anthropic.MessageParam[] = [
    ...history.map((h) => {
      let content = h.content;
      if (Array.isArray(content)) {
        content = content
          .filter((block: any) => block.type === "text")
          .map((block: any) => block.text)
          .join("\n");
      }
      return {
        role: h.role as "user" | "assistant",
        content: typeof content === "string" ? content : JSON.stringify(content) || " ",
      };
    }),
    { role: "user", content: userMessage },
  ];

  const toolCalls: ToolCallRecord[] = [];
  let totalCreditsUsed = 0;
  let turns = 0;

  // Create tool handler lookup
  const toolHandlers = new Map<string, AgentTool>();
  for (const tool of config.tools) {
    toolHandlers.set(tool.name, tool);
  }

  // Agent loop
  while (turns < maxTurns) {
    turns++;

    const response = await anthropic.messages.create({
      model,
      max_tokens: 4096,
      system: config.systemPrompt,
      tools: anthropicTools.length > 0 ? anthropicTools : undefined,
      messages,
      temperature: config.temperature ?? 0.3,
    });

    // If the model wants to stop, extract text and return
    if (response.stop_reason === "end_turn" || response.stop_reason === "stop_sequence") {
      const textBlocks = response.content.filter(
        (b): b is Anthropic.TextBlock => b.type === "text"
      );
      const finalText = textBlocks.map((b) => b.text).join("\n");

      return {
        finalResponse: finalText,
        toolCalls,
        totalCreditsUsed,
        turns,
        model,
      };
    }

    // If the model wants to use tools
    if (response.stop_reason === "tool_use") {
      // Add the assistant's response (with tool_use blocks) to messages
      messages.push({ role: "assistant", content: response.content });

      // Process each tool use block
      const toolResults: Anthropic.ToolResultBlockParam[] = [];

      for (const block of response.content) {
        if (block.type !== "tool_use") continue;

        const tool = toolHandlers.get(block.name);
        if (!tool) {
          toolResults.push({
            type: "tool_result",
            tool_use_id: block.id,
            content: `Error: Unknown tool "${block.name}"`,
            is_error: true,
          });
          continue;
        }

        const creditCost = tool.creditCost || 0;
        const startMs = Date.now();

        try {
          const output = await tool.handler(block.input as Record<string, unknown>);
          const durationMs = Date.now() - startMs;

          totalCreditsUsed += creditCost;
          toolCalls.push({
            name: block.name,
            input: block.input as Record<string, unknown>,
            output,
            creditsUsed: creditCost,
            durationMs,
          });

          toolResults.push({
            type: "tool_result",
            tool_use_id: block.id,
            content: typeof output === "string" ? output : JSON.stringify(output),
          });
        } catch (err) {
          const durationMs = Date.now() - startMs;
          const errorMsg = err instanceof Error ? err.message : String(err);

          toolCalls.push({
            name: block.name,
            input: block.input as Record<string, unknown>,
            output: { error: errorMsg },
            creditsUsed: 0, // Don't charge for errors
            durationMs,
          });

          toolResults.push({
            type: "tool_result",
            tool_use_id: block.id,
            content: `Error: ${errorMsg}`,
            is_error: true,
          });
        }
      }

      // Add tool results to messages
      messages.push({ role: "user", content: toolResults });
      continue;
    }

    // Unexpected stop reason — extract what we can
    const textBlocks = response.content.filter(
      (b): b is Anthropic.TextBlock => b.type === "text"
    );
    return {
      finalResponse: textBlocks.map((b) => b.text).join("\n") || "I encountered an unexpected issue. Please try again.",
      toolCalls,
      totalCreditsUsed,
      turns,
      model,
    };
  }

  // Max turns exceeded — return last text
  return {
    finalResponse: "I've reached the maximum number of steps for this request. Here's what I found so far based on the tools I used.",
    toolCalls,
    totalCreditsUsed,
    turns,
    model,
  };
}
