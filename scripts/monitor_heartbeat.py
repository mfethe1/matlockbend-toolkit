import asyncio
from nats.aio.client import Client as NATS

async def main():
    nc = NATS()
    await nc.connect('nats://127.0.0.1:4222')
    async def cb(msg):
        print(msg.subject, msg.data.decode())
    await nc.subscribe('swarm.warden.heartbeat', cb=cb)
    await asyncio.sleep(20)

asyncio.run(main())
