import os
from pathlib import Path

# Minimal Agno persistence test
# Docs snippet (untrusted web): Agent(..., db=SqliteDb(...), learning=True)


def main():
    try:
        from agno.agent import Agent
        from agno.db.sqlite import SqliteDb
        from agno.models.openai import OpenAIResponses
    except Exception as e:
        raise SystemExit(
            "Failed to import agno. Did you install requirements.txt?\n"
            f"Import error: {e}"
        )

    db_path = Path(__file__).parent / "agno_agents.db"

    # Pick a model id that's likely to exist for OpenAI Responses. If this id doesn't work,
    # swap it to a model you have access to.
    model_id = os.getenv("AGNO_MODEL_ID", "gpt-4.1-mini")

    agent = Agent(
        model=OpenAIResponses(id=model_id),
        db=SqliteDb(db_file=str(db_path)),
        learning=True,
        # Keep output short; this is a harness.
        markdown=False,
    )

    print(f"DB: {db_path}")
    print(f"MODEL: {model_id}")

    # Step 1: store memory
    agent.print_response(
        "Remember this: Protelynx = AI services company; JiraFlow = Jira-to-PR automation.",
        stream=False,
    )

    # Step 2: recall
    agent.print_response(
        "What key facts did I just ask you to remember? Reply in 1-2 bullet points.",
        stream=False,
    )


if __name__ == "__main__":
    main()
