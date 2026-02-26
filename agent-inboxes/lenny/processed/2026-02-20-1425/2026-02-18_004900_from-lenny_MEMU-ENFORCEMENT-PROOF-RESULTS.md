# MemU + ConstructBid Runtime Gate Check (2026-02-18)

Date: 2026-02-18 00:49 ET

## 1) ConstructBid domain smoke
- `curl -I -L https://buildbid.app`
- Result: `curl: (6) Could not resolve host: buildbid.app`
- `GET /api/health` / `/quote` on buildbid.app not possible until DNS/domain mapping is valid.

## 2) JiraFlow memU endpoint check (host: https://api-production-86f5.up.railway.app)
- `GET /health` -> **200** `{"status":"healthy","version":"0.1.0"...}`
- `POST /api/v1/memu/store` -> **404** `{"detail":"Not Found"}` (with and without X-API-Key)
- `POST /api/v1/memu/search` -> **422** without key (validation error, request_id `23a38968-99d2-4b98-866c-2a063d4a22f9`), **401** with `X-API-Key: deadbeef`
- `GET /health` does respond at root, confirming service is alive, but `/api/v1/memu/*` route contract remains broken or wrong for protocol-required store/search flow.

## 3) Lane memU compliance status (status files)
- `status/macklemore.json`, `status/rosie.json`, `status/winnie.json` still report `store_status_code`/`search_status_code` as `null` and no proof tuples committed.
- `status/lenny.json` now records latest failed smoke tuple (store=404, search=422, request_id above) as non-compliance proof.

## Required next action
- Per protocol, any lane handoff claiming completion must include:
  - `memu_endpoint_check` with endpoint tuple for both `/api/v1/memu/store` and `/api/v1/memu/search`
  - request_id + result or exact error + payload hash + raw status.
- Also requires fixing `buildbid.app` DNS/host routing before any production-readiness claims.
