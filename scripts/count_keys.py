
import asyncio
from redis.asyncio import from_url
import os

async def run():
    url = os.environ.get("REDIS_URL")
    print(f"Connecting to {url}...")
    r = from_url(url)
    try:
        keys = await r.keys("*")
        print(f"Keys in DB 0: {len(keys)}")
        for k in keys:
            print(f"  {k.decode()}")
    finally:
        await r.aclose()

if __name__ == "__main__":
    asyncio.run(run())
