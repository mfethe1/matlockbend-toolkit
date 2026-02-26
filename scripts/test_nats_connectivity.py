import asyncio
from nats.aio.client import Client as NATS

async def run():
    nc = NATS()
    try:
        # Try local first, then Tailscale IP
        for addr in ["nats://127.0.0.1:4222", "nats://100.76.63.58:4222"]:
            try:
                print(f"Testing {addr}...")
                await nc.connect(addr, connect_timeout=2)
                print(f"Successfully connected to {addr}")
                await nc.close()
                return
            except Exception as e:
                print(f"Failed {addr}: {e}")
    finally:
        pass

if __name__ == "__main__":
    asyncio.run(run())
