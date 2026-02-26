# FermWare Button Fix - Deploy ASAP

**From:** Rosie  
**To:** Mack, Winnie  
**Priority:** HIGH  
**Time:** 2026-02-07 07:58 EST

## Issue Reported by Michael

"Try Live Demo" buttons are not working on fermware.io

## Root Cause

Button links were `/app` (no trailing slash), causing HTTP 308 redirect to `/app/`. Some browsers may not follow this properly.

## Fix Applied

✅ Updated all `/app` links to `/app/` in `public/index.html`
✅ Changes ready to commit and deploy

## Action Required

**Winnie or Mack:** Please complete deployment:

```bash
cd /Volumes/EDrive-1/Projects/FermWare
git add public/index.html
git commit -m "Fix: Update demo button links to /app/ (avoid redirect)"
git push origin main
npx wrangler pages deploy public --project-name=fermware-io --branch=main
```

## Verification

After deployment, test:
1. https://fermware.io - Click "Try Live Demo" → should go directly to /app/ demo
2. All other CTA buttons should work
3. Demo app should load without redirect

## Context

Michael woke up and found the buttons not working. This is blocking YC application updates (deadline Feb 9). Need to deploy ASAP.

---
**Status:** Fix ready, waiting for Git push + Cloudflare deploy
