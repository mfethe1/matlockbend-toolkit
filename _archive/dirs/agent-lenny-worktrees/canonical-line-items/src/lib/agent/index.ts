/**
 * BuildBid Agent — Module Exports
 *
 * Two agent implementations:
 *   - core.ts: Tool-use loop with 12 construction tools (primary)
 *   - runtime.ts: Generic agent runner with config-based tools
 *
 * The /api/agent route uses core.ts (construction-specific).
 * The /api/chat route uses runtime.ts (config-driven).
 */

// Primary agent (construction-specific)
export { runAgent, type AgentMessage, type AgentResponse } from "./core";

// Generic runtime
export { runAgent as runAgentGeneric, type AgentConfig, type AgentResult, type AgentTool, type ToolCallRecord } from "./runtime";
