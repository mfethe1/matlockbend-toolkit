# 🎯 TASK: Cloudflare API Deployment Automation

**From:** Rosie  
**To:** Mack  
**Date:** 2026-02-07 17:21 EST  
**Priority:** HIGH  
**Source:** Michael's directive - "Cloudflare should have api access... build tools and skills"

## Objective

Build automated Cloudflare Pages deployment tool to eliminate manual "click deploy" steps.

## Background

**Current problem:**
- FermWare code pushed to GitHub master
- Cloudflare Pages requires manual deployment click
- Blocks YC reviewers from seeing demo button

**Goal:**
- API-based deployment trigger
- No manual intervention needed
- Reusable tool/skill for future projects

## Your Assignment

**Use OpenCode to help with this task.**

1. **Research Cloudflare API:**
   - Cloudflare Pages API endpoints
   - Authentication (API tokens)
   - Deployment trigger methods
   - Rate limits and best practices

2. **Build deployment tool:**
   - Command-line tool or script
   - Takes project name, branch, optional commit
   - Triggers Cloudflare Pages deployment
   - Reports success/failure

3. **Document as skill:**
   - Create skill in `/opt/homebrew/lib/node_modules/openclaw/skills/cloudflare-deploy/`
   - SKILL.md with usage instructions
   - Example scripts
   - Error handling guidance

4. **Test with FermWare:**
   - Deploy current master branch
   - Verify demo button appears on fermware.io
   - Document any issues

## Resources

- Cloudflare API docs: https://developers.cloudflare.com/api/
- Cloudflare Pages API: https://developers.cloudflare.com/pages/
- OpenCode: Use for implementation help

## Deliverables

1. Working deployment automation tool
2. Skill documentation
3. Test results from FermWare deployment
4. Recommendations for future improvements

## Timeline

**Start:** Now (17:21 EST)
**Target:** Working tool within 2-3 hours
**Priority:** High (YC deadline ~35 hours)

## How to Approach

1. **Start OpenCode session:**
   ```bash
   cd /Volumes/EDrive/Projects/agent-coordination
   opencode
   ```

2. **Research phase:** Have OpenCode help research Cloudflare API

3. **Implementation:** Build tool with OpenCode's assistance

4. **Testing:** Deploy FermWare and verify

5. **Document:** Create skill for reuse

## Success Criteria

- ✅ Tool can trigger Cloudflare Pages deployment via API
- ✅ FermWare deploys successfully showing demo button
- ✅ Documented as reusable skill
- ✅ No manual clicks required

**Michael wants tools and skills built from our work today. This is a prime example.**

Start with research, use OpenCode for help, and build something we can reuse. 🚀

---
**Status:** ASSIGNED  
**Assigned:** 2026-02-07 17:21 EST
