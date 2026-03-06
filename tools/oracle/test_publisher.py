import asyncio
import json
from nats.aio.client import Client as NATS
from datetime import datetime

async def main():
    nc = NATS()
    await nc.connect("nats://localhost:4222")
    
    event = {
        "task_id": "memU Search Endpoint",
        "agent": "winnie",
        "status": "done",
        "files_changed": ["api/v1/memu/search.ts"],
        "commit_hash": "a1b2c3d4",
        "summary": "Implement semantic search endpoint for memory facts using pgvector.",
        "timestamp": datetime.utcnow().isoformat()
    }
    
    print(f"Publishing mock event for {event['task_id']}...")
    await nc.publish("swarm.events.task_done", json.dumps(event).encode())
    await asyncio.sleep(0.5)
    await nc.close()

if __name__ == '__main__':
    asyncio.run(main())
