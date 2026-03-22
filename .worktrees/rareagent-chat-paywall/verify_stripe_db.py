import sqlite3

conn = sqlite3.connect(r"E:\Projects\jira_agent\test.db")
cur = conn.cursor()
cur.execute("PRAGMA table_info(organizations)")
cols = [r[1] for r in cur.fetchall()]
required = [
    "plan",
    "stripe_customer_id",
    "stripe_subscription_id",
    "subscription_status",
    "current_period_end",
]
missing = [c for c in required if c not in cols]
print("missing:", missing)
print("ok" if not missing else "fail")
conn.close()
