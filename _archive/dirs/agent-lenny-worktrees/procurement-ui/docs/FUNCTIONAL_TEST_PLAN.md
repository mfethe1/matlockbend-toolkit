# BuildBid Functional Test Plan

## Critical User Journeys

### Journey 1: Upload → Estimate → Review (Core Loop)
1. [ ] User uploads a blueprint PDF → classifier detects document type
2. [ ] Project router identifies domain (residential/civil/commercial)
3. [ ] Correct extraction prompt runs (civil prompt for sewer plans, NOT residential)
4. [ ] Line items generated with unit costs from cost database
5. [ ] Proactive validator runs automatically, flags issues
6. [ ] Estimate displayed in editable grid with confidence scores
7. [ ] User can click any cell to edit quantity, unit cost, description
8. [ ] Totals recalculate on every edit
9. [ ] Changes persist to Supabase

### Journey 2: Chat Agent Interaction
1. [ ] User types "what's the total?" → agent responds without tool use
2. [ ] User types "change sewer pipe to 3000 LF" → agent uses update_line_item tool
3. [ ] User types "swap PVC for DIP at $55/LF" → agent uses swap_material tool
4. [ ] User types "add dewatering for $15,000" → agent uses add_line_item tool
5. [ ] User types "remove the erosion control" → agent uses remove_line_item tool
6. [ ] User types "validate this estimate" → agent runs validate_estimate, reports issues
7. [ ] User types "what does 8 inch PVC cost?" → agent uses lookup_cost tool
8. [ ] Chat history persists across page reloads (chat_sessions table)
9. [ ] Audit trail recorded for every tool call (ai_agent_logs table)

### Journey 3: Civil Project Accuracy (Creek Park Fix)
1. [ ] Upload Creek Park sewer plans
2. [ ] Router classifies as "civil" (NOT residential)
3. [ ] Civil extraction prompt extracts: pipe runs, manholes, crossings
4. [ ] Estimate total is $1.5-2.5M (NOT $480K)
5. [ ] Line items include: 8" PVC at $32-85/LF, manholes at $4,200+/EA
6. [ ] Missing scope flagged: dewatering, CCTV, MOT, bonds, as-builts

### Journey 4: Learning Loop
1. [ ] User corrects a unit cost (e.g., $42 → $55 for sewer pipe)
2. [ ] Correction recorded in cost_corrections table
3. [ ] Next estimate for similar item uses learned cost
4. [ ] User marks bid as "won" or "lost" → recorded in bid_outcomes
5. [ ] Historical comparison available: "similar projects in this region cost $X-$Y"

### Journey 5: Auth + Billing
1. [ ] New user signs up via Supabase auth
2. [ ] Free tier: 3 estimates, basic chat
3. [ ] Stripe checkout for Pro plan
4. [ ] Credits deducted per tool call
5. [ ] Credit exhaustion blocks tool use (but not chat)

## API Endpoint Tests

| Endpoint | Method | Status |
|----------|--------|--------|
| `/api/health` | GET | ✅ Returns 200 |
| `/api/upload` | POST | Test with blueprint PDF |
| `/api/chat` | POST | Test with estimateId + message |
| `/api/agent/chat` | POST | Test agent loop with tool use |
| `/api/estimate/[id]` | GET | Test estimate retrieval |
| `/api/demo` | POST | Test demo flow |
| `/api/nic-scan` | POST | Test NIC scanner |
| `/api/rfi/generate` | POST | Test RFI generation |
| `/api/market-data` | GET | Test market data lookup |
| `/api/bid-outcome` | POST | Test bid outcome recording |
| `/api/stripe/checkout` | POST | Test Stripe session creation |

## Component Tests

| Component | What to Verify |
|-----------|---------------|
| Project Router | "sewer plan.pdf" → civil, "floor plan.pdf" → residential |
| Civil Extraction | Returns pipe LF, manhole counts, not rooms/sqft |
| Estimate Engine | Civil items priced from civil DB, not residential |
| Proactive Validator | Flags missing mobilization, bonds, testing for civil |
| Learning Engine | Corrections stored and retrieved by region+domain |
| Cost Database | 200+ items searchable, regional multipliers work |
| Scope Completeness | Detects missing electrical rough-in, cleanup, permits |

## Deployment Checklist

- [ ] `npm run build` succeeds with zero errors
- [ ] Railway deployment completes
- [ ] `/api/health` returns 200
- [ ] Supabase migrations applied (all tables exist)
- [ ] Anthropic API key set in Railway env vars
- [ ] Stripe keys configured (test mode for staging)
- [ ] CORS headers allow bidcraft-app-production domain
