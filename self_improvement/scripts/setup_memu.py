#!/usr/bin/env python3
import os

import psycopg2

SCHEMA_FILE = "self_improvement/scripts/schema.sql"


def run_setup() -> None:
    """Initialize memU schema.

    Uses MEMU_DATABASE_URL as the single source of truth.

    Example:
      source ./secrets/memu.env
      python3 self_improvement/scripts/setup_memu.py
    """

    db_url = os.getenv("MEMU_DATABASE_URL")
    if not db_url:
        raise SystemExit("ERROR: MEMU_DATABASE_URL is not set")

    print("Connecting to Postgres via MEMU_DATABASE_URL...")

    try:
        conn = psycopg2.connect(db_url)
        cur = conn.cursor()

        with open(SCHEMA_FILE, "r") as f:
            sql = f.read()

        print("Executing schema...")
        cur.execute(sql)
        conn.commit()
        print("Schema setup complete!")

        cur.close()
        conn.close()

    except Exception as e:
        raise SystemExit(f"Error: {e}")


if __name__ == "__main__":
    run_setup()
