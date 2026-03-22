import asyncio
import sys
import os

# Add src to sys.path
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import create_async_engine
from jiraflow.core.config import settings

async def check_schema():
    print(f"Checking database at {settings.database.url}")
    # Fallback to SQLite if Postgres fails or for testing
    # url = settings.database.url.get_secret_value().replace("postgresql://", "postgresql+asyncpg://")
    url = "sqlite+aiosqlite:///jiraflow_dev.db"
    print(f"Using SQLite URL: {url}")
    engine = create_async_engine(url)
    
    async with engine.connect() as conn:
        # List all tables
        result = await conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))
        tables = [row.name for row in result.fetchall()]
        print(f"Tables in DB: {', '.join(tables)}")

        # Check for usage_records table (SQLite version)
        result = await conn.execute(text("SELECT name FROM sqlite_master WHERE type='table' AND name='usage_records'"))
        table_exists = result.scalar()
        
        if table_exists:
            print("[OK] Table 'usage_records' exists.")
            
            # Check columns using PRAGMA
            result = await conn.execute(text("PRAGMA table_info(usage_records)"))
            columns = [row.name for row in result.fetchall()]
            print(f"   Columns: {', '.join(columns)}")
        else:
            print("[MISSING] Table 'usage_records' DOES NOT exist.")

        # Check for organizations table
        result = await conn.execute(text("SELECT name FROM sqlite_master WHERE type='table' AND name='organizations'"))
        if result.scalar():
            print("[OK] Table 'organizations' exists.")
            # Check columns
            result = await conn.execute(text("PRAGMA table_info(organizations)"))
            columns = [row.name for row in result.fetchall()]
            
            subscription_fields = ['stripe_customer_id', 'stripe_subscription_id', 'plan', 'subscription_status']
            for field in subscription_fields:
                if field in columns:
                    print(f"   [OK] Column '{field}' exists.")
                else:
                    print(f"   [MISSING] Column '{field}' MISSING.")
        else:
            print("[MISSING] Table 'organizations' DOES NOT exist.")

if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    loop.run_until_complete(check_schema())
