import requests
import os
import sys
import json
from pathlib import Path

# Paths
SECRETS_DIR = Path("/Users/mfethe/.openclaw/secrets")
MEMU_KEY_FILE = SECRETS_DIR / "memu_api_key"
MEMU_API_URL = "https://api-production-86f5.up.railway.app/api/v1/memu/search"
OLLAMA_URL = "http://localhost:11434/api/embeddings"

def check_memu():
    print("--- MemU Backend Check ---")
    if not MEMU_KEY_FILE.exists():
        print(f"❌ Error: MemU API key file missing at {MEMU_KEY_FILE}")
        return False
    
    auth_token = MEMU_KEY_FILE.read_text().strip()
    
    headers = {
        "Content-Type": "application/json",
        "X-API-Key": auth_token
    }
    
    payload = {
        "query": "health check",
        "limit": 1
    }
    
    try:
        response = requests.post(MEMU_API_URL, headers=headers, json=payload, timeout=10)
        
        if response.status_code == 200:
            print("✅ MemU API Healthy (Search Endpoint)")
            return True
        elif response.status_code == 401:
            print("❌ MemU API Authentication Failed (401)")
            print(f"Key: {auth_token[:5]}...{auth_token[-5:]}")
        elif response.status_code == 429:
            print("❌ MemU API Rate Limit / Quota Exceeded (429)")
            try:
                print(response.json())
            except:
                print(response.text)
        else:
            print(f"❌ MemU API Error: {response.status_code}")
            print(response.text)
            
    except requests.exceptions.RequestException as e:
        print(f"❌ MemU API Connection Error: {e}")
    return False

def check_ollama():
    print("\n--- Local Ollama Check ---")
    payload = {
        "model": "mxbai-embed-large",
        "prompt": "health check"
    }
    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=5)
        if response.status_code == 200:
            print("✅ Ollama Embeddings Healthy (mxbai-embed-large)")
            return True
        else:
            print(f"❌ Ollama Error: {response.status_code}")
            print(response.text)
    except requests.exceptions.RequestException as e:
        print(f"❌ Ollama Connection Error: {e}")
        print("Is Ollama running? (brew services start ollama or ollama serve)")
    return False

if __name__ == "__main__":
    memu_ok = check_memu()
    ollama_ok = check_ollama()
    
    if not (memu_ok and ollama_ok):
        sys.exit(1)
