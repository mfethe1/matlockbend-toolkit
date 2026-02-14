
import asyncio
import os
from redis.asyncio import from_url

async def scan():
    url = os.environ.get("REDIS_URL")
    print(f"Scanning Redis at {url}...")
    redis = from_url(url)
    try:
        keys = await redis.keys("*")
        print(f"Total keys: {len(keys)}")
        for k in keys:
            val = await redis.get(k)
            ttl = await redis.ttl(k)
            print(f"Key: {k.decode()} | Value: {val.decode() if val else 'None'} | TTL: {ttl}")
    finally:
        await redis.close()

if __name__ == "__main__":
    asyncio.run(scan())
