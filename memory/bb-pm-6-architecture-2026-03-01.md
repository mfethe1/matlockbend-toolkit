# BB-PM-6 — Systems Thinking Architecture Review
**Date:** 2026-03-01  
**Agent:** Systems Architect (Lenny)  
**Status:** COMPLETE ✅

---

## 1. System Map

```
┌─────────────────────────────────────────────────────────────────────┐
│                        BUILDBID SYSTEM MAP                          │
└─────────────────────────────────────────────────────────────────────┘

FRONTEND (Next.js 14 App Router)
├── /upload            → Upload blueprints/CAD files
├── /estimate/[id]     → Estimate view + AI agent chat
├── /vision            → Vision pipeline (floor plans, 3D)
├── /dashboard         → Project management
├── /share/[id]        → Public estimate sharing
├── /billing           → Stripe subscription management
└── /world, /demo-3d   → 3D rendering (react-three-fiber)

        ↕ HTTP (Next.js API routes)

NEXT.JS API LAYER (src/app/api/)
├── /upload/*          → Presign S3/R2, batch ingestion
├── /estimate/*        → CRUD, markup, export, proposal generation
├── /agent/*           → AI agent chat, job queue, Outlook sync
├── /vision/*          → Gemini/Claude vision (floorplan, 3D extract)
├── /3d/*              → Three.js model gen, quantity extraction
├── /rfi/*             → RFI draft, generation, CRUD
├── /connectors/status → Procore + Outlook health check
├── /stripe/*          → Checkout + webhook (subscriptions)
├── /co-factory/*      → Change order approval workflow
├── /webhooks/email-parse → Incoming email → sub quote parsing
└── /auth/*            → Procore OAuth, Outlook OAuth, Supabase

        ↕

CORE LIB LAYER (src/lib/)
├── AI / Agents
│   ├── agent/core.ts          — Main AI agent loop (Claude tool use)
│   ├── agent/runtime.ts       — AgentTool registry + loop
│   ├── agent/worker.ts        — Background job runner (persistent)
│   ├── agent/tools/           — estimate.ts, cost-lookup.ts
│   ├── ai-reviewer.ts         — Estimate review (Gemini/Claude)
│   ├── gemini-review-gate.ts  — Gemini confidence gate
│   └── estimate-reviewer.ts   — Multi-pass validator
│
├── Estimation Pipeline
│   ├── extraction.ts          — Blueprint → quantities
│   ├── cad-extraction.ts      — CAD/DWG processing
│   ├── blueprint-extractor.ts — Vision-based extraction
│   ├── estimate-engine.ts     — Core estimation logic
│   ├── cost-engine.ts         — Cost assembly
│   ├── pricing-engine.ts      — Market pricing
│   ├── regional-pricing.ts    — Location adjustments
│   ├── spec-pricing.ts        — Spec-based pricing
│   └── trade-partitioning.ts  — Trade package splitting
│
├── Connectors / Integrations
│   ├── connectors/procore.ts    — Procore REST API (OAuth2)
│   ├── outlook-integration.ts   — MS Graph (MSAL OAuth2)
│   ├── connectors/bls-pricing.ts — BLS labor cost API
│   ├── connectors/rsmeans.ts     — RSMeans pricing
│   └── firecrawl-scraper.ts      — Web data scraping
│
├── Storage
│   ├── db.ts                  — Supabase admin + Postgres pool
│   ├── supabase.ts            — Auth client
│   ├── r2-storage.ts          — Cloudflare R2 (file storage)
│   ├── estimate-storage.ts    — Estimate persistence layer
│   ├── upload-storage.ts      — Upload tracking
│   └── memu-review-store.ts   — memU AI review storage
│
└── Change Order Factory
    ├── co-factory.ts           — CO generation
    ├── co-factory-loop.ts      — CO approval loop
    ├── co-factory-webhook.ts   — Webhook intake
    └── co-factory-procore-serializer.ts — Procore CO push

        ↕

DATABASE LAYER (Supabase / Postgres)
├── profiles            — User accounts
├── estimates           — Core estimates (JSONB)
├── projects            — Project entities
├── share_tokens        — Public sharing
├── ai_agent_logs       — Agent audit trail
├── chat_sessions       — Conversation persistence
├── agent_jobs          — Background job queue
├── learning_tables     — Historical bid patterns
├── leveling_quotes     — Vendor bid comparison
├── bid_outreach        — Trade package invites
├── pricing_inquiries   — Free tier guardrails
└── civil_cost_schema   — Civil cost codes

        ↕

EXTERNAL SERVICES
├── Anthropic Claude    — Primary AI (agent, vision, chat)
├── Google Gemini       — Review gate, 3D vision
├── Fal.ai             — Image-to-3D model generation
├── Procore            — Construction PM sync (OAuth2)
├── Microsoft Graph    — Outlook email integration (MSAL)
├── Stripe             — Billing + subscriptions
├── Cloudflare R2      — File storage (blueprints, renders)
├── BLS / RSMeans      — Labor + material pricing data
└── Firecrawl          — Web scraping for market data
```

