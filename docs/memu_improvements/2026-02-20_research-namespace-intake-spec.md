# memU tiny spec — Research Intake Guardrail (2026-02-20 09:05 ET)

## Audit finding
Adoption is active (114 memories, health OK) but skewed: `knowledge`=52 while `memory-research`=8. Research learnings are under-captured and harder to retrieve.

## Tiny improvement
Add `store-research` command in `tools/memu_client.sh`:
- Forces namespace=`memory-research`
- Requires `[CONFIDENCE: ...]` and optional `[EXPIRES: ...]` in content
- Key prefix enforced: `rsch-YYYYMMDD-...`

## Acceptance
- `store-research` writes successfully
- Missing confidence tag fails with clear error
- Reduces malformed/non-research writes into other namespaces