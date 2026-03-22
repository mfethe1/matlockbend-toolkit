/**
 * /api/agent/chat — BuildBid's embedded AI agent
 *
 * This replaces the old /api/chat with a real tool-use agent.
 * Architecture: OpenClaw-style tool loop, sandboxed to Supabase + cost DB.
 *
 * POST { estimateId, message, history? }
 * → { reply, toolCalls, updatedEstimate?, dirty }
 */

import { NextRequest, NextResponse } from "next/server";
import { createClient } from "@supabase/supabase-js";
import { createServerClient } from "@supabase/ssr";
import { cookies } from "next/headers";
import { adminDb } from "@/lib/db";
import { runAgent, type AgentMessage } from "@/lib/agent/core";
import { type EstimateContext } from "@/lib/agent/tools";
import { getPersistedEstimate, persistEstimateRevisioned } from "@/lib/estimate-storage";
import { appendEstimateAgentEvent } from "@/lib/estimate-agent-events";

export async function POST(request: NextRequest) {
  try {
    // ── Auth ──────────────────────────────────────────────────────
    const authHeader = request.headers.get("Authorization");
    const bearerToken = authHeader?.startsWith("Bearer ") ? authHeader.slice(7) : null;
    let userId: string | null = null;

    if (bearerToken) {
      const supabase = createClient(
        process.env.NEXT_PUBLIC_SUPABASE_URL!,
        process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!
      );
      const { data } = await supabase.auth.getUser(bearerToken);
      userId = data.user?.id ?? null;
    } else {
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
    }

    // Allow unauthenticated access for demo estimates
    const { estimateId, message, history = [] } = await request.json();

    if (!estimateId || !message) {
      return NextResponse.json(
        { error: "estimateId and message required" },
        { status: 400 }
      );
    }

    // ── Load estimate ────────────────────────────────────────────
    const persistedEstimate = await getPersistedEstimate(estimateId);
    if (!persistedEstimate) {
      return NextResponse.json(
        { error: "Estimate not found" },
        { status: 404 }
      );
    }

    const estimateData = persistedEstimate;
    const baseRevision =
      typeof estimateData.revision === "number"
        ? Math.max(0, Math.floor(estimateData.revision))
        : 0;

    // ── Build context ────────────────────────────────────────────
    const ctx: EstimateContext = {
      estimateId,
      userId: userId || "anonymous",
      data: JSON.parse(JSON.stringify(estimateData)), // Deep clone
      dirty: false,
      revision: baseRevision,
    };

    // ── Run agent ────────────────────────────────────────────────
    const result = await runAgent(
      message,
      history as AgentMessage[],
      ctx
    );

    // ── Log tool usage for audit trail ───────────────────────────
    if (result.toolCalls.length > 0) {
      console.log(
        `[Agent] ${result.toolCalls.length} tool calls for estimate ${estimateId}:`,
        result.toolCalls.map((tc) => tc.tool).join(", ")
      );

      // Store audit log in Supabase
      if (adminDb) {
        try {
          await adminDb.from("ai_calculation_logs").insert({
            estimate_id: estimateId,
            user_id: userId,
            action: "agent_chat",
            input_data: {
              message,
              toolCalls: result.toolCalls.map((tc) => ({ tool: tc.tool, input: tc.input })),
            },
            output_data: { reply: result.reply.slice(0, 500), dirty: result.dirty },
          });
        } catch (_) {
          // Non-fatal — audit log failure shouldn't break the chat
        }
      }
    }

    // ── Persist estimate if modified (DB + in-memory cache) ──────────
    let persistedRevision = result.revision ?? baseRevision;

    if (result.dirty && result.updatedEstimate) {
      const saveResult = await persistEstimateRevisioned(result.updatedEstimate, userId, {
        expectedRevision: result.revision,
      });

      if (saveResult.conflict) {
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
        return NextResponse.json(
          { error: saveResult.error || "Failed to persist agent edits" },
          { status: 500 }
        );
      }

      persistedRevision = saveResult.revision;
      result.updatedEstimate.revision = persistedRevision;

      await appendEstimateAgentEvent({
        estimateId,
        actorUserId: userId,
        source: "api.agent.chat",
        eventType: "estimate.agent.turn_saved",
        expectedRevision: result.revision,
        resultingRevision: persistedRevision,
        toolCalls: result.toolCalls,
        mutationSummary: {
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

    return NextResponse.json({
      reply: result.reply,
      toolCalls: result.toolCalls,
      updatedEstimate: result.updatedEstimate,
      dirty: result.dirty,
      revision: persistedRevision,
    });
  } catch (error) {
    console.error("[Agent] Error:", error);
    return NextResponse.json(
      { error: "Agent failed", detail: error instanceof Error ? error.message : String(error) },
      { status: 500 }
    );
  }
}
