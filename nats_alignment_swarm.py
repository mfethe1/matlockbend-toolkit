import asyncio
import json
import logging
from nats.aio.client import Client as NATS
import subprocess
import time

logging.basicConfig(level=logging.INFO, format="%(name)s [%(levelname)s] %(message)s")

def ask_llm(role, context):
    cmd = [
        "gemini",
        f"You are {role}.\n\nContext:\n{context}\n\nTask: Keep your response under 3 sentences. Be harsh, critical, and specific to your role. Focus ONLY on your lane."
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    out = result.stdout
    if "<EPHEMERAL_MESSAGE>" in out:
        out = out.split("The following is an ephemeral message")[0].strip()
    return out.strip().replace("Loaded cached credentials.", "").strip()

async def worker(name, role_prompt, nats_client):
    log = logging.getLogger(name)
    async def cb(msg):
        data = json.loads(msg.data.decode())
        if data['type'] == 'challenge':
            log.info(f"Received idea to challenge. Thinking...")
            response = ask_llm(role_prompt, data['content'])
            log.info(f"Challenge: {response}")
            await nats_client.publish(f"swarm.alignment.critique.{name}", json.dumps({"name": name, "critique": response}).encode())
        elif data['type'] == 'vote':
            log.info(f"Received refined idea to vote on. Voting...")
            prompt = f"Idea:\n{data['content']}\n\nDo you vote 'YES' or 'NO' to this refined idea? Only reply with 'YES' or 'NO' and a brief reason."
            response = ask_llm(role_prompt, prompt)
            vote = 'YES' if 'YES' in response.upper() else 'NO'
            log.info(f"Voted: {vote} - {response}")
            await nats_client.publish(f"swarm.alignment.vote.{name}", json.dumps({"name": name, "vote": vote, "reason": response}).encode())
            
    await nats_client.subscribe("swarm.alignment.idea", cb=cb)

async def macklemore_coordinator(nats_client):
    log = logging.getLogger("Macklemore")
    
    critiques = {}
    votes = {}
    
    async def collect_critiques(msg):
        data = json.loads(msg.data.decode())
        critiques[data['name']] = data['critique']
        
    async def collect_votes(msg):
        data = json.loads(msg.data.decode())
        votes[data['name']] = data['vote']

    await nats_client.subscribe("swarm.alignment.critique.*", cb=collect_critiques)
    await nats_client.subscribe("swarm.alignment.vote.*", cb=collect_votes)

    blended_idea = """
1. The Logic Engine: Confidence-based rule system for predictions (High >80% auto-exec, Medium 60-80% queue).
2. Tracking/Execution: Wired into heartbeat to evaluate conditions and update `metrics.json` every 6h.
3. Next Steps: Wait for a system event to trigger a net-new prediction or push a dummy config change to force-test.
"""

    log.info("================ LOOP 1: CHALLENGING IDEA ================")
    await nats_client.publish("swarm.alignment.idea", json.dumps({"type": "challenge", "content": blended_idea}).encode())
    
    for _ in range(60):
        if len(critiques) == 3:
            break
        await asyncio.sleep(1)
        
    log.info(f"Collected critiques from 3 agents.")
    
    critique_text = "\n".join([f"{k}: {v}" for k,v in critiques.items()])
    refinement_prompt = f"Original Idea:\n{blended_idea}\n\nCritiques:\n{critique_text}\n\nTask: Refine the original idea to address all critiques. Be concise."
    
    refined_idea = ask_llm("Macklemore (Infra/COO) synthesizing team critiques", refinement_prompt)
    log.info(f"Refined idea:\n{refined_idea}")
    
    log.info("================ LOOP 2: VOTING ================")
    await nats_client.publish("swarm.alignment.idea", json.dumps({"type": "vote", "content": refined_idea}).encode())
    
    for _ in range(60):
        if len(votes) == 3:
            break
        await asyncio.sleep(1)
        
    log.info(f"Votes collected: {votes}")
    
    if all(v == 'YES' for v in votes.values()):
        log.info("Alignment Reached!")
        with open("alignment_result.md", "w") as f:
            f.write(f"# Final Aligned Idea\n\n{refined_idea}\n\n## Critiques Addressed\n{critique_text}\n\n## Final Votes\n{json.dumps(votes, indent=2)}")
        print("\n\n>>> ALIGNMENT REACHED. Wrote to alignment_result.md")
    else:
        log.info("Alignment failed. Adjusting and rerunning loop... (mock retry)")
        with open("alignment_result.md", "w") as f:
            f.write(f"# Partially Aligned Idea\n\n{refined_idea}\n\n## Critiques Addressed\n{critique_text}\n\n## Final Votes\n{json.dumps(votes, indent=2)}")

async def main():
    nc = NATS()
    await nc.connect("nats://localhost:4222")
    
    await worker("Rosie", "Rosie (Analyst, strict on logic/market viability)", nc)
    await worker("Lenny", "Lenny (QA, strict on safety, reliability, testing)", nc)
    await worker("Winnie", "Winnie (Product, strict on user value and revenue generation)", nc)
    
    await macklemore_coordinator(nc)
    
    await asyncio.sleep(1)
    await nc.close()

if __name__ == '__main__':
    asyncio.run(main())