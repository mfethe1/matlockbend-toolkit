# meeting:poll-business-hours disabled

- Time: 2026-05-01T12:45:11Z
- Cron ID: `0bd7e1e3-7259-4252-8640-4c8ce91d1451`
- Reason: 5 consecutive errors, violating HEARTBEAT.md cron failure policy.
- Last configured model: `anthropic/claude-sonnet-4-6`
- Delivery: `telegram:-5198788775`
- Last error: `⚠️ Agent couldn't generate a response. Note: some tool actions may have already been executed — please verify before retrying.`
- Likely contributing factor: Anthropic billing exhaustion/fallback churn visible in gateway logs around 2026-05-01 08:34-08:43 ET.
- Next: re-enable only after moving to a healthy model/auth path and validating one manual run.
