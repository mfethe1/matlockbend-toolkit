/**
 * Agent End-to-End Integration Tests
 *
 * Tests the full agent loop: message → tool use → response
 * Run with: npx vitest run tests/integration/agent-e2e.test.ts
 */

import { describe, it, expect, vi } from "vitest";
import { runAgent, type AgentConfig } from "../../src/lib/agent/runtime";

// Mock the Anthropic SDK
vi.mock("@anthropic-ai/sdk", () => {
  return {
    default: class {
      messages = {
        create: vi.fn().mockImplementation(async ({ messages, tools }) => {
          const lastMsg = messages[messages.length - 1].content;
          
          if (lastMsg.includes("total cost") && tools?.length > 0) {
            return {
              stop_reason: "tool_use",
              content: [
                {
                  type: "tool_use",
                  id: "call_123",
                  name: "get_estimate_summary",
                  input: {}
                }
              ]
            };
          }
          
          return {
            stop_reason: "end_turn",
            content: [{ type: "text", text: "Hello! I am your AI estimator." }]
          };
        })
      };
    }
  };
});

const MOCK_CONFIG: AgentConfig = {
  systemPrompt: "You are a helpful construction estimator.",
  tools: [
    {
      name: "get_estimate_summary",
      description: "Get a summary of the current estimate",
      input_schema: { type: "object", properties: {} },
      handler: async () => "Estimate total: $160,597.50. High confidence items: 3, Low confidence: 1."
    }
  ]
};

describe("Agent Runtime", () => {
  it("should handle a simple question without tool calls", async () => {
    const response = await runAgent(
      { ...MOCK_CONFIG, tools: [] },
      [],
      "Say hello"
    );

    expect(response.finalResponse).toBeTruthy();
    expect(response.turns).toBe(1);
  }, 30000);

  it("should use a tool when needed", async () => {
    const response = await runAgent(
      MOCK_CONFIG,
      [],
      "What is the total cost of this project?"
    );

    // Note: In the actual loop, after tool_use, it would call Anthropic again with the result.
    // Our mock above returns stop_reason: tool_use the first time.
    expect(response.toolCalls.length).toBeGreaterThan(0);
    expect(response.toolCalls[0].name).toBe("get_estimate_summary");
  }, 30000);
});
