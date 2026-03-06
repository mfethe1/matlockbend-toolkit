import json
import os
import glob
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("PatternExtractor")

def extract_user_patterns(sessions_dir):
    pattern_data = []
    files = glob.glob(os.path.join(sessions_dir, "*.jsonl"))
    logger.info(f"Scanning {len(files)} session files for user intent patterns...")

    for file in files:
        with open(file, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    data = json.loads(line)
                    if data.get("type") == "message":
                        msg = data.get("message", {})
                        if msg.get("role") == "user":
                            content = msg.get("content", [])
                            if content and isinstance(content, list) and content[0].get("type") == "text":
                                text = content[0].get("text", "")
                                # Filter out cron jobs, status commands, NO_REPLY
                                if len(text) > 30 and "[cron" not in text and not text.startswith("/") and "NO_REPLY" not in text and "HEARTBEAT" not in text:
                                    pattern_data.append(text)
                except json.JSONDecodeError:
                    continue

    logger.info(f"Extracted {len(pattern_data)} substantial user instructions.")
    return pattern_data

if __name__ == '__main__':
    sessions = extract_user_patterns("/Users/mfethe/.openclaw/agents/main/sessions/")
    for i in range(min(5, len(sessions))):
        logger.info(f"Sample: {sessions[i][:100]}...")
