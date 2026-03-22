from memu.client import MemUClient
import os

client = MemUClient("http://localhost:8000", api_key="memu-dev-key")
recent = client.get_recent(limit=1)
print(recent[0].content if recent else "None")
