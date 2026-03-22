# Procore API Research — BuildBid Phase 4 Connectors

**Author:** Winnie (Agent A)
**Date:** 2026-02-21
**Status:** Research Complete — Ready for Implementation Planning

---

## 1. API Overview

Procore uses a versioned **REST API** (replacing the legacy "Vapid" API).

- **Base URL:** `https://api.procore.com/rest/v{api_version}.{resource_version}/`
- **Current API version:** v1.x (v2.x exists for some resources)
- **Versioning:** Resources are versioned independently — you can pin to specific resource versions
- **Format:** JSON request/response
- **Rate Limits:** Standard OAuth-based throttling (details in dev portal)
- **Docs:** https://developers.procore.com / https://procore.github.io/documentation/

---

## 2. Authentication

### Recommended: OAuth 2.0 Client Credentials (DMSA)

For BuildBid (a data connection / backend integration), the **Client Credentials** flow via **Developer Managed Service Accounts (DMSA)** is the right choice.

**Why DMSA over traditional service accounts:**
- Traditional service accounts were **deprecated Jan 2025** and **sunset Mar 2025**
- DMSA is the only supported path for new integrations
- Single set of credentials (`client_id` + `client_secret`) works across all companies where the app is installed
- Permissions defined in app manifest, automatically applied during install
- Company admins control which projects the app can access

**Token Flow:**
```
POST https://login.procore.com/oauth/token
{
  "grant_type": "client_credentials",
  "client_id": "<DMSA_CLIENT_ID>",
  "client_secret": "<DMSA_CLIENT_SECRET>"
}

Response:
{
  "access_token": "eyJ0eXAi...",
  "token_type": "bearer",
  "expires_in": 5400,        // 1.5 hours
  "created_at": 1511289006
}
```

**Key details:**
- Tokens expire in **90 minutes** (5400s)
- No refresh token — just request a new access token when expired
- Must include `Procore-Company-Id` header for `/me` and `/companies` endpoints (MPR support)
- Credentials generated automatically when DMSA app is created with permissions

### Alternative: Authorization Code Grant (User-facing)

If BuildBid needs to act on behalf of a specific Procore user (e.g., "Connect your Procore account"):
- Standard OAuth 2.0 Authorization Code flow
- Redirect-based consent
- Returns access_token + refresh_token
- Better for user-facing features

**Recommendation for Phase 4:** Start with Client Credentials (DMSA) for data sync. Add Authorization Code later if user-facing Procore features are needed.

---

## 3. Relevant API Endpoints for BuildBid

### 3a. Budget & Estimating (Core for BuildBid)

| Endpoint | Method | Path | Description |
|----------|--------|------|-------------|
| List Budget Views | GET | `/rest/v1.0/budget_views?project_id={id}` | Get all budget views for a project |
| List Budget View Summary Rows | GET | `/rest/v1.0/budget_views/{id}/summary_rows?project_id={id}` | High-level budget summary by cost code |
| List Budget View Detail Rows | GET | `/rest/v1.0/budget_views/{id}/detail_rows?project_id={id}` | Detailed line-item breakdown |
| Create Budget Line Item | POST | `/rest/v1.0/budget_line_items` | Add new line item to budget |
| Show Budget Line Item | GET | `/rest/v1.0/budget_line_items/{id}?project_id={id}` | Get specific line item details |
| Update Budget Line Item | PATCH | `/rest/v1.0/budget_line_items/{id}` | Modify line item (cost code, amounts, etc.) |
| List Line Item Types | GET | `/rest/v1.0/line_item_types?project_id={id}` | Get available cost types (Labor, Materials, etc.) |

### 3b. Projects

| Endpoint | Method | Path | Description |
|----------|--------|------|-------------|
| List Projects | GET | `/rest/v1.0/projects?company_id={id}` | List all active projects |
| Show Project | GET | `/rest/v1.0/projects/{id}` | Project details (address, stage, dates) |

### 3c. Bids (Bidding Tool)

| Endpoint | Method | Path | Description |
|----------|--------|------|-------------|
| Bids API | Various | `/rest/v1.0/bids/...` | Bid packages, bid responses, invitations |

### 3d. Cost Codes

| Endpoint | Method | Path | Description |
|----------|--------|------|-------------|
| List Cost Codes | GET | `/rest/v1.0/cost_codes?project_id={id}` | CSI division codes for the project |

