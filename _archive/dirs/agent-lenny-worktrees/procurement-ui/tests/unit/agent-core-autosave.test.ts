import { beforeEach, describe, expect, it, vi } from "vitest";

const mockMessagesCreate = vi.fn();
const executeToolMock = vi.fn();

vi.mock("@anthropic-ai/sdk", () => ({
  default: class MockAnthropic {
    messages = {
      create: mockMessagesCreate,
    };
  },
}));

vi.mock("../../src/lib/agent/memory", () => ({
  AgentMemory: class {
    async getRelevantContext() {
      return "";
    }
  },
}));

vi.mock("../../src/lib/agent/sandbox", () => ({
  createSandboxedTools: (tools: any[]) => tools,
  loadCredits: async () => 100,
}));

vi.mock("../../src/lib/agent/tools", () => ({
  TOOL_DEFINITIONS: [
    {
      name: "edit_line_item",
      description: "Edit a line item",
      input_schema: { type: "object", properties: {} },
    },
    {
      name: "save_estimate",
      description: "Persist estimate",
      input_schema: { type: "object", properties: {} },
    },
  ],
  isMutatingTool: (toolName: string) => toolName === "edit_line_item",
  executeTool: (...args: unknown[]) => executeToolMock(...args),
}));

import { runAgent } from "../../src/lib/agent/core";

describe("agent core autosave contract", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("auto-persists after mutating tool calls even without explicit save_estimate", async () => {
    mockMessagesCreate
      .mockResolvedValueOnce({
        stop_reason: "tool_use",
        content: [
          {
            type: "tool_use",
            id: "tool_1",
            name: "edit_line_item",
            input: { item_index: 0, quantity: 5 },
          },
        ],
      })
      .mockResolvedValueOnce({
        stop_reason: "end_turn",
        content: [{ type: "text", text: "Updated." }],
      });

    executeToolMock.mockImplementation(async (toolName: string, _input: any, ctx: any) => {
      if (toolName === "edit_line_item") {
        ctx.data.total = 12345;
        ctx.dirty = true;
        return { result: "edited", ctx };
      }

      if (toolName === "save_estimate") {
        ctx.dirty = false;
        return { result: "✅ Estimate saved.", ctx };
      }

      return { result: "noop", ctx };
    });

    const result = await runAgent("change qty", [], {
      estimateId: "est-1",
      userId: "user-1",
      data: { lineItems: [{ quantity: 1 }], total: 100 },
      dirty: false,
    });

    expect(result.dirty).toBe(false);
    expect(result.updatedEstimate).toBeNull();
    expect(result.toolCalls.some((c) => c.tool === "save_estimate" && c.input?.reason === "edit_line_item")).toBe(true);
  });

  it("keeps dirty state when autosave fails so caller can fallback-persist", async () => {
    mockMessagesCreate
      .mockResolvedValueOnce({
        stop_reason: "tool_use",
        content: [
          {
            type: "tool_use",
            id: "tool_1",
            name: "edit_line_item",
            input: { item_index: 0, quantity: 7 },
          },
        ],
      })
      .mockResolvedValueOnce({
        stop_reason: "end_turn",
        content: [{ type: "text", text: "Done." }],
      });

    executeToolMock.mockImplementation(async (toolName: string, _input: any, ctx: any) => {
      if (toolName === "edit_line_item") {
        ctx.data.total = 777;
        ctx.dirty = true;
        return { result: "edited", ctx };
      }

      if (toolName === "save_estimate") {
        return { result: "❌ Save failed: db unavailable", ctx };
      }

      return { result: "noop", ctx };
    });

    const result = await runAgent("change qty", [], {
      estimateId: "est-2",
      userId: "user-2",
      data: { lineItems: [{ quantity: 1 }], total: 100 },
      dirty: false,
    });

    expect(result.dirty).toBe(true);
    expect(result.updatedEstimate).toBeTruthy();

    const autoSaveCalls = result.toolCalls.filter((c) => c.tool === "save_estimate");
    expect(autoSaveCalls.length).toBeGreaterThanOrEqual(2);
    expect(autoSaveCalls.some((c) => c.input?.reason === "finalize")).toBe(true);
  });
});