---

## 2. Data Flow Diagrams

### Blueprint → Estimate Flow
```
User Upload (PDF/DWG/Image)
  → /api/upload/presign    → Cloudflare R2 (raw file)
  → /api/upload            → triggers extraction pipeline
  → extraction.ts          → blueprint-extractor.ts / cad-extraction.ts
  → estimate-engine.ts     → cost-engine.ts → pricing-engine.ts
  → regional-pricing.ts    → spec-pricing.ts
  → ai-reviewer.ts         → gemini-review-gate.ts
  → saveEstimate()         → Supabase `estimates` table (JSONB)
  → /estimate/[id]         → rendered to user
```

### Agent Chat Flow
```
User Message (POST /api/agent)
  → Auth check (Supabase JWT or Bearer)
  → Credit check (profiles table)
  → agent/core.ts          → runAgent() loop
  → agent/tools/           → estimate.ts, cost-lookup.ts
  → Anthropic Claude API   → tool_use responses
  → persistEstimate()      → Supabase update
  → ai_agent_logs insert   → audit trail
  → Response stream        → frontend EstimateAgent.tsx
```

### Procore Sync Flow
```
Background: agent/worker.ts (AgentWorker.pollForProcoreSync)
  → connectors/procore.ts  → ProcoreClient.listRFIs/listSubmittals/listChangeEvents
  → procore-reconciliation/reconcile.ts → diff with local estimates
  → buildReconcileReport() → update Supabase
  → (reverse) toBuildBidLineItems() → push CO to Procore
```

### Change Order Factory Flow
```
External Webhook (POST /api/co-factory/webhook)
  → co-factory-webhook.ts   → validate + parse DraftEvent
  → co-factory-loop.ts      → ingestDraftEvent()
  → co-factory.ts           → generate CO document
  → co-factory-email-approval.ts → send approval email via Outlook
  → co-factory-procore-serializer.ts → push approved CO to Procore
```

---

## 3. Top 5 Architectural Risks

### RISK-1: Dual Storage Pattern (estimate-store vs estimates-store vs estimate-storage)
**Severity:** HIGH  
Three overlapping estimate persistence modules exist:
- `src/lib/estimate-store.ts`
- `src/lib/estimates-store.ts` (re-exported via `store.ts`)
- `src/lib/estimate-storage.ts` (imports from estimates-store)

**Risk:** Data split across in-memory store and DB; inconsistent reads; cache invalidation bugs.  
**Mitigation:** Consolidate to single `estimate-storage.ts` as authoritative layer. Remove `estimate-store.ts` and `estimates-store.ts` after confirming all consumers migrated.

### RISK-2: Background Worker Not Production-Ready
**Severity:** HIGH  
`agent/worker.ts` runs as a persistent Node.js class but there's no clear process manager or queue backend — it appears to use Supabase as a job queue (polling), but no evidence of robust restart/crash recovery.  
**Risk:** Jobs lost on deploy/restart; no dead letter queue; no retry limits.  
**Mitigation:** Add Supabase `agent_jobs` table with proper status state machine, max retry count, and dead-letter status. Wire into Railway worker service.

### RISK-3: adminDb Null Silently Swallowed
**Severity:** HIGH  
In `src/lib/db.ts`, `adminDb` is set to `null as unknown as ReturnType<typeof createClient>` when env vars are missing. Code that calls `adminDb.from(...)` will runtime-crash with unhelpful errors in production if env vars drift.  
**Mitigation:** Add explicit startup validation that throws on missing DB config. Add health check endpoint that validates `adminDb` connectivity.

### RISK-4: No Rate Limiting on AI Endpoints
**Severity:** MEDIUM  
API routes `/api/agent`, `/api/vision/*`, `/api/3d/*` call paid AI APIs (Claude, Gemini, Fal.ai) without documented rate limiting beyond credit checks. Credit checks are per-user but no server-side rate limiter protects against concurrent burst.  
**Mitigation:** Add per-user rate limiter middleware (sliding window) using Supabase or Upstash Redis. Enforce max concurrent AI calls per org.

### RISK-5: Procore Token Storage
**Severity:** MEDIUM  
Procore tokens (access_token, refresh_token) are stored in Supabase but the storage location is not encrypted at rest beyond Supabase's default. Token refresh logic is spread across connector + worker.  
**Mitigation:** Store tokens encrypted (AES-256) in Supabase using a server-side encryption key. Centralize refresh logic in a single `procore-token-manager.ts` module.

