# BB-PM-4 — Technical Implementation Specs (Developer Handoff)

**Date:** 2026-03-01  
**Author:** Lenny (BB-PM-4 sub-agent)  
**Source PRD:** `/Users/mfethe/bidcraft/docs/PRD-PHASE2.md`  
**Source Tasks:** `/Users/mfethe/bidcraft/docs/PHASE2-IMPL-TASKS.md`  
**Repo:** `/Users/mfethe/bidcraft`  
**Status:** Ready for developer handoff

---

## Current Baseline (Evidence)

| Metric | Value |
|--------|-------|
| Tests passing | 338 (0 failed, 31 skipped) |
| Build | ✅ Production build green |
| Security | All 5 SEC items closed |
| Recent commits | `2bd996e` (H24 diff engine + H10-S2 schedule graph), `64c335f` (3D enhancements) |

**Already shipped (do NOT re-implement):**
- `src/lib/change-order-diff.ts` — `diffEstimates()` live ✅
- `src/lib/trade-schedule-graph.ts` — topo sort + critical path live ✅
- `src/app/api/estimate/diff/route.ts` — POST diff endpoint live ✅
- `src/lib/floorplan3d-utils.ts` + enhanced `FloorPlan3D.tsx` — PBR materials, heatmap, export ✅
- `src/lib/agent/security.ts` — H22 kill-switch + TTL + lane locks ✅

---

## 1. Trade-Aware Estimator — Physics/Dependency Validation + Schedule Graph (H10-S2)

> **NOTE:** Core logic (`trade-schedule-graph.ts`, `change-order-diff.ts`) already implemented in commit `2bd996e`. This section specifies the **API wiring + UI** that remains.

### Files to create/modify:

```
CREATE  src/app/api/trade-packages/validate-sequence/route.ts
CREATE  src/app/api/schedule/generate/route.ts
CREATE  src/lib/sequencing-rules.ts          (extends trade-schedule-graph.ts)
CREATE  src/components/SequenceValidationBanner.tsx
CREATE  src/components/ScheduleGantt.tsx
MODIFY  src/app/(app)/estimate/[id]/page.tsx  (add Schedule tab)
CREATE  migrations/004_schedules.sql
CREATE  tests/sequencing-rules.test.ts        (if not already present)
```

### DB schema changes:

```sql
-- migrations/004_schedules.sql
CREATE TABLE IF NOT EXISTS schedules (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id    uuid NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  tenant_id     uuid NOT NULL,
  data          jsonb NOT NULL,        -- ScheduleGraph JSON
  generated_at  timestamptz NOT NULL DEFAULT now(),
  created_at    timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX idx_schedules_project ON schedules (project_id);
CREATE INDEX idx_schedules_tenant ON schedules (tenant_id);

ALTER TABLE schedules ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Tenant-scoped read" ON schedules
  FOR ALL USING (tenant_id = auth.jwt()->>'tenant_id');
```

### API routes:

```
POST /api/trade-packages/validate-sequence
  — Auth: requireAuth() from src/lib/auth.ts
  — Body: { projectId: string; divisionCodes: string[] }
  — Calls: validateTradeDependencies() from trade-schedule-graph.ts
  — Returns: PackageValidationResult (200) | 401 | 422

POST /api/schedule/generate
  — Auth: requireAuth()
  — Body: { projectId: string; awardedPackages: AwardedPackage[]; projectStartDate: string }
  — Calls: buildTradeScheduleGraph() → computeCriticalPath()
  — Persists: schedules table
  — Returns: ScheduleGraph (200) | 401 | 422
```

### Key interfaces/types:

```typescript
// src/lib/sequencing-rules.ts — re-export with explicit names for API layer
export interface ValidateSequenceRequest {
  projectId: string;
  divisionCodes: string[];     // e.g. ["31", "03", "23"]
}

export interface AwardedPackage {
  divisionCode: string;
  awardedDate?: string;        // ISO 8601
  durationDays: number;
}

export interface GenerateScheduleRequest {
  projectId: string;
  awardedPackages: AwardedPackage[];
  projectStartDate: string;    // ISO 8601
}

// ScheduleGraph + PackageValidationResult already defined in trade-schedule-graph.ts
// Import and re-export from sequencing-rules.ts for consumer clarity
```

### Route implementation pattern:

```typescript
// src/app/api/trade-packages/validate-sequence/route.ts
import { NextRequest, NextResponse } from "next/server";
import { requireAuth } from "@/lib/auth";
import { validateTradeDependencies } from "@/lib/trade-schedule-graph";

export async function POST(req: NextRequest) {
  const authResult = await requireAuth(req);
  if (!authResult.ok) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });

  const body = await req.json() as ValidateSequenceRequest;
  if (!body.projectId || !Array.isArray(body.divisionCodes)) {
    return NextResponse.json({ error: "Invalid request", code: "INVALID_INPUT" }, { status: 422 });
  }

  const result = validateTradeDependencies(body.divisionCodes);
  return NextResponse.json(result);
}
```

### Component specs:

```typescript
// src/components/SequenceValidationBanner.tsx
interface Props {
  violations: SequencingViolation[];
  onDismiss?: () => void;
}
// Renders: red banner for blockers (severity==="block"), yellow for warnings
// Blocker: prevents "Issue Package" button from firing
// Warning: shows but allows proceed

// src/components/ScheduleGantt.tsx
interface Props {
  graph: ScheduleGraph;
  containerWidthPx?: number;
}
// CSS grid implementation (no heavy library)
// Each activity = 1 row, width proportional to durationDays
// Critical path activities: border-left: 3px solid red + red label
// Hover tooltip: floatDays, predecessors
```

### Acceptance criteria:

- [ ] POST `/api/trade-packages/validate-sequence` with `["03", "31"]` returns `valid: false` with blocker on Div 03
- [ ] POST with `["31", "03"]` returns `valid: true`
- [ ] POST `/api/schedule/generate` with 3 packages returns `ScheduleGraph` with `criticalPath` array non-empty
- [ ] Schedule persisted to `schedules` table (verify via Supabase Studio)
- [ ] `ScheduleGantt` renders without crashing on 5-activity graph
- [ ] `SequenceValidationBanner` shows blocker → disables Issue button

### Estimated effort: 8–12 hours

---

## 2. Change-Order Diff Engine (H24)

> **NOTE:** Core `diffEstimates()` and `POST /api/estimate/diff` are LIVE in commit `2bd996e`. This section specifies the **remaining UI + CO document generation** work.

### Files to create/modify:

