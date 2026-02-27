"""Example usage of the Social Engine API."""
import httpx
import asyncio
from datetime import datetime, timedelta


BASE_URL = "http://localhost:8000"


async def example_workflow():
    """Demonstrate a complete content creation workflow."""
    
    async with httpx.AsyncClient() as client:
        print("🚀 Social Engine API Example Workflow\n")
        
        # 1. Check API health
        print("1️⃣ Checking API status...")
        response = await client.get(f"{BASE_URL}/")
        print(f"   Status: {response.json()['status']}\n")
        
        # 2. Generate content ideas
        print("2️⃣ Generating content ideas...")
        response = await client.get(
            f"{BASE_URL}/ideas/artificial%20intelligence",
            params={"count": 3, "platform": "twitter"}
        )
        ideas = response.json()
        if "error" in ideas:
            print(f"   ⚠️  {ideas['error']}")
        else:
            print(f"   Generated {len(ideas['ideas'])} ideas:")
            for i, idea in enumerate(ideas['ideas'], 1):
                print(f"   {i}. {idea}")
        print()
        
        # 3. Generate actual content
        print("3️⃣ Generating content with AI...")
        response = await client.post(
            f"{BASE_URL}/generate",
            json={
                "topic": "The impact of AI on creative industries",
                "tone": "thought-provoking",
                "context": "For tech professionals"
            }
        )
        content_data = response.json()
        if "error" in content_data:
            print(f"   ⚠️  {content_data['error']}")
            content = "AI is transforming creative industries in unprecedented ways. #AI #Creativity"
        else:
            content = content_data["content"]
            print(f"   Generated: {content}")
            print(f"   Length: {content_data.get('length', len(content))} characters")
        print()
        
        # 4. Schedule the post
        print("4️⃣ Scheduling the post...")
        scheduled_time = datetime.utcnow() + timedelta(hours=2)
        response = await client.post(
            f"{BASE_URL}/schedule",
            json={
                "content": content,
                "platform": "twitter",
                "scheduled_time": scheduled_time.isoformat() + "Z"
            }
        )
        schedule_data = response.json()
        print(f"   ✅ Post scheduled (ID: {schedule_data['id']})")
        print(f"   Time: {schedule_data['scheduled_time']}")
        print()
        
        # 5. View queue
        print("5️⃣ Viewing content queue...")
        response = await client.get(
            f"{BASE_URL}/queue",
            params={"status": "pending", "limit": 5}
        )
        queue_data = response.json()
        print(f"   Queue contains {queue_data['count']} pending posts")
        for item in queue_data['items'][:3]:
            print(f"   - [{item['id']}] {item['content'][:50]}...")
        print()
        
        # 6. Try analytics (will fail with current auth, but shows the pattern)
        print("6️⃣ Attempting analytics (requires valid Twitter auth)...")
        try:
            response = await client.get(
                f"{BASE_URL}/analytics/twitter",
                params={"days": 7}
            )
            if response.status_code == 200:
                analytics = response.json()
                print(f"   Analyzed {analytics['tweet_count']} tweets")
            else:
                print(f"   ⚠️  Authentication needed: {response.status_code}")
        except Exception as e:
            print(f"   ⚠️  Error: {e}")
        print()
        
        print("✨ Workflow complete!\n")


async def simple_generate_example():
    """Simple content generation example."""
    async with httpx.AsyncClient() as client:
        print("📝 Simple Content Generation Example\n")
        
        topics = [
            {"topic": "Remote work productivity", "tone": "professional"},
            {"topic": "Weekend hiking adventures", "tone": "casual"},
            {"topic": "Coffee and code", "tone": "witty"}
        ]
        
        for item in topics:
            print(f"Topic: {item['topic']} ({item['tone']})")
            response = await client.post(f"{BASE_URL}/generate", json=item)
            result = response.json()
            
            if "content" in result:
                print(f"  ➜ {result['content']}\n")
            elif "error" in result:
                print(f"  ⚠️  {result['error']}\n")
            else:
                print(f"  ⚠️  {result.get('fallback', 'Unknown error')}\n")


if __name__ == "__main__":
    print("=" * 60)
    print("Social Engine API - Example Usage")
    print("=" * 60)
    print("\nMake sure the API server is running:")
    print("  python main.py")
    print("\nOr:")
    print("  uvicorn main:app --reload\n")
    print("=" * 60)
    print()
    
    # Run the full workflow example
    asyncio.run(example_workflow())
    
    # Uncomment to run simple generation example
    # asyncio.run(simple_generate_example())
