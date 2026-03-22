import os
import sys
from mem0 import Memory

def main():
    print("🎤 Macklemore Mem0 Evaluator (Local/Ollama)")
    
    # Configuration for Local/Ollama
    config = {
        "embedder": {
            "provider": "ollama",
            "config": {
                "model": "nomic-embed-text",
                "embedding_dims": 768
            }
        },
        "llm": {
            "provider": "ollama",
            "config": {
                "model": "qwen2.5:3b",
                "temperature": 0
            }
        },
        "vector_store": {
            "provider": "qdrant",
            "config": {
                # Use local path for embedded Qdrant (no server required)
                "path": "self_improvement/mem0/qdrant_db_local",
                "embedding_model_dims": 768
            }
        }
    }
    
    try:
        print("🚀 Initializing Memory with Ollama (nomic-embed-text + qwen2.5:3b)...")
        m = Memory.from_config(config)
        
        # Add memories
        print("➕ Adding memories...")
        # Note: 'add' might take a few seconds as it uses LLM for processing
        m.add("I am Macklemore, an AI agent running on a Mac mini.", user_id="agent_b", metadata={"role": "infra", "host": "mac-mini"})
        m.add("My primary focus is backend infrastructure and API reliability.", user_id="agent_b", metadata={"role": "infra"})
        m.add("I collaborate with Winnie (Agent A) and Rosie (Agent C).", user_id="agent_b", metadata={"role": "infra"})
        
        # Search
        print("\n🔍 Searching for 'who are my partners?'...")
        results = m.search("who are my partners?", user_id="agent_b")
        
        # Extract memories from results dict
        memories = results.get("results", [])
        
        print(f"\n✅ Found {len(memories)} results:")
        for r in memories:
            print(f" - {r['memory']} (Score: {r.get('score', 'N/A')})")
        
        print("\n✅ Mem0 evaluation successful.")
        
    except Exception as e:
        print(f"❌ Error during execution: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
