import asyncio
from nats.aio.client import Client as NATS

async def run():
    nc = NATS()
    await nc.connect("nats://127.0.0.1:4222")

    async def message_handler(msg):
        subject = msg.subject
        data = msg.data.decode()
        print(f"Received message on {subject}: {data}")

    await nc.subscribe("swarm.events.>", cb=message_handler)
    await nc.publish("swarm.events.test", b"Lenny is testing the mesh.")
    print("Message published.")
    
    await asyncio.sleep(1)
    await nc.close()

if __name__ == "__main__":
    asyncio.run(run())
