import asyncio
import nats
import json

async def main():
    try:
        nc = await nats.connect("nats://localhost:4222")
        jsm = nc.jsm()
        info = await jsm.stream_info("swarm-events")
        print(f"Name: {info.config.name}")
        print(f"Subjects: {info.config.subjects}")
        print(f"Messages: {info.state.messages}")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        if 'nc' in locals():
            await nc.close()

if __name__ == "__main__":
    asyncio.run(main())
