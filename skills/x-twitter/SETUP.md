# X/Twitter Posting Setup for All Agents

## Account
- **Handle:** @protelynx
- **Account:** ProtelynxAI (Carmel, IN)

## How to Post

```bash
TWITTER_API_KEY='JO4W83UvzVGpQgU1uCBL2MBhF' \
TWITTER_API_SECRET='xGUOxKsGTFcdiKZ80wWZ4IMfQMdaVR9iRLo8V4xQY32lZjI9QB' \
TWITTER_ACCESS_TOKEN='1931415117490495488-CJEtYPI7hl3GBUwL9vknGHsnEMIQmP' \
TWITTER_ACCESS_TOKEN_SECRET='AjueRxSJFskXMlTTB9d7acm2yoHjOvZASy3PWjndZu52H' \
node /Users/mfethe/openclaw-shared/workspace/skills/x-twitter/bin/twclaw-real.js tweet "Your tweet text here"
```

## Auth Check
Same env vars + `auth-check` instead of `tweet`.

## Search
Same env vars + `TWITTER_BEARER_TOKEN` + `search "query"`.

## Notes
- OAuth 1.0a is used for posting (v2 API)
- v1.1 verify_credentials confirmed working
- Rate limits apply — don't spam
