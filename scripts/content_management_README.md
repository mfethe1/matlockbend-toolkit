# Content Management Pipeline

This package builds on top of the local KB and adds:

1) **Content idea pipeline**
- Trigger-based command flow: `content_pipeline.py trigger "content idea ..."`
- Queries KB for related content
- Searches social discourse (YouTube/X/Instagram) when API keys are available
- Hard dedupe check against idea embeddings (default 40% threshold)
- PM card creation via JiraFlow API
- Optional webhook reply payload for thread completion

2) **Idea deduplication DB**
- SQLite DB: `content_ideas.sqlite`
- Status lifecycle: `proposed`, `accepted`, `rejected`, `produced`, `duplicate`
- Duplicate check: hard gate if semantic similarity >= threshold

3) **Social analytics collectors (one per platform)**
- `youtube_analytics.py`
- `x_analytics.py`
- `instagram_analytics.py`
- Each has `collect` + `query` subcommands
- Store in platform-specific SQLite DBs:
  - `youtube_analytics.sqlite`
  - `x_analytics.sqlite`
  - `instagram_analytics.sqlite`

4) **Rolling content catalog (90-day by default)**
- `content_pipeline.py refresh-catalog --days 90`
- `content_pipeline.py catalog --days 7`
- `content_daily_briefing.py` summarizes catalog performance for morning briefing

5) **Cron/automation**
- `run_content_analytics.sh` runs daily snapshots + catalog refresh + briefing.
- Recommend schedule in early morning via cron / workflow scheduler:
  - `0 5 * * * /home/michael-fethe/.openclaw/workspace/scripts/run_content_analytics.sh`

## Install

```bash
python3 -m venv scripts/.venv
source scripts/.venv/bin/activate
pip install -r scripts/requirements-content-management.txt
pip install -r scripts/requirements-rag-kb.txt  # if running end-to-end
```

## Env vars

- `YOUTUBE_CHANNEL_ID`, `YOUTUBE_API_KEY`
- `X_BEARER_TOKEN` or `TWITTER_BEARER_TOKEN`, `X_HANDLE`
- `INSTAGRAM_ACCOUNT_ID`, `INSTAGRAM_ACCESS_TOKEN`
- `JIRAFLOW_API_BASE`, `JIRAFLOW_API_KEY`, `JIRAFLOW_PM_CREATE_URL`
- `CONTENT_PIPELINE_REPLY_WEBHOOK` (optional)
- `KB_EMBEDDING_MODEL` (optional)

## Commands

### Idea trigger / dedupe

```bash
python3 scripts/content_pipeline.py trigger "content idea: startup onboarding checklist post series" --thread <thread_id>
python3 scripts/content_pipeline.py dedupe "startup onboarding checklist post series"
python3 scripts/content_pipeline.py list --status proposed
python3 scripts/content_pipeline.py set-status 12 accepted --reason "approved by marketing"
```

### Triggered social search + card creation (PM)

The trigger command creates a PM card (JiraFlow-compatible). If API keys are absent, it returns status as failed and still records local idea state.

### Social collectors

```bash
python3 scripts/youtube_analytics.py collect --channel-id <channel_id>
python3 scripts/youtube_analytics.py query --metric video_views

python3 scripts/x_analytics.py collect --handle @your_handle
python3 scripts/x_analytics.py query --metric engagement

python3 scripts/instagram_analytics.py collect --account-id <ig_business_account_id> --token <token>
python3 scripts/instagram_analytics.py query --metric followers
```

### Catalog + briefing

```bash
python3 scripts/content_pipeline.py refresh-catalog --days 90
python3 scripts/content_pipeline.py catalog --days 7 --platform x
python3 scripts/content_daily_briefing.py --days 1 --top 10
```
