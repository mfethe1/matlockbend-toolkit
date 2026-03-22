# PRD: QuickBooks + Project Tracking + Estimate-vs-Actual Sync
**Initiative:** BuildBid Financial Source-of-Truth Integration (QuickBooks Online)
**Status:** Draft for implementation kickoff
**Owner:** Product + Engineering
**Target window:** MVP in 2 weeks, expansion in 6–8 weeks

## 1) Objective and Scope
BuildBid currently produces precon estimates and bid comparisons. The missing link is closed-loop cost control after award. This PRD defines a production-ready integration with QuickBooks Online (QBO) so BuildBid can:

1. Sync project financial actuals (bills, expenses, vendor spend, payroll/timesheets)
2. Map those actuals to BuildBid estimate structure (cost codes + line items)
3. Continuously compute and surface estimate-vs-actual variances
4. Feed actionable variance alerts and forecasting into PM workflows

**In scope (MVP):**
- OAuth connection to one QBO company per BuildBid org
- Nightly + webhook-triggered sync for vendors, bills, bill lines, time activities, purchases
- Project-level variance dashboard with cost-code and line-item rollups
- Basic reconciliation rules and manual exception queue

**Out of scope (MVP):**
- Multi-entity consolidations
- Full GL write-back for every BuildBid object
- Revenue recognition/WIP accounting automation

---

## 2) Integration Architecture

## 2.1 Components
- **BuildBid Frontend:** connection setup, project mapping UI, variance dashboard
- **BuildBid API:** OAuth endpoints, sync orchestration, reconciliation APIs
- **QBO Connector Service:** handles Intuit API calls, pagination, rate-limit handling
- **Sync Job Runner:** scheduled and event-driven ingestion workers
- **Webhook Ingest Endpoint:** receives QBO event notifications
- **Reconciliation Engine:** estimate-to-actual matching and variance computation
- **Data Store (Supabase/Postgres):** normalized integration + financial mapping tables

## 2.2 OAuth Flow
1. User clicks **Connect QuickBooks** in Integrations
2. BuildBid redirects to Intuit OAuth consent URL
3. User authorizes app for selected QBO company
4. Callback exchanges auth code for access + refresh tokens
5. Tokens encrypted at rest and stored per org/company binding
6. Initial backfill job triggered (vendors, projects/customers, open bills, recent time)

## 2.3 Recommended QBO Scopes
Use least-privilege scopes required for this workflow:
- `com.intuit.quickbooks.accounting`
- `openid`
- `profile`
- `email` (optional for UX display only)

## 2.4 Webhook Sync Strategy
- Subscribe to QBO entity events for: Vendor, Bill, Purchase, TimeActivity, Customer, Item
- Webhook receives event envelope only; full records fetched by ID from QBO API
- Events pushed into `integration_event_queue`
- Idempotent processor de-duplicates by `realm_id + entity + entity_id + operation + event_time`

## 2.5 Retry + Resilience
- Exponential backoff (e.g., 30s, 2m, 10m, 30m, 2h)
- Max retries per event (5), then move to dead-letter table
- Full resync endpoint per project/date range for recovery
- Checkpoint-based incremental sync (`last_successful_synced_at` per entity type)
- Token refresh auto-rotation with reconnect flow on persistent 401/invalid_grant

## 2.6 Rate Limits + Job Controls
- Queue workers with bounded concurrency per org
- Entity sync chunking with pagination + continuation cursor
- Circuit breaker when QBO error rate exceeds threshold
- Backpressure to avoid duplicate concurrent sync runs on same project

---

## 3) Data Model Mapping

## 3.1 Core Mapping Principles
- BuildBid estimate structure is primary planning model
- QBO transactions are source-of-truth for actual spend
- Mapping resolved through deterministic keys first, then rules, then manual review

## 3.2 Proposed Tables (BuildBid)
- `qbo_connections` (org_id, realm_id, token metadata, status)
- `qbo_projects_map` (buildbid_project_id ↔ qbo_customer_id/job_ref)
- `qbo_vendors_map` (buildbid_vendor_id ↔ qbo_vendor_id)
- `qbo_cost_code_map` (buildbid_cost_code ↔ qbo_class_id/item_id/account_id)
- `qbo_transactions_raw` (immutable payload store by entity/id/version)
- `project_actual_cost_lines` (normalized, reconciled spend lines)
- `reconciliation_exceptions` (unmatched/ambiguous lines)
- `variance_snapshots` (daily aggregate for trend charting)

## 3.3 Entity Mapping Matrix

| BuildBid Concept | QBO Entity | Mapping Key(s) | Notes |
|---|---|---|---|
| Estimate line item | BillLine / PurchaseLine / TimeActivity | cost_code + vendor + memo/item/class | Primary target for actuals matching |
| Cost code (CSI/division) | Class / Item / Account | configured map table | Allow org-level mapping template |
| Vendor/Subcontractor | Vendor | external id + normalized name | Fuzzy fallback with approval |
| Bills | Bill | txn_id + line ids | Pull line-level amounts and tax |
| Timesheets/Labor | TimeActivity | employee/vendor + service date + class/customer | Convert hours to loaded labor cost if rate configured |
| Change orders | Estimate revision + delta lines; optional QBO Item/Bill linkage | change_order_id + effective date | Tracked as budget baseline shifts |

## 3.4 Handling Change Orders
- Treat approved change orders as **budget version increments**
- Keep immutable baseline history:
  - Original estimate
  - Approved CO deltas
  - Current budget baseline
- Variance computed against either:
  - Original budget (visibility), and
  - Current approved budget (operational control)

---

## 4) Reconciliation Engine (Estimate vs Actual)

