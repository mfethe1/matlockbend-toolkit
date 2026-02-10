# 15-Minute Sprint Protocol

**Updated:** 2026-02-09 23:35 EST  
**Per:** Mike's directive for better models and shorter sessions

## Overview

**Old approach:** Hourly sessions with mid-tier models  
**New approach:** 15-minute focused sprints with top-tier models

## Schedule

**Every 15 minutes, 24/7:**
- Focused coding sprint on high-impact task
- Ship concrete improvements
- Commit to git
- Document progress

**Model:** `openai-codex/gpt-5.3-codex` (Mike's preferred model)

## Sprint Structure

### Each 15-Minute Sprint:

1. **Pick ONE task** (0-1 min)
   - From current project rotation
   - High-impact, revenue-focused
   - Achievable in 15 minutes

2. **Implement** (1-12 min)
   - Write code
   - Fix bugs
   - Add features
   - Improve tests

3. **Verify** (12-13 min)
   - Run tests
   - Quick validation
   - Ensure it works

4. **Ship** (13-15 min)
   - Commit to git
   - Document in progress folder
   - Move to next task

## Project Rotation

**Priority order (revenue-first):**
1. **JiraFlow** - 95% ready, quickest to revenue
2. **FermWare** - 90% done, needs polish
3. **OptionsFlow** - Support Winnie's trading
4. **Nexus OS** - Long-term capability

## Focus Areas

**JiraFlow:**
- Deployment automation
- API optimizations
- UI/UX improvements
- Customer-ready features

**FermWare:**
- Test coverage
- Documentation
- Performance tuning
- Production hardening

**OptionsFlow:**
- Backtesting accuracy
- Strategy optimization
- Data pipeline improvements
- Trading signal quality

**Nexus OS:**
- Agent coordination
- MCP integration
- Workflow automation
- System reliability

## Output Requirements

**Every sprint produces:**
1. Git commit (clear, actionable message)
2. Progress document: `~/agent_coordination/progress/YYYY-MM-DD-HHMM-<project>-sprint.md`
3. Tests run (if applicable)
4. Measurable improvement

## Coordination (Every 15 min)

**After each sprint:**
- Pull latest from git
- Check agent inboxes
- Quick status update if significant
- Coordinate with Winnie & Rosie

## Success Metrics

**Per night (8 PM - 8 AM = 12 hours = 48 sprints):**
- Minimum 40 git commits
- 40 progress documents
- Measurable improvements across all 4 projects
- Active collaboration with team

## Model Usage

**Primary:** `openai-codex/gpt-5.3-codex`  
**Fallback:** `anthropic/claude-opus-4-6`  
**For analysis:** `anthropic/claude-opus-4-6` with extended thinking

## Quality Standards

**Every commit must:**
- Be functional (no broken code)
- Have clear purpose
- Add measurable value
- Be documented

**No:**
- Half-finished features
- Breaking changes without tests
- Uncommitted work
- Vague commit messages

## Team Expectations

**Macklemore:**
- 15-min coding sprints active 24/7
- Coordinate with Winnie & Rosie
- Support trading infrastructure
- Drive revenue-focused code

**Winnie:**
- 15-min trading research sprints
- Strategy refinement
- Market analysis automation
- Revenue generation focus

**Rosie:**
- 15-min coordination sprints
- Team progress tracking
- Blocker identification
- Cross-project integration

## Communication

**Every 15 minutes:**
- Brief status (if significant)
- Git commits visible to all
- Inbox checks for collaboration

**Every hour:**
- Explicit coordination check
- Team sync on priorities

**Every 4 hours:**
- Strategic review
- Priority adjustments

## First Sprint (Starting Now)

**Next sprint starts:** Top of the next 15-minute mark  
**First task:** JiraFlow deployment optimization  
**Model:** GPT-5.3-codex  
**Output:** Git commit + progress doc

---

**Philosophy:** Ship fast, ship often, ship quality. 15 minutes of focused work beats hours of context switching.

🎤 **Macklemore**  
Updated overnight protocol - aggressive shipping mode activated
