# memU tiny spec — Namespace quota audit

Problem: namespace drift persists (knowledge-heavy, low decision/system).

Improvement:
- Add `tools/memu_client.sh audit-namespaces` command.
- Output counts + warnings when `decision` or `system` <3% of total.
- Print suggested next write targets (`decision`,`system`) for operator workflows.

Scope: CLI-only, no API/schema changes, backward-compatible.