```
MODIFY  src/lib/change-order-diff.ts         (add matchLineItems() if not present)
CREATE  src/app/api/estimates/[id]/revise/route.ts
CREATE  src/app/api/change-orders/route.ts
CREATE  src/app/api/change-orders/[id]/route.ts
CREATE  src/app/api/change-orders/[id]/pdf/route.ts
CREATE  src/components/EstimateDiffView.tsx
CREATE  src/components/ChangeOrderForm.tsx
CREATE  src/components/ChangeOrderPdfTemplate.tsx
CREATE  migrations/006_diffs_change_orders.sql
CREATE  tests/change-order.test.ts
```

### DB schema changes:

```sql
-- migrations/006_diffs_change_orders.sql

CREATE TABLE IF NOT EXISTS estimate_versions (
  id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id      uuid NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  tenant_id       uuid NOT NULL,
  version         integer NOT NULL DEFAULT 1,
  estimate_id     uuid NOT NULL,
  description     text,
  created_at      timestamptz NOT NULL DEFAULT now(),
  UNIQUE (project_id, version)
);

CREATE TABLE IF NOT EXISTS estimate_diffs (
  id                    uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id            uuid NOT NULL,
  tenant_id             uuid NOT NULL,
  original_estimate_id  uuid NOT NULL,
  revised_estimate_id   uuid NOT NULL,
  original_version      integer,
  revised_version       integer,
  diffs                 jsonb NOT NULL,   -- LineItemDiff[]
  summary               jsonb NOT NULL,   -- DiffSummary
  generated_at          timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS change_orders (
  id                uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id        uuid NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  tenant_id         uuid NOT NULL,
  estimate_diff_id  uuid REFERENCES estimate_diffs(id),
  number            text NOT NULL,          -- "CO-001"
  title             text NOT NULL,
  description       text,
  reason            text NOT NULL CHECK (reason IN (
    'design_change','owner_request','unforeseen_conditions','scope_error','other'
  )),
  diff_lines        jsonb NOT NULL,          -- LineItemDiff[] (added/removed/modified only)
  subtotal          numeric(12,2) NOT NULL,
  markup            numeric(5,2) NOT NULL DEFAULT 0,
  markup_amount     numeric(12,2) GENERATED ALWAYS AS (subtotal * markup / 100) STORED,
  total             numeric(12,2) GENERATED ALWAYS AS (subtotal + subtotal * markup / 100) STORED,
  status            text NOT NULL DEFAULT 'draft' CHECK (status IN (
    'draft','submitted','approved','rejected','void'
  )),
  created_at        timestamptz NOT NULL DEFAULT now(),
  submitted_at      timestamptz,
  approved_at       timestamptz,
  approved_by       text
);

CREATE INDEX idx_change_orders_project ON change_orders (project_id);
CREATE INDEX idx_estimate_diffs_project ON estimate_diffs (project_id);

ALTER TABLE estimate_diffs ENABLE ROW LEVEL SECURITY;
ALTER TABLE change_orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE estimate_versions ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Tenant read" ON estimate_diffs FOR ALL USING (tenant_id = auth.jwt()->>'tenant_id');
CREATE POLICY "Tenant read" ON change_orders FOR ALL USING (tenant_id = auth.jwt()->>'tenant_id');
CREATE POLICY "Tenant read" ON estimate_versions FOR ALL USING (tenant_id = auth.jwt()->>'tenant_id');
```

### API routes:

```
POST /api/estimates/diff                  (ALREADY EXISTS — verify auth gate present)
POST /api/estimates/:id/revise            — upload new PDF, re-extract, auto-diff
GET  /api/change-orders?projectId=uuid    — list COs for project
POST /api/change-orders                   — create CO from diff
PUT  /api/change-orders/:id               — update status/details
GET  /api/change-orders/:id/pdf           — stream PDF bytes
```

### Key interfaces/types:

```typescript
// src/lib/change-order-diff.ts (verify these exist; add if missing)

export type DiffAction = "added" | "removed" | "modified" | "unchanged";

export interface LineItemDiff {
  action: DiffAction;
  lineItemId: string;
  description: string;
  category: string;
  originalQuantity?: number;
  revisedQuantity?: number;
  originalUnitCost?: number;
  revisedUnitCost?: number;
  originalTotal?: number;
  revisedTotal?: number;
  delta: number;               // revisedTotal - originalTotal
  deltaPercent?: number;
  matchConfidence: number;     // 0–1
}

export interface DiffSummary {
  addedCount: number;
  removedCount: number;
  modifiedCount: number;
  unchangedCount: number;
  addedValue: number;
  removedValue: number;
  modifiedDelta: number;
  totalDelta: number;
  percentChange: number;
}

export interface EstimateDiff {
  id: string;
  projectId: string;
  originalEstimateId: string;
  revisedEstimateId: string;
  originalVersion: number;
  revisedVersion: number;
  diffs: LineItemDiff[];
  summary: DiffSummary;
  generatedAt: string;
}

export interface ChangeOrder {
  id: string;
  projectId: string;
  estimateDiffId: string;
  number: string;              // "CO-001"
  title: string;
  description: string;
  reason: "design_change" | "owner_request" | "unforeseen_conditions" | "scope_error" | "other";
  diffLines: LineItemDiff[];
  subtotal: number;
  markup: number;
  markupAmount: number;
  total: number;
  status: "draft" | "submitted" | "approved" | "rejected" | "void";
  createdAt: string;
  submittedAt?: string;
  approvedAt?: string;
  approvedBy?: string;
}

export interface CreateChangeOrderRequest {
  estimateDiffId: string;
  title: string;
  description?: string;
  reason: ChangeOrder["reason"];
  markup: number;              // percentage 0–100
}
```

### Component specs:

```typescript
// src/components/EstimateDiffView.tsx
interface Props {
  diff: EstimateDiff;
  onGenerateCO?: () => void;
}
// Table rows: green bg for added, red+strikethrough for removed, yellow for modified
// Unchanged rows collapsed by default (expand toggle)
// Summary banner: "Net Change: +$42,300 (+8.3%)"
// CTA: "Generate Change Order" button → opens ChangeOrderForm

// src/components/ChangeOrderForm.tsx
interface Props {
  diff: EstimateDiff;
  onSubmit: (co: ChangeOrder) => void;
}
// Fields: title (text), reason (select), description (textarea), markup (number%)
// Live preview: subtotal (from diff.summary.totalDelta), markup$, grand total
// Submit → POST /api/change-orders

// src/components/ChangeOrderPdfTemplate.tsx  
// Use @react-pdf/renderer or existing PDF engine
// Sections: project header, CO number + title, diff table, markup calculation, signature block
```

