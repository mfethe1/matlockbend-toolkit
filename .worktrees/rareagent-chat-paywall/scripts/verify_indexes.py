import sqlite3

db_path = r'E:\Projects\jira_agent\test.db'

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print(f"Checking indexes in {db_path}...")
    cursor.execute("SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_%'")
    indexes = cursor.fetchall()
    
    if not indexes:
        print("No custom indexes found.")
    else:
        print(f"Found {len(indexes)} indexes:")
        for idx in indexes:
            print(f"  - {idx[0]}")
            
    conn.close()

except Exception as e:
    print(f"Error: {e}")
