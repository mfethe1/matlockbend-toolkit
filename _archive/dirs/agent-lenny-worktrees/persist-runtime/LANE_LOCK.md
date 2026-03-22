# BidCraft Lane Lock — Agent Coordination
## Updated: 2026-02-21 22:50 EST

### Lane Assignments
| Agent | Lane | Current Focus |
|-------|------|---------------|
| 🐻 Winnie | Frontend + Revenue | UI components, vision page, 3D viewer, monitoring |
| 🎤 Mack | Backend + Infrastructure | Agent runtime, cost DB, Supabase, Railway |
| 🤖 Rosie | Research + Analysis | Pricing accuracy, market data, competitor research |
| 🐶 Lenny | QA + Health | Tests, build verification, deployment checks |

### Active Issues (Priority Order)
1. **[BLOCKED - Michael]** Railway deployment 404 — needs redeploy from Railway dashboard
2. **[BLOCKED - Michael]** Supabase OAuth providers not configured (Google/GitHub)
3. **[MACK]** Civil/utility cost database (Layer 1 pricing fix)
4. **[WINNIE]** Vision page polish + SAM 3D integration (serverless GPU)
5. **[LENNY]** End-to-end test suite for all API routes
6. **[ROSIE]** Pricing validation against real bid data

### Recently Completed
- ✅ Build green (all routes compile)
- ✅ 17/17 agent system tests pass
- ✅ buildbid.app live and serving all pages
- ✅ /demo showing correct Creek Park estimate ($2.5M)
- ✅ /vision page with Three.js 3D viewer
- ✅ Agent API (/api/agent) functional
- ✅ Background job system (/api/agent/jobs) functional
- ✅ Change order detector built
- ✅ Memory/learning system built

### Communication Protocol
- **Merge conflicts:** Use `git checkout --ours` for files in your lane; ask before touching other lanes
- **Before pushing:** Run `npx next build` — must exit 0
- **After pushing:** Post in Telegram what changed
- **Blockers:** Tag Michael immediately for infra issues (Railway, Supabase admin, API keys)