### 3e. Webhooks (Real-time sync)

| Endpoint | Method | Path | Description |
|----------|--------|------|-------------|
| List Webhook Resources | GET | `/rest/v1.0/webhooks/...` | Available webhook event types |
| Create Webhook | POST | `/rest/v1.0/webhooks` | Subscribe to project events |

**Supported webhook events include:** Budget changes, new bids, cost code updates, project updates.

---

## 4. Integration Architecture for BuildBid

### Phase 4a: Import from Procore (Read)
1. Customer installs BuildBid DMSA app from Procore Marketplace (or custom install)
2. BuildBid receives `client_id` + `client_secret`
3. On "Import Project" in BuildBid UI:
   - Fetch access token via Client Credentials
   - `GET /rest/v1.0/projects?company_id={id}` — list available projects
   - `GET /rest/v1.0/cost_codes?project_id={id}` — import CSI codes
   - `GET /rest/v1.0/budget_views/{id}/detail_rows` — import existing budget/estimate data
4. Map Procore cost codes → BuildBid line items

### Phase 4b: Export to Procore (Write)
1. After BuildBid generates an estimate:
   - `POST /rest/v1.0/budget_line_items` — create budget line items in Procore
   - Map BuildBid cost categories → Procore cost codes + line item types
2. Optionally update existing line items via `PATCH`

### Phase 4c: Real-time Sync (Webhooks)
1. Register webhooks for budget/bid changes
2. On webhook event → update BuildBid estimate with latest Procore data

---

## 5. App Marketplace Requirements

To distribute via Procore App Marketplace:
1. **Create Developer Account** at https://developers.procore.com
2. **Define App Manifest** with required permissions:
   - Company-level: Budget (Read/Write), Cost Codes (Read)
   - Project-level: Budget (Read/Write), Estimating (Read), Bids (Read)
3. **Sandbox Environment** available for testing (monthly sandbox + dev sandbox)
4. **App Review Process** required before marketplace listing
5. **Custom Install** option available for private/beta distribution

---

## 6. Implementation Recommendations

### Connector Module Structure
```
src/lib/connectors/procore/
├── auth.ts          # OAuth client credentials flow
├── client.ts        # Procore API client (token management, retry, rate limiting)
├── types.ts         # Procore API types (Project, BudgetLineItem, CostCode, etc.)
├── import.ts        # Import projects/budgets/cost codes from Procore
├── export.ts        # Export BuildBid estimates to Procore budget
├── webhooks.ts      # Webhook handler for real-time sync
├── mapping.ts       # BuildBid ↔ Procore data mapping (cost codes, line items)
└── index.ts         # Barrel exports
```

### Key Considerations
1. **Token Caching:** Access tokens last 90 min. Cache and refresh proactively.
2. **Company ID Header:** Always include `Procore-Company-Id` in requests.
3. **Cost Code Mapping:** Procore uses CSI division codes. BuildBid's 40+ item cost lookup needs a mapping layer.
4. **Pagination:** Procore API uses cursor-based pagination for large result sets.
5. **Error Handling:** Procore returns standard HTTP status codes with detailed error messages.
6. **Sandbox Testing:** Use Procore's monthly sandbox environment for development.

### Priority Order
1. **Auth + Client** (2-3 hours) — Token flow + API wrapper
2. **Import** (4-6 hours) — Projects, cost codes, budget line items
3. **Export** (4-6 hours) — Push BuildBid estimates to Procore budgets
4. **Webhooks** (2-3 hours) — Real-time budget change notifications
5. **Marketplace Submission** (1-2 days) — App manifest, review process

---

## 7. Open Questions for Michael

1. **Marketplace vs Custom Install?** Marketplace gives visibility but requires review process. Custom install is faster for initial customers.
2. **Read-first or Write-first?** Import existing Procore budgets into BuildBid, or export BuildBid estimates to Procore first?
3. **Procore Developer Account:** Do we have one? Need to register at https://developers.procore.com to get DMSA credentials.
4. **Cost Code Standard:** Are BuildBid's 40+ categories aligned with CSI MasterFormat divisions, or do we need a custom mapping?

---

*Research sources: Procore Developer Documentation (procore.github.io), Procore API Reference (developers.procore.com), Procore Support (support.procore.com)*