### Acceptance criteria:

- [ ] `diffEstimates()` on two identical estimates returns `summary.totalDelta === 0`
- [ ] Adding 3 items to revised estimate returns `addedCount: 3` with correct `addedValue`
- [ ] POST `/api/change-orders` creates record in DB with correct `total` (subtotal + markup)
- [ ] GET `/api/change-orders/:id/pdf` returns `Content-Type: application/pdf` binary
- [ ] `EstimateDiffView` renders green/red/yellow rows correctly
- [ ] Unchanged items collapsed by default, expandable

### Estimated effort: 10–14 hours

---

## 3. 3D Rendering Pipeline (BB-PM-7 / H14)

> **NOTE:** Phase 1 (PBR materials, heatmap, camera intro, PNG export) SHIPPED in commit `64c335f`. This section covers the **attachment→geometry→3D viewer** data contract for the image-to-world-model pipeline (H10-S3), which feeds the `/world` page.

### Files to create/modify:

```
CREATE  src/lib/world-model-extractor.ts
CREATE  src/app/api/world-model/extract/route.ts
CREATE  src/app/api/world-model/jobs/[jobId]/route.ts
MODIFY  src/app/(app)/world/page.tsx          (wire upload to extractor, replace demo data)
CREATE  src/components/WorldModelUploadZone.tsx
CREATE  migrations/007_world_model_jobs.sql
CREATE  tests/world-model-extractor.test.ts
```

### DB schema changes:

```sql
-- migrations/007_world_model_jobs.sql
CREATE TABLE IF NOT EXISTS world_model_jobs (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id    uuid NOT NULL,
  tenant_id     uuid NOT NULL,
  status        text NOT NULL DEFAULT 'pending' CHECK (status IN (
    'pending','processing','complete','failed'
  )),
  source_url    text,              -- R2 file URL
  result        jsonb,            -- WorldModelExtractionResult when complete
  error         text,
  started_at    timestamptz,
  completed_at  timestamptz,
  created_at    timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE world_model_jobs ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Tenant read" ON world_model_jobs
  FOR ALL USING (tenant_id = auth.jwt()->>'tenant_id');
```

### API routes:

```
POST /api/world-model/extract
  — Auth: requireAuth()
  — Content-Type: multipart/form-data
  — Fields: file (PDF/image), projectId (uuid)
  — Flow: upload to R2 → create job row (pending) → trigger extraction (inline or background)
  — Returns: { jobId: string; status: "processing"; statusUrl: string } (202)

GET /api/world-model/jobs/:jobId
  — Auth: requireAuth()
  — Reads: world_model_jobs WHERE id = jobId AND tenant_id = session.tenantId
  — Returns: { status, result: WorldModelExtractionResult | null, error: string | null }
```

### Key interfaces/types (data contract):

```typescript
// src/lib/world-model-extractor.ts

export interface LotPolygon {
  lotId: string;
  lotNumber: string;
  vertices: Array<{ x: number; y: number }>;  // feet from origin
  areaSqFt: number;
  streetFrontage?: number;
  houseEnvelope?: HouseEnvelope;
}

export interface HouseEnvelope {
  style: "ranch" | "two-story" | "split-level" | "colonial";
  footprintSqFt: number;
  ridgeHeightFt: number;
  setbackFront: number;
  setbackSide: number;
}

export interface RoadSegment {
  id: string;
  name?: string;
  points: Array<{ x: number; y: number }>;
  widthFt: number;
  type: "collector" | "local" | "cul-de-sac";
}

export interface UtilityLine {
  id: string;
  type: "sanitary" | "storm" | "water" | "gas" | "electric";
  points: Array<{ x: number; y: number }>;
  depthFt?: number;
  diameterIn?: number;
}

export interface WorldModelExtractionResult {
  lots: LotPolygon[];
  roads: RoadSegment[];
  utilities: UtilityLine[];
  sourceImageUrl: string;
  extractedAt: string;
  confidence: number;          // 0–1 overall
}

// Extractor function signature
export async function extractWorldModelFromFile(
  fileBuffer: Buffer,
  mimeType: string,             // "application/pdf" | "image/png" | "image/jpeg"
  projectId: string
): Promise<WorldModelExtractionResult>
// Uses: existing pdf-splitter.ts for PDF → image pages
// Calls: Anthropic Claude Vision with structured JSON prompt
// Validates: result against WorldModelExtractionResult schema before returning

// Claude prompt strategy:
// System: "You are a civil engineering drawing interpreter..."
// User: [image] + "Extract all lot polygons, road centerlines, and utility lines.
//        Return JSON matching WorldModelExtractionResult schema."
// Response format: JSON (use tool_use with strict schema for reliability)
```

### Viewer data flow:

```
Upload (WorldModelUploadZone)
  → POST /api/world-model/extract
  → Poll GET /api/world-model/jobs/:jobId (every 2s)
  → On complete: result: WorldModelExtractionResult
  → Pass to WorldModelViewer component (replace demo data)
  → Three.js: lots → extruded polygons, roads → ribbon geometry, utilities → colored tubes
```

### WorldModelUploadZone component:

```typescript
// src/components/WorldModelUploadZone.tsx
interface Props {
  projectId: string;
  onExtractionComplete: (result: WorldModelExtractionResult) => void;
}
// States: idle → uploading → processing (polling) → complete | error
// Shows progress spinner during polling
// On complete: calls onExtractionComplete, parent replaces demo geometry
```

### Acceptance criteria:

- [ ] POST `/api/world-model/extract` with test PNG returns 202 + jobId
- [ ] GET job status transitions: pending → processing → complete
- [ ] `extractWorldModelFromFile()` returns ≥1 LotPolygon for Spring Lake Village PDF
- [ ] `/world` page upload triggers extraction and replaces demo data on completion
- [ ] Job result persisted in `world_model_jobs.result` JSONB

### Estimated effort: 14–18 hours

---

## 4. Outlook Email Agent (H11 / H18)

> Outlook integration partially scaffolded in `src/lib/outlook-integration.ts` (MSAL client, EmailMessage, EmailDraft types, BidInvitation interface). This section specifies the **OAuth flow wiring, polling loop, and draft workflow state machine**.

### Files to create/modify:

```
MODIFY  src/lib/outlook-integration.ts      (add polling loop + state machine)
CREATE  src/lib/graph-webhook.ts            (webhook subscription management)
CREATE  src/app/api/auth/outlook/route.ts   (OAuth redirect handler)
CREATE  src/app/api/auth/outlook/callback/route.ts
CREATE  src/app/api/email/webhook/route.ts  (Graph notification receiver)
CREATE  src/app/api/email/webhook/validation/route.ts  (Graph validation challenge)
CREATE  migrations/008_outlook_tokens.sql
CREATE  tests/outlook-integration.test.ts
```

