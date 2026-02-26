import asyncio
import nats

async def main():
    try:
        nc = await nats.connect("nats://localhost:4222")
        jsm = nc.jsm()
        streams = await jsm.streams_info()
        print([s.config.name for s in streams])
    except Exception as e:
        print(f"Error: {e}")
    finally:
        if 'nc' in locals():
            await nc.close()

if __name__ == "__main__":
    asyncio.run(main())
