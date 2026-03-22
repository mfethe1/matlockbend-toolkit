
import asyncio
import sys
import os
from uuid import uuid4

# Add src to sys.path
sys.path.append(os.path.join(os.getcwd(), "src"))

from httpx import AsyncClient, ASGITransport
from jiraflow.api.app import app
from jiraflow.core.config import settings
from jiraflow.core.database import db

async def test():
    # Set environment to test to use NullPool
    settings.environment = "test"
    
    # Initialize database manually since lifespan events are not triggered in this test setup
    db.init(
        database_url=settings.database.url.get_secret_value(),
        echo=False
    )
    
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        unique_id = uuid4().hex[:8]
        email = f"user_{unique_id}@example.com"
        password = "StrongPassword123!"
        
        print(f"Testing registration for {email}...")
        
        response = await ac.post(
            "/api/v1/auth/register",
            json={
                "email": email,
                "password": password,
                "full_name": "Test User",
                "organization_name": "My Great Org"
            }
        )
        
        print(f"Status: {response.status_code}")
        if response.status_code != 200:
            print(f"Response: {response.text}")
            return
            
        print(f"Response: {response.json()}")
        print("Registration successful!")
            
        # Now test login
        print("Testing login...")
        login_response = await ac.post(
            "/api/v1/auth/login",
            json={
                "email": email,
                "password": password
            }
        )
        print(f"Login Status: {login_response.status_code}")
        if login_response.status_code == 200:
            print("Login successful!")
        else:
            print(f"Login failed: {login_response.text}")

if __name__ == "__main__":
    asyncio.run(test())
