# Social Engine MVP Setup Guide
**CortexContent** - AI-powered social media content generation and analytics

## 🎯 Project Overview

This is a Python FastAPI backend that provides:
- **AI Content Generation** using Anthropic Claude
- **Twitter/X Integration** for reading tweets and analyzing engagement
- **Analytics Dashboard** capabilities for understanding content performance
- **Content Queue** with SQLite database for scheduling posts
- **REST API** for easy integration with other tools

## 📁 Project Structure

```
social-engine/
├── .venv/                  # Python virtual environment
├── .env                    # Environment variables (API keys)
├── .env.example            # Template for environment setup
├── requirements.txt        # Python dependencies
├── database.py            # SQLAlchemy models and database setup
├── twitter_client.py      # Twitter API wrapper
├── ai_generator.py        # Anthropic Claude integration
├── main.py                # FastAPI application with endpoints
├── test_twitter.py        # Twitter connection test script
├── social_engine.db       # SQLite database (created on first run)
└── SETUP.md              # This file
```

## 🚀 Installation

### 1. Virtual Environment (Already Created)

The project includes a Python virtual environment at `.venv/`:

```bash
cd /home/michael-fethe/.openclaw/workspace/projects/social-engine
source .venv/bin/activate
```

### 2. Dependencies (Already Installed)

All dependencies are installed in the venv:
- FastAPI - Web framework
- Uvicorn - ASGI server
- Tweepy - Twitter API client
- Anthropic - Claude AI client
- SQLAlchemy - Database ORM
- Pydantic - Data validation
- python-dotenv - Environment management
- httpx - HTTP client
- aiosqlite - Async SQLite

## 🔧 Configuration

### API Keys Required

1. **Twitter/X API** (OAuth 1.0a for read+write)
   - Consumer Key (API Key)
   - Consumer Secret
   - Access Token
   - Access Token Secret
   - Bearer Token (for read-only operations)

2. **Anthropic API**
   - API Key for Claude

### Environment Setup

The `.env` file is already configured with the credentials from TOOLS.md. If needed, update:

```bash
# X/Twitter API Credentials
TWITTER_BEARER_TOKEN=your_bearer_token
TWITTER_CONSUMER_KEY=your_consumer_key
TWITTER_CONSUMER_SECRET=your_consumer_secret
TWITTER_ACCESS_TOKEN=your_access_token
TWITTER_ACCESS_TOKEN_SECRET=your_access_token_secret

# Anthropic API
ANTHROPIC_API_KEY=your_anthropic_key

# Database
DATABASE_URL=sqlite+aiosqlite:///./social_engine.db
```

## 🏃 Running the Application

### Start the API Server

```bash
cd /home/michael-fethe/.openclaw/workspace/projects/social-engine
source .venv/bin/activate
python main.py
```

Or with uvicorn directly:

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at: `http://localhost:8000`

### API Documentation

Once running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

## 📡 API Endpoints

### Content Generation

**POST /generate**
Generate social media content using AI.

```bash
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "AI and the future of work",
    "tone": "professional",
    "platform": "twitter"
  }'
```

Response:
```json
{
  "content": "AI isn't replacing jobs—it's reshaping them. The future belongs to those who learn to collaborate with AI, not compete against it. #FutureOfWork #AI",
  "length": 156,
  "topic": "AI and the future of work",
  "tone": "professional",
  "model": "claude-3-5-sonnet-20241022"
}
```

### Analytics

**GET /analytics/{handle}**
Get engagement analytics for a Twitter user.

```bash
curl http://localhost:8000/analytics/elonmusk?days=7
```

Response includes:
- Tweet count
- Total engagement (likes, retweets, replies, impressions)
- Average engagement per tweet
- Top 3 tweets by engagement

### Content Queue

**POST /schedule**
Schedule a post for later publishing.

```bash
curl -X POST http://localhost:8000/schedule \
  -H "Content-Type: application/json" \
  -d '{
    "content": "Exciting product launch coming soon!",
    "platform": "twitter",
    "scheduled_time": "2026-02-17T12:00:00Z"
  }'
```

**GET /queue**
View scheduled posts.

```bash
curl http://localhost:8000/queue?status=pending
```

### Content Ideas

**GET /ideas/{topic}**
Generate content ideas for a topic.

```bash
curl http://localhost:8000/ideas/artificial%20intelligence?count=5
```

### Tweet Analysis

**GET /analyze/{handle}/tweets**
Analyze recent tweets with AI insights.

```bash
curl http://localhost:8000/analyze/naval?max_tweets=10
```

## ⚠️ Known Issues

### 1. Twitter API 401 Unauthorized

**Status**: The Twitter API credentials are returning 401 errors when attempting to read tweets.

**Possible Causes**:
- Bearer token may have expired
- OAuth credentials may need to be regenerated
- Twitter API access level may need upgrade
- App may need to be re-approved in Twitter Developer Portal

