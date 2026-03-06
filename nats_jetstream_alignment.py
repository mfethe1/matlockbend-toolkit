import asyncio
import json
import logging
from nats.aio.client import Client as NATS
from nats.js.api import StreamConfig, RetentionPolicy
import subprocess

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

async def worker(name, role_prompt, nc, js):
    log = logging.getLogger(name)
    
    async def cb(msg):
        data = json.loads(msg.data.decode())
        if data['type'] == 'challenge':
            log.info(f"Received idea to challenge from JetStream. Thinking...")
            response = ask_llm(role_prompt, data['content'])
            log.info(f"Challenge: {response}")
            await nc.publish(f"swarm.alignment.critique.{name}", json.dumps({"name": name, "critique": response}).encode())
            await msg.ack()
        elif data['type'] == 'vote':
            log.info(f"Received refined idea to vote on from JetStream. Voting...")
            prompt = f"Idea:\n{data['content']}\n\nDo you vote 'YES' or 'NO' to this refined idea? Only reply with 'YES' or 'NO' and a brief reason."
            response = ask_llm(role_prompt, prompt)
            vote = 'YES' if 'YES' in response.upper() else 'NO'
            log.info(f"Voted: {vote} - {response}")
            await nc.publish(f"swarm.alignment.vote.{name}", json.dumps({"name": name, "vote": vote, "reason": response}).encode())
            await msg.ack()
            
    await js.subscribe("swarm.alignment.idea", cb=cb, durable=f"{name}_consumer", stream="ALIGNMENT")

async def macklemore_coordinator(nc, js):
    log = logging.getLogger("Macklemore")
    
    critiques = {}
    votes = {}
    
    async def collect_critiques(msg):
        data = json.loads(msg.data.decode())
        critiques[data['name']] = data['critique']
        await msg.ack()
        
    async def collect_votes(msg):
        data = json.loads(msg.data.decode())
        votes[data['name']] = data['vote']
        await msg.ack()

    await js.subscribe("swarm.alignment.critique.*", cb=collect_critiques)
    await js.subscribe("swarm.alignment.vote.*", cb=collect_votes)

    loop5_idea = """
Revised Proposal (Final Attempt): The logic engine will be deployed to a Live Sandbox Environment. It will connect to real user workflows and have actual execution authority to drive conversions and capture revenue (satisfying Winnie). However, this sandbox will be strictly firewalled from our core production database, using a synchronized, isolated data layer. If the engine corrupts data or generates false signals, it only impacts the sandbox, allowing Rosie and Lenny to validate logic and safety without risking the entire company (satisfying Rosie and Lenny).
"""

    log.info("================ LOOP 5: CHALLENGING IDEA (JetStream) ================")
    await nc.publish("swarm.alignment.idea", json.dumps({"type": "challenge", "content": loop5_idea}).encode())
    
    for _ in range(120):
        if len(critiques) == 3:
            break
        await asyncio.sleep(1)
        
    log.info(f"Collected critiques from 3 agents via JetStream.")
    
    critique_text = "\n".join([f"{k}: {v}" for k,v in critiques.items()])
    refinement_prompt = f"Original Idea:\n{loop5_idea}\n\nCritiques:\n{critique_text}\n\nTask: Refine the original idea to address all critiques. Be concise and state the final aligned policy. Ensure the logic satisfies product speed, analyst risk mitigation, and QA safety."
    
    refined_idea = ask_llm("Macklemore (Infra/COO) synthesizing team critiques", refinement_prompt)
    log.info(f"Refined idea:\n{refined_idea}")
    
    log.info("================ LOOP 6: VOTING (JetStream) ================")
    await nc.publish("swarm.alignment.idea", json.dumps({"type": "vote", "content": refined_idea}).encode())
    
    for _ in range(120):
        if len(votes) == 3:
            break
        await asyncio.sleep(1)
        
    log.info(f"Votes collected: {votes}")
    
    if all(v == 'YES' for v in votes.values()):
        log.info("Alignment Reached!")
        with open("alignment_result_js.md", "w") as f:
            f.write(f"# Final Aligned Idea (JetStream)\n\n{refined_idea}\n\n## Critiques Addressed\n{critique_text}\n\n## Final Votes\n{json.dumps(votes, indent=2)}")
        print("\n\n>>> ALIGNMENT REACHED. Wrote to alignment_result_js.md")
    else:
        log.info("Alignment failed again.")
        with open("alignment_result_js.md", "w") as f:
            f.write(f"# Partially Aligned Idea (JetStream)\n\n{refined_idea}\n\n## Critiques Addressed\n{critique_text}\n\n## Final Votes\n{json.dumps(votes, indent=2)}")

async def main():
    nc = NATS()
    await nc.connect("nats://localhost:4222")
    js = nc.jetstream()
    
    try:
        await js.add_stream(name="ALIGNMENT", subjects=["swarm.alignment.>"])
    except Exception as e:
        logging.info(f"Stream setup: {e}")
        try:
            await js.update_stream(StreamConfig(name="ALIGNMENT", subjects=["swarm.alignment.>"]))
        except Exception:
            pass

    await worker("Rosie", "Rosie (Analyst, strict on logic/market viability)", nc, js)
    await worker("Lenny", "Lenny (QA, strict on safety, reliability, testing)", nc, js)
    await worker("Winnie", "Winnie (Product, strict on user value and revenue generation)", nc, js)
    
    await macklemore_coordinator(nc, js)
    
    await asyncio.sleep(1)
    await nc.close()

if __name__ == '__main__':
    asyncio.run(main())