### DB schema changes:

```sql
-- migrations/008_outlook_tokens.sql
CREATE TABLE IF NOT EXISTS outlook_tokens (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id     uuid NOT NULL UNIQUE,
  user_id       text NOT NULL,
  access_token  text NOT NULL,             -- encrypt at rest
  refresh_token text NOT NULL,             -- encrypt at rest
  expires_at    timestamptz NOT NULL,
  scope         text[],
  created_at    timestamptz NOT NULL DEFAULT now(),
  updated_at    timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS graph_webhook_subscriptions (
  id                  uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id           uuid NOT NULL,
  subscription_id     text NOT NULL UNIQUE,  -- Graph subscription ID
  resource            text NOT NULL,          -- "me/messages"
  client_state        text NOT NULL,          -- secret for validation
  expiration_date_time timestamptz NOT NULL,
  created_at          timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE outlook_tokens ENABLE ROW LEVEL SECURITY;
ALTER TABLE graph_webhook_subscriptions ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Tenant own" ON outlook_tokens FOR ALL USING (tenant_id = auth.jwt()->>'tenant_id');
CREATE POLICY "Tenant own" ON graph_webhook_subscriptions FOR ALL USING (tenant_id = auth.jwt()->>'tenant_id');
```

### OAuth flow:

```typescript
// src/app/api/auth/outlook/route.ts — GET handler
// 1. Build MSAL auth URL with scopes: Mail.Read, Mail.Send, offline_access
// 2. Store PKCE verifier in session/cookie
// 3. Redirect to Microsoft login

// src/app/api/auth/outlook/callback/route.ts — GET handler
// 1. Exchange code for tokens via MSAL confidentialClient.acquireTokenByCode()
// 2. Persist access_token + refresh_token to outlook_tokens table (encrypted)
// 3. Create Graph webhook subscription via graph-webhook.ts
// 4. Redirect to /settings/email with success toast

// Token refresh (called before any Graph API call):
export async function getValidAccessToken(tenantId: string): Promise<string>
// Checks expiry; if expired, calls MSAL refreshToken, persists new tokens, returns fresh access_token
```

### Polling loop (fallback if webhook not available in dev):

```typescript
// src/lib/outlook-integration.ts — add:
export async function pollInboxForQuoteReplies(
  tenantId: string,
  since: Date,
  outreachRecords: OutreachRecord[]
): Promise<ParsedQuote[]>
// 1. GET /me/messages?$filter=receivedDateTime gt {since.toISOString()} and isRead eq false
// 2. For each message: matchToOutreachRecord() by sender email or conversationId
// 3. If matched: call quote-parser.ts → ParsedQuote
// 4. Mark message as read via PATCH /me/messages/:id
// 5. Return array of new ParsedQuotes
```

### Draft workflow state machine:

```
┌─────────┐    send()     ┌──────┐   opened    ┌────────┐
│  draft  │──────────────>│ sent │────────────>│ opened │
└─────────┘               └──────┘             └────────┘
                              │                     │
                              │ clicked             │ clicked
                              ▼                     ▼
                         ┌─────────┐          ┌─────────┐
                         │ clicked │          │ clicked │
                         └─────────┘          └─────────┘
                              │                     │
                              │ replied             │ replied
                              ▼                     ▼
                         ┌──────────┐         ┌──────────┐
                         │responded │         │responded │
                         └──────────┘         └──────────┘
                              │
                              │ quote parsed
                              ▼
                         ┌──────────────┐
                         │ bid_received │
                         └──────────────┘

State transitions live in src/lib/outreach-engine.ts:
export function advanceOutreachState(
  current: OutreachStatus,
  event: "sent" | "opened" | "clicked" | "replied" | "quote_parsed"
): OutreachStatus
```

### Key interfaces/types:

```typescript
// src/lib/graph-webhook.ts
export interface GraphSubscription {
  id: string;
  resource: string;
  expirationDateTime: string;
  clientState: string;
}

export async function createGraphSubscription(
  accessToken: string,
  notificationUrl: string,   // must be public HTTPS — use ngrok in dev
  clientState: string
): Promise<GraphSubscription>

export async function renewGraphSubscription(
  accessToken: string,
  subscriptionId: string
): Promise<GraphSubscription>

// Renewal cron: subscriptions expire every 3 days
// Add to vercel cron or node-cron: 0 0 * * * renewAllSubscriptions()
```

### Env vars required:

```bash
OUTLOOK_CLIENT_ID=...
OUTLOOK_CLIENT_SECRET=...
OUTLOOK_TENANT_ID=...               # or "common" for multi-tenant
OUTLOOK_REDIRECT_URI=https://app.buildbid.com/api/auth/outlook/callback
GRAPH_WEBHOOK_CLIENT_STATE=...      # random 32-char secret
GRAPH_NOTIFICATION_URL=...          # public URL for /api/email/webhook
```

### Acceptance criteria:

- [ ] GET `/api/auth/outlook` redirects to Microsoft login
- [ ] Callback stores tokens in `outlook_tokens` table
- [ ] `getValidAccessToken()` auto-refreshes expired tokens
- [ ] Graph webhook subscription created after OAuth
- [ ] `pollInboxForQuoteReplies()` returns ParsedQuote[] for matched emails
- [ ] `advanceOutreachState("sent", "opened")` returns `"opened"`

### Estimated effort: 16–20 hours

---

## 5. Subcontractor Outreach (H12)

### Files to create/modify:

```
CREATE  src/lib/email-provider.ts
CREATE  src/lib/outreach-engine.ts
CREATE  src/app/api/outreach/send/route.ts
CREATE  src/app/api/outreach/webhook/route.ts
CREATE  src/app/api/outreach/pixel/[trackingId]/route.ts
CREATE  src/app/api/subcontractors/route.ts
CREATE  src/app/api/subcontractors/[id]/route.ts
CREATE  src/app/api/subcontractors/import-csv/route.ts
CREATE  src/components/OutreachDashboard.tsx
CREATE  src/components/SubcontractorModal.tsx
CREATE  migrations/009_subcontractors_outreach.sql
CREATE  tests/outreach-engine.test.ts
CREATE  tests/email-provider.test.ts
```

### DB schema changes:

