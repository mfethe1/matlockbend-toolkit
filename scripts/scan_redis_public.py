
import asyncio
import os
from redis.asyncio import from_url

async def scan():
    # Use the public URL provided by the user or from variables
    url = "redis://default:JdgpunQqpGctFQpbWErpbyruHNwLFrnw@metro.proxy.rlwy.net:18753"
    print(f"Scanning Redis at {url}...")
    redis = from_url(url)
    try:
        keys = await redis.keys("*")
        print(f"Total keys: {len(keys)}")
        for k in keys:
            k_type = await redis.type(k)
            k_str = k.decode() if isinstance(k, bytes) else str(k)
            val = "N/A"
            if k_type == b"string" or k_type == "string":
                val = await redis.get(k)
                val = val.decode() if isinstance(val, bytes) else str(val)
            ttl = await redis.ttl(k)
            print(f"Key: {k_str} | Type: {k_type} | Value: {val} | TTL: {ttl}")
    finally:
        await redis.aclose()

if __name__ == "__main__":
    asyncio.run(scan())
