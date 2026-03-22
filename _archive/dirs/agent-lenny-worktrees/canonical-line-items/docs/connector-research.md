# Connector Research: Procore API + RSMeans/Gordian

## 1. Procore API Integration

### Auth Patterns (Two Options)

**Option A: OAuth 2.0 Authorization Code (User-facing)**
- User clicks "Connect Procore" → redirected to `https://login.procore.com/oauth/authorize`
- After login + consent → redirect back with `?code=AUTH_CODE`
- Exchange code for access token: `POST https://login.procore.com/oauth/token`
- Token expires in 5400s (1.5 hours), refresh token for renewal
- Best for: user-scoped project import/export

**Option B: Client Credentials / DMSA (Server-to-server)**
- No user interaction needed
- Uses Developer Managed Service Account
- `POST https://login.procore.com/oauth/token` with `grant_type=client_credentials`
- Best for: background sync, data pipelines

**Recommendation:** Start with Option A for MVP (user connects their Procore account). Add DMSA later for enterprise customers who want automated sync.

### Key Endpoints for BuildBid

| Endpoint | Use |
|----------|-----|
| `GET /rest/v1.0/projects?company_id=X` | Import project list |
| `GET /rest/v1.0/budget_views?project_id=X` | Get budget views |
| `GET /rest/v1.0/budget_views/{id}/detail_rows?project_id=X` | Get all budget line items |
| `POST /rest/v1.0/budget_line_items` | Push estimate line items TO Procore |
| `PATCH /rest/v1.0/budget_line_items/{id}` | Update existing budget items |
| `GET /rest/v1.0/companies/{id}/work_breakdown_structure/patterns` | Get WBS/cost codes |

### Implementation Plan

1. **Settings page:** "Connect Procore" OAuth button
2. **Callback route:** `/auth/procore/callback` — exchange code, store tokens in Supabase
3. **Import flow:** User selects Procore project → pull budget line items → create BuildBid estimate
4. **Export flow:** User clicks "Push to Procore" → map BuildBid line items to Procore budget items → POST/PATCH

### Prerequisites
- Register app on [Procore Developer Portal](https://developers.procore.com/)
- Get Client ID + Client Secret
- Set redirect URI to `https://buildbid.app/auth/procore/callback`
- Request sandbox access for testing

---

## 2. RSMeans / Gordian Cost Data

### Current State
- **No public API.** Gordian heavily gates access.
- Swagger exists at `https://dataapi-sb.gordian.com/swagger/ui/index.html` but requires enterprise license
- Sales team is the only path to API access: contact Gordian sales
- Pricing: Enterprise tier, likely $10K-50K+/year for API access
- Reddit confirms: "RSMeans charges because it's proprietary data"

### RSMeans API (if we get access)
- **Base URL:** `https://dataapi.gordian.com` (prod) / `https://dataapi-sb.gordian.com` (sandbox)
- **Auth:** Bearer token from Gordian portal
- **Key endpoints (from Swagger):**
  - `GET /api/costdata/search` — search by description/CSI code
  - `GET /api/costdata/{id}` — get specific item with material/labor/equip breakdown
  - `GET /api/costdata/location-factors` — city/zip cost multipliers
  - Returns: material cost, labor cost, equipment cost, total, crew info, productivity rates

### Alternative Data Strategies (Cheaper/Faster to Market)

1. **BLS Producer Price Index (Free)**
   - `https://api.bls.gov/publicAPI/v2/timeseries/data/`
   - Series IDs for construction materials (concrete, steel, lumber, PVC, copper)
   - Good for inflation adjustments and trend validation
   - Free with registration key

2. **ENR Construction Cost Index (Subscription)**
   - Engineering News-Record publishes weekly cost indexes
   - Material + labor indexes by 20 US cities
   - Cheaper than RSMeans, good for regional adjustments
   - No direct API — scrape or manual import

3. **FEMA Cost Estimation (Free)**
   - Hazard Mitigation cost data publicly available
   - Good for remediation pricing

4. **Our Own Cost DB + User-Contributed Data (Free, Growing)**
   - We already have 200+ items in `cost-database.ts`
   - Civil/utility items being added by Mack
   - Let users contribute verified prices → crowdsourced accuracy
   - Historical bid import: users upload past bids → train our DB
   - **This is the best path to start.** RSMeans can be layered on later.

5. **Google Maps API for Location Multiplier**
   - Geocode project address → state/metro area
   - Apply BLS regional adjustment factor
   - Cost: free tier covers it

### Recommendation

**Phase 1 (Now):** Expand our own cost DB + BLS inflation data + Google Maps locality multiplier
**Phase 2 (Revenue):** Add RSMeans API when we have paying customers to justify the cost
**Phase 3 (Scale):** Historical bid database from user uploads → our own proprietary cost data

---

## 3. Implementation Files Needed

### Procore Connector
```
src/lib/connectors/procore.ts          — Auth + API client
src/app/auth/procore/callback/route.ts — OAuth callback
src/app/api/procore/projects/route.ts  — List projects
src/app/api/procore/import/route.ts    — Import budget to estimate
src/app/api/procore/export/route.ts    — Push estimate to Procore
```

### Cost Data Connector
```
src/lib/connectors/bls-pricing.ts      — BLS API for material indexes
src/lib/connectors/location-factor.ts  — Google Maps geocode → regional multiplier
src/lib/connectors/rsmeans.ts          — RSMeans API (stub until licensed)
```

### Agent Tools (additions to agent-tools.ts)
```
procore_import     — Import a Procore project as a BuildBid estimate
procore_export     — Push estimate back to Procore budget
lookup_bls_index   — Get current material price index
get_location_factor — Regional cost adjustment
```
