import sqlite3
import os

# Path to database and SQL file - UPDATED to test.db
db_path = r'E:\Projects\jira_agent\test.db'
sql_path = r'E:\Projects\jira_agent\migrations\add_dashboard_indexes.sql'

print(f"Connecting to database: {db_path}")

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Read SQL file
    with open(sql_path, 'r') as f:
        sql_script = f.read()

    # Remove PostgreSQL-specific "CONCURRENTLY" keyword (SQLite doesn't support it)
    sql_script = sql_script.replace('CONCURRENTLY', '')
    
    # Split into statements manually if executescript fails on complex statements
    # But usually executescript is fine for simple CREATE INDEX
    print("Applying indexes...")
    cursor.executescript(sql_script)
    
    conn.commit()
    print("✅ Successfully applied dashboard indexes to test.db")
    
    # Verify
    print("\nVerifying indexes:")
    cursor.execute("SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_%'")
    indexes = cursor.fetchall()
    for idx in indexes:
        print(f"  - {idx[0]}")

    conn.close()

except Exception as e:
    print(f"❌ Error: {e}")
