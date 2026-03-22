path = '/Users/mfethe/openclaw-shared/workspace/fumemory/memu/client.py'
with open(path, 'r') as f:
    content = f.read()

sync_recent = """
    def get_recent(
        self, limit: int = 10, agent_id: str | None = None, memory_type: str | None = None
    ) -> list[Memory]:
        params = {"limit": limit}
        if agent_id:
            params["agent_id"] = agent_id
        if memory_type:
            params["memory_type"] = memory_type
        r = self._client.get("/memories/recent", params=params)
        r.raise_for_status()
        return [Memory.model_validate(item) for item in r.json()]
"""

async_recent = """
    async def get_recent(
        self, limit: int = 10, agent_id: str | None = None, memory_type: str | None = None
    ) -> list[Memory]:
        params = {"limit": limit}
        if agent_id:
            params["agent_id"] = agent_id
        if memory_type:
            params["memory_type"] = memory_type
        r = await self._client.get("/memories/recent", params=params)
        r.raise_for_status()
        return [Memory.model_validate(item) for item in r.json()]
"""

content = content.replace("    def get(self, memory_id: str | UUID) -> Memory:", sync_recent + "\n    def get(self, memory_id: str | UUID) -> Memory:")
content = content.replace("    async def get(self, memory_id: str | UUID) -> Memory:", async_recent + "\n    async def get(self, memory_id: str | UUID) -> Memory:")

with open(path, 'w') as f:
    f.write(content)

