"""Twitter/X API client wrapper."""
import os
import tweepy
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()


class TwitterClient:
    """Wrapper for Twitter API v2 using Tweepy."""
    
    def __init__(self):
        """Initialize Twitter client with OAuth 1.0a credentials."""
        self.bearer_token = os.getenv("TWITTER_BEARER_TOKEN")
        self.consumer_key = os.getenv("TWITTER_CONSUMER_KEY")
        self.consumer_secret = os.getenv("TWITTER_CONSUMER_SECRET")
        self.access_token = os.getenv("TWITTER_ACCESS_TOKEN")
        self.access_token_secret = os.getenv("TWITTER_ACCESS_TOKEN_SECRET")
        
        # Client for read operations (uses bearer token)
        self.read_client = tweepy.Client(
            bearer_token=self.bearer_token,
            wait_on_rate_limit=True
        )
        
        # Client for write operations (uses OAuth 1.0a)
        self.write_client = tweepy.Client(
            consumer_key=self.consumer_key,
            consumer_secret=self.consumer_secret,
            access_token=self.access_token,
            access_token_secret=self.access_token_secret,
            wait_on_rate_limit=True
        )
    
    async def get_user_tweets(
        self, 
        username: str, 
        max_results: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Fetch recent tweets from a user.
        
        Args:
            username: Twitter username (without @)
            max_results: Number of tweets to fetch (5-100)
        
        Returns:
            List of tweet data dictionaries
        """
        try:
            # Get user ID from username
            user = self.read_client.get_user(
                username=username,
                user_fields=["public_metrics"]
            )
            
            if not user.data:
                return []
            
            user_id = user.data.id
            
            # Get user's tweets
            tweets = self.read_client.get_users_tweets(
                id=user_id,
                max_results=min(max_results, 100),
                tweet_fields=["created_at", "public_metrics", "text"],
                exclude=["retweets", "replies"]
            )
            
            if not tweets.data:
                return []
            
            results = []
            for tweet in tweets.data:
                results.append({
                    "id": tweet.id,
                    "text": tweet.text,
                    "created_at": tweet.created_at.isoformat() if tweet.created_at else None,
                    "metrics": {
                        "likes": tweet.public_metrics.get("like_count", 0),
                        "retweets": tweet.public_metrics.get("retweet_count", 0),
                        "replies": tweet.public_metrics.get("reply_count", 0),
                        "impressions": tweet.public_metrics.get("impression_count", 0)
                    }
                })
            
            return results
            
        except tweepy.errors.TweepyException as e:
            print(f"Twitter API error: {e}")
            return []
    
    async def get_rate_limits(self) -> Dict[str, Any]:
        """
        Check current rate limit status.
        
        Returns:
            Dictionary with rate limit information
        """
        try:
            # Note: Tweepy v4.14 handles rate limits automatically
            # This is a placeholder for manual checking if needed
            return {
                "status": "Rate limits are handled automatically by Tweepy",
                "wait_on_rate_limit": True,
                "note": "Client will automatically wait when rate limited"
            }
        except Exception as e:
            return {
                "error": str(e)
            }
    
    async def post_tweet(self, text: str) -> Optional[Dict[str, Any]]:
        """
        Post a tweet (currently disabled for testing).
        
        Args:
            text: Tweet text (max 280 characters)
        
        Returns:
            Tweet data if successful, None otherwise
        """
        try:
            # DISABLED FOR TESTING - uncomment when ready to post
            # response = self.write_client.create_tweet(text=text)
            # return {
            #     "id": response.data["id"],
            #     "text": text,
            #     "created_at": datetime.utcnow().isoformat()
            # }
            
            # For now, just return mock data
            return {
                "status": "MOCK_POST",
                "message": "Posting disabled for testing",
                "text": text,
                "length": len(text)
            }
        except tweepy.errors.TweepyException as e:
            print(f"Error posting tweet: {e}")
            return None
    
    async def analyze_engagement(
        self, 
        username: str, 
        days: int = 7
    ) -> Dict[str, Any]:
        """
        Analyze engagement metrics for a user's recent tweets.
        
        Args:
            username: Twitter username (without @)
            days: Number of days to analyze
        
        Returns:
            Dictionary with aggregated metrics and insights
        """
        tweets = await self.get_user_tweets(username, max_results=100)
        
        if not tweets:
            return {
                "error": "No tweets found or user doesn't exist",
                "username": username
            }
        
        # Filter tweets by date range
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        recent_tweets = [
            t for t in tweets 
            if t.get("created_at") and 
            datetime.fromisoformat(t["created_at"].replace("Z", "+00:00")) > cutoff_date
        ]
        
        if not recent_tweets:
            return {
                "username": username,
                "days": days,
                "tweet_count": 0,
                "message": "No tweets in the specified time period"
            }
        
        # Calculate aggregated metrics
        total_likes = sum(t["metrics"]["likes"] for t in recent_tweets)
        total_retweets = sum(t["metrics"]["retweets"] for t in recent_tweets)
        total_replies = sum(t["metrics"]["replies"] for t in recent_tweets)
        total_impressions = sum(t["metrics"]["impressions"] for t in recent_tweets)
        
        tweet_count = len(recent_tweets)
        
        return {
            "username": username,
            "days": days,
            "tweet_count": tweet_count,
            "total_engagement": {
                "likes": total_likes,
                "retweets": total_retweets,
                "replies": total_replies,
                "impressions": total_impressions
            },
            "average_per_tweet": {
                "likes": round(total_likes / tweet_count, 2),
                "retweets": round(total_retweets / tweet_count, 2),
                "replies": round(total_replies / tweet_count, 2),
                "impressions": round(total_impressions / tweet_count, 2)
            },
            "top_tweets": sorted(
                recent_tweets,
                key=lambda t: t["metrics"]["likes"] + t["metrics"]["retweets"],
                reverse=True
            )[:3]
        }
