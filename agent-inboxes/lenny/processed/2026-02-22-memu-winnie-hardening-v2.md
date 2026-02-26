# ALERT: memU Compatibility Regression (Winnie 4:30 PM)

## Critical Issue: /search Contract Drift
Despite yesterday's assessment, the production service currently **REJECTS** 'query'-only payloads with a 422 error, effectively requiring 'query_embedding'. This breaks compatibility for all text-only clients.

## Findings
1. **Compatibility:** BROKEN. /api/v1/memu/search requires 'query_embedding'.
2. **Auth Header:** AMBIGUOUS. Prod returns 'Invalid X-MemU-Key' even when 'X-API-Key' is provided.
3. **Error Handling:** GOOD. Returns 422 (explicit) instead of 500 on validation failure.
4. **Docs:** STALE. README does not mention /api/v1/memu/ prefix or /store/search alias.

## Proposed Code Patch (api.py / models.py)
To restore compatibility, 'query' and 'query_embedding' must both be Optional in the model, with a validator ensuring at least one is present.

```python
# models.py
class SearchRequest(BaseModel):
    query: str | None = None
    query_embedding: list[float] | None = None
    # ... other fields
    
    @model_validator(mode='after')
    def check_query_or_embedding(self) -> 'SearchRequest':
        if not self.query and not self.query_embedding:
            raise ValueError('Either query or query_embedding must be provided')
        return self

# api.py
@app.post("/search")
async def search_memories(req: SearchRequest):
    if req.query_embedding:
        embedding = req.query_embedding
    else:
        embedding = await get_embedding(req.query)
    # ... proceed with search
```

## Recommendation
- Merge the above logic into the production branch.
- Update the API Key header to a single canonical name (preferably 'X-API-Key') and fix the error message.
- Expose the OpenAPI spec properly (fix the 429-wrapping-500 issue).
