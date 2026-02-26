import asyncio, json, time, logging
from nats.aio.client import Client as NATS
logging.basicConfig(level=logging.INFO)

async def main():
    nc = NATS()
    try:
        await nc.connect("nats://127.0.0.1:4222")
        print("MONITOR: Connected to NATS.")
        sub = await nc.subscribe("swarm.>")
        start = time.time()
        while time.time() - start < 30:
            try:
                msg = await sub.next_msg(timeout=2)
                data = msg.data.decode()
                print(f"[{msg.subject}] {data[:160]}")
            except asyncio.TimeoutError:
                pass
        await nc.close()
    except Exception as e:
        print(f"MONITOR ERROR: {e}")

if __name__ == "__main__":
    asyncio.run(main())
