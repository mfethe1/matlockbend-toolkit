"""
Social Engine MVP - CortexContent
A FastAPI backend for social media content generation and analytics.
"""
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from database import init_db, get_db, ContentQueue, EngagementMetrics
from twitter_client import TwitterClient
from ai_generator import AIContentGenerator

# Initialize FastAPI app
app = FastAPI(
    title="Social Engine API",
    description="AI-powered social media content generation and analytics",
    version="0.1.0"
)

# CORS middleware for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure properly in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize clients
twitter_client = TwitterClient()
ai_generator = AIContentGenerator()


# Pydantic models for request/response
class GenerateContentRequest(BaseModel):
    topic: str = Field(..., description="Topic or theme for the content")
    tone: str = Field(default="professional", description="Tone of the content")
    context: Optional[str] = Field(None, description="Additional context")
    platform: str = Field(default="twitter", description="Target platform")


class SchedulePostRequest(BaseModel):
    content: str = Field(..., description="Post content")
    platform: str = Field(default="twitter", description="Target platform")
    scheduled_time: datetime = Field(..., description="When to post (ISO format)")


class AnalyticsResponse(BaseModel):
    username: str
    days: int
    tweet_count: int
    total_engagement: Dict[str, int]
    average_per_tweet: Dict[str, float]
    top_tweets: List[Dict[str, Any]]


# Database initialization
@app.on_event("startup")
async def startup_event():
    """Initialize database on startup."""
    await init_db()
    print("✅ Database initialized")


# Health check endpoint
@app.get("/")
async def root():
    """Health check and API info."""
    return {
        "name": "Social Engine API",
        "version": "0.1.0",
        "status": "running",
        "endpoints": {
            "generate": "POST /generate - Generate content using AI",
            "analytics": "GET /analytics/{handle} - Get engagement analytics",
            "schedule": "POST /schedule - Schedule a post",
            "queue": "GET /queue - View scheduled posts",
            "rate_limits": "GET /rate-limits - Check Twitter API limits"
        }
    }


# Content generation endpoint
@app.post("/generate")
async def generate_content(request: GenerateContentRequest):
    """
    Generate social media content using AI.
    
    - **topic**: What the content should be about
    - **tone**: Tone/style (professional, casual, witty, etc.)
    - **context**: Additional context or requirements
    - **platform**: Target platform (twitter, linkedin, etc.)
    """
    if request.platform == "twitter":
        result = await ai_generator.generate_tweet(
            topic=request.topic,
            tone=request.tone,
            context=request.context,
            max_length=280
        )
        return result
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Platform '{request.platform}' not yet supported. Currently supports: twitter"
        )


# Analytics endpoint
@app.get("/analytics/{handle}")
async def get_analytics(
    handle: str,
    days: int = 7,
    db: AsyncSession = Depends(get_db)
):
    """
    Get engagement analytics for a Twitter handle.
    
    - **handle**: Twitter username (without @)
    - **days**: Number of days to analyze (default: 7)
    """
    # Get analytics from Twitter
    analytics = await twitter_client.analyze_engagement(handle, days)
    
    if "error" in analytics:
        raise HTTPException(status_code=404, detail=analytics["error"])
    
    # Store metrics in database for historical tracking
    if analytics.get("top_tweets"):
        for tweet in analytics["top_tweets"]:
            metrics = EngagementMetrics(
                platform="twitter",
                handle=handle,
                post_id=str(tweet["id"]),
                post_content=tweet["text"],
                likes=tweet["metrics"]["likes"],
                retweets=tweet["metrics"]["retweets"],
                replies=tweet["metrics"]["replies"],
                impressions=tweet["metrics"]["impressions"],
                post_created_at=datetime.fromisoformat(tweet["created_at"].replace("Z", "+00:00")) if tweet.get("created_at") else None
            )
            db.add(metrics)
        
        await db.commit()
    
    return analytics


# Schedule post endpoint
@app.post("/schedule")
async def schedule_post(
    request: SchedulePostRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Schedule a post for later publishing.
    
    - **content**: The post content
    - **platform**: Target platform (twitter, etc.)
    - **scheduled_time**: When to post (ISO 8601 datetime)
    """
    # Create queue entry
    queue_item = ContentQueue(
        content=request.content,
        platform=request.platform,
        scheduled_time=request.scheduled_time,
        status="pending"
    )
    
    db.add(queue_item)
    await db.commit()
    await db.refresh(queue_item)
    
    return {
        "id": queue_item.id,
        "content": queue_item.content,
        "platform": queue_item.platform,
        "scheduled_time": queue_item.scheduled_time.isoformat(),
        "status": queue_item.status,
        "message": "Post scheduled successfully"
    }


# View queue endpoint
@app.get("/queue")
async def get_queue(
    status: Optional[str] = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_db)
):
    """
    View scheduled posts in the queue.
    
    - **status**: Filter by status (pending, posted, failed)
    - **limit**: Maximum number of items to return (default: 50)
    """
    query = select(ContentQueue).order_by(ContentQueue.scheduled_time.desc()).limit(limit)
    
    if status:
        query = query.where(ContentQueue.status == status)
    
    result = await db.execute(query)
    queue_items = result.scalars().all()
    
    return {
        "count": len(queue_items),
        "items": [
            {
                "id": item.id,
                "content": item.content,
                "platform": item.platform,
                "scheduled_time": item.scheduled_time.isoformat(),
                "status": item.status,
                "created_at": item.created_at.isoformat(),
                "posted_at": item.posted_at.isoformat() if item.posted_at else None,
                "external_id": item.external_id,
                "error_message": item.error_message
            }
            for item in queue_items
        ]
    }


# Rate limits endpoint
@app.get("/rate-limits")
async def get_rate_limits():
    """
    Check Twitter API rate limit status.
    """
    limits = await twitter_client.get_rate_limits()
    return limits


# Content ideas endpoint
@app.get("/ideas/{topic}")
async def get_content_ideas(
    topic: str,
    count: int = 5,
    platform: str = "twitter"
):
    """
    Generate content ideas for a topic.
    
    - **topic**: Main topic or theme
    - **count**: Number of ideas to generate (default: 5)
    - **platform**: Target platform (default: twitter)
    """
    ideas = await ai_generator.generate_content_ideas(
        topic=topic,
        count=count,
        platform=platform
    )
    return ideas


# Tweet analysis endpoint
@app.get("/analyze/{handle}/tweets")
async def analyze_tweets(
    handle: str,
    max_tweets: int = 10
):
    """
    Analyze recent tweets and provide AI-powered insights.
    
    - **handle**: Twitter username (without @)
    - **max_tweets**: Number of tweets to analyze (default: 10)
    """
    # Get recent tweets
    tweets = await twitter_client.get_user_tweets(handle, max_results=max_tweets)
    
    if not tweets:
        raise HTTPException(
            status_code=404,
            detail=f"No tweets found for @{handle}"
        )
    
    # Get AI analysis
    analysis = await ai_generator.analyze_tweet_performance(tweets, max_tweets=max_tweets)
    
    return {
        "handle": handle,
        "tweets_analyzed": len(tweets),
        "tweets": tweets,
        "ai_insights": analysis
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
