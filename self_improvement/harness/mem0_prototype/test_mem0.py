import os
from mem0 import Memory

# Check for API keys
openai_key = os.getenv("OPENAI_API_KEY")
openrouter_key = os.getenv("OPENROUTER_API_KEY")

print(f"OpenAI Key present: {bool(openai_key)}")
print(f"OpenRouter Key present: {bool(openrouter_key)}")

if not openai_key:
    print("Skipping execution because OPENAI_API_KEY is missing.")
    # Try to find it in likely places
    likely_env_files = ["../../../.env", "../../../jira_agent_local/.env", "../../../backend.env"]
    for f in likely_env_files:
        if os.path.exists(f):
            print(f"Found .env at {f}")
            with open(f, "r") as env_file:
                for line in env_file:
                    if line.startswith("OPENAI_API_KEY="):
                        os.environ["OPENAI_API_KEY"] = line.strip().split("=")[1]
                        print("Loaded OPENAI_API_KEY from file.")
                        break

# Initialize Memory
try:
    m = Memory()
    
    # Add a memory
    print("Adding memory...")
    m.add("Mike prefers Python over Java for backend work.", user_id="mike")
    m.add("Mike is working on JiraFlow.", user_id="mike")
    
    # Search
    print("Searching...")
    results = m.search("What language does Mike like?", user_id="mike")
    print("Results:")
    for r in results:
        print(r)
        
    results2 = m.search("What project is active?", user_id="mike")
    print("Results 2:")
    for r in results2:
        print(r)

except Exception as e:
    print(f"Error: {e}")