---

## 4. Top 5 Missing Connections / Gaps

### GAP-1: No Webhook Signature Verification
`/api/co-factory/webhook` and `/api/webhooks/email-parse` accept external webhooks without HMAC signature verification. Any caller can inject fake events.  
**Fix:** Add `x-buildbid-signature` HMAC-SHA256 verification middleware.

### GAP-2: Outlook Connector Not Wired to Agent Chat
`outlook-integration.ts` is imported only in `agent/worker.ts` background sync. The agent chat endpoint (`/api/agent`) cannot surface email context to Claude during user conversations.  
**Fix:** Add `readProjectEmails` tool to `agent/tools/` that calls `readInbox()` with project context filtering.

### GAP-3: No Error Boundary on Vision Pipeline
`/api/vision/*` routes call Gemini/Claude with large images. There is no timeout enforcement, no partial result handling, and failures bubble as 500s.  
**Fix:** Add `AbortController` with 30s timeout per vision call; return partial results with `confidence: 0` on timeout.

### GAP-4: 3D Pipeline Not Connected to Estimate Engine
`/api/3d/quantities` extracts quantities from 3D models but the output is not automatically fed back into the estimate engine. Manual re-upload required.  
**Fix:** Add auto-ingest hook in 3D quantities route that calls `estimate-engine.ts` directly with extracted quantities.

### GAP-5: No Multi-Tenant Isolation in Background Worker
`AgentWorker` in `worker.ts` processes jobs across all orgs in a single instance. An org's slow job blocks others (no queue priority or tenant isolation).  
**Fix:** Add `org_id` priority queue with Supabase `SELECT FOR UPDATE SKIP LOCKED` to isolate tenants.

---

## 5. Ten Concrete Technical Tasks

| # | Task | File Path | Priority |
|---|------|-----------|----------|
| T1 | Consolidate estimate-store / estimates-store → single module | `src/lib/estimates-store.ts`, `src/lib/estimate-store.ts`, `src/lib/estimate-storage.ts` | P0 |
| T2 | Add HMAC webhook signature verification | `src/app/api/co-factory/webhook/route.ts`, `src/app/api/webhooks/email-parse/route.ts` | P0 |
| T3 | Add adminDb null guard with explicit startup error | `src/lib/db.ts` | P0 |
| T4 | Add AbortController timeout to all vision routes | `src/app/api/vision/floorplan/route.ts`, `vision/extract-3d/route.ts`, etc. | P1 |
| T5 | Add `readProjectEmails` tool to agent tools | `src/lib/agent/tools/` (new file: `outlook.ts`) | P1 |
| T6 | Add SKIP LOCKED tenant queue isolation to worker | `src/lib/agent/worker.ts` | P1 |
| T7 | Wire 3D quantity output directly to estimate engine | `src/app/api/3d/quantities/route.ts` | P1 |
| T8 | Centralize Procore token refresh logic | `src/lib/connectors/procore.ts` → extract `procore-token-manager.ts` | P2 |
| T9 | Add per-user rate limiter middleware on AI routes | `src/middleware.ts` | P2 |
| T10 | Add architecture.md with current system map | `ARCHITECTURE.md` (replace stub with full diagram) | P2 |

---

## 6. Concrete Fixes Implemented

### Fix 1: adminDb Null Guard (db.ts)
Added explicit warning log when adminDb is null to surface missing env var early.
See: `src/lib/db.ts`

### Fix 2: ARCHITECTURE.md Updated
Replaced minimal stub with full system map reflecting actual codebase.

---

## 7. Build Evidence

```
Build: npm run build
Result: ✅ EXIT CODE 0

Key routes compiled:
  ○ /upload        3.41 kB
  ○ /vision        6.61 kB (379 kB with 3JS)
  ƒ /estimate/[id] 46 kB
  ƒ /share/[id]    7.66 kB
  ○ /world         14.3 kB (405 kB)
  ƒ Middleware     85.7 kB

No TypeScript errors. No missing modules.
```

---

## DID / NEXT / NEED

**DID:**
- Full system map produced (Frontend → API → DB → External → Agents)
- Data flow diagrams for 4 key flows
- 5 architectural risks identified with mitigations
- 5 gaps identified with fixes
- 10 concrete technical tasks prioritized
- 2 concrete fixes implemented (adminDb guard, ARCHITECTURE.md)
- Build passed: exit code 0

**NEXT:**
- Execute T1 (consolidate estimate stores) — highest impact
- Execute T2 (webhook HMAC) — security gap
- Execute T3 follow-up: add startup validator

**NEED:**
- Nothing blocked
