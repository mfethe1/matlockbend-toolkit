import asyncio
import json
import logging
import os
import requests
import subprocess
from nats.aio.client import Client as NATS

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("OracleWorker")

MEMU_API_URL = "https://api-production-86f5.up.railway.app/api/v1/memu/search-text"
with open(os.path.expanduser("~/.openclaw/secrets/memu_api_key"), "r") as f:
    MEMU_API_KEY = f.read().strip()

async def query_memu(task_summary: str) -> list:
    headers = {"X-API-Key": MEMU_API_KEY, "Content-Type": "application/json"}
    payload = {"query": task_summary, "limit": 1}
    try:
        response = requests.post(MEMU_API_URL, json=payload, headers=headers, timeout=5)
        response.raise_for_status()
        return response.json().get("results", [])
    except Exception as e:
        logger.error(f"memU query failed: {e}")
        return []

async def predict_next_step(task_data):
    history = await query_memu(task_data.get("summary", ""))
    
    if history:
        matched_content = history[0].get('content', '')[:100].replace('\n', ' ')
        logger.info(f"Found historical context items: {matched_content}")
        predicted_task = f"Draft speculative implementation based on past pattern: {matched_content}..."
        confidence = 0.88
    else:
        logger.info("No historical context found. Defaulting to general sequence.")
        predicted_task = f"Write unit and integration tests for the recently completed {task_data.get('task_id')} changes."
        confidence = 0.85

    return {
        "original_task": task_data.get("task_id"),
        "predicted_next_task": predicted_task,
        "confidence": confidence,
    }

async def trigger_temporal_workflow(prediction):
    task_desc = prediction['predicted_next_task']
    logger.info(f"*** TRIGGERING SPECULATIVE WORKFLOW (Sub-Agent Spawn) ***")
    logger.info(f"Task: {task_desc}")
    
    cmd = [
        "openclaw", "sessions", "spawn", 
        "--runtime", "subagent", 
        "--task", f"SPECULATIVE-EXECUTION: {task_desc}"
    ]
    try:
        # Popen with null outputs so it detaches properly
        process = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        logger.info(f"Sub-agent spawned with PID {process.pid}")
    except Exception as e:
        logger.error(f"Failed to spawn subagent: {e}")

async def message_handler(msg):
    try:
        data = json.loads(msg.data.decode())
        if data.get("status") != "done": return
        prediction = await predict_next_step(data)
        if prediction["confidence"] >= 0.8:
            await trigger_temporal_workflow(prediction)
    except Exception as e:
        logger.error(f"Error handling message: {e}")

async def main():
    nc = NATS()
    await nc.connect("nats://localhost:4222")
    await nc.subscribe("swarm.events.task_done", cb=message_handler)
    logger.info("Listening on swarm.events.task_done... (Waiting for events)")
    while True:
        await asyncio.sleep(1)

if __name__ == '__main__':
    asyncio.run(main())
