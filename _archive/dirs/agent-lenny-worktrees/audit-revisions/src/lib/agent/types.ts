/**
 * Agent Type Definitions — shared across runtime, tools, and sandbox.
 */

// ── Tool System ────────────────────────────────────────────────────────────

export interface ToolDefinition {
  name: string;
  description: string;
  input_schema: Record<string, unknown>;
  /** Max execution time in ms before the tool is killed */
  timeoutMs?: number;
  /** Credit cost per invocation (default: 1) */
  creditCost?: number;
  /** Whether this tool modifies state (triggers audit logging) */
  mutates?: boolean;
}

export interface ToolResult {
  success: boolean;
  data?: unknown;
  error?: string;
  /** If the tool mutated the estimate, return the updated data */
  updatedEstimate?: unknown;
}

export type ToolHandler = (
  input: Record<string, unknown>,
  context: AgentContext
) => Promise<ToolResult>;

export interface RegisteredTool {
  definition: ToolDefinition;
  handler: ToolHandler;
}

// ── Agent Context ──────────────────────────────────────────────────────────

export interface AgentContext {
  /** Authenticated user ID */
  userId: string;
  /** The estimate being worked on */
  estimateId: string;
  /** Current estimate data (mutable — tools can update this) */
  estimateData: any;
  /** Organization ID for multi-tenant scoping (future) */
  orgId?: string;
  /** Remaining credits for this request */
  creditsRemaining: number;
  /** Audit log entries accumulated during this request */
  auditLog: AuditEntry[];
  /** Number of tool calls executed so far in this turn */
  toolCallCount: number;
  /** Maximum tool calls allowed per request */
  maxToolCalls: number;
}

// ── Audit Trail ────────────────────────────────────────────────────────────

export interface AuditEntry {
  timestamp: string;
  toolName: string;
  input: Record<string, unknown>;
  result: "success" | "error" | "denied";
  detail?: string;
  /** Duration in ms */
  durationMs: number;
  /** Credit cost charged */
  creditCost: number;
}

// ── Agent Response ─────────────────────────────────────────────────────────

export interface AgentResponse {
  /** The agent's text reply to show the user */
  reply: string;
  /** Updated estimate data (if any tools mutated it) */
  updatedEstimate?: unknown;
  /** Whether any mutations were applied */
  mutationsApplied: boolean;
  /** Tool calls that were executed */
  toolCalls: Array<{
    name: string;
    input: Record<string, unknown>;
    result: ToolResult;
  }>;
  /** Audit trail for this request */
  audit: AuditEntry[];
  /** Total credits consumed */
  creditsUsed: number;
  /** Stop reason */
  stopReason: "complete" | "max_turns" | "error" | "credit_limit";
}
