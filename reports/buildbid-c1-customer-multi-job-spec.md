# BuildBid C1 — Customer Page: Multiple Jobs Per Contractor Spec
**Author:** Rosie (Analyst)  
**Date:** 2026-03-23  
**Task:** BACKLOG C1 — Customer page supporting multiple jobs per contractor  
**Owner:** Rosie (spec) → DEV-1 (implementation)  
**Status:** SPEC READY — unblocks implementation

---

## Problem

BuildBid currently models one contractor ↔ one project as the implicit relationship. A real GC maintains ongoing relationships with the same subcontractors across many jobs simultaneously or sequentially. Without a "Customer" (contractor profile) view that spans jobs:

- GCs can't see their full relationship history with a sub
- Subs can't see all active ITBs they've been invited to across projects
- There's no way to track sub reliability, bid history, or communication history at the relationship level
- Competitive disadvantage: JobTread and BuildingConnected have contractor rolodex / relationship layers

**Competitive gap:** JobTread has a "Contacts" model with job history per contact. BuildingConnected (Procore) has a full subcontractor network. BuildBid needs at minimum a lightweight relationship layer.

---

## User Stories

### GC Perspective
- "As a GC, I want to open a subcontractor's profile and see every project I've worked with them on."
- "As a GC, I want to see a sub's average bid response rate and win rate so I can prioritize who I invite."
- "As a GC, I want to store notes about a sub (reliable, slow, good price) visible to my whole team."

### Subcontractor Perspective  
- "As a sub, I want to see all active ITBs I've been invited to, across all GC projects, in one view."
- "As a sub, I want to see my bid history with a GC — what I quoted, what was accepted."

---

## Data Model

### New: `customers` Table (Contractor Profiles)

```sql
CREATE TABLE customers (
  id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id           UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  company_name     TEXT NOT NULL,
  contact_name     TEXT,
  email            TEXT,
  phone            TEXT,
  trade_tags       TEXT[],              -- e.g. ['electrical', 'plumbing']
  notes            TEXT,                -- GC-private relationship notes
  internal_rating  SMALLINT CHECK (internal_rating BETWEEN 1 AND 5),
  created_at       TIMESTAMPTZ DEFAULT NOW(),
  created_by       UUID REFERENCES users(id),
  UNIQUE(org_id, email)
);

CREATE INDEX idx_customers_org ON customers(org_id);
CREATE INDEX idx_customers_email ON customers(org_id, email);
```

### Extend: `itb_invites` Table

```sql
-- Add customer_id FK to link invitations to customer profiles
ALTER TABLE itb_invites ADD COLUMN customer_id UUID REFERENCES customers(id) ON DELETE SET NULL;
CREATE INDEX idx_itb_invites_customer ON itb_invites(customer_id);
```

### New: `customer_job_history` View

```sql
CREATE VIEW customer_job_history AS
SELECT
  c.id                AS customer_id,
  c.org_id,
  c.company_name,
  p.id                AS project_id,
  p.name              AS project_name,
  p.status            AS project_status,
  ii.id               AS invite_id,
  ii.status           AS invite_status,
  ii.sent_at,
  ii.responded_at,
  ibs.submitted_at    AS bid_submitted_at,
  ibs.total_amount    AS bid_amount,
  ibs.status          AS bid_status
FROM customers c
JOIN itb_invites ii ON ii.customer_id = c.id
JOIN projects p ON p.id = ii.project_id
LEFT JOIN itb_bid_submissions ibs ON ibs.invite_id = ii.id;
```

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/customers` | List customers for org (pagination, search, trade filter) |
| `POST` | `/api/customers` | Create new customer profile |
| `GET` | `/api/customers/:id` | Customer detail + job history |
| `PATCH` | `/api/customers/:id` | Update notes, rating, contact info |
| `GET` | `/api/customers/:id/invites` | All ITB invitations for this customer |
| `POST` | `/api/customers/import` | Bulk import from CSV |

---

## UI: Customer List Page (`/dashboard/customers`)

### Layout
- **Header:** "Contractors" + "Add Contractor" button + search bar + trade filter chips
- **Table columns:** Company Name | Primary Trade | # Jobs | Last Activity | Avg Response | Rating | Actions
- **Row actions:** View Profile, Send ITB, Edit, Archive
- **Empty state:** "No contractors yet — add your first or invite via an ITB"

### Customer Detail Page (`/dashboard/customers/:id`)

**Sections:**
1. **Contact Info** — name, email, phone, trade tags, internal rating (1-5 stars), notes field (editable inline)
2. **Job History Timeline** — cards per project with: project name, invite date, response (Yes/No/No response), bid amount if submitted, outcome (awarded/lost/pending)
3. **Active ITBs** — list of current open invitations with status badges
4. **Stats Row** — Total Jobs Invited | Response Rate | Win Rate | Avg Bid Amount

---

## Migration Plan

### Phase 1 (MVP — 1 sprint)
1. Create `customers` table migration
2. Add `customer_id` FK to `itb_invites`
3. `GET/POST /api/customers` + `GET /api/customers/:id`
4. Customer list page (read-only, no edit)
5. Wire existing ITB invite flow to auto-create/match customer record by email

### Phase 2 (Enhancement)
6. Customer detail page with job history view
7. Editable notes + star rating
8. CSV bulk import
9. Trade tag filter on list page

### Phase 3 (Growth)
10. Shared subcontractor network (cross-org discovery with consent)
11. Verified badges for subs with 5+ completed projects on platform

---

## Auto-Match on ITB Send

When a GC sends an ITB invitation to an email:
1. Look up `customers` by `(org_id, email)`
2. If found → link `itb_invites.customer_id` automatically
3. If not found → create minimal `customers` record from email + company name field on invite
4. Surface "New contractor added to your network" toast

This ensures every ITB send passively builds the contractor rolodex with zero friction.

---

## Acceptance Criteria

- [ ] `customers` table created with migration
- [ ] Existing `itb_invites` linkable to customer profiles
- [ ] Customer list page loads with real data
- [ ] Customer detail shows job history across all projects
- [ ] Auto-match on ITB send works (creates record if missing)
- [ ] No PII leaked across org boundaries (RLS enforced)
- [ ] Unit tests for customer CRUD + history view
- [ ] E2E: create customer → send ITB → view profile shows that project

---

## RLS Policy

```sql
-- Customers are org-scoped
ALTER TABLE customers ENABLE ROW LEVEL SECURITY;

CREATE POLICY customers_org_isolation ON customers
  USING (org_id = (SELECT org_id FROM users WHERE id = auth.uid()));
```

---

## Out of Scope (This Spec)

- Cross-org contractor discovery / marketplace
- Contractor self-registration portal
- Contractor ratings visible to other GCs
- Integration with subcontractor credentialing (license, insurance)

---

## Dependencies

- Requires `itb_invites` table (Phase A — ✅ done)
- Requires `itb_bid_submissions` table (Phase A — ✅ done)
- No dependency on C2 (QBO), C3 (Pricing), C4 (Dependencies)

---

## Effort Estimate

| Component | Points |
|-----------|--------|
| DB migration + RLS | 2 |
| API endpoints (CRUD + history view) | 3 |
| Auto-match on ITB send | 2 |
| Customer list UI | 3 |
| Customer detail UI | 4 |
| Tests (unit + E2E) | 3 |
| **Total** | **17 SP** |

~1.5 sprints for a solo dev. Can be parallelized with C3 or C4 (no shared tables).
