import asyncio, json, time, logging
from nats.aio.client import Client as NATS

async def main():
    nc = NATS()
    try:
        await nc.connect("nats://127.0.0.1:4222")
        sub = await nc.subscribe("swarm.>")
        start = time.time()
        print("MONITOR: Active.")
        while time.time() - start < 10:
            try:
                msg = await sub.next_msg(timeout=2)
                print(f"[{msg.subject}] {msg.data.decode()[:120]}")
            except asyncio.TimeoutError:
                pass
        await nc.close()
    except Exception as e:
        print(f"MONITOR ERROR: {e}")

if __name__ == "__main__":
    asyncio.run(main())
