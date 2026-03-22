import sys
from agno.agent import Agent
from agno.models.ollama import Ollama
from agno.db.sqlite import SqliteDb

# Setup DB
db = SqliteDb(db_file="agent_storage.db")

# specific session_id to test persistence
session_id = "test_session_v1"

# Create a Learning Agent
agent = Agent(
    model=Ollama(id="qwen2.5:3b"),
    db=db,
    session_id=session_id,
    add_history_to_context=True,
    read_chat_history=True,
    debug_mode=False
)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        msg = " ".join(sys.argv[1:])
        print(f"User: {msg}")
        agent.print_response(msg, stream=True)
    else:
        print("Usage: python learning_agent.py <message>")
