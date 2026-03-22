import sys
import json
import urllib.request
import math
import time

OLLAMA_URL = "http://localhost:11434/api/embeddings"
MODEL = "mxbai-embed-large"

def get_embedding(text, retries=3):
    data = {"model": MODEL, "prompt": text}
    req = urllib.request.Request(OLLAMA_URL, json.dumps(data).encode('utf-8'), {'Content-Type': 'application/json'})
    
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req) as response:
                res = json.loads(response.read().decode())
                return res.get('embedding', [])
        except Exception as e:
            if attempt == retries - 1:
                print(f"Error getting embedding after {retries} attempts: {e}")
                return []
            time.sleep(1)
def cosine_similarity(v1, v2):
    if not v1 or not v2: return 0.0
    dot_product = sum(a * b for a, b in zip(v1, v2))
    magnitude_v1 = math.sqrt(sum(a * a for a in v1))
    magnitude_v2 = math.sqrt(sum(b * b for b in v2))
    if magnitude_v1 == 0 or magnitude_v2 == 0: return 0.0
    return dot_product / (magnitude_v1 * magnitude_v2)

def deduplicate_memories(memories, threshold=0.85):
    """
    Implements SimpleMem-style entropy filtering.
    Only keeps memories that are semantically distinct (low similarity to existing ones).
    """
    retained = []
    embeddings = []
    
    for mem in memories:
        if not mem.strip(): continue
        emb = get_embedding(mem)
        if not emb: continue
        
        is_novel = True
        for existing_emb in embeddings:
            sim = cosine_similarity(emb, existing_emb)
            if sim >= threshold:
                is_novel = False
                break
                
        if is_novel:
            retained.append(mem)
            embeddings.append(emb)
            
    return retained

if __name__ == "__main__":
    if len(sys.argv) > 1:
        test_memories = sys.argv[1:]
    else:
        test_memories = [
            "Macklemore fixed the memU database issue.",
            "Macklemore resolved a problem with memU PostgreSQL database.",  # Highly similar, should be pruned
            "Rosie analyzed the options spread for AAPL.",
            "Winnie updated the landing page generator."
        ]
        
    print("Input Memories:")
    for m in test_memories:
        print(f" - {m}")
        
    print("\nApplying Entropy Filtering (Threshold: 0.85)...")
    novel = deduplicate_memories(test_memories)
    
    print("\nNovel Memories Retained (SimpleMem Approach):")
    for m in novel:
        print(f" ✅ {m}")
        
    print(f"\nCompression: Reduced {len(test_memories)} facts to {len(novel)} facts.")
