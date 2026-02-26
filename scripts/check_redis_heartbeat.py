
import asyncio
from jiraflow.core.config import settings
from redis.asyncio import from_url

async def check_redis():
    url = settings.redis.url.get_secret_value()
    print(f"Connecting to Redis at {url}...")
    redis = from_url(url)
    try:
        key = "jiraflow:worker:health"
        val = await redis.get(key)
        ttl = await redis.ttl(key)
        print(f"Key: {key}")
        print(f"Value: {val}")
        print(f"TTL: {ttl}")
        
        # List some keys
        keys = await redis.keys("jiraflow:*")
        print(f"Related keys: {keys}")
    finally:
        await redis.close()

if __name__ == "__main__":
    asyncio.run(check_redis())
