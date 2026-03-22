import os
import sys
import logging
from mem0 import Memory

logging.basicConfig(level=logging.INFO)

def main():
    print("🎤 Macklemore MemU Evaluator (Local Postgres+pgvector)")
    
    # Configuration for Gemini + Postgres
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("❌ GEMINI_API_KEY is not set.")
        return

    config = {
        "embedder": {
            "provider": "gemini",
            "config": {
                "model": "models/embedding-001",
                "embedding_dims": 768,
                "api_key": api_key
            }
        },
        "llm": {
            "provider": "gemini",
            "config": {
                "model": "gemini-1.5-flash",
                "temperature": 0,
                "api_key": api_key
            }
        },
        "vector_store": {
            "provider": "pgvector",
            "config": {
                "collection_name": "mem0",
                "embedding_model_dims": 768,
                "dbname": "memu",
                "user": "mfethe",
                "password": "",
                "host": "localhost",
                "port": 5432
            }
        }
    }
    
    try:
        print("🚀 Initializing Memory with Postgres (pgvector) + Gemini...")
        m = Memory.from_config(config)
        
        # Add memories
        print("➕ Adding memories to Postgres...")
        m.add("The project name is MemU.", user_id="agent_b_pg", metadata={"role": "infra"})
        m.add("MemU uses Postgres and pgvector.", user_id="agent_b_pg", metadata={"role": "infra"})
        
        # Search
        print("\n🔍 Searching for 'what is memu?'...")
        results = m.search("what is memu?", user_id="agent_b_pg")
        
        memories = results.get("results", [])
        print(f"\n✅ Found {len(memories)} results in Postgres:")
        for r in memories:
            print(f" - {r['memory']} (Score: {r.get('score', 'N/A')})")
        
        print("\n✅ MemU (pgvector) evaluation successful.")
        
    except Exception as e:
        print(f"❌ Error during execution: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
