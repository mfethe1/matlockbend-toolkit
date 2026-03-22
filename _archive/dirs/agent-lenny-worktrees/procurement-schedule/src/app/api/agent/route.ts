import { NextRequest, NextResponse } from "next/server";
import { createClient } from "@supabase/supabase-js";
import { createServerClient } from "@supabase/ssr";
import { cookies } from "next/headers";
import { runAgent as runAgentCore } from "@/lib/agent/core";
import type { AgentMessage } from "@/lib/agent/core";
import { adminDb } from "@/lib/db";
import { getPersistedEstimate, persistEstimateRevisioned } from "@/lib/estimate-storage";
import { appendEstimateAgentEvent } from "@/lib/estimate-agent-events";
import {
  checkAgentDispense,
  createAgentSession,
  releaseLaneLock,
  validateTenantCredential,
} from "@/lib/agent/security";

export async function POST(request: NextRequest) {
  // Outer-scope vars needed for finally-style cleanup
  let _tenantId = "demo-user";
  let _agentType = "buildbid-core";

  try {
    // ─── Auth ───────────────────────────────────────────
    let userId: string | null = null;
    let userCredits = 100;

    const authHeader = request.headers.get("Authorization");
    const bearerToken = authHeader?.startsWith("Bearer ") ? authHeader.slice(7) : null;

    if (bearerToken && process.env.NEXT_PUBLIC_SUPABASE_URL?.startsWith("http")) {
      try {
        const supabase = createClient(
          process.env.NEXT_PUBLIC_SUPABASE_URL!,
          process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!
        );
        const { data } = await supabase.auth.getUser(bearerToken);
        userId = data.user?.id ?? null;
      } catch { /* auth optional */ }
    } else if (process.env.NEXT_PUBLIC_SUPABASE_URL?.startsWith("http")) {
      try {
        const cookieStore = await cookies();
        const supabase = createServerClient(
          process.env.NEXT_PUBLIC_SUPABASE_URL!,
          process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
          {
            cookies: {
              getAll: () => cookieStore.getAll(),
              setAll: (toSet) =>
                toSet.forEach(({ name, value, options }) =>
                  cookieStore.set(name, value, options)
                ),
            },
          }
        );
        const { data } = await supabase.auth.getUser();
        userId = data.user?.id ?? null;
      } catch { /* auth optional */ }
    }

    if (userId && adminDb) {
      try {
        const { data: profile } = await adminDb
          .from("profiles")
          .select("credits")
          .eq("id", userId)
          .single();
        if (profile) userCredits = profile.credits || 100;
      } catch { /* use default */ }
    }

    if (!userId) userId = "demo-user";

    // ─── Security Gate (H22) ────────────────────────────
    // tenantId = userId (each user is their own tenant in the current model)
    const tenantId = userId;
    const agentType = "buildbid-core";
    _tenantId = tenantId;
    _agentType = agentType;

    // issuedAt can be sent by the client as part of a signed session;
    // fall back to now (new session per request) for backward compat.
    const requestedIssuedAt = (request.headers.get("x-agent-issued-at") &&
      Number(request.headers.get("x-agent-issued-at"))) || Date.now();

    const session = createAgentSession({
      tenantId,
      agentType,
      issuedAt: requestedIssuedAt,
    });

    const dispenseCheck = checkAgentDispense({ session, action: "chat" });

    if (!dispenseCheck.allowed) {
      return NextResponse.json(
        { error: dispenseCheck.reason },
        { status: dispenseCheck.statusCode ?? 403 }
      );
    }

    // ─── Parse Request ──────────────────────────────────
    const { estimateId, message, history = [], connectorTenantId } = await request.json();
    const mockMode = request.headers.get("x-agent-mock") === "1" || process.env.NODE_ENV === "test";

    if (!message) {
      releaseLaneLock(tenantId, agentType);
      return NextResponse.json({ error: "message required" }, { status: 400 });
    }

    // ─── Tenant-Scoped Connector Credential Check ───────
    // If caller supplies a connectorTenantId (from a stored OAuth token record),
    // validate it matches the session tenant before any connector is accessed.
    if (connectorTenantId !== undefined) {
      const credCheck = validateTenantCredential({
        sessionTenantId: tenantId,
        credentialTenantId: connectorTenantId,
      });
      if (!credCheck.valid) {
        releaseLaneLock(tenantId, agentType);
        return NextResponse.json({ error: credCheck.reason }, { status: 403 });
      }
    }

    if (mockMode) {
      releaseLaneLock(tenantId, agentType);
      return NextResponse.json({
        reply: "BuildBid agent test mode: received your question and prepared a mock response.",
        toolCalls: [],
        creditsUsed: 0,
        updatedEstimate: null,
        mutationsApplied: false,
      });
    }

    if (!process.env.ANTHROPIC_API_KEY) {
      releaseLaneLock(tenantId, agentType);
      return NextResponse.json(
        {
          reply:
            "BuildBid agent is currently unavailable in this environment. Configure ANTHROPIC_API_KEY to enable live responses.",
        },
        { status: 500 }
      );
    }

    // ─── Load Estimate Data ─────────────────────────────
    let estimateData: unknown = null;

    if (estimateId) {
      estimateData = await getPersistedEstimate(estimateId);
    }

    // ─── Build Context ──────────────────────────────────
    if (process.env.NODE_ENV === "test") {
      releaseLaneLock(tenantId, agentType);
      return NextResponse.json({
        reply:
          "BuildBid agent test mode: received your question and queued local mock response.",
        toolCalls: [],
        creditsUsed: 0,
        updatedEstimate: null,
        mutationsApplied: false,
      });
    }

    const baseRevision =
      estimateData && typeof (estimateData as { revision?: unknown }).revision === "number"
        ? Math.max(0, Math.floor((estimateData as { revision?: number }).revision ?? 0))
        : 0;

    const ctx = {
      data: estimateData || { lineItems: [] },
      estimateId: estimateId || "none",
      userId: userId || "anonymous",
      dirty: false,
      revision: baseRevision,
    };

    // ─── Run Agent (core.ts — tool-use loop) ────────────
    const agentHistory: AgentMessage[] = (history || []).map((h: any) => ({
      role: h.role as "user" | "assistant",
      content: h.content,
    }));

    const result = await runAgentCore(message, agentHistory, ctx);

    // ─── Persist Estimate Updates ───────────────────────
    let persistedRevision = result.revision ?? baseRevision;

    if (result.dirty && estimateId && result.updatedEstimate) {
      const saveResult = await persistEstimateRevisioned(result.updatedEstimate, userId, {
        expectedRevision: result.revision,
      });

      if (saveResult.conflict) {
        releaseLaneLock(tenantId, agentType);
        return NextResponse.json(
          {
            error: "Estimate changed during agent turn. Reload and retry.",
            code: "REVISION_CONFLICT",
            currentRevision: saveResult.currentRevision ?? null,
          },
          { status: 409 }
        );
      }

      if (!saveResult.ok) {
        releaseLaneLock(tenantId, agentType);
        return NextResponse.json({ error: saveResult.error || "Failed to persist agent edits" }, { status: 500 });
      }

      persistedRevision = saveResult.revision;
      result.updatedEstimate.revision = persistedRevision;

      await appendEstimateAgentEvent({
        estimateId,
        actorUserId: userId,
        source: "api.agent",
        eventType: "estimate.agent.turn_saved",
        expectedRevision: result.revision,
        resultingRevision: persistedRevision,
        toolCalls: result.toolCalls,
        mutationSummary: {
          dirty: result.dirty,
          lineItemCount: Array.isArray(result.updatedEstimate?.lineItems)
            ? result.updatedEstimate.lineItems.length
            : null,
          total: result.updatedEstimate?.total ?? null,
        },
        metadata: {
          messagePreview: String(message).slice(0, 160),
        },
      });
    }

    releaseLaneLock(tenantId, agentType);
    return NextResponse.json({
      reply: result.reply,
      toolCalls: result.toolCalls,
      creditsUsed: 0,
      updatedEstimate: result.updatedEstimate || null,
      mutationsApplied: result.dirty,
      revision: persistedRevision,
    });
  } catch (error) {
    // Always release the lane lock on error
    try { releaseLaneLock(_tenantId, _agentType); } catch { /* ignore */ }
    console.error("[Agent API] Error:", error);
    return NextResponse.json(
      { error: "Agent failed. Check logs." },
      { status: 500 }
    );
  }
}
