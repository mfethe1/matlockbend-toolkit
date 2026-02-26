import asyncio
import nats

async def main():
    nc = await nats.connect("nats://localhost:4222")
    jsm = nc.jsm()
    try:
        await jsm.add_stream(name="swarm-events", subjects=["swarm.events"])
        print("Stream 'swarm-events' created for subject 'swarm.events'")
    except Exception as e:
        print(f"Error creating stream: {e}")
    finally:
        await nc.close()

if __name__ == "__main__":
    asyncio.run(main())
