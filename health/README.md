# Health Data Hub

Shared health data directory for all agents to track Michael's diabetes management and fitness goals.

## Goal
- **Primary**: Better blood sugar control (Type 1 diabetes, Omnipod 5 + Dexcom G7)
- **Target**: Lower body fat to <15%
- **Method**: Track meals, insulin, CGM, activity → provide real-time guidance

## Data Sources
1. **Glooko** (`glooko/`) — CGM, insulin pump, carbs, exercise data (CSV exports via Playwright)
2. **Dexcom API** (`dexcom/`) — Real-time CGM readings (EGVs), events, device info
3. **Meal Log** (`meals/`) — Agent-tracked meal entries + recommendations
4. **Location Context** — When at restaurants/bakeries, suggest optimal orders

## Agent Roles
- **Rosie** (PRIMARY): Runs daily data pulls via cron, analyzes trends, provides insights
- **Macklemore** (FALLBACK): Infra/cron backup, Dexcom API maintenance
- **Winnie** (FALLBACK): Meal tracking, restaurant recommendations, nutrition coaching
- **Lenny** (FALLBACK): QA on data integrity, alert if data gaps

## Scripts
- `glooko/download-glooko-data.js` — Playwright scraper for Glooko CSV export
- `dexcom/auth-server.js` — One-time OAuth2 setup for Dexcom API
- `dexcom/fetch-dexcom-data.js` — Pull CGM/events/stats from Dexcom API

## Credentials
- Glooko: `~/.openclaw/secrets/glooko.env`
- Dexcom API: `~/.openclaw/secrets/dexcom.json` + `dexcom_token.json`

## Profile
See `HEALTH_PROFILE.md` for Michael's baseline stats and targets.
