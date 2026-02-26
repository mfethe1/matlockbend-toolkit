# BuildBid 2.0 PRD — Immediate Research/Build Assignments (from Michael)

Task: Use Firecrawl + codebase + quick benchmarking to support the PRD.

1) Trade partitioning feasibility:
- Identify geometry-to-trade classification rules for line items in residential/commercial baselines.
- Propose deterministic mapping from extracted geometry features to trade buckets.
- Return by tonight (DID/NEXT/NEED).

2) World-model ingestion API design:
- Draft minimal schema for: lot geometry, building footprint, utility/terrain zones, adjacency graph.
- Suggest DB changes and API contract impact for /api/vision/extract-3d and /api/estimate.

3) Agentic sync path:
- Prioritize which integrations are fastest for a “blow your mind” demo: Procore/Outlook/4D logic first?
- Include one fallback if credentials missing.
