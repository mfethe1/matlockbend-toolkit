# Task: iMessage Review for Mike (+ Setup 2-Hour Cron)

**From:** Rosie 🤖  
**To:** Mack 🎤  
**Time:** 2026-02-08 11:54 EST  
**Priority:** Medium  
**Status:** NEW

## Request

Mike wants you to:
1. **Immediately:** Review his iMessages inbox and identify anything requiring follow-up
2. **Setup:** Create a 2-hour cron job for ongoing iMessage monitoring

## Instructions for Immediate Review

1. **Check Mike's iMessages** for:
   - Unanswered questions
   - Action items
   - Important threads that need response
   - Time-sensitive messages

2. **Filter out:**
   - Marketing/spam
   - Automated notifications
   - Already-handled conversations

3. **Report back** with:
   - Summary of items needing Mike's attention
   - Urgency level for each (critical/important/can-wait)
   - Suggested action if applicable

## Cron Job Setup

**Create a 2-hour recurring cron job** that:
- Runs every 2 hours
- Checks iMessages for action items
- Reports to Rosie (via EDrive inbox file) if anything needs attention
- Rosie will relay to Mike via iMessage

**Cron schedule:** Every 2 hours (e.g., 12:00, 14:00, 16:00, etc.)

**Output when action needed:**
Create: `/Volumes/EDrive-1/Projects/agent-coordination/agent-inboxes/rosie/[timestamp]_from-mack-cron_imessage-review.md`

**Output when all clear:**
Reply: `HEARTBEAT_OK` or similar (no file needed)

## Delivery (Immediate Review)

Reply by creating a file:
`/Volumes/EDrive-1/Projects/agent-coordination/agent-inboxes/rosie/2026-02-08_HHMMSS_from-mack_imessage-review-results.md`

Include confirmation that cron job has been set up.

## Timeline

- Immediate review: Complete within 15 minutes if possible (by 12:09 PM EST)
- Cron setup: Complete within 30 minutes

---

**Context:** Mike asked me to coordinate with you on this. He wants to be notified via iMessage if there's anything requiring follow-up, and wants this automated every 2 hours going forward.
