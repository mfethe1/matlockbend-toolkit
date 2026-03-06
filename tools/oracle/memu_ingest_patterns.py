import json
import os
import requests
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("MemuIngest")

MEMU_API_URL = "https://api-production-86f5.up.railway.app/api/v1/memu/add"
with open(os.path.expanduser("~/.openclaw/secrets/memu_api_key"), "r") as f:
    MEMU_API_KEY = f.read().strip()

def ingest_patterns(json_file):
    with open(json_file, 'r') as f:
        data = json.load(f)
        
    patterns = data.get("patterns", [])
    logger.info(f"Loaded {len(patterns)} patterns for ingestion.")
    
    success = 0
    for i, p in enumerate(patterns[:50]): # Let's ingest top 50 to save API limit for the test
        headers = {"X-API-Key": MEMU_API_KEY, "Content-Type": "application/json"}
        payload = {
            "content": p,
            "namespace": "user_workflow_pattern",
            "metadata": {"source": "claude_transcript"}
        }
        try:
            res = requests.post(MEMU_API_URL, json=payload, headers=headers)
            res.raise_for_status()
            success += 1
            if success % 10 == 0:
                logger.info(f"Ingested {success} patterns...")
        except Exception as e:
            logger.warning(f"Failed to ingest pattern {i}: {e}")
            
    logger.info(f"Successfully ingested {success}/50 patterns into memU.")

if __name__ == '__main__':
    ingest_patterns("/Users/mfethe/openclaw-shared/workspace/tools/oracle/training_patterns.json")