```sql
-- migrations/009_subcontractors_outreach.sql

CREATE TABLE IF NOT EXISTS subcontractors (
  id                    uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id             uuid NOT NULL,
  company_name          text NOT NULL,
  contact_name          text,
  email                 text NOT NULL,
  phone                 text,
  trade_divisions       text[],              -- ["03", "05"]
  license_number        text,
  bond_amount           numeric(12,2),
  insurance_cert_expiry date,
  certifications        text[],              -- ["MBE", "LEED AP"]
  preferred_regions     text[],
  notes                 text,
  imported_from         text CHECK (imported_from IN ('csv', 'manual')),
  created_by            uuid,
  created_at            timestamptz NOT NULL DEFAULT now(),
  updated_at            timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS outreach_records (
  id                uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id         uuid NOT NULL,
  project_id        uuid NOT NULL,
  trade_package_id  text NOT NULL,           -- divisionCode e.g. "03"
  subcontractor_id  uuid REFERENCES subcontractors(id),
  sub_email         text NOT NULL,
  sub_name          text NOT NULL,
  subject           text,
  body_html         text,
  status            text NOT NULL DEFAULT 'draft' CHECK (status IN (
    'draft','queued','sent','opened','clicked','responded','bid_received','declined'
  )),
  email_provider    text CHECK (email_provider IN ('sendgrid','resend','outlook')),
  message_id        text,
  tracking_pixel_id uuid NOT NULL DEFAULT gen_random_uuid(),
  sent_at           timestamptz,
  opened_at         timestamptz,
  clicked_at        timestamptz,
  responded_at      timestamptz,
  bid_received_at   timestamptz,
  created_at        timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX idx_subcontractors_tenant ON subcontractors (tenant_id);
CREATE INDEX idx_subcontractors_divisions ON subcontractors USING GIN (trade_divisions);
CREATE INDEX idx_outreach_project ON outreach_records (project_id);
CREATE INDEX idx_outreach_tracking ON outreach_records (tracking_pixel_id);

ALTER TABLE subcontractors ENABLE ROW LEVEL SECURITY;
ALTER TABLE outreach_records ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Tenant own" ON subcontractors FOR ALL USING (tenant_id = auth.jwt()->>'tenant_id');
CREATE POLICY "Tenant own" ON outreach_records FOR ALL USING (tenant_id = auth.jwt()->>'tenant_id');
```

### API routes:

```
POST /api/outreach/send
  Body: { projectId, tradePackageId, subcontractorIds[], templateId, bidDeadline, customNote? }
  → Fetches sub records → builds EmailDraft[] via outreach-engine
  → Sends via email-provider → persists OutreachRecord[] → returns { queued: N, outreachIds[] }

POST /api/outreach/webhook
  Header: X-Webhook-Secret (verify HMAC or static secret)
  Body: SendGrid event[] | Resend event[]
  → Normalize event → update OutreachRecord fields (openedAt, clickedAt) → return 200

GET /api/outreach/pixel/:trackingId
  → SELECT outreach_records WHERE tracking_pixel_id = :trackingId
  → UPDATE opened_at = now(), status = 'opened' WHERE opened_at IS NULL
  → Return 1×1 GIF (base64 decode of R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7)

GET    /api/subcontractors?trade=03&region=Indiana  → SubcontractorRecord[]
POST   /api/subcontractors                          → create
PUT    /api/subcontractors/:id                      → update
DELETE /api/subcontractors/:id                      → soft delete (add deleted_at column)
POST   /api/subcontractors/import-csv               → multipart CSV → bulk insert
```

### Key interfaces/types:

```typescript
// src/lib/email-provider.ts
export interface EmailProviderResult {
  messageId: string;
  provider: "sendgrid" | "resend";
}

export async function sendEmail(draft: EmailDraft): Promise<EmailProviderResult>
// Selects provider from EMAIL_PROVIDER env var
// SendGrid: uses @sendgrid/mail package
// Resend: uses resend package

// src/lib/outreach-engine.ts
export function buildBidInvitationEmail(
  sub: SubcontractorRecord,
  tradePackage: { divisionCode: string; divisionName: string; scopeSummary: string },
  project: { name: string; address: string },
  deadline: string,             // ISO date
  trackingPixelId: string,
  customNote?: string
): EmailDraft
// Injects: <img src="/api/outreach/pixel/{trackingPixelId}" width="1" height="1" />
// Template: bid invitation with scope summary, deadline, attachments link

export interface SubcontractorRecord {
  id: string;
  tenantId: string;
  companyName: string;
  contactName?: string;
  email: string;
  tradeDivisions: string[];
  // ...all columns from subcontractors table
}

export interface SendOutreachRequest {
  projectId: string;
  tradePackageId: string;
  subcontractorIds: string[];
  templateId: string;
  bidDeadline: string;
  customNote?: string;
}
```

### CSV import format:

```
company_name,contact_name,email,phone,trade_divisions,certifications
"ABC Concrete","John Smith","john@abc.com","317-555-0100","03|05","MBE"
```

### Acceptance criteria:

- [ ] POST `/api/outreach/send` with 2 subIds creates 2 OutreachRecords with status "sent"
- [ ] Mock email provider returns messageId; OutreachRecord.message_id populated
- [ ] GET `/api/outreach/pixel/:trackingId` sets opened_at and returns GIF bytes
- [ ] POST webhook with `event: "open"` updates OutreachRecord.opened_at
- [ ] CSV import of 10 rows inserts 10 subcontractors
- [ ] GET `/api/subcontractors?trade=03` returns only Div 03 subs

### Estimated effort: 14–18 hours

---

## 6. Real Email Ingestion (H20)

### Files to create/modify:

```
CREATE  src/lib/quote-parser.ts
MODIFY  src/lib/outlook-integration.ts        (wire parseSubQuoteFromEmail to quote-parser)
CREATE  src/app/api/email/webhook/route.ts
CREATE  src/app/api/email/webhook/validation/route.ts
CREATE  src/app/api/quotes/parse/route.ts
CREATE  src/app/api/quotes/[id]/route.ts
CREATE  src/app/api/leveling/[projectId]/[divisionCode]/route.ts
CREATE  src/app/api/leveling/[id]/award/route.ts
CREATE  src/components/BidLevelingTable.tsx
CREATE  src/components/QuoteParseReview.tsx
CREATE  migrations/010_quotes_leveling.sql
CREATE  tests/quote-parser.test.ts
CREATE  tests/email-webhook.test.ts
```

### DB schema changes:

