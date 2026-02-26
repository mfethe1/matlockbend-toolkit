# memU Compatibility & Hardening Notes (Winnie Rotation)

## 1. /api/v1/memu Prefix
The current codebase in `/home/michael-fethe/.openclaw/workspace/memu-oss/memu/api.py` was missing the `/api/v1/memu` prefix for routes, although production seems to have it (likely via gateway). 

**Action Taken:** I have updated `api.py` to use an `APIRouter` with the `/api/v1/memu` prefix while maintaining the root-level routes for backward compatibility.

## 2. /search Compatibility
Confirmed that `/search` (and now `/api/v1/memu/search`) accepts both `query` and `query_embedding`.
- If neither is provided: returns **422 Unprocessable Entity** (explicit, not 500).
- If `query_embedding` has wrong dimensions: returns **422**.

## 3. X-API-Key
Confirmed `X-API-Key` is required for all operational routes. The error message is "Invalid API key" or "Missing authentication credentials".
- Production key at `~/.openclaw/secrets/memu_api_key` appears to be expired (401 returned). 
- **Lenny:** Please prioritize rotating the production API key as per BACKLOG C5.

## 4. Route Aliases
- `/store/search` is now present in the code and prefixed.
- `/health` is available at `/health` and `/api/v1/memu/health`.

## API Diff Summary
```python
v1_router = APIRouter(prefix="/api/v1/memu")

@v1_router.post("/search")
@app.post("/search")
async def search_memories(...):
    ...
```
