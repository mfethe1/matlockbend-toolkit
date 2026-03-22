# Realistic Stress Benchmark Pack (BuildBid)

Generated for upload + extraction + estimation pressure tests.

## Primary files

1. `residential_subdivision_fullset_120MB.pdf`
   - Size: ~112 MB
   - Pages: 26
   - Scenario: neighborhood subdivision + utility/site sheets

2. `commercial_mixed_use_fullset_1_04GB.pdf`
   - Size: ~1.04 GB
   - Pages: 240
   - Scenario: mixed-use commercial full drawing set

## Supplemental transport-only files
(Already generated in `samples/stress-benchmark/`)
- `mixed_use_complex_synthetic_3GB.pdf`
- `city_block_redevelopment_synthetic_5GB.pdf`

Use these two for upload pipeline pressure only (not extraction accuracy).

## Expected output benchmark targets

### Residential (120MB)
- Project type inferred: residential / subdivision
- Trades detected: sitework, utility, concrete, framing, electrical, plumbing
- Estimate confidence target: >= 0.80
- Missing critical scope items: <= 2
- Processing SLA target: <= 8 min

### Commercial (1.04GB)
- Project type inferred: commercial / mixed-use
- Trades detected: civil, structural, architectural, mechanical, electrical, plumbing, fire-protection
- Estimate confidence target: >= 0.75
- Missing critical scope items: <= 4
- Processing SLA target: <= 20 min

## Scoring template
For each run capture:
- upload_success (bool)
- presign_latency_ms
- upload_latency_ms
- extraction_latency_ms
- total_time_ms
- estimate_confidence
- trade_coverage_percent
- critical_scope_gaps_count
- 3d_consistency_score (if runQa enabled)
- user_visible_errors (array)

## Run command ideas
- Upload test: use `/upload` UI with each file
- API path: `/api/upload/presign` then `/api/upload` with directUploads metadata
- 3D QA pass: call `/api/3d/generate-model` with `runQa=true`
