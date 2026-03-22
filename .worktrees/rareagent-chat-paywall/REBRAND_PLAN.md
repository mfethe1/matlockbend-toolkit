# IssueFlow Rebrand Plan

**From:** JiraFlow  
**To:** IssueFlow  
**Date:** 2026-02-04

---

## Phase 1: External Branding (Do Now)
These are customer-facing and should be updated immediately:

- [ ] README.md - Update title, description, badges
- [ ] pyproject.toml - Update name, description, author email
- [ ] Landing page - All copy references
- [ ] API docs title (OpenAPI schema)
- [ ] Domain: issueflow.io

## Phase 2: Internal Code (Do Later)
Keep as `jiraflow` package name to avoid breaking changes:

- `src/jiraflow/` → Keep for now
- Import statements → Keep for now  
- Database tables → Keep for now

**Rationale:** Package rename is high-risk, low-value. Users don't see import names.

## Phase 3: Full Rename (Optional, Post-Launch)
Only if we have time and want clean naming:

- Rename `src/jiraflow/` to `src/issueflow/`
- Update all imports
- Database migration for any table names
- Update Docker image names

---

## Marketing Copy Updates

**Old tagline:** "Autonomous Jira-to-PR agent powered by Claude Code"

**New tagline options:**
1. "Your AI dev intern that never sleeps"
2. "Turn issues into pull requests automatically"
3. "AI-powered issue-to-code automation"

**Recommended:** "Turn issues into pull requests automatically"
- No trademark issues
- Clear value proposition
- Works for Jira, GitHub Issues, Linear, etc.

---

## Domain Checklist

- [ ] Register issueflow.io (Cloudflare)
- [ ] Set up DNS → Railway
- [ ] SSL certificate (auto via Railway)
- [ ] Email: hello@issueflow.io (optional, later)

---

## Status

- [ ] Mike: Check issueflow.io availability
- [ ] Mike: Railway login
- [x] Mack: Railway CLI installed
- [x] Mack: railway.toml created
- [ ] Winnie: Landing page copy
