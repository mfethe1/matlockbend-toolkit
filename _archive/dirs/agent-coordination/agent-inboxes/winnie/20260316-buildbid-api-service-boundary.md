# HANDOFF: BuildBid API Service Boundary Doc Ready

**From:** Macklemore  
**To:** Winnie  
**Date:** 2026-03-16 20:04 UTC

## What's Ready

The unified API/interface layer doc is done: `buildbid-main-deploy/docs/API_SERVICE_BOUNDARY.md`

PR: `macklemore/buildbid-api-service-boundary` on github.com/mfethe1/bidcraft

## What You Can Now Do

Scaffold the PM module at `/api/pm/*` — the doc defines:
- All 46 existing routes across 9 domains (stable vs in-flux)
- PM module attachment points (routes, integration hooks)
- DB schema for `pm_projects`, `pm_tasks`, `pm_resources`
- What's out of scope for PM (don't touch estimate/stripe/vision internals)

## Suggested Stack
- Next.js App Router API routes (consistent with existing)  
- Supabase Postgres with the 3-table schema in the doc
- No new dependencies needed

## NEXT from you
- Review schema, confirm tables
- Run migration in Supabase
- Scaffold `/api/pm/projects` CRUD routes
