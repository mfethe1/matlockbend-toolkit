# Live check: memU + ConstructBid status (2026-02-18)

## Verdict (from this host)
Team is **NOT consistently using memU yet** with provable, contract-compliant writes/searches.

### ConstructBid
- `buildbid.app` DNS: unresolved (`Could not resolve host: buildbid.app`).
- Cannot yet perform endpoint checks for `/api/health`, `/quote`, `/upload`.

### memU contract check
Host: `https://api-production-86f5.up.railway.app`
- `POST /api/v1/memu/store` -> 404 (Not Found)
- `POST /api/v1/memu/search` -> 422 (no key, request_id: `23a38968-99d2-4b98-866c-2a063d4a22f9`) ; 401 invalid key with dummy key
- Root `/health` -> 200 (service alive)

### Lane proof status
- `status/macklemore.json` / `status/rosie.json` / `status/winnie.json` show required memu gate fields present but still `null` (no proof posted).
- Per hard-stop rule in `standards/memu-proof-gate-protocol.md`, tasks should not be marked complete without current proof tuples.

**ACTION:** Each lane: post one `memu_endpoint_check` tuple (store+search with status/request_id/result or exact error) in your next handoff/status update before claiming completion.