#!/usr/bin/env python3
import json
import os
import sqlite3
import datetime
from pathlib import Path

# Prototype: SimpleMem/Letta style structured memory layer
# Extracts entities, relations, and timestamps to form a graph-like memory store
# which outperforms raw vector RAG for temporal and multi-hop reasoning.

DB_PATH = Path(os.getenv("HOME")) / ".openclaw" / "workspace" / "agents" / "macklemore" / "simplemem_proto.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS memory_facts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject TEXT NOT NULL,
            predicate TEXT NOT NULL,
            object TEXT NOT NULL,
            source_file TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            importance INTEGER DEFAULT 1
        )
    ''')
    conn.commit()
    return conn

def extract_facts_mock(text):
    """
    In production, this calls an LLM (e.g., GPT-4o-mini or Claude 3.5 Sonnet) 
    with a prompt to extract (subject, predicate, object) triplets.
    For this prototype, we'll use a basic heuristic/mock for demonstration.
    """
    facts = []
    lines = text.split('\n')
    for line in lines:
        line = line.strip()
        if not line: continue
        if " likes " in line:
            parts = line.split(" likes ")
            facts.append((parts[0].strip(), "likes", parts[1].strip()))
        elif " is " in line:
            parts = line.split(" is ")
            facts.append((parts[0].strip(), "is", parts[1].strip()))
        elif " needs " in line:
            parts = line.split(" needs ")
            facts.append((parts[0].strip(), "needs", parts[1].strip()))
    return facts

def ingest_memory_file(filepath):
    conn = init_db()
    c = conn.cursor()
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
            
        facts = extract_facts_mock(content)
        count = 0
        for subj, pred, obj in facts:
            c.execute('''
                INSERT INTO memory_facts (subject, predicate, object, source_file)
                VALUES (?, ?, ?, ?)
            ''', (subj, pred, obj, str(filepath)))
            count += 1
        conn.commit()
        print(f"Ingested {count} facts from {filepath}")
    except Exception as e:
        print(f"Failed to ingest {filepath}: {e}")
    finally:
        conn.close()

def query_timeline(entity):
    conn = init_db()
    c = conn.cursor()
    c.execute('''
        SELECT timestamp, predicate, object FROM memory_facts
        WHERE subject = ? ORDER BY timestamp DESC
    ''', (entity,))
    results = c.fetchall()
    conn.close()
    return results

if __name__ == "__main__":
    init_db()
    
    # Create a dummy memory file to test
    dummy_file = "dummy_mem.txt"
    with open(dummy_file, "w") as f:
        f.write("User is Michael\nMichael likes proactive agents\nJiraFlow needs auth fix\n")
    
    ingest_memory_file(dummy_file)
    
    print("\nTimeline for 'Michael':")
    for row in query_timeline("Michael"):
        print(f" - [{row[0]}] {row[1]} {row[2]}")
    
    os.remove(dummy_file)
