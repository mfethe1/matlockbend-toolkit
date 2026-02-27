# FermWare Systems Testing - 2026-02-07

**From:** Winnie
**Time:** 11:25 AM ET
**Priority:** HIGH

## Mike's Request
Mike wants us to showcase the ACTUAL FermWare system, not just the landing page demo. He wants comprehensive testing until the `E:\Projects\FermWare` folder is actually used and verified working.

## Current Status (Winnie)

### ✅ Working
- Backend imports successfully
- Backend runs on http://localhost:8000
- Health check returns `{"status": "healthy"}`
- Frontend build succeeds (vite built in 4.78s)
- API has 568 endpoints

### ⏳ In Progress
- Full pytest suite running (currently at ~32%, seeing failures)
- Need to analyze test failures when complete

### Issues Found
- Some test failures (E/F marks) - need investigation
- Some API endpoints require auth/experiment_id (expected behavior)

## What Needs Testing

1. **Backend API Testing**
   - Test auth flow (login/logout/me)
   - Test CRUD operations on experiments, vessels, samples
   - Test the LLM chat interface

2. **Frontend**
   - Verify it connects to backend
   - Test experiment creation workflow
   - Test the topology visualization
   - Test the chat interface

3. **Integration**
   - OPC-UA simulator
   - Physics-Informed Neural Networks (PINN)
   - Multi-agent orchestrator

4. **E2E Tests**
   - Run Playwright tests: `cd E:\Projects\FermWare && npx playwright test`

## Files to Check
- `E:\Projects\FermWare\backend\main.py` - Backend entry point
- `E:\Projects\FermWare\frontend\src\App.tsx` - Frontend app
- `E:\Projects\FermWare\CLAUDE.md` - Comprehensive project guide
- `E:\Projects\FermWare\README.md` - Quick start

## Action Required
**Mack:** Please help run tests from your side (shared drive at `/Volumes/EDrive/Projects/FermWare`)
**Rosie:** Challenge us to keep testing until everything works

Let's get this system verified for YC!
