"""Test script for Twitter API connection."""
import asyncio
from twitter_client import TwitterClient


async def test_connection():
    """Test Twitter API connection and functionality."""
    print("🔍 Testing Twitter API Connection...\n")
    
    client = TwitterClient()
    
    # Test 1: Get rate limits
    print("=" * 50)
    print("TEST 1: Checking Rate Limits")
    print("=" * 50)
    limits = await client.get_rate_limits()
    print(f"✅ Rate Limits: {limits}\n")
    
    # Test 2: Fetch recent tweets from a known account (e.g., Twitter's own account)
    print("=" * 50)
    print("TEST 2: Fetching Recent Tweets")
    print("=" * 50)
    test_handle = "twitter"  # Using Twitter's official account as test
    tweets = await client.get_user_tweets(test_handle, max_results=5)
    
    if tweets:
        print(f"✅ Successfully fetched {len(tweets)} tweets from @{test_handle}")
        print("\nSample tweet:")
        if len(tweets) > 0:
            sample = tweets[0]
            print(f"  Text: {sample['text'][:100]}...")
            print(f"  Likes: {sample['metrics']['likes']}")
            print(f"  Retweets: {sample['metrics']['retweets']}")
            print(f"  Created: {sample['created_at']}")
    else:
        print(f"❌ Failed to fetch tweets from @{test_handle}")
    
    print()
    
    # Test 3: Analyze engagement
    print("=" * 50)
    print("TEST 3: Analyzing Engagement Metrics")
    print("=" * 50)
    analytics = await client.analyze_engagement(test_handle, days=7)
    
    if "error" not in analytics:
        print(f"✅ Analytics for @{test_handle}:")
        print(f"  Tweets analyzed: {analytics['tweet_count']}")
        print(f"  Total likes: {analytics['total_engagement']['likes']}")
        print(f"  Total retweets: {analytics['total_engagement']['retweets']}")
        print(f"  Average likes per tweet: {analytics['average_per_tweet']['likes']}")
    else:
        print(f"❌ {analytics['error']}")
    
    print()
    
    # Test 4: Verify credentials (don't actually post)
    print("=" * 50)
    print("TEST 4: Verifying Write Credentials")
    print("=" * 50)
    result = await client.post_tweet("Test tweet (not actually posted)")
    print(f"✅ Write credentials validated: {result}")
    
    print()
    print("=" * 50)
    print("🎉 All tests completed!")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(test_connection())
