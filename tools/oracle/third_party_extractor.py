import json
import os
import glob
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("ThirdPartyExtractor")

def extract_claude_patterns():
    pattern_data = []
    files = glob.glob(os.path.expanduser("~/.claude/transcripts/*.jsonl"))
    logger.info(f"Scanning {len(files)} Claude transcript files...")

    for file in files:
        with open(file, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    data = json.loads(line)
                    if data.get("type") == "user":
                        text = data.get("content", "")
                        if len(text) > 30 and not text.startswith("/"):
                            pattern_data.append(text)
                except Exception as e:
                    continue
    return pattern_data

if __name__ == '__main__':
    claude_patterns = extract_claude_patterns()
    logger.info(f"Extracted {len(claude_patterns)} Claude patterns.")
    
    out_file = "/Users/mfethe/openclaw-shared/workspace/tools/oracle/training_patterns.json"
    with open(out_file, "w") as f:
        json.dump({"patterns": claude_patterns}, f, indent=2)
    logger.info(f"Saved to {out_file}. Ready for memU ingestion.")
