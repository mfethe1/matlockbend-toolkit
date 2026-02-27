import asyncio
import json
from nats.aio.client import Client as NATS

async def main():
    nc = NATS()
    await nc.connect('nats://127.0.0.1:4222')
    sub = await nc.subscribe('swarm.>', cb=None)

    async for msg in sub.messages:
        try:
            print(msg.subject, msg.data.decode())
        except Exception:
            pass

asyncio.run(main())
