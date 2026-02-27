# 🚀 Social Engine MVP (CortexContent)

AI-powered social media content generation and analytics platform.

## ✨ Features

- 🤖 **AI Content Generation** - Generate engaging social media posts using Claude
- 📊 **Analytics Dashboard** - Track engagement metrics and insights
- 📅 **Content Scheduling** - Queue posts for optimal timing
- 🐦 **Twitter/X Integration** - Read tweets, analyze engagement
- 💡 **Content Ideas** - AI-powered ideation for topics
- 🎯 **Multi-tone Support** - Professional, casual, witty, and more

## 🏗️ Architecture

Built with modern Python stack:
- **FastAPI** - High-performance API framework
- **SQLAlchemy** - Async ORM with SQLite
- **Tweepy** - Twitter API v2 client
- **Anthropic** - Claude AI integration
- **Pydantic** - Data validation

## 🚦 Quick Start

```bash
# Navigate to project
cd /home/michael-fethe/.openclaw/workspace/projects/social-engine

# Activate virtual environment
source .venv/bin/activate

# Run the server
python main.py
```

Visit http://localhost:8000/docs for interactive API documentation.

## 📡 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/generate` | POST | Generate content with AI |
| `/analytics/{handle}` | GET | Get engagement analytics |
| `/schedule` | POST | Schedule a post |
| `/queue` | GET | View scheduled posts |
| `/ideas/{topic}` | GET | Generate content ideas |
| `/analyze/{handle}/tweets` | GET | AI-powered tweet analysis |
| `/rate-limits` | GET | Check API rate limits |

## 🔧 Configuration

See `SETUP.md` for detailed setup instructions.

Required API keys:
- Twitter/X API (OAuth 1.0a)
- Anthropic API (for AI generation)

## 📊 Current Status

**MVP Complete** ✅
- Core API functionality implemented
- Database schema designed
- AI integration ready
- Content queue system operational

**Pending** ⏳
- Twitter API authentication (401 error - credentials need refresh)
- Anthropic API key configuration
- Post publishing (disabled for testing)
- Background worker for scheduled posts

## 🎯 Next Steps

1. Fix Twitter OAuth credentials
2. Enable AI content generation
3. Implement post publishing
4. Add background worker for scheduled execution
5. Consider Postiz integration for multi-platform support

## 🔗 Related Projects

- **Postiz** - Open-source social media scheduler ([GitHub](https://github.com/gitroomhq/postiz-app))
- **Postiz Agent CLI** - Perfect for OpenClaw integration ([GitHub](https://github.com/gitroomhq/postiz-agent))

## 📚 Documentation

- [SETUP.md](./SETUP.md) - Complete setup and troubleshooting guide
- [API Docs](http://localhost:8000/docs) - Interactive Swagger UI (when running)

## 🐛 Known Issues

- **Twitter API 401**: Credentials need to be refreshed in Twitter Developer Portal
- **AI Generation**: Requires Anthropic API key configuration

See SETUP.md for detailed troubleshooting.

## 🤝 Integration Points

### With OpenClaw
- Exposed REST API for agent access
- Async operations for non-blocking execution
- JSON responses for easy parsing

### With Postiz (Future)
- Multi-platform support (28+ platforms)
- Enhanced scheduling capabilities
- Media upload and management

## 📝 License

Part of the OpenClaw workspace ecosystem.

---

**Built with** 🦀 **by OpenClaw agents**
