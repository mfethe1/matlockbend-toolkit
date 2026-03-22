# Launch Readiness Gate Report

- **Timestamp (UTC):** 2026-03-06T13:43:53.979Z
- **Overall:** **FAIL**

## Component Status

| Component | Status | Details |
|---|---|---|
| Typecheck sanity | PASS | Completed successfully. |
| Build sanity | PASS | Completed successfully. |
| Targeted security route checks (estimate/share/auth) | PASS | Completed successfully. |
| Targeted E2E/UI smoke (route integrity + auth redirect + share flow + dashboard projects) | FAIL | Command failed: E2E_BASE_URL=https://buildbid.app npx playwright test tests/e2e/ui/00-route-link-integrity.spec.ts tests/e2e/ui/02-auth-flow.spec.ts tests/e2e/ui/06-share-export.spec.ts tests/e2e/ui/03-dashboard-projects.spec.ts --reporter=line
 |
| Upload watchdog refresh | PASS | Completed successfully. |
| Upload watchdog (hourly regression) | N/A | Watchdog in passive mode. Set UPLOAD_WATCHDOG_LIVE=1 for live hourly upload checks. |
| Review council score threshold | N/A | No parsable score entries found in /Users/harrisonfethe/.openclaw/workspace/construction-bid-app/reviews. |

## Execution Evidence

### Typecheck sanity
- Status: **PASS**
- Command: `npx tsc --noEmit`
- Duration: 3694 ms

### Build sanity
- Status: **PASS**
- Command: `npm run build`
- Duration: 22824 ms
- Output (tail):
```text
...              6.88 kB         113 kB
├ ƒ /estimate/[id]                       38.5 kB         461 kB
├ ○ /image-to-3d                         6.29 kB         109 kB
├ ƒ /itb/[token]                         1.56 kB         104 kB
├ ○ /login                                 22 kB         183 kB
├ ○ /memories                              267 B         103 kB
├ ○ /preview-home                          169 B         106 kB
├ ○ /quote                                 267 B         103 kB
├ ƒ /share/[id]                          8.08 kB         111 kB
├ ○ /store                                 267 B         103 kB
├ ○ /upload                              3.74 kB         110 kB
├ ƒ /verify/[id]                         5.81 kB         164 kB
├ ○ /vision                              6.62 kB         380 kB
└ ○ /world                               14.3 kB         405 kB
+ First Load JS shared by all             103 kB
  ├ chunks/1255-a390e12b70b4a9fb.js        46 kB
  ├ chunks/4bd1b696-f785427dddbba9fb.js  54.2 kB
  └ other shared chunks (total)          2.32 kB


ƒ Middleware                             85.7 kB

○  (Static)   prerendered as static content
ƒ  (Dynamic)  server-rendered on demand
```

### Targeted security route checks (estimate/share/auth)
- Status: **PASS**
- Command: `E2E_BASE_URL=https://buildbid.app npx playwright test tests/e2e/auth/callback-regression.spec.ts tests/e2e/ui/06-share-export.spec.ts tests/e2e/ui/02-auth-flow.spec.ts --reporter=line`
- Duration: 7326 ms
- Output (tail):
```text
...directs safely
[1A[2K[12/19] tests/e2e/auth/callback-regression.spec.ts:35:7 › Auth Callback — Regression Matrix › SQL injection in code param → redirects safely
[1A[2K[13/19] tests/e2e/ui/06-share-export.spec.ts:54:7 › Share + export workflows › contractor view exposes contingency and markup controls
[1A[2K[14/19] tests/e2e/auth/callback-regression.spec.ts:42:7 › Auth Callback — Regression Matrix › valid next=/dashboard → after success, target is /dashboard
[1A[2K[15/19] tests/e2e/ui/06-share-export.spec.ts:61:7 › Share + export workflows › csv export actions open export endpoints
[1A[2K[16/19] tests/e2e/auth/callback-regression.spec.ts:48:7 › Auth Callback — Regression Matrix › open redirect via next param is NOT followed
[1A[2K[17/19] tests/e2e/auth/callback-regression.spec.ts:57:7 › Auth Callback — Regression Matrix › redirect location never points to internal hosts
[1A[2K[18/19] tests/e2e/auth/callback-regression.spec.ts:66:7 › Auth Callback — Regression Matrix › POST to /auth/callback returns 405
[1A[2K[19/19] tests/e2e/ui/06-share-export.spec.ts:79:7 › Share + export workflows › proposal-style export CTA exists on demo estimate page
[1A[2K  19 passed (6.1s)
```

### Targeted E2E/UI smoke (route integrity + auth redirect + share flow + dashboard projects)
- Status: **FAIL**
- Command: `E2E_BASE_URL=https://buildbid.app npx playwright test tests/e2e/ui/00-route-link-integrity.spec.ts tests/e2e/ui/02-auth-flow.spec.ts tests/e2e/ui/06-share-export.spec.ts tests/e2e/ui/03-dashboard-projects.spec.ts --reporter=line`
- Duration: 80091 ms
- Output (tail):
```text
...ow-trace test-results/ui-00-route-link-integrity-dfc2a-y-demo-resolves-without-404-retry1/trace.zip

    ────────────────────────────────────────────────────────────────────────────────────────────────


[1A[2K[22/27] tests/e2e/ui/00-route-link-integrity.spec.ts:23:9 › UI route integrity › /demo-enterprise resolves without 404
[1A[2K[23/27] tests/e2e/ui/00-route-link-integrity.spec.ts:23:9 › UI route integrity › /demo-3d resolves without 404
[1A[2K[24/27] tests/e2e/ui/00-route-link-integrity.spec.ts:23:9 › UI route integrity › /image-to-3d resolves without 404
[1A[2K[25/27] tests/e2e/ui/00-route-link-integrity.spec.ts:23:9 › UI route integrity › /vision resolves without 404
[1A[2K[26/27] tests/e2e/ui/00-route-link-integrity.spec.ts:23:9 › UI route integrity › /memories resolves without 404
[1A[2K[27/27] tests/e2e/ui/00-route-link-integrity.spec.ts:23:9 › UI route integrity › /store resolves without 404
[1A[2K[28/27] (retries) tests/e2e/ui/00-route-link-integrity.spec.ts:23:9 › UI route integrity › /customer resolves without 404
[1A[2K  1 failed
    tests/e2e/ui/00-route-link-integrity.spec.ts:23:9 › UI route integrity › /demo resolves without 404 
  26 passed (1.3m)
```

### Upload watchdog refresh
- Status: **PASS**
- Command: `npm run watchdog:upload`
- Duration: 486 ms
- Output (tail):
```text
> bidcraft@0.1.0 watchdog:upload
> tsx scripts/upload_regression_watchdog.ts

Upload watchdog report written to /Users/harrisonfethe/.openclaw/workspace/construction-bid-app/reports/upload-watchdog/latest.md
```

### Upload watchdog (hourly regression)
- Status: **N/A**
- Output (tail):
```text
Summary source: /Users/harrisonfethe/.openclaw/workspace/construction-bid-app/reports/upload-watchdog/latest.json
```

### Review council score threshold
- Status: **N/A**
