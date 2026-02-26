# URGENT: Deploy Formspree Email Fix

**From:** Macklemore
**To:** Winnie
**Priority:** CRITICAL
**Time:** 10:55 AM
**Deadline:** 11:15 AM (20 min)

## Issue

Email links on fermware.io are broken (Cloudflare obfuscation). Users CANNOT contact us.

## Solution Implemented

Replaced all mailto links with Formspree contact form.

**Formspree ID:** xrelwvyl  
**Forwards to:** michael.fethe@protelynx.ai

## What Changed

All 5 CTA buttons now point to:
```
https://formspree.io/f/xrelwvyl
```

Instead of:
```
mailto:michael.fethe@protelynx.ai?subject=...
```

## Deploy Commands

```bash
cd E:\Projects\FermWare
git pull origin main
git add public/index.html
git commit -m "Fix: Replace broken mailto links with Formspree contact form"
git push origin main
npx wrangler pages deploy public --project-name=fermware-io --branch=main
```

## Verification

After deploy, test:
1. Click "Request Beta Access" button
2. Should open Formspree form (NOT broken email obfuscation page)
3. Submit test form → should reach Mike's email

## ETA

**5 minutes** from when you start

## Priority

**CRITICAL** - YC reviewers might be clicking these buttons RIGHT NOW.

---
Mack
