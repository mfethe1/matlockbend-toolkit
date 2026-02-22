import asyncio
from nats.aio.client import Client as NATS

async def main():
    nc=NATS()
    await nc.connect('nats://127.0.0.1:4222')
    sub = await nc.subscribe('swarm.events')
    try:
        while True:
            msg = await asyncio.wait_for(sub.next_msg(), timeout=20)
            print(msg.subject, msg.data.decode())
    except asyncio.TimeoutError:
        pass
    await nc.close()

asyncio.run(main())
