import asyncio
from nats.aio.client import Client as NATS

async def main():
    nc=NATS()
    await nc.connect('nats://127.0.0.1:4222')
    sub = await nc.subscribe('swarm.events')
    try:
        for _ in range(30):
            msg = await sub.next_msg(timeout=5)
            print(msg.subject, msg.data.decode())
    except Exception:
        pass
    await nc.close()

asyncio.run(main())
