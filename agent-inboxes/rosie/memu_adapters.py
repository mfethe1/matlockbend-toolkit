import os
import httpx
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

# --- Base MemU Client ---
class MemUClient:
    """Generic REST client for the memU Postgres+pgvector backend."""
    def __init__(self, api_url: Optional[str] = None, api_key: Optional[str] = None):
        self.api_url = api_url or os.getenv("MEMU_API_URL", "https://memu.railway.internal")
        self.api_key = api_key or os.getenv("MEMU_API_KEY", "")
        self.client = httpx.Client(headers={"Authorization": f"Bearer {self.api_key}"})

    def search(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        try:
            response = self.client.post(f"{self.api_url}/api/v1/search", json={"query": query, "limit": limit})
            response.raise_for_status()
            return response.json().get("results", [])
        except Exception as e:
            return [{"error": str(e), "content": f"Search failed: {str(e)}"}]

    def store(self, content: str, metadata: Optional[Dict[str, Any]] = None) -> bool:
        try:
            response = self.client.post(f"{self.api_url}/api/v1/store", json={"content": content, "metadata": metadata or {}})
            response.raise_for_status()
            return True
        except Exception as e:
            return False

# ==========================================
# 1. LangGraph Adapter
# ==========================================
from langchain_core.tools import BaseTool

class SearchMemUSchema(BaseModel):
    query: str = Field(description="The semantic query to search in memU")
    limit: int = Field(default=5, description="Number of results to return")

class MemULangGraphTool(BaseTool):
    name: str = "memu_search"
    description: str = "Search the memU shared memory database for context, previous decisions, and system knowledge."
    args_schema: type[BaseModel] = SearchMemUSchema
    client: MemUClient = None

    def __init__(self, client: Optional[MemUClient] = None, **kwargs):
        super().__init__(**kwargs)
        self.client = client or MemUClient()

    def _run(self, query: str, limit: int = 5) -> str:
        results = self.client.search(query, limit)
        return "\n".join([f"- {r.get('content', r)}" for r in results])


# ==========================================
# 2. CrewAI Adapter
# ==========================================
from crewai.tools import tool

class MemUCrewAITools:
    @staticmethod
    @tool("MemU Search Tool")
    def search(query: str) -> str:
        """Search the MemU shared memory database for past context and knowledge."""
        client = MemUClient()
        results = client.search(query, limit=5)
        return "\n".join([f"- {r.get('content', r)}" for r in results])

    @staticmethod
    @tool("MemU Store Tool")
    def store(content: str) -> str:
        """Store important decisions and context into the MemU shared memory."""
        client = MemUClient()
        success = client.store(content)
        return "Stored successfully" if success else "Failed to store"


# ==========================================
# 3. PydanticAI Adapter
# ==========================================
from pydantic_ai import RunContext

# PydanticAI tools are often async functions bound to the agent context
async def pydantic_memu_search(ctx: RunContext[Any], query: str, limit: int = 5) -> str:
    """Search the MemU database."""
    # Note: For strict async, httpx.AsyncClient should be used. Using sync client here for simplicity.
    client = MemUClient()
    results = client.search(query, limit)
    return "\n".join([f"- {r.get('content', r)}" for r in results])

async def pydantic_memu_store(ctx: RunContext[Any], content: str) -> str:
    """Store context in the MemU database."""
    client = MemUClient()
    success = client.store(content)
    return "Stored successfully" if success else "Failed to store"
