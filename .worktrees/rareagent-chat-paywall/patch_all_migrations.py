import os
import glob
import re

versions_dir = r"E:\Projects\jira_agent\alembic\versions"
files = glob.glob(os.path.join(versions_dir, "*.py"))

for file_path in files:
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    new_content = content
    
    # Generic replacements
    new_content = new_content.replace("import sqlalchemy.dialects.postgresql", "")
    new_content = new_content.replace("from sqlalchemy.dialects import postgresql", "")
    
    # Replace UUID
    # postgresql.UUID(as_uuid=True) -> sa.Uuid()
    new_content = new_content.replace("postgresql.UUID(as_uuid=True)", "sa.Uuid()")
    new_content = new_content.replace("sa.dialects.postgresql.UUID(as_uuid=True)", "sa.Uuid()")
    
    # Replace JSONB
    new_content = new_content.replace("postgresql.JSONB()", "sa.JSON()")
    new_content = new_content.replace("sa.dialects.postgresql.JSONB()", "sa.JSON()")
    
    # Handle direct import
    if "from sqlalchemy.dialects.postgresql import UUID" in content:
        new_content = new_content.replace("from sqlalchemy.dialects.postgresql import UUID", "")
        new_content = new_content.replace("UUID(as_uuid=True)", "sa.Uuid()")

    if content != new_content:
        print(f"Patching {os.path.basename(file_path)}")
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(new_content)
    else:
        print(f"Skipping {os.path.basename(file_path)} (no changes)")