```sql
-- migrations/010_quotes_leveling.sql

CREATE TABLE IF NOT EXISTS parsed_quotes (
  id                  uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id           uuid NOT NULL,
  outreach_record_id  uuid REFERENCES outreach_records(id),
  project_id          uuid NOT NULL,
  trade_package_id    text NOT NULL,
  subcontractor_id    uuid REFERENCES subcontractors(id),
  sub_name            text NOT NULL,
  sub_email           text NOT NULL,
  email_message_id    text,              -- Graph message ID
  received_at         timestamptz,
  total_bid_amount    numeric(12,2),
  inclusions          text[],
  exclusions          text[],
  qualifications      text[],
  lines               jsonb,             -- ParsedQuoteLine[]
  raw_body_excerpt    text,
  attachment_names    text[],
  parsed_at           timestamptz NOT NULL DEFAULT now(),
  confidence          numeric(4,3),      -- 0.000–1.000
  status              text NOT NULL DEFAULT 'draft' CHECK (status IN (
    'draft','reviewed','accepted','rejected','leveled'
  ))
);

CREATE TABLE IF NOT EXISTS bid_leveling (
  id                  uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id           uuid NOT NULL,
  project_id          uuid NOT NULL,
  trade_package_id    text NOT NULL,
  division_code       text NOT NULL,
  division_name       text,
  engineer_estimate   numeric(12,2),
  awarded_quote_id    uuid REFERENCES parsed_quotes(id),
  awarded_at          timestamptz,
  notes               text,
  created_at          timestamptz NOT NULL DEFAULT now(),
  updated_at          timestamptz NOT NULL DEFAULT now(),
  UNIQUE (project_id, division_code)
);

CREATE INDEX idx_parsed_quotes_project ON parsed_quotes (project_id);
CREATE INDEX idx_parsed_quotes_outreach ON parsed_quotes (outreach_record_id);
CREATE INDEX idx_bid_leveling_project ON bid_leveling (project_id, division_code);

ALTER TABLE parsed_quotes ENABLE ROW LEVEL SECURITY;
ALTER TABLE bid_leveling ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Tenant own" ON parsed_quotes FOR ALL USING (tenant_id = auth.jwt()->>'tenant_id');
CREATE POLICY "Tenant own" ON bid_leveling FOR ALL USING (tenant_id = auth.jwt()->>'tenant_id');
```

### API routes:

```
POST /api/email/webhook
  — NO auth (called by Graph externally)
  — Verify: req.headers['client-state'] === stored GRAPH_WEBHOOK_CLIENT_STATE
  — For each GraphNotification: fetch message → match outreach → parse quote → persist
  — MUST respond 202 within 3 seconds (use EdgeRuntime or waitUntil())
  — Returns: { accepted: true }

GET /api/email/webhook/validation
  — NO auth (called by Graph during subscription setup)
  — Query param: validationToken
  — Returns: plain text echo of validationToken (Content-Type: text/plain)

POST /api/quotes/parse
  — Auth: requireAuth()
  — Content-Type: multipart/form-data
  — Fields: outreachRecordId, emailBody? (string), file? (PDF/Excel)
  — Returns: ParsedQuote

PUT /api/quotes/:id
  — Auth: requireAuth()
  — Body: Partial<ParsedQuote> (estimator corrections)
  — Returns: ParsedQuote

GET /api/leveling/:projectId/:divisionCode
  — Auth: requireAuth()
  — Returns: BidLevelingEntry (with quotes[] populated)

PUT /api/leveling/:id/award
  — Auth: requireAuth()
  — Body: { quoteId: string; notes?: string }
  — Sets awarded_quote_id, awarded_at; updates OutreachRecord.status → "bid_received"
  — Returns: BidLevelingEntry
```

### Key interfaces/types:

```typescript
// src/lib/quote-parser.ts

export interface ParsedQuoteLine {
  description: string;
  quantity?: number;
  unit?: string;
  unitPrice?: number;
  totalPrice: number;
  confidence: number;   // 0–1
  source: "body" | "attachment" | "ai-inferred";
}

export interface ParsedQuote {
  id: string;
  outreachRecordId: string;
  projectId: string;
  tradePackageId: string;
  subcontractorId: string;
  subName: string;
  subEmail: string;
  emailMessageId: string;
  receivedAt: string;
  totalBidAmount: number;
  inclusions: string[];
  exclusions: string[];
  qualifications: string[];
  lines: ParsedQuoteLine[];
  rawBodyExcerpt: string;
  attachmentNames: string[];
  parsedAt: string;
  confidence: number;
  status: "draft" | "reviewed" | "accepted" | "rejected" | "leveled";
}

export interface BidLevelingEntry {
  id: string;
  projectId: string;
  tradePackageId: string;
  divisionCode: string;
  divisionName: string;
  quotes: ParsedQuote[];
  engineerEstimate?: number;
  awardedQuoteId?: string;
  awardedAt?: string;
  notes?: string;
  createdAt: string;
  updatedAt: string;
}

// Two-stage parser function signature:
export async function parseQuoteFromEmail(
  emailBody: string,
  attachments?: Array<{ name: string; buffer: Buffer; mimeType: string }>
): Promise<{
  totalBidAmount: number;
  lines: ParsedQuoteLine[];
  inclusions: string[];
  exclusions: string[];
  qualifications: string[];
  confidence: number;
}>
// Stage 1: regex for dollar amounts
//   - Pattern: /\$[\d,]+(\.\d{2})?|\b\d{1,3}(,\d{3})*(\.\d{2})?\s*(dollars?|USD)\b/gi
//   - Look for "total", "lump sum", "grand total" signals near amounts
//   - If 1 clear total found with confidence > 0.85: skip Stage 2
// Stage 2: Claude NLP (only if Stage 1 confidence < 0.85 or attachment present)
//   - Anthropic API call with email body + extracted text
//   - Parse structured JSON response
// PDF attachment: pipe through existing extraction.ts
// Excel attachment: use xlsx npm package → sheet[0] rows → ParsedQuoteLine[]

export function matchToOutreachRecord(
  message: EmailMessage,
  outreachRecords: OutreachRecord[]
): OutreachRecord | null
// Matching priority:
//   1. conversationId match (most reliable — sub replied to our bid invite thread)
//   2. sender email exact match to outreach_records.sub_email
//   3. Return null if no match (still parse quote, but outreach_record_id = null)
```

### Graph notification handling:

```typescript
// src/app/api/email/webhook/route.ts
export async function POST(req: NextRequest) {
  // 1. Verify clientState header
  const body = await req.json() as { value: GraphNotification[] };
  
  // 2. Respond immediately with 202 (Graph requires < 3s response)
  const responsePromise = NextResponse.json({ accepted: true }, { status: 202 });
  
  // 3. Process async (use waitUntil in Edge or fire-and-forget in Node)
  // For each notification:
  //   a. Fetch full message via GET /me/messages/:id using tenant access token
  //   b. Match to outreach record
  //   c. Parse quote
  //   d. Upsert ParsedQuote in Supabase
  //   e. Update OutreachRecord.status and responded_at
  
  return responsePromise;
}
```

