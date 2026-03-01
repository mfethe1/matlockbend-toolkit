import os
import sys
import json
import urllib.request
import urllib.error
import argparse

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

def search(query, model):
    api_key = get_api_key()
    if not api_key:
        print("Error: OPENROUTER_API_KEY not found in env or ~/.openclaw/secrets/openrouter_api_key", file=sys.stderr)
        sys.exit(1)

    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/openclaw",
        "X-Title": "OpenClaw Team"
    }
    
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
        err_msg = e.read().decode('utf-8')
        print(f"HTTP Error {e.code}: {err_msg}", file=sys.stderr)
        try:
            err_data = json.loads(err_msg)
            print(json.dumps(err_data, indent=2), file=sys.stderr)
        except Exception:
            pass
        sys.exit(1)
    except Exception as e:
        print(f"Error: {str(e)}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Query Perplexity Sonar models via OpenRouter.")
    
    # Flags for models
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--reasoning", action="store_const", dest="model", const="perplexity/sonar-reasoning-pro", help="Coding + examples (Chain-of-Thought)")
    group.add_argument("--pro", action="store_const", dest="model", const="perplexity/sonar-pro", help="In-between (detailed research with citations)")
    group.add_argument("--pro-search", action="store_const", dest="model", const="perplexity/sonar-pro-search", help="Agentic multi-step search")
    group.add_argument("--deep", action="store_const", dest="model", const="perplexity/sonar-deep-research", help="Deep research synthesis across many sources")
    
    parser.add_argument("query", help="The search query")
    
    # Default model
    parser.set_defaults(model="perplexity/sonar")
    
    args = parser.parse_args()
    search(args.query, args.model)
