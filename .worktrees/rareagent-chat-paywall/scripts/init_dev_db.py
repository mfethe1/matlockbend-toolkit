from sqlalchemy import create_engine, MetaData
from sqlalchemy.orm import sessionmaker
import os

# Create a new SQLite database with tables
db_path = r'E:\Projects\jira_agent\jiraflow_dev.db'
db_url = f"sqlite:///{db_path}"

# Import models
import sys
from pathlib import Path
sys.path.insert(0, r'E:\Projects\jira_agent\src')
from jiraflow.core.database import Base
import jiraflow.core.models

def init_db():
    print(f"Initializing database at {db_path}")
    engine = create_engine(db_url)
    
    # Create all tables
    print("Creating tables...")
    Base.metadata.create_all(engine)
    print("✅ Tables created successfully")
    
    # Verify
    from sqlalchemy import inspect
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    print("Tables created:")
    for table in tables:
        print(f"  - {table}")

if __name__ == "__main__":
    init_db()
