# Skill: agentic-digest
**Version:** 0.1.0 | **Owner:** Lenny (QA) | **Created:** 2026-03-05

## Description
Weekly automated pipeline that produces the AgenticEdge digest — sourcing agentic AI developments, synthesizing them into a quality-gated research digest, formatting to Protelynx letterhead, pushing audio to AudioPod, and publishing gated content to the website.

## Trigger
- Scheduled: Every Sunday at 6 AM ET (cron: `0 6 * * 0`)
- Manual: `/agentic-digest run [--date YYYY-MM-DD] [--topic <topic>]`

## Pipeline Steps

### Step 1: Source Collection
```
Collect from:
- arXiv: query "agentic AI OR multi-agent OR LLM orchestration" filtered to last 7 days
- GitHub: trending repos with topics: agent, llm-agent, multi-agent, orchestration
- YouTube: transcripts from channels (list in config/sources.json)
- Hacker News: search "agent" OR "autonomous AI" last 7 days
- Twitter/X: curated practitioner list (config/twitter-list.json)

Output: raw-sources-YYYY-MM-DD.json
```

### Step 2: Recency Weighting + Deduplication
```
Apply recency weights:
- Published 0-7 days ago: weight 1.0
- Published 7-30 days ago: weight 0.6
- Published 30-90 days ago: weight 0.3
- Older than 90 days: weight 0.1 (only if seminal/foundational)

Deduplicate by: URL, title similarity (>85% = duplicate), topic clustering
Rank: recency_weight × relevance_score × source_authority

Output: ranked-sources-YYYY-MM-DD.json
```

### Step 3: Synthesis (Research Agent)
```
Generate digest sections:
1. Top 5 Developments (1 paragraph each, cited)
2. Deep Dive (1 topic, 400-600 words, 3+ citations)
3. Implementation Tips (3 practical takeaways, each linked to a real repo or paper)
4. Upcoming Events (conferences, paper deadlines, major releases)
5. Quote of the Week (from a practitioner or researcher)

Each claim must include: source URL, source date, source authority score
Output: digest-draft-YYYY-MM-DD.md
```

### Step 4: Quality Gate (Lenny QA)
```
Checks:
□ All claims have citations
□ No source older than 90 days without justification
□ Minimum 3 unique sources per section
□ No duplicate content from previous 3 digests
□ Recency score average > 0.6 for top 5 section
□ Word count: 800-1200 words for email version
□ Links are live (HTTP 200)

Fail = regenerate step 3 with stricter sourcing
Pass = proceed to formatting
```

### Step 5: PDF Formatting
```
Apply Protelynx letterhead template (templates/letterhead.html)
Include:
- Logo (assets/protelynx-logo.png)
- Date of issue
- Issue number
- "Protelynx AgenticEdge Weekly Digest — Confidential"
- All sections formatted with headers
- Citations in footnotes
- Page numbers
- QR code linking to web version

Output: digest-YYYY-MM-DD.pdf
```

### Step 6: AudioPod Script + Push
```
Convert digest to podcast script:
- Intro (30 sec)
- Top 5 developments (2 min each)
- Deep dive (5 min)
- Implementation tips (3 min)
- Outro + CTA (30 sec)

Push to AudioPod API (see TOOLS.md for API key env var)
Endpoint: POST /episodes with script + metadata
Output: audio episode URL

Total target duration: 25-30 minutes
```

### Step 7: Email HTML Formatting
```
Generate email version:
- Subject: "AgenticEdge #[N]: [Top Development of the Week]"
- Preview text: first sentence of deep dive
- Mobile-responsive HTML
- CTA: "Get the full PDF report" → links to gated download
- Unsubscribe footer (CAN-SPAM compliant)

Output: digest-email-YYYY-MM-DD.html
```

### Step 8: Publish
```
1. Upload PDF to /protelynx-products/digests/ (gated via auth)
2. Create web preview page (executive summary only)
3. Send email via configured email provider to subscriber list
4. Post AudioPod episode link to public page
5. Update /research store page with new issue link

Log: publish-log-YYYY-MM-DD.json
```

### Step 9: Analytics Logging
```
Record:
- Issue number + date
- Source count by category
- Average recency score
- Word count
- Topics covered
- Subscriber count at send time

Append to: analytics/digest-analytics.jsonl
```

## Configuration
```json
{
  "schedule": "0 6 * * 0",
  "output_dir": "protelynx-products/digests",
  "template": "templates/letterhead.html",
  "sources": "config/sources.json",
  "recency_weights": {
    "0-7": 1.0,
    "7-30": 0.6,
    "30-90": 0.3,
    "90+": 0.1
  },
  "quality_gate": {
    "min_citations_per_section": 3,
    "min_recency_score": 0.6,
    "min_word_count": 800,
    "max_word_count": 1200,
    "max_source_age_days": 90
  }
}
```

## Output Files
| File | Location | Description |
|------|----------|-------------|
| raw-sources-YYYY-MM-DD.json | /digests/raw/ | All collected sources before filtering |
| ranked-sources-YYYY-MM-DD.json | /digests/ranked/ | Scored + deduplicated sources |
| digest-draft-YYYY-MM-DD.md | /digests/drafts/ | Raw AI-generated draft |
| digest-YYYY-MM-DD.pdf | /digests/ | Final branded PDF |
| digest-email-YYYY-MM-DD.html | /digests/email/ | Email HTML version |
| publish-log-YYYY-MM-DD.json | /digests/logs/ | Publish record |

## Dependencies
- AudioPod API key: `$AUDIOPOD_API_KEY` (see TOOLS.md)
- Email provider: configured in openclaw.json (channel: email)
- Stripe product IDs: in `/protelynx-products/config/stripe-products.json`
- Letterhead template: `/protelynx-products/templates/letterhead.html`
- Logo: `/protelynx-products/templates/assets/protelynx-logo.png`

## Related Files
- Product brief: `protelynx-products/AGENTICEDGE-PRODUCT-BRIEF.md`
- Source config: `skills/agentic-digest/config/sources.json`
- Analytics: `skills/agentic-digest/analytics/digest-analytics.jsonl`