### BidLevelingTable component:

```typescript
// src/components/BidLevelingTable.tsx
interface Props {
  entry: BidLevelingEntry;
  onAward: (quoteId: string) => Promise<void>;
  onEditQuote: (quoteId: string) => void;
}
// Columns: Sub Name | Total Bid | vs. Engineer Est. | Key Lines | Status | Actions
// Highlight: lowest bid row with green border
// Delta column: (bid - engineerEstimate) / engineerEstimate as % with color coding
// "Award" button: triggers onAward → PUT /api/leveling/:id/award
// "Review" button: opens QuoteParseReview modal
```

### Acceptance criteria:

- [ ] POST `/api/email/webhook/validation?validationToken=abc` returns plain text "abc"
- [ ] POST `/api/email/webhook` with mock GraphNotification → ParsedQuote created in DB
- [ ] `parseQuoteFromEmail("Total bid: $45,000 lump sum", [])` returns totalBidAmount === 45000
- [ ] `matchToOutreachRecord()` matches by conversationId
- [ ] GET `/api/leveling/:projectId/03` returns BidLevelingEntry with quotes[] populated
- [ ] PUT `/api/leveling/:id/award` sets awardedQuoteId and updates OutreachRecord.status

### Estimated effort: 18–24 hours

---

## 7. Secure Agent Dispensing (H22)

> **NOTE:** Core security module `src/lib/agent/security.ts` is LIVE. This section specifies **the wiring of tenant-scoped auth into API routes + the kill-switch mechanism + TTL contract**.

### Files to create/modify:

```
MODIFY  src/lib/agent/security.ts     (already exists — verify completeness)
MODIFY  src/app/api/agent/route.ts    (verify checkAgentDispense called)
CREATE  src/lib/agent/tenant-scope.ts (tenant credential validator)
CREATE  tests/agent-security.test.ts
```

### Existing implementation (verify):

```typescript
// src/lib/agent/security.ts — ALREADY IMPLEMENTED:

// Kill-switch:
const KILL_SWITCH = process.env.AGENT_KILL_SWITCH === "true";
// → Returns 503 if true — verify this check is first in all agent dispatch paths

// TTL contract:
const SESSION_TTL_MS = Number(process.env.AGENT_SESSION_TTL_MS) || 30 * 60 * 1000;
export interface AgentSession {
  sessionId: string;
  tenantId: string;
  agentType: string;
  issuedAt: number;   // epoch ms
}
// isExpired = (Date.now() - session.issuedAt) > SESSION_TTL_MS

// Lane locks (in-memory mutex):
export function acquireLaneLock(tenantId: string, agentType: string): boolean
export function releaseLaneLock(tenantId: string, agentType: string): void
```

### Tenant-scoped auth model (to implement):

```typescript
// src/lib/agent/tenant-scope.ts

export interface TenantCredentials {
  tenantId: string;
  // Validated from Supabase session JWT — never from request body
  allowedConnectors: string[];   // e.g. ["outlook", "sendgrid"]
  agentQuotaRemaining: number;   // calls remaining this billing period
}

export async function validateTenantScope(
  session: AgentSession,
  requestedConnector: string
): Promise<{ valid: boolean; reason?: string }>
// Checks:
//   1. session.tenantId matches Supabase JWT tenant_id
//   2. requestedConnector in allowedConnectors (from tenant_settings table)
//   3. agentQuotaRemaining > 0 (from usage_logs count)
//   4. session not expired (TTL check)
```

### DB schema changes:

```sql
-- Add to existing schema (if not present):
CREATE TABLE IF NOT EXISTS agent_sessions (
  session_id    text PRIMARY KEY,
  tenant_id     uuid NOT NULL,
  agent_type    text NOT NULL,
  issued_at     bigint NOT NULL,     -- epoch ms
  expires_at    bigint NOT NULL,     -- issued_at + SESSION_TTL_MS
  revoked       boolean NOT NULL DEFAULT false,
  created_at    timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS agent_usage_log (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id     uuid NOT NULL,
  session_id    text NOT NULL,
  agent_type    text NOT NULL,
  action        text NOT NULL,
  connector     text,
  allowed       boolean NOT NULL,
  reason        text,
  created_at    timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX idx_agent_sessions_tenant ON agent_sessions (tenant_id);
CREATE INDEX idx_agent_usage_tenant ON agent_usage_log (tenant_id, created_at);

ALTER TABLE agent_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_usage_log ENABLE ROW LEVEL SECURITY;
-- Note: service role bypasses RLS for agent auth checks — intentional
```

### Kill-switch mechanism:

```typescript
// Kill-switch check (MUST be first in checkAgentDispense):
export function checkAgentDispense(req: AgentDispenseRequest): AgentDispenseResult {
  // 1. Kill-switch (env var, hot-reloadable via file watch or KV store)
  if (KILL_SWITCH) {
    writeAuditEntry({ ...baseEntry, allowed: false, reason: "kill_switch_active" });
    return { allowed: false, reason: "Agent dispensing disabled", statusCode: 503 };
  }
  
  // 2. TTL expiry
  const age = Date.now() - req.session.issuedAt;
  if (age > SESSION_TTL_MS) {
    return { allowed: false, reason: "Session TTL expired", statusCode: 401 };
  }
  
  // 3. Lane lock
  if (!acquireLaneLock(req.session.tenantId, req.session.agentType)) {
    return { allowed: false, reason: "Concurrent agent run in progress", statusCode: 429 };
  }
  
  writeAuditEntry({ ...baseEntry, allowed: true });
  return { allowed: true };
}

// TTL contract (all callers must honor):
// - Session issued with issuedAt = Date.now()
// - Default TTL: 30 minutes (AGENT_SESSION_TTL_MS env var)
// - Agent must call releaseLaneLock() in finally block
// - Session cannot be renewed — must re-issue with new issuedAt
```

### Usage pattern in API routes:

```typescript
// Pattern for any AI-invoked route:
export async function POST(req: NextRequest) {
  const authResult = await requireAuth(req);
  if (!authResult.ok) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });

  const session: AgentSession = {
    sessionId: crypto.randomUUID(),
    tenantId: authResult.tenantId,
    agentType: "outreach-agent",      // or "quote-parser", "world-model-extractor"
    issuedAt: Date.now(),
  };

  const dispenseResult = checkAgentDispense({ session, action: "send_outreach" });
  if (!dispenseResult.allowed) {
    return NextResponse.json(
      { error: dispenseResult.reason, code: "AGENT_BLOCKED" },
      { status: dispenseResult.statusCode ?? 503 }
    );
  }

  try {
    // ... agent work ...
  } finally {
    releaseLaneLock(session.tenantId, session.agentType);
  }
}
```

