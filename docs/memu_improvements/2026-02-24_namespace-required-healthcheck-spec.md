# memU tiny spec — Require namespace on healthcheck writes (2026-02-24)

## Audit finding
`/recent?limit=100` shows **100/100 entries missing `metadata.namespace`**, so namespace analytics and balancing are blind. Most writes are automated healthchecks.

## Change
Add a server-side defaulting guard in `POST /api/v1/memu/add|upsert`:
- If `metadata.namespace` missing and `metadata.type=="healthcheck"` OR content matches `watchdog|probe|health check`, set namespace=`system-health`.
- Else if missing, set namespace=`unclassified` and include `metadata.namespace_inferred=true`.

## Why
Preserves backward compatibility while restoring adoption visibility and reducing `knowledge/default` drift.

## Success metric (24h)
- `<10%` of new writes have null namespace.
- `system-health` becomes dominant for probes; operational memories stay queryable by explicit namespaces.
