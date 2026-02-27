#!/usr/bin/env python3
"""
LLM-based Memory Extractor — Agno-style continuous learning.

Uses local Ollama (qwen2.5:3b) for cheap, fast extraction.
Falls back to pattern-based extraction if LLM is unavailable.

Extracts structured memories: facts, decisions, learnings, skills, preferences, errors.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
import time
from typing import Any

OLLAMA_BASE = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("EXTRACTION_MODEL", "qwen2.5:3b")

EXTRACTION_PROMPT = """You are a memory extraction system. Extract structured memories from the following agent session text.

For each memory, output a JSON object with:
- "content": the key fact, decision, learning, or skill (concise, one sentence)
- "kind": one of "fact", "decision", "learning", "skill", "preference", "error"
- "confidence": 0.0-1.0 (how certain/important this is)
- "tags": list of relevant tags

Rules:
- Extract only genuinely useful information worth remembering
- Skip routine status updates, greetings, and filler
- Decisions and learnings are highest value
- Error root causes are high confidence (0.9)
- Be concise — each memory should be one clear sentence
- Output a JSON array of objects, nothing else

Session text:
{text}

Extract memories (JSON array only):"""


def extract_via_llm(text: str, agent: str = "unknown") -> list[dict]:
    """Use local Ollama to extract structured memories from text."""
    prompt = EXTRACTION_PROMPT.format(text=text[:4000])  # cap input

    payload = json.dumps({
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.1, "num_predict": 2000},
    }).encode()

    req = urllib.request.Request(
        f"{OLLAMA_BASE}/api/generate",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read())
            response_text = data.get("response", "")
    except Exception as e:
        return []

    # Parse JSON from response
    try:
        # Try to find JSON array in response
        start = response_text.find("[")
        end = response_text.rfind("]") + 1
        if start >= 0 and end > start:
            memories = json.loads(response_text[start:end])
            if isinstance(memories, list):
                # Add agent tag to each
                for m in memories:
                    if "tags" not in m:
                        m["tags"] = []
                    m["tags"].append(agent)
                    m["agent"] = agent
                return memories
    except (json.JSONDecodeError, ValueError):
        pass

    return []


def is_ollama_available() -> bool:
    """Check if Ollama is running and the extraction model is available."""
    try:
        req = urllib.request.Request(f"{OLLAMA_BASE}/api/tags")
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = json.loads(resp.read())
            models = [m["name"].split(":")[0] for m in data.get("models", [])]
            return OLLAMA_MODEL.split(":")[0] in models
    except Exception:
        return False


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "check":
        available = is_ollama_available()
        print(f"Ollama available: {available}")
        print(f"Model: {OLLAMA_MODEL}")
        print(f"Base: {OLLAMA_BASE}")
    elif len(sys.argv) > 1 and sys.argv[1] == "extract":
        text = sys.stdin.read() if len(sys.argv) < 3 or sys.argv[2] == "-" else open(sys.argv[2]).read()
        agent = sys.argv[3] if len(sys.argv) > 3 else "unknown"
        memories = extract_via_llm(text, agent)
        print(json.dumps(memories, indent=2))
    else:
        print("Usage:")
        print("  python llm_extractor.py check           — Check Ollama availability")
        print("  python llm_extractor.py extract [file] [agent]  — Extract via LLM")
        print("  echo 'text' | python llm_extractor.py extract - agent")
