
import asyncio
import sys
import os
from uuid import uuid4
from sqlalchemy import select

# Add src to sys.path to allow imports
sys.path.append(os.path.join(os.getcwd(), "src"))

from jiraflow.core.database import db
from jiraflow.core.models import UserModel, OrganizationModel, OrganizationMembershipModel
from jiraflow.auth.password import hash_password
from jiraflow.core.config import settings

async def setup():
    print("Initializing database...")
    db.init(
        database_url=settings.database.url.get_secret_value(),
        echo=True
    )
    
    async with db.engine.begin() as conn:
        from jiraflow.core.database import Base
        print("Creating tables if they don't exist...")
        await conn.run_sync(Base.metadata.create_all)
        
    async with db.session() as session:
        # Check if master exists
        email = "admin@jiraflow.io"
        stmt = select(UserModel).where(UserModel.email == email)
        result = await session.execute(stmt)
        user = result.scalars().first()
        
        if not user:
            print(f"Creating master account: {email}")
            user = UserModel(
                email=email,
                full_name="Master Admin",
                password_hash=hash_password("MasterAdmin123!"),
                is_active=True,
                is_superuser=True,
                email_verified=True
            )
            session.add(user)
            await session.flush()
            
            org = OrganizationModel(
                name="System Admin",
                slug="system-admin"
            )
            session.add(org)
            await session.flush()
            
            membership = OrganizationMembershipModel(
                user_id=user.id,
                organization_id=org.id,
                role="owner"
            )
            session.add(membership)
            
            await session.commit()
            print(f"Master account created successfully!")
            print(f"Email: {email}")
            print(f"Password: MasterAdmin123!")
        else:
            print(f"Master account already exists: {email}")
            
    await db.close()

if __name__ == "__main__":
    asyncio.run(setup())
