import asyncio
import json
import logging
import os
import time
from nats.aio.client import Client as NATS
from datetime import datetime

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("CompletionWatcher")

COMPLETIONS_FILE = "/Users/mfethe/openclaw-shared/workspace/subagent-completions.jsonl"

async def tail_and_publish():
    nc = NATS()
    try:
        await nc.connect("nats://localhost:4222")
        logger.info("Connected to NATS on 4222")
        
        # Ensure file exists
        if not os.path.exists(COMPLETIONS_FILE):
            open(COMPLETIONS_FILE, 'a').close()
            
        with open(COMPLETIONS_FILE, "r") as f:
            # Go to the end of the file
            f.seek(0, 2)
            logger.info(f"Tailing {COMPLETIONS_FILE}...")
            
            while True:
                line = f.readline()
                if not line:
                    await asyncio.sleep(1)
                    continue
                
                try:
                    data = json.loads(line)
                    # Transform subagent-completions format to task_done schema
                    # subagent format: {"ts":"2026-03-02T13:54:17Z","agent":"lenny","task":"3D-005-OVERLAY","status":"done","evidence":"...","commit":"n/a","notes":"..."}
                    event = {
                        "task_id": data.get("task", "unknown"),
                        "agent": data.get("agent", "unknown"),
                        "status": data.get("status", "unknown"),
                        "files_changed": [data.get("evidence")] if data.get("evidence") else [],
                        "commit_hash": data.get("commit"),
                        "summary": data.get("notes", f"Task {data.get('task')} completed"),
                        "timestamp": data.get("ts", datetime.utcnow().isoformat())
                    }
                    
                    logger.info(f"Publishing task_done event for {event['task_id']}")
                    await nc.publish("swarm.events.task_done", json.dumps(event).encode())
                    
                except json.JSONDecodeError:
                    logger.warning(f"Failed to parse line: {line.strip()}")
                except Exception as e:
                    logger.error(f"Error publishing: {e}")
                    
    except Exception as e:
        logger.error(f"Failed to connect or run: {e}")
    finally:
        if nc.is_connected:
            await nc.close()

if __name__ == '__main__':
    asyncio.run(tail_and_publish())
