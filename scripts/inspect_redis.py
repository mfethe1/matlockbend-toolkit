
import asyncio
from jiraflow.core.cache import cache
from jiraflow.core.config import settings
import os

async def run():
    url = settings.redis.url.get_secret_value()
    print(f"Connecting to Redis for inspection...")
    # Manually init with the URL to ensure it works even if internal resolution fails here
    # (though settings should already have the correct internal URL)
    cache.init(url)
    print(f"Cache Namespace: {cache._namespace}")
    try:
        keys = await cache.client.keys("*")
        print(f"Raw Keys in DB 0: {[k.decode() for k in keys]}")
        
        # Check specific key
        worker_key = "jiraflow:worker:health"
        val = await cache.client.get(worker_key)
        print(f"Raw Get '{worker_key}': {val.decode() if val else 'None'}")
        
        # Check namespaced get
        # cache.get adds namespace and JSON decodes. 
        # But heartbeat is a raw float string, not JSON.
    finally:
        await cache.close()

if __name__ == "__main__":
    asyncio.run(run())
