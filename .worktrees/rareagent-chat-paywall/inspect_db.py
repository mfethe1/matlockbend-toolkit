import sqlite3

conn = sqlite3.connect(r'E:\Projects\jira_agent\test.db')
cursor = conn.cursor()
cursor.execute("SELECT sql FROM sqlite_master WHERE type='table';")
tables = cursor.fetchall()
for table in tables:
    print(table[0])
conn.close()
