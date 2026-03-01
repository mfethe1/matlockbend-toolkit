#!/usr/bin/env python3
"""
MemU Refine: Sleep-time Compute Prototype (Inspired by Letta/MemGPT)
Periodically compresses recent noisy memory entries into a single, high-density summary
to save context tokens during agent runs.
"""
import sys
import subprocess
import json
import datetime
import os

def run_cmd(cmd):
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        return None
    try:
        return json.loads(result.stdout)
    except:
        return result.stdout.strip()

def main():
    agent = sys.argv[1] if len(sys.argv) > 1 else "macklemore"
    limit = 20
    
    # 1. Fetch recent episodic memories
    print(f"Fetching last {limit} memories for {agent}...")
    recent = run_cmd(f"bash /Users/mfethe/openclaw-shared/workspace/tools/memu_client.sh recent {agent} {limit}")
    
    if not recent or not isinstance(recent, dict):
        print("Failed to fetch recent memories or empty.")
        return
        
    mem_list = recent.get("results") or recent.get("memories", [])
    if not mem_list:
        print("No memory entries found.")
        return
        
    memories_text = "\n".join([f"- {m.get('content', '')}" for m in mem_list if m.get('metadata', {}).get('namespace') != 'compressed'])
    
    if len(memories_text.strip()) < 50:
        print("Not enough memory to compress.")
        return

    print("Compressing memory using sleep-time compute...")
    # 2. Use a local fast model to summarize (or mock it for prototype)
    prompt = f"Summarize these recent agent actions into a dense, 2-sentence context block:\n{memories_text}"
    
    summary = ""
    if os.environ.get("OPENAI_API_KEY"):
        # Just an example of how we'd call an LLM if needed
        # We will use a fallback static compression for the prototype
        summary = f"[{datetime.datetime.now().strftime('%Y-%m-%d')}] {agent} executed {len(mem_list)} recent actions, focusing on background operations and self-healing."
    else:
        # Simple extraction prototype
        words = memories_text.split()
        summary = f"[{datetime.datetime.now().strftime('%Y-%m-%d')}] Sleep-time compression of {len(mem_list)} events. Key entities/actions: {' '.join(words[:15])}..."

    # 3. Store the compressed memory
    key = f"compressed-{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}"
    print(f"Storing compressed memory: {key}")
    
    store_cmd = f"bash /Users/mfethe/openclaw-shared/workspace/tools/memu_client.sh store {agent} {key} \"{summary}\" compressed"
    res = subprocess.run(store_cmd, shell=True, capture_output=True, text=True)
    
    if res.returncode == 0:
        print("✅ Sleep-time compute compression complete.")
    else:
        print(f"❌ Failed to store: {res.stderr}")

if __name__ == "__main__":
    main()
