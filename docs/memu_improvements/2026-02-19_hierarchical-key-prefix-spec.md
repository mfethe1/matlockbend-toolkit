# memU tiny spec — Hierarchical key prefixes

Gap: retrieval scans broad namespaces; weak intent hints in keys.

Proposal:
- Standardize key prefixes: `dec:`, `sys:`, `rsch:`, `coord:`, `ops:`.
- Add `search-text --prefix <p>` filter in `tools/memu_client.sh` (optional, backward-compatible).
- Start with docs + examples; no schema change.

Target: faster operator recalls and fewer irrelevant matches in list/search workflows.