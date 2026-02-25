# memU improvement spec — Namespace Balance Guard

Problem: memU usage is skewed (`knowledge` 52/87) while `decision` and `system` are underused (1 each), reducing retrieval precision for operational recalls.

Tiny improvement:
- Add soft warning in `tools/memu_client.sh store` when namespace is omitted; suggest one of: `decision|system|coordination|memory-research` based on key prefix (`dec-`, `sys-`, `coord-`, `rsch-`).
- Keep write path backward compatible (warning only, no block).

Success metric: reduce default/knowledge-overload by +20% targeted namespace adoption in 7 days.