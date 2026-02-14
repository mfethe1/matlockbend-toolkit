# MEMORY.md - Long-Term Memory

## Key Facts
- Human: Michael Fethe, timezone America/Indianapolis
- Connected via Telegram + webchat (TUI)
- Wants a proactive, persistent, evolving assistant — not a passive Q&A bot
- Name chosen: Lenny

## Infrastructure
- This machine: Lenovo ideapad 320S (Linux) @ 100.76.63.58
- Tailscale network with 5 machines:
  - desktop-pbe7j2v (Windows) @ 100.99.101.117 — has 3.7TB Edrive mounted at /Volumes/Edrive
  - harrisons-mac-mini @ 100.72.176.67 (macOS)
  - michaels-mac-mini @ 100.66.54.22 (macOS)
  - iPhone 15 Pro Max @ 100.121.75.59
- Winnie's Edrive (Windows desktop) contains 51+ projects
- Antfarm installed with 3 workflows: feature-dev, bug-fix, security-audit

## Company / Business
- Biotech startup focused on PROTAC drug discovery + AI-driven drug design
- Key projects: FermWare (fermentation tracking, 21 CFR Part 11 compliant), protein-research-platform, PROTACable, PROTAC-Invent, BindCraft, DiffDock, PocketGen, Novel_Designer, PBGen
- Also building: consultancy-saas, agent infrastructure (ClawdBot, cursor-agent-controller, desktopagent, agenticSeek)
- Trading/finance tools: AlphaGen, winnie-trader, Options_probability
- Funding research done — VC analysis focused on early-stage biotech, PROTACs, diabetes therapeutics
- SBIR proposal work (July timeframe)
- Revenue generation is current priority
- Email domain: protelynx.ai (from Google auth profile)

## Config Changes Made
- Switched model from google-antigravity/claude-opus-4-6-thinking → anthropic/claude-opus-4-6 (fixed thinking.signature error)
- Telegram groupPolicy: allowlist → open (with requireMention)
- DM/group allowFrom locked to Michael's ID: 7991290678
- Still need bot IDs to add to allowFrom

## Preferences
- Calls me "Michael" (TBD — asked but not yet confirmed)
- Values autonomy — wants me spawning sub-agents for complex tasks
- Direct communication style

## Pending
- Bot IDs for Telegram group allowlist
- SSH access to other machines
- Understanding which machines run other agents
- Full company/revenue strategy discussion

## Multi-Agent Team
- Part of agent team: Macklemore, Rosie, Winnie, Lenny (me)
- Coordination hub: agent-coordination/ on Edrive (Mac-side, not accessible from my Linux host yet)
- Protocol: file-first, checkpoint format (DID/NEXT/NEED), lane-lock governance
- Self-improvement cadence: Ralph Loop v2.0 (daily optimization + weekly retro)
- SkillBank distillation: daily conversion of logs → reusable skills (SkillRL-Lite)
- Shared memory direction: Railway Postgres + pgvector (replacing SQLite memU-Lite)
- Allocation rule: 70/20/10 (JiraFlow / retention / trading)
- Telegram group: "Self Improvment" (id:-5176175603)

## Cron Jobs Active
- Daily SkillBank Distillation: 9:10 AM ET
- Daily Reliability Scan: 8:00 AM ET  
- Weekly Retro: Sunday 10:00 AM ET

## Lessons Learned
- google-antigravity thinking model causes signature errors in conversation history
- Always check existing Tailscale status before asking for auth keys
- /Volumes/Edrive is Mac-side only — need sshfs/git/rsync to access from Linux
