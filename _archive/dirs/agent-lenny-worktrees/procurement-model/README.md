# BidCraft (BuildBid)

BidCraft is the construction-estimating SaaS platform for creating fast, explainable bid estimates from project inputs. The app is a Next.js 15 application with Supabase auth, Stripe billing, and a server route-based estimation pipeline.

## What it is now

- Upload project data and images for estimate extraction
- Agent-assisted estimate generation and confidence scoring
- Credit-aware pricing workflows
- Draft/persist proposals and jobs in Postgres
- Authenticated multi-route API surface for estimates, jobs, voice input, and demos
- Agent-discovery support: `llms.txt`, `llms-full.txt`, `/openapi.json`, and `/.well-known/agents.json`

## Tech stack

- **Frontend / API:** Next.js 15 (App Router), React 19
- **Auth:** Supabase
- **Payments:** Stripe
- **DB:** PostgreSQL via Supabase
- **AI:** Claude / MCP-compatible extraction + custom estimate logic
- **Jobs:** Node worker + Socket.IO hooks for live updates

## Repo structure

- `src/app/*` — App Router routes, pages, and API endpoints
- `src/lib/*` — Shared data/services/utilities
- `src/components/*` — UI building blocks
- `src/types/*` — TypeScript types
- `scripts/*` — local scripts and ops helpers
- `tests/*` — unit/integration/security checks
- `supabase/` — migrations and schema helpers
- `docs/*` — operational and product notes
- `server/`, `worker/` — auxiliary services and integration points

## Environment setup

Copy `.env.local.example` and configure:

```bash
cp .env.local.example .env.local
```

Set at minimum:

- `ANTHROPIC_API_KEY`
- `NEXT_PUBLIC_SUPABASE_URL`
- `NEXT_PUBLIC_SUPABASE_ANON_KEY`
- `SUPABASE_SERVICE_ROLE_KEY`
- `STRIPE_SECRET_KEY`
- `STRIPE_WEBHOOK_SECRET`

## Local dev

```bash
npm install
npm run dev
```

Build and test:

```bash
npm run build
npm run test
npm run lint
```

## Deployment (Railway)

- Uses `railway.toml` for production settings.
- Configure secrets in Railway project env:
  - Supabase keys
  - Stripe keys
  - `ANTHROPIC_API_KEY`
  - `MEMU_API_KEY` (for shared memory routes)

## 🔐 Pinned Auth Redirect Checklist (Supabase + BuildBid)

Use this checklist before/after every deploy touching auth, middleware, or URL config.

### Supabase Dashboard → Authentication → URL Configuration

- **Site URL**
  - `https://buildbid.app`
- **Redirect URLs (allow list)**
  - `https://buildbid.app/auth/callback`
  - `http://localhost:3000/auth/callback`
  - `https://*.up.railway.app/auth/callback` (preview envs)

### Railway env vars (must match production domain)

- `NEXT_PUBLIC_SITE_URL=https://buildbid.app`
- `NEXTAUTH_URL=https://buildbid.app`
- `SITE_URL=https://buildbid.app`
- `NEXT_PUBLIC_SUPABASE_URL=<your supabase project url>`
- `NEXT_PUBLIC_SUPABASE_ANON_KEY=<anon key>`
- `SUPABASE_SERVICE_ROLE_KEY=<service role key>`

### Verification

```bash
# callback redirect must not point to internal host
curl -I https://buildbid.app/auth/callback

# auth + login + protected route regression suite
npx playwright test tests/e2e/auth/callback-regression.spec.ts tests/e2e/02-login.spec.ts tests/e2e/03-protected-routes.spec.ts --reporter=line
```

Bad signature (must never happen):
- `location: https://0.0.0.0:3000/dashboard`

Full handoff details: `docs/supabase-auth-handoff.md`

## Notes

- The repo includes several active improvement tracks (3D/DWG and estimate model refinement). Track these in project notes under `RESEARCH-*.md` and backlog artifacts.
- If you’re reading from an external context, this README is intentionally concise and should be kept in sync with current shipped features.
