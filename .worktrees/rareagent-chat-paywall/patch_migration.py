import os

file_path = r"E:\Projects\jira_agent\alembic\versions\965c874cf8d0_initial_schema.py"

with open(file_path, "r", encoding="utf-8") as f:
    content = f.read()

# Replacements
content = content.replace("from sqlalchemy.dialects import postgresql", "")
content = content.replace("sa.dialects.postgresql.UUID(as_uuid=True)", "sa.Uuid()")
content = content.replace("postgresql.JSONB()", "sa.JSON()")
content = content.replace("postgresql.UUID(as_uuid=True)", "sa.Uuid()")

# Also replace specific column usages if any remaining
content = content.replace("sa.Column(\"id\", sa.Uuid(), primary_key=True)", "sa.Column(\"id\", sa.Uuid(), primary_key=True)")

with open(file_path, "w", encoding="utf-8") as f:
    f.write(content)

print("Modified initial_schema.py")
