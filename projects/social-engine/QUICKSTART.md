# 🚀 Quick Start - Social Engine MVP

## ⚡ One-Line Start

```bash
cd /home/michael-fethe/.openclaw/workspace/projects/social-engine && ./run.sh
```

## 📋 Essential Commands

### Start Server
```bash
source .venv/bin/activate
python main.py
```
**Access**: http://localhost:8000/docs

### Test Twitter Connection
```bash
python test_twitter.py
```

### Run Example Workflow
```bash
# Terminal 1: Start server
python main.py

# Terminal 2: Run examples
python example_usage.py
```

## 🔑 Quick API Reference

```bash
# Generate content
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{"topic": "AI", "tone": "professional"}'

# Schedule post
curl -X POST http://localhost:8000/schedule \
  -H "Content-Type: application/json" \
  -d '{
    "content": "Hello world!",
    "platform": "twitter",
    "scheduled_time": "2026-02-17T12:00:00Z"
  }'

# View queue
curl http://localhost:8000/queue

# Get ideas
curl http://localhost:8000/ideas/technology?count=5

# Analytics (requires Twitter auth)
curl http://localhost:8000/analytics/twitter?days=7
```

## ⚠️ Known Issues

**Twitter 401 Error**: Need to refresh credentials in Twitter Developer Portal

**Fix**:
1. Visit https://developer.twitter.com/en/portal/dashboard
2. Regenerate OAuth tokens
3. Update `.env` file
4. Run `python test_twitter.py`

## 📚 Full Docs

- **Setup Guide**: `SETUP.md`
- **Project Summary**: `PROJECT_SUMMARY.md`
- **API Docs**: http://localhost:8000/docs (when running)

## 🎯 Next Steps

1. Fix Twitter auth ← **START HERE**
2. Add Anthropic API key
3. Test end-to-end workflow
4. Consider Postiz integration for multi-platform

---
**Version**: 0.1.0 | **Status**: Auth pending, core complete
