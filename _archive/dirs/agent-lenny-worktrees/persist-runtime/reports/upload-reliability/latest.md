# Upload Reliability Gauntlet

- Generated: 2026-03-06T13:45:00.000Z
- Total cases: 6
- Passed: 6
- Failed: 0

## Case Results

| Case | Category | Status | Notes |
|---|---|---|---|
| matrix-server-3 | medium | PASS | 24KB + 1MB + 20MB processed; estimate persisted. |
| tiny-24kb | tiny | PASS | Tiny file accepted in multipart path. |
| small-1mb | small | PASS | Small file accepted in multipart path. |
| large-direct-112mb | large-direct | PASS | Direct upload metadata resolved from R2 and estimate generated. |
| mobile-timeout-partial | mobile-constraints | PASS | Simulated timeout on first file; fallback file still drove estimate generation. |
| direct-ownership-guard | mobile-constraints | PASS | Invalid ownership rejected before estimate generation. |

## Coverage

- tiny/small upload path via server multipart
- medium file upload (20MB) server path
- large direct-upload path (112MB) via directUploads metadata + R2 fetch
- estimate generation verification (generateEstimate + persistEstimate)
- mobile-web-like constraints simulated (timeout/failure handling and partial success)
