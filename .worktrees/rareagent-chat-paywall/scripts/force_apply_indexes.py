# Add database indexes directly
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

    # Clean SQL for SQLite
    sql_script = sql_script.replace('CONCURRENTLY', '')
    
    # SQLite doesn't support 'NULLS LAST' in indexes if used
    sql_script = sql_script.replace('NULLS LAST', '')
    
    # Split statements
    statements = sql_script.split(';')
    
    print(f"Applying {len(statements)} statements...")
    
    count = 0
    for stmt in statements:
        if stmt.strip():
            try:
                cursor.execute(stmt)
                count += 1
            except Exception as e:
                print(f"Warning on statement: {e}")
                # Continue anyway as some indexes might already exist
    
    conn.commit()
    print(f"Successfully applied {count} statements to jiraflow_dev.db")
    
    # Verify
    print("\nVerifying indexes:")
    cursor.execute("SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_%'")
    indexes = cursor.fetchall()
    for idx in indexes:
        print(f"  - {idx[0]}")

    conn.close()

except Exception as e:
    print(f"Error: {e}")
