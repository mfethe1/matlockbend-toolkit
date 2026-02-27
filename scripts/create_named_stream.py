import asyncio
import nats

async def main():
    try:
        nc = await nats.connect("nats://localhost:4222")
        jsm = nc.jsm()
        await jsm.add_stream(name="swarm.events", subjects=["swarm.events"])
        print("Stream 'swarm.events' created.")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        if 'nc' in locals():
            await nc.close()

if __name__ == "__main__":
    asyncio.run(main())
