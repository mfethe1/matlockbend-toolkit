/**
 * Agent Dispensing Security Controls (H22)
 *
 * Provides:
 * 1. Kill-switch  — AGENT_KILL_SWITCH=true blocks all dispatch (503)
 * 2. TTL control  — agent sessions expire after AGENT_SESSION_TTL_MS (default 30 min)
 * 3. Lane locks   — per-tenant/per-agent in-memory mutex (prevents duplicate runs)
 * 4. Tenant scope — credentials validated against tenant context before connector access
 * 5. Audit trail  — structured log for every invocation
 */

import * as fs from "fs";
import * as path from "path";

// ─── Config ────────────────────────────────────────────────────────────────

const KILL_SWITCH = process.env.AGENT_KILL_SWITCH === "true";
const SESSION_TTL_MS =
  Number(process.env.AGENT_SESSION_TTL_MS) || 30 * 60 * 1000; // 30 min default
const AUDIT_LOG_PATH =
  process.env.AGENT_AUDIT_LOG ||
  path.join(process.cwd(), "logs", "agent-audit.jsonl");

// ─── Types ─────────────────────────────────────────────────────────────────

export interface AgentSession {
  sessionId: string;
  tenantId: string;
  agentType: string;
  issuedAt: number; // epoch ms
}

export interface AgentDispenseRequest {
  session: AgentSession;
  action: string;
  connectorType?: string; // e.g. "procore", "outlook"
}

export interface AgentDispenseResult {
  allowed: boolean;
  reason?: string;
  statusCode?: number;
}

export type AuditEntry = {
  timestamp: string;
  tenant_id: string;
  agent_type: string;
  action: string;
  session_id: string;
  allowed: boolean;
  reason?: string;
};

// ─── Lane Locks (in-memory mutex per tenant+agentType) ─────────────────────

const _activeLocks = new Map<string, boolean>();

function lockKey(tenantId: string, agentType: string): string {
  return `${tenantId}::${agentType}`;
}

/**
 * Try to acquire an exclusive lane lock for a tenant+agentType.
 * Returns true if acquired, false if already locked (concurrent run in progress).
 */
export function acquireLaneLock(tenantId: string, agentType: string): boolean {
  const key = lockKey(tenantId, agentType);
  if (_activeLocks.get(key)) return false;
  _activeLocks.set(key, true);
  return true;
}

/**
 * Release lane lock. Must be called after agent run completes or errors.
 */
export function releaseLaneLock(tenantId: string, agentType: string): void {
  _activeLocks.delete(lockKey(tenantId, agentType));
}

/**
 * Check if lane lock is held (for testing/visibility).
 */
export function isLaneLocked(tenantId: string, agentType: string): boolean {
  return _activeLocks.get(lockKey(tenantId, agentType)) === true;
}

// ─── Audit Trail ───────────────────────────────────────────────────────────

/**
 * Write a structured audit entry to the JSONL log file.
 * Silently skips if log dir can't be created (e.g. read-only test env).
 */
export function writeAuditEntry(entry: AuditEntry): void {
  try {
    const dir = path.dirname(AUDIT_LOG_PATH);
    if (!fs.existsSync(dir)) {
      fs.mkdirSync(dir, { recursive: true });
    }
    fs.appendFileSync(AUDIT_LOG_PATH, JSON.stringify(entry) + "\n", "utf8");
  } catch {
    // Non-fatal: don't break agent dispatch because of logging failure
  }
}

// ─── TTL Validation ────────────────────────────────────────────────────────

/**
 * Returns true if the session is still within its TTL window.
 */
export function isSessionValid(session: AgentSession): boolean {
  const age = Date.now() - session.issuedAt;
  return age < SESSION_TTL_MS;
}

// ─── Tenant Credential Validation ──────────────────────────────────────────

/**
 * Validate that a connector credential belongs to the requesting tenant.
 *
 * In production this would query Supabase/DB for tenant-owned credentials.
 * Here we enforce that the credentialTenantId must match the session tenantId,
 * and the credential must not be expired.
 */
export function validateTenantCredential(opts: {
  sessionTenantId: string;
  credentialTenantId: string;
  credentialIssuedAt?: number;
}): { valid: boolean; reason?: string } {
  if (opts.sessionTenantId !== opts.credentialTenantId) {
    return {
      valid: false,
      reason: `Cross-tenant credential access blocked: session=${opts.sessionTenantId} credential=${opts.credentialTenantId}`,
    };
  }
  if (
    opts.credentialIssuedAt !== undefined &&
    Date.now() - opts.credentialIssuedAt > SESSION_TTL_MS
  ) {
    return {
      valid: false,
      reason: "Connector credential TTL expired",
    };
  }
  return { valid: true };
}

// ─── Main Gate ─────────────────────────────────────────────────────────────

/**
 * Central security gate for agent dispensing.
 * Call before invoking any agent or connector.
 *
 * Checks (in order):
 *   1. Kill-switch
 *   2. Session TTL
 *   3. Lane lock
 *
 * Writes an audit entry for every invocation attempt (allowed or denied).
 *
 * IMPORTANT: caller MUST call releaseLaneLock() after the agent run completes.
 */
export function checkAgentDispense(
  req: AgentDispenseRequest
): AgentDispenseResult {
  const { session, action } = req;
  let result: AgentDispenseResult;

  // 1. Kill-switch
  if (KILL_SWITCH) {
    result = {
      allowed: false,
      reason: "AGENT_KILL_SWITCH is active — all agent dispensing blocked",
      statusCode: 503,
    };
  }
  // 2. TTL
  else if (!isSessionValid(session)) {
    result = {
      allowed: false,
      reason: `Session TTL expired (issuedAt=${session.issuedAt}, ttl=${SESSION_TTL_MS}ms)`,
      statusCode: 401,
    };
  }
  // 3. Lane lock
  else if (!acquireLaneLock(session.tenantId, session.agentType)) {
    result = {
      allowed: false,
      reason: `Lane lock held: agent ${session.agentType} already running for tenant ${session.tenantId}`,
      statusCode: 429,
    };
  }
  // All checks passed
  else {
    result = { allowed: true };
  }

  // Audit every attempt
  writeAuditEntry({
    timestamp: new Date().toISOString(),
    tenant_id: session.tenantId,
    agent_type: session.agentType,
    action,
    session_id: session.sessionId,
    allowed: result.allowed,
    reason: result.reason,
  });

  return result;
}

// ─── Convenience: Build session from userId + agentType ───────────────────

/**
 * Create a fresh agent session (call at the top of the API route).
 * In production, issuedAt would come from a signed token/DB record.
 */
export function createAgentSession(opts: {
  tenantId: string;
  agentType: string;
  sessionId?: string;
  issuedAt?: number;
}): AgentSession {
  return {
    sessionId: opts.sessionId ?? crypto.randomUUID(),
    tenantId: opts.tenantId,
    agentType: opts.agentType,
    issuedAt: opts.issuedAt ?? Date.now(),
  };
}
