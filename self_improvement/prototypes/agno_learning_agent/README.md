# Agno Learning Agent Prototype (local)

Goal: validate **cross-session memory** using Agno's `learning=True` + local SQLite DB.

## What this does
- Creates an `Agent` backed by `SqliteDb(db_file=...)`
- Runs a small 2-step interaction ("remember X" then "what did I ask you to remember?")
- Re-run the script to confirm it retrieves memory from the same DB file.

## Setup
```bash
cd self_improvement/prototypes/agno_learning_agent
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# set your model key (example: OpenAI)
export OPENAI_API_KEY=...

python run.py
python run.py  # run twice; second run should show persistence
```

## Notes
- This is intentionally minimal and *local-only*.
- If we like this, we can adapt the persistence pattern to OpenClaw (e.g., write-ahead memory DB for agents, plus periodic distillation into markdown).
