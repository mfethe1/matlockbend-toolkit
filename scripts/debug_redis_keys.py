
import asyncio
import os
import time
from jiraflow.core.cache import cache
from jiraflow.core.config import settings

async def debug_worker_health():
    print(f"REDIS_URL: {settings.redis.url.get_secret_value()}")
    cache.init()
    
    key = "jiraflow:worker:health"
    val = await cache.client.get(key)
    print(f"Direct fetch of '{key}': {val}")
    
    all_keys = await cache.client.keys("*")
    print(f"All keys in DB: {[k.decode() if isinstance(k, bytes) else k for k in all_keys]}")
    
    # Check if maybe it's namespaced twice?
    namespaced_key = cache._make_key(key)
    val2 = await cache.client.get(namespaced_key)
    print(f"Direct fetch of '{namespaced_key}': {val2}")

if __name__ == "__main__":
    asyncio.run(debug_worker_health())
