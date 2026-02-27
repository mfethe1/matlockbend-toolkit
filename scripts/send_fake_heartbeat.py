import asyncio, json
from nats.aio.client import Client as NATS

async def main():
    nc=NATS()
    await nc.connect('nats://127.0.0.1:4222')
    payload={"gateway_id":"gw-lenny-live","task_id":"00000000-0000-0000-0000-000000000001","timestamp":"2026-02-22T00:00:00Z","fencing_token":1}
    await nc.publish('swarm.warden.heartbeat', json.dumps(payload).encode())
    await nc.flush()
    await nc.close()

asyncio.run(main())
