import re

with open('/Users/mfethe/openclaw-shared/workspace/fumemory/memu/client.py', 'r') as f:
    code = f.read()

# Replace httpx.Client initialization
code = code.replace(
    'self._client = httpx.Client(',
    'self._client = httpx.Client(\n            transport=httpx.HTTPTransport(retries=3),'
)

# Replace httpx.AsyncClient initialization
code = code.replace(
    'self._client = httpx.AsyncClient(',
    'self._client = httpx.AsyncClient(\n            transport=httpx.AsyncHTTPTransport(retries=3),'
)

with open('/Users/mfethe/openclaw-shared/workspace/fumemory/memu/client.py', 'w') as f:
    f.write(code)

print("Patched client.py")