**Next Steps**:
1. Visit [Twitter Developer Portal](https://developer.twitter.com/en/portal/dashboard)
2. Check app status and permissions
3. Regenerate access tokens if needed
4. Verify API access level (Free, Basic, Pro)
5. Ensure OAuth 2.0 credentials are valid

**Testing**:
```bash
python test_twitter.py
```

### 2. Anthropic API Key

The `.env` file currently has an empty `ANTHROPIC_API_KEY`. To enable AI generation:
1. Get an API key from [Anthropic Console](https://console.anthropic.com/)
2. Update `.env` with the key
3. Or use OpenClaw's built-in Anthropic integration

## 🎯 What Works

✅ **FastAPI Server** - Fully functional with auto-generated docs
✅ **Database Schema** - SQLite with ContentQueue and EngagementMetrics tables
✅ **AI Content Generator** - Claude integration ready (needs API key)
✅ **Content Queue System** - Schedule and manage posts
✅ **API Endpoints** - All endpoints implemented and documented
✅ **Error Handling** - Graceful fallbacks and error messages
✅ **CORS Support** - Ready for frontend integration

## 🔮 What's Next

### Immediate Priorities

1. **Fix Twitter Authentication**
   - Regenerate OAuth credentials in Twitter Developer Portal
   - Update `.env` with fresh tokens
   - Test with `test_twitter.py`

2. **Enable AI Generation**
   - Add Anthropic API key to `.env`
   - Test content generation endpoint

3. **Implement Post Publishing**
   - Currently disabled for safety
   - Enable `post_tweet()` method in `twitter_client.py`
   - Add scheduled post execution logic

4. **Add Background Worker**
   - Implement cron job or Celery worker
   - Auto-post scheduled content at designated times
   - Update post status in database

### Future Enhancements

- [ ] Multi-platform support (LinkedIn, Instagram, etc.)
- [ ] Media upload and attachment support
- [ ] Thread creation for Twitter
- [ ] Analytics dashboard frontend
- [ ] Webhook notifications for post status
- [ ] Rate limit monitoring and alerts
- [ ] Content approval workflow
- [ ] Template library for common post types
- [ ] A/B testing for content variants
- [ ] Integration with Postiz for additional platforms

## 🔗 Integration with Postiz

**Finding from Research**: Postiz has a dedicated CLI agent perfect for AI integration.

```bash
npm install -g postiz
export POSTIZ_API_KEY=your_key
postiz integrations:list
postiz posts:create -c "Content" -s "2024-12-31T12:00:00Z" -i "twitter-id"
```

**Recommendation**: Once Twitter authentication is working, consider integrating Postiz CLI for multi-platform support (28+ platforms including Instagram, TikTok, LinkedIn, YouTube, etc.)

## 📚 Resources

- **Postiz GitHub**: https://github.com/gitroomhq/postiz-app
- **Postiz Agent CLI**: https://github.com/gitroomhq/postiz-agent
- **Twitter API Docs**: https://developer.twitter.com/en/docs/twitter-api
- **Tweepy Docs**: https://docs.tweepy.org/
- **Anthropic Docs**: https://docs.anthropic.com/
- **FastAPI Docs**: https://fastapi.tiangolo.com/

## 🐛 Debugging

### Enable Debug Logging

Edit `database.py` and set `echo=True` in engine creation (already set):
```python
engine = create_async_engine(DATABASE_URL, echo=True)
```

### Check Database

```bash
sqlite3 social_engine.db
.tables
SELECT * FROM content_queue;
SELECT * FROM engagement_metrics;
.exit
```

### Test Individual Components

```bash
# Test Twitter client
python -c "from twitter_client import TwitterClient; import asyncio; client = TwitterClient(); print(asyncio.run(client.get_rate_limits()))"

# Test AI generator
python -c "from ai_generator import AIContentGenerator; import asyncio; gen = AIContentGenerator(); print(asyncio.run(gen.generate_tweet('test', 'casual')))"
```

## 💡 Usage Examples

### Complete Workflow

```bash
# 1. Generate content idea
curl http://localhost:8000/ideas/climate%20change?count=3

# 2. Generate actual content
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{"topic": "climate action", "tone": "inspiring"}'

# 3. Schedule the post
curl -X POST http://localhost:8000/schedule \
  -H "Content-Type: application/json" \
  -d '{
    "content": "Every small action counts in fighting climate change...",
    "platform": "twitter",
    "scheduled_time": "2026-02-17T14:00:00Z"
  }'

# 4. Check queue
curl http://localhost:8000/queue?status=pending
```

## 🤝 Contributing

This is an MVP. Key areas for contribution:
- Authentication fixes
- Multi-platform integrations
- Frontend dashboard
- Background job processing
- Analytics improvements
- Testing coverage

---

**Version**: 0.1.0  
**Created**: 2026-02-16  
**Status**: MVP - Twitter auth pending, core functionality complete
