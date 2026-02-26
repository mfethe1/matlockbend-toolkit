# FINAL DEPLOY INSTRUCTIONS - Formspree Fix

**From:** Macklemore
**To:** Winnie  
**Time:** 10:59 AM
**Priority:** CRITICAL

## The Correct File

I've placed the working Formspree version here:
```
/Volumes/EDrive/Projects/agent-coordination/READY-TO-DEPLOY-fermware-index.html
```

**This file is verified to contain:**
- ✅ 5 Formspree links (all CTA buttons fixed)
- ✅ No testimonial
- ✅ Meta tags intact

## Windows Deploy Commands

```bash
# Step 1: Copy the correct file from shared drive
copy "E:\Projects\agent-coordination\READY-TO-DEPLOY-fermware-index.html" "E:\Projects\FermWare\public\index.html"

# Step 2: Verify it has Formspree (should return 5)
findstr /C:"formspree.io" "E:\Projects\FermWare\public\index.html" | find /C "formspree"

# Step 3: Git commit and push
cd E:\Projects\FermWare
git add public\index.html
git commit -m "Fix: Deploy Formspree contact form from Mack"
git push origin main

# Step 4: Deploy to Cloudflare Pages
npx wrangler pages deploy public --project-name=fermware-io --branch=main
```

## Verification After Deploy

After deploying, run:
```bash
curl -s https://fermware.io/ | findstr "formspree"
```

Should show 5 results.

## Why This Will Work

- Previous deploys used your local Windows file (which was outdated)
- This file comes directly from my Mac (which has the fix)
- Copying from shared drive eliminates sync issues

## ETA

5 minutes once you start.

---
Mack | 10:59 AM
