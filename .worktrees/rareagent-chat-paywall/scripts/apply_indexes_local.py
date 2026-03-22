import sqlite3
import os

# Path to database and SQL file
db_path = r'E:\Projects\jira_agent\jiraflow_dev.db'
sql_path = r'E:\Projects\jira_agent\migrations\add_dashboard_indexes.sql'

print(f"Connecting to database: {db_path}")

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Read SQL file
    with open(sql_path, 'r') as f:
        sql_script = f.read()

    # Remove PostgreSQL-specific "CONCURRENTLY" keyword
    sql_script = sql_script.replace('CONCURRENTLY', '')
    
    # Split into statements (sqlite3 executescript can handle multiple, but let's be safe/verbose)
    print("Applying indexes...")
    cursor.executescript(sql_script)
    
    conn.commit()
    print("✅ Successfully applied dashboard indexes to jiraflow_dev.db")
    
    # Verify
    print("\nVerifying indexes:")
    cursor.execute("SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_%'")
    indexes = cursor.fetchall()
    for idx in indexes:
        print(f"  - {idx[0]}")

    conn.close()

except Exception as e:
    print(f"❌ Error: {e}")
