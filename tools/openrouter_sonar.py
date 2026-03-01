import os
import sys
import json
import urllib.request
import urllib.error

def get_api_key():
    # Try env var
    key = os.environ.get("OPENROUTER_API_KEY")
    if key: return key
    # Try secrets file
    secret_path = os.path.expanduser("~/.openclaw/secrets/openrouter_api_key")
    if os.path.exists(secret_path):
        with open(secret_path, 'r') as f:
            return f.read().strip()
    return None

def search(query, model="perplexity/sonar-pro"):
    api_key = get_api_key()
    if not api_key:
        print("Error: OPENROUTER_API_KEY not found in env or ~/.openclaw/secrets/openrouter_api_key", file=sys.stderr)
        print("To fix: echo 'your-key' > ~/.openclaw/secrets/openrouter_api_key", file=sys.stderr)
        sys.exit(1)

    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/openclaw",
        "X-Title": "OpenClaw Team"
    }
    
    # Map friendly names to actual OpenRouter model strings if needed
    if model == "sonar-pro":
        model = "perplexity/sonar-pro"
    elif model == "sonar-deep":
        model = "perplexity/sonar-reasoning"
    
    data = {
        "model": model,
        "messages": [{"role": "user", "content": query}]
    }

    print(f"[*] Querying OpenRouter using model: {model}...", file=sys.stderr)

    req = urllib.request.Request(url, data=json.dumps(data).encode('utf-8'), headers=headers)
    try:
        with urllib.request.urlopen(req) as response:
            result = json.loads(response.read().decode('utf-8'))
            content = result['choices'][0]['message']['content']
            print("\n" + content)
    except urllib.error.HTTPError as e:
        print(f"HTTP Error {e.code}: {e.read().decode('utf-8')}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {str(e)}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 openrouter_sonar.py \"<query>\" [model]")
        print("Available models: perplexity/sonar-pro (default), perplexity/sonar-reasoning, etc.")
        sys.exit(1)
    
    query = sys.argv[1]
    model = sys.argv[2] if len(sys.argv) > 2 else "perplexity/sonar-pro"
    search(query, model)
