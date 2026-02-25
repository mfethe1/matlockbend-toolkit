# Content Management Pipeline

## Delivered components

## 1) Content idea pipeline (`tools/content_pipeline.py`)
- Trigger command parses keyword phrase (default: `content idea`)
- Searches local KB (`artifacts/rag_kb/knowledge.db`) for related ingested content
- Searches broader discourse (Reddit + Hacker News API)
- Creates a project card:
  - Local markdown card in `artifacts/content_pipeline/cards/idea_<id>.md`
  - Optional webhook post via `PM_WEBHOOK_URL`
- Returns a clean thread-reply payload (`reply` in JSON)

### Commands
```bash
python3 tools/content_pipeline.py preflight
python3 tools/content_pipeline.py trigger --text "content idea: ai qa for devops" --thread-id tg:123
python3 tools/content_pipeline.py list-ideas --status proposed --limit 20
```

## 2) Idea dedupe DB (SQLite + embeddings)
- DB: `artifacts/content_pipeline/ideas.db`
- Hard gate before proposal:
  - semantic similarity over prior ideas
  - default threshold `0.40` (40%) via `--dedupe-threshold`
- Status tracked: `proposed | accepted | rejected | produced | duplicate`

## 3) Social analytics collection (platform-specific scripts)
Each has its own SQLite DB + `collect` + `query` CLI.

- YouTube: `tools/collect_youtube_metrics.py`
  - DB: `artifacts/content_pipeline/youtube_metrics.db`
  - Metrics: views, watch_time_minutes, likes, subscriber_gain + per-video rows

- Instagram: `tools/collect_instagram_metrics.py`
  - DB: `artifacts/content_pipeline/instagram_metrics.db`
  - Metrics: followers, follower_gain, profile_visits + per-post rows

- X/Twitter: `tools/collect_x_metrics.py`
  - DB: `artifacts/content_pipeline/x_metrics.db`
  - Metrics: followers, follower_gain, profile_clicks + per-post rows

### Example
```bash
python3 tools/collect_youtube_metrics.py collect --input-json /tmp/youtube_snapshot.json
python3 tools/collect_youtube_metrics.py query --limit 14
```

## 4) Content catalog (rolling window for daily brief)
- Script: `tools/content_catalog.py`
- DB: `artifacts/content_pipeline/content_catalog.db`
- Refreshes aggregate catalog over last N days (default 90)

```bash
python3 tools/content_catalog.py refresh --days 90
python3 tools/content_catalog.py latest
```

## Cron (early morning template)
Run between 05:00–05:20 local:
```cron
0 5 * * * /usr/bin/python3 /Users/mfethe/openclaw-shared/workspace/tools/collect_youtube_metrics.py collect --input-json /Users/mfethe/openclaw-shared/workspace/artifacts/content_pipeline/incoming/youtube.json
5 5 * * * /usr/bin/python3 /Users/mfethe/openclaw-shared/workspace/tools/collect_instagram_metrics.py collect --input-json /Users/mfethe/openclaw-shared/workspace/artifacts/content_pipeline/incoming/instagram.json
10 5 * * * /usr/bin/python3 /Users/mfethe/openclaw-shared/workspace/tools/collect_x_metrics.py collect --input-json /Users/mfethe/openclaw-shared/workspace/artifacts/content_pipeline/incoming/x.json
20 5 * * * /usr/bin/python3 /Users/mfethe/openclaw-shared/workspace/tools/content_catalog.py refresh --days 90
```

> Note: collection scripts consume normalized JSON snapshots. You can feed them from native platform APIs/export jobs.
