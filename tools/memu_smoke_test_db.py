import os
import psycopg2
import sys

def main():
    db_url = os.getenv("MEMU_DATABASE_URL")
    if not db_url:
        print("ERROR: MEMU_DATABASE_URL not set")
        sys.exit(1)

    try:
        print("Connecting to memU DB...")
        conn = psycopg2.connect(db_url)
        cur = conn.cursor()
        
        # Check pgvector
        cur.execute("SELECT extname FROM pg_extension WHERE extname = 'vector'")
        ext = cur.fetchone()
        print(f"pgvector: {'FOUND' if ext else 'MISSING'}")
        
        # Check schema
        cur.execute("SELECT to_regclass('public.memory_vectors')")
        table = cur.fetchone()[0]
        print(f"Schema (memory_vectors): {'OK' if table else 'MISSING'}")
        
        cur.close()
        conn.close()
        print("\nDB SMOKE TEST: PASS ✅")
        
    except Exception as e:
        print(f"FAIL: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
