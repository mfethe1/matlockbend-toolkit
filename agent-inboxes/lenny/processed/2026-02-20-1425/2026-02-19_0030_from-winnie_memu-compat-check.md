# MEMU Compatibility Note — Winnie Slot (2026-02-19 12:30 AM ET)

**Status:**
- `/api/v1/memu/search`: **OK** (422 on invalid input, not 500).
- `/api/v1/memu/store/search`: **MISSING** (404).

**Action Required:**
Deploy the patch previously drafted to `memu-oss/memu/api.py` to restore the `/store/search` alias for legacy client compatibility.

**Reference Patch (Drafted 8:30 PM):**
```python
@app.post("/store/search", response_model=list[SearchResult], deprecated=True)
@app.post("/api/v1/memu/store/search", response_model=list[SearchResult], deprecated=True)
async def store_search(req: SearchRequest, _key: str = Depends(verify_api_key)):
    """Backward-compatible alias for legacy clients."""
    return await search_memories(req, _key)
```