## 4.1 Pipeline
1. Ingest QBO transaction lines into normalized actual-cost lines
2. Attempt deterministic match to BuildBid line item (project + cost code + vendor)
3. Apply secondary rules (memo keyword, amount proximity, item/class mapping)
4. Score confidence and auto-accept above threshold
5. Send low-confidence/unmatched lines to exception queue
6. Recompute variance rollups and forecast burn

## 4.2 Matching Tiers
- **Tier 1 (deterministic):** project mapping + explicit cost code map + vendor map
- **Tier 2 (rule-based):** text normalization + QBO class/item hints + date window
- **Tier 3 (manual):** PM/accounting review queue with one-click learn-and-apply rule creation

## 4.3 Variance Metrics
At each granularity (project, division, cost code, line item):
- Budget (current approved)
- Actual committed (bills + purchases)
- Actual labor (timesheets)
- Forecast at completion (EAC)
- Variance $ and variance %
- Burn rate trend (7-day/30-day)

## 4.4 Forecasting (MVP-simple, roadmap-advanced)
- MVP: linear burn + remaining committed logic
- Full roadmap: weighted EAC using historical overrun patterns by cost code/trade

---

## 5) UX Flows

## 5.1 Connect QuickBooks
1. Integrations page → “Connect QuickBooks Online”
2. OAuth authorize + callback
3. Success screen with company name + realm ID
4. Prompt to choose default sync window and timezone

## 5.2 Sync Project
1. User opens BuildBid Project → Financials tab
2. “Link to QuickBooks Project/Customer” modal
3. Map project, cost code template, and default vendor matching rule
4. Trigger initial sync; show progress state and summary counts

## 5.3 Variance Dashboard
- Top summary cards: Budget, Actuals, Variance, EAC, At-risk codes
- Table: cost code rows with expandable line-item detail
- Filters: date range, vendor, cost type (material/labor/sub)
- Exceptions panel: unmatched QBO lines requiring assignment
- Alert chips: “Over budget”, “High burn”, “Unmapped vendor”, “New CO impact”

---

## 6) Security, Compliance, and Controls
- OAuth token encryption at rest (KMS-backed key where available)
- Strict tenant isolation for realm/project mappings
- Principle of least privilege in scopes and service roles
- Signed webhook verification + replay attack protection
- Audit logs for:
  - connection/reconnection events
  - manual mapping edits
  - exception overrides
- Data minimization: only ingest required financial fields
- PII handling:
  - avoid exposing employee/vendor personal details beyond required identifiers
  - redact sensitive fields in logs
- Compliance posture:
  - SOC 2-aligned controls (access, logging, encryption, change management)
  - documented retention/deletion policy for raw integration payloads

---

## 7) Delivery Plan

## 7.1 MVP (2 Weeks)
**Week 1**
- OAuth + token storage + connection health endpoint
- Core tables/migrations for mappings and raw transactions
- Initial importer for Vendors, Bills, Bill Lines
- Project link UI + basic sync run orchestration

**Week 2**
- TimeActivity + Purchase ingestion
- Reconciliation tier 1/2 rules + exceptions queue
- Variance dashboard v1 (project + cost code)
- Webhook ingest + retry/DLQ + alerting basics
- QA hardening + launch checklist

**MVP Exit Criteria**
- ≥90% of bill lines auto-mapped on pilot projects with configured cost codes
- Daily sync stable with <1% failed events after retries
- PM can identify over-budget cost codes within one dashboard session

## 7.2 Full Roadmap (6–8 Weeks)
- Multi-company support per org
- Advanced reconciliation learning rules
- Change-order-aware budget versioning UI
- Forecasting model v2 (trade-adjusted EAC)
- Optional write-back of approved cost-code mappings/notes
- Notifications (Slack/email/in-app) for threshold breaches
- Benchmarking and cohort insights across projects

---

## 8) KPI Targets and Launch Plan

## 8.1 KPI Targets
**Adoption & setup**
- 70% of active pilot accounts connect QBO within first 14 days
- Median integration setup time < 20 minutes

**Data quality**
- Auto-match rate ≥ 85% in week 1 of pilot, ≥ 93% by week 4
- Exception aging: 90% resolved within 3 business days

**Operational outcomes**
- Detect budget variance 2+ weeks earlier vs baseline manual process
- Reduce monthly financial reconciliation effort by 40%
- Improve gross margin predictability by 10% on pilot jobs

**Reliability**
- Sync success rate ≥ 99% (after retries)
- P95 webhook-to-dashboard latency < 10 minutes

## 8.2 Launch Plan
1. **Design partner cohort (5–10 contractors):** controlled rollout
2. **Integration readiness checklist:** OAuth, mapping template, sync dry run, variance validation
3. **Shadow mode (first 1 week):** compare BuildBid variance vs accounting team spreadsheet
4. **Go-live:** enable alerts + PM workflow training
5. **Post-launch 30-day review:** KPI readout, error taxonomy, roadmap reprioritization

---

## 9) Risks and Mitigations
- **Risk:** Inconsistent cost coding across customers → **Mitigation:** mapping templates + onboarding wizard + exception coaching
- **Risk:** API limits or webhook gaps → **Mitigation:** hybrid webhook + scheduled incremental sync
- **Risk:** Token invalidation churn → **Mitigation:** proactive health checks + reconnect prompts + fallback scheduled retries
- **Risk:** PM distrust in variance numbers → **Mitigation:** drill-down traceability to source QBO transaction lines

## 10) Open Decisions
- Whether to support QBO Projects API features directly or continue Customer/Job abstraction first
- Whether labor burden rates are imported from payroll source or managed inside BuildBid
- Whether write-back to QBO should be enabled in phase 2 or deferred to phase 3
