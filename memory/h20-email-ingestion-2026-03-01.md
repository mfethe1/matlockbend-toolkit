# H20 — Real Email Ingestion + Quote Parsing Loop
**Date:** 2026-03-01  
**Agent:** Lenny (QA / backend subagent)

---

## Objective
Implement a webhook/parser flow to extract quote data from inbound emails into the bid leveling table.

---

## Implementation Summary

### Files Created

#### 1. `src/lib/email/quote-parser.ts`
Enhanced quote parser with a proper `QuoteExtraction` interface (superset of existing `ParsedQuote`).
- **New types:** `ExtractedLineItem` (adds `confidence` + `tradeHint` per item), `QuoteExtraction` (adds `tradeType`, `fieldConfidence` breakdown)
- **Trade detection:** keyword-based heuristic across 10 trade categories (Concrete, Framing, Electrical, Plumbing, HVAC, Roofing, Drywall, Excavation, Masonry, Steel)
- **Line item extraction:** 3-pass regex (detailed qty+unit+price, numbered list, simple description+price)
- **Per-field confidence:** `vendorName`, `tradeType`, `totalCost`, `lineItems` all scored independently
- **Back-compat shim:** `parseEmailQuoteCompat()` wraps output in original `ParsedQuote` shape

#### 2. `src/app/api/email/ingest/route.ts`
POST webhook endpoint (`/api/email/ingest`).
- Accepts `{ from, subject, body, attachments?, projectId? }`
- Enriches body with From/Subject headers if not present
- Calls `parseQuoteFromEmail` → `syncQuoteToLevelingTable`
- Returns `{ success, quoteId, projectId, vendorName, tradeType, confidence, extractedItems, lineItems, levelingRows }`
- In-memory leveling store (stub — ready for Supabase upsert TODO marked)

#### 3. `src/lib/email/leveling-sync.ts`
Merges parsed extractions into `LevelingTable` structure.
- `syncQuoteToLevelingTable(extraction, existingTable, projectId)`: upsert by normalized description
- `buildLevelingView(table)`: produces flat rows with lowestCost / lowestVendor for UI rendering
- Null-fills existing vendor columns when new rows are added

---

## Test Results

**File:** `tests/quote-parser.test.ts`  
**Command:** `npx vitest run tests/quote-parser.test.ts`

```
 ✓ tests/quote-parser.test.ts (7 tests) 4ms

 Test Files  1 passed (1)
       Tests  7 passed (7)
    Start at  06:39:32
    Duration  169ms
```

### Test Coverage
| # | Test | Result |
|---|------|--------|
| TC1 | Valid full quote (vendor + total + line items + trade detection) | ✅ |
| TC2 | Partial quote — no explicit total, inferred from line items | ✅ |
| TC3 | No quote detected — safe defaults returned | ✅ |
| TC4 | Price extraction accuracy (detailed line items with qty/unit/price) | ✅ |
| TC5 | Vendor detection from multiple patterns + email fallback | ✅ |
| TC6 | Line item array — structure, length, confidence per item | ✅ |
| TC7 | Empty body — no throw, confidence=0, lineItems=[] | ✅ |

---

## Build Status

`npm run build` fails with a **pre-existing** error unrelated to H20:
```
Type error: File '.next/types/app/api/3d/generate-model/route.ts' not found.
```

TypeScript check on H20 files specifically:
```bash
$ npx tsc --noEmit 2>&1 | grep "src/lib/email\|src/app/api/email"
(no output — zero errors in H20 files)
```

Total pre-existing TS errors in repo: 113 (all in tests/ or unrelated src/ files).  
**H20 files are type-clean.**

---

## DID / NEXT / NEED

**DID:**
- Implemented `quote-parser.ts`, `leveling-sync.ts`, `ingest/route.ts`
- 7/7 tests passing
- Zero TypeScript errors in H20 files

**NEXT:**
- Replace in-memory store in `ingest/route.ts` with real Supabase `leveling_quotes` upsert
- Wire `POST /api/email/ingest` into SendGrid/Mailgun inbound webhook config
- Build leveling UI component using `buildLevelingView()` output

**NEED:**
- Supabase `leveling_quotes` table schema creation (migration)
- Email provider webhook secret for HMAC verification