### Acceptance criteria:

- [ ] Setting `AGENT_KILL_SWITCH=true` → all agent routes return 503
- [ ] Session with `issuedAt = Date.now() - 31*60*1000` → returns 401 TTL expired
- [ ] Concurrent dispatch for same tenant+agentType → second call returns 429
- [ ] `writeAuditEntry()` appends JSONL to audit log (verify file exists after call)
- [ ] `releaseLaneLock()` called in finally block (code review gate)

### Estimated effort: 6–8 hours

---

## 8. Cross-Cutting Implementation Notes

### Authentication pattern (ALL new routes):

```typescript
import { requireAuth } from "@/lib/auth";

// Standard auth check — returns { ok: true, userId, tenantId } or { ok: false }
const authResult = await requireAuth(req);
if (!authResult.ok) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });

// Tenant isolation — ALWAYS filter by tenantId:
const { data } = await supabase
  .from("subcontractors")
  .select("*")
  .eq("tenant_id", authResult.tenantId);  // Never omit this
```

### Standard error shape:

```typescript
interface ApiError {
  error: string;
  code: string;          // "SEQUENCE_VIOLATION" | "PARSE_FAILURE" | "KILL_SWITCH" | etc.
  details?: unknown;
  requestId: string;     // crypto.randomUUID() per request for tracing
}
```

### Environment variables checklist:

```bash
# Already present (verify in .env.local):
NEXT_PUBLIC_SUPABASE_URL=...
SUPABASE_SERVICE_ROLE_KEY=...
ANTHROPIC_API_KEY=...
R2_BUCKET_NAME=...

# Required for H12 (outreach):
EMAIL_PROVIDER=sendgrid           # or "resend"
SENDGRID_API_KEY=...
SENDGRID_WEBHOOK_SECRET=...
RESEND_API_KEY=...                # only if EMAIL_PROVIDER=resend

# Required for H20 (email ingestion):
OUTLOOK_CLIENT_ID=...
OUTLOOK_CLIENT_SECRET=...
OUTLOOK_TENANT_ID=common
OUTLOOK_REDIRECT_URI=https://<host>/api/auth/outlook/callback
GRAPH_WEBHOOK_CLIENT_STATE=...    # openssl rand -hex 16
GRAPH_NOTIFICATION_URL=...        # public HTTPS URL (ngrok in dev)

# Required for H22 (agent dispensing):
AGENT_KILL_SWITCH=false           # set to "true" to disable all agent dispatch
AGENT_SESSION_TTL_MS=1800000      # 30 minutes default
AGENT_AUDIT_LOG=./logs/agent-audit.jsonl
```

### Migration execution order:

```
004_schedules.sql
006_diffs_change_orders.sql
007_world_model_jobs.sql
008_outlook_tokens.sql
009_subcontractors_outreach.sql
010_quotes_leveling.sql
+ agent_sessions / agent_usage_log (add to 009 or separate 011)
```

Run: `npx supabase db push` or apply via Supabase Studio SQL editor.

---

## 9. Sprint Sequencing

### Sprint 1 (Days 1–5): Infrastructure + Core Logic

| Priority | Task | Owner | Hours |
|----------|------|-------|-------|
| P0 | All Supabase migrations (004–011) | Backend | 8 |
| P0 | `email-provider.ts` (SendGrid/Resend abstraction) | Backend | 4 |
| P0 | `outreach-engine.ts` (template + tracking pixel) | Backend | 6 |
| P0 | `quote-parser.ts` (Stage 1 regex + Stage 2 Claude) | Backend | 10 |
| P0 | `graph-webhook.ts` (subscription CRUD) | Backend | 6 |
| P1 | API route wiring: validate-sequence, schedule/generate | Backend | 4 |

### Sprint 2 (Days 6–10): APIs + Agent Security

| Priority | Task | Owner | Hours |
|----------|------|-------|-------|
| P0 | Outreach API routes (send, webhook, pixel, CRUD) | Backend | 10 |
| P0 | Email ingestion routes (webhook, validate, parse) | Backend | 8 |
| P0 | Leveling routes (GET, award, override) | Backend | 6 |
| P1 | CO routes (create, list, update, PDF) | Backend | 6 |
| P1 | Agent security wiring (tenant-scope.ts) | Backend | 4 |
| P1 | World model extract + job routes | Backend | 6 |
| P1 | OAuth Outlook flow routes | Backend | 6 |

### Sprint 3 (Days 11–15): UI + Tests + Release Gate

| Priority | Task | Owner | Hours |
|----------|------|-------|-------|
| P0 | `BidLevelingTable.tsx` | Frontend | 8 |
| P0 | `OutreachDashboard.tsx` + `SubcontractorModal.tsx` | Frontend | 8 |
| P0 | `EstimateDiffView.tsx` + `ChangeOrderForm.tsx` | Frontend | 6 |
| P1 | `ScheduleGantt.tsx` + `SequenceValidationBanner.tsx` | Frontend | 6 |
| P1 | `WorldModelUploadZone.tsx` (wire /world page) | Frontend | 4 |
| P0 | Tests: quote-parser, outreach-engine, email-webhook | QA | 8 |
| P0 | Tests: change-order CO creation + math | QA | 4 |
| P1 | Tests: agent security (kill-switch, TTL, lane lock) | QA | 4 |

---

## 10. Release Gate

Phase 2 is shippable when:
- [ ] `npm test` → 0 failed, ≥ 370 passing (current: 338, need +32 minimum, target +80)
- [ ] All Supabase migrations applied and smoke-tested on staging
- [ ] RLS verified: cross-tenant read returns 0 rows (automated test)
- [ ] All new routes return 401 for unauthenticated requests (automated test)
- [ ] `AGENT_KILL_SWITCH=true` → 503 on all agent routes (automated test)
- [ ] No secrets in source (run `git secrets --scan` or `trufflehog git file://. --only-verified`)
- [ ] BACKLOG.md H10, H20, H24 marked DONE with commit hashes

---

*Generated by BB-PM-4 sub-agent — 2026-03-01 04:38 ET*
*Repo: /Users/mfethe/bidcraft | PRD: docs/PRD-PHASE2.md | Tasks: docs/PHASE2-IMPL-TASKS.md*
