import asyncio
import sys
from sqlalchemy import text
from jiraflow.core.database import DatabaseManager


async def check_db():
    db = DatabaseManager()
    db.init()
    engine = db.engine
    async with engine.connect() as conn:
        result = await conn.execute(text("SELECT COUNT(*) FROM users"))
        count = result.scalar()
        print(f"User count: {count}")

        result = await conn.execute(text("SELECT id, email FROM users"))
        users = result.fetchall()
        print("Users:")
        for u in users:
            print(f"  {u[0]} - {u[1]}")

        result = await conn.execute(text("SELECT id, name FROM organizations"))
        orgs = result.fetchall()
        print("Organizations:")
        for o in orgs:
            print(f"  {o[0]} - {o[1]}")

        result = await conn.execute(
            text("SELECT user_id, organization_id, role FROM organization_memberships")
        )
        memberships = result.fetchall()
        print("Memberships:")
        for m in memberships:
            print(f"  user={m[0]}, org={m[1]}, role={m[2]}")


if __name__ == "__main__":
    asyncio.run(check_db())
