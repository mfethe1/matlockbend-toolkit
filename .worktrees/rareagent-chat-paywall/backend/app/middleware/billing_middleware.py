from fastapi import HTTPException, Request



async def require_tier(min_tier: str):
    tier_order = {"free": 0, "starter": 1, "pro": 2, "team": 3, "enterprise": 4}
    normalized = (min_tier or "").lower()
    if normalized not in tier_order:
        raise ValueError("Unknown tier")

    async def _middleware(request: Request):
        user = getattr(request.state, "user", None)
        user_tier = (getattr(user, "tier", "free") or "free").lower()
        if tier_order.get(user_tier, 0) < tier_order[normalized]:
            raise HTTPException(status_code=402, detail="Payment required: upgrade your plan")
        return True

    return _middleware
