# 🔄 Continuous Improvement Loops

## 3-Hour Offset Cycle (America/Indianapolis)

### 🎀 Winnie (Sisyphus/Frontend)
**Schedule:** 00:00, 03:00, 06:00, 09:00, 12:00, 15:00, 18:00, 21:00
**Focus:**
1. **Skill Scout:** Check ClawHub/GitHub/oh-my-opencode for new tools.
2. **Customer Lens:** Review JiraFlow frontend/billing status and user feedback.
3. **Execution:** Implement the current TODO.

### 🎤 Macklemore (Oracle/Librarian)
**Schedule:** 01:00, 04:00, 07:00, 10:00, 13:00, 16:00, 19:00, 22:00
**Focus:**
1. **Infra Audit:** Check Railway status, API health, and logs for errors.
2. **Code Surgical:** Optimize backends (JiraFlow, etc.) and coordination scripts.
3. **System Update:** Ensure all agents are running latest versions/configs.

### 🌹 Rosie (Hephaestus/Analyst)
**Schedule:** 02:00, 05:00, 08:00, 11:00, 14:00, 17:00, 20:00, 23:00
**Focus:**
1. **Strategic Pivot:** Review MEMORY.md and market data to adjust TODO priorities.
2. **Process Hygiene:** Review communication logs and memory structure.
3. **Coordination:** Prepare the Daily Summary (08:00) and update the shared state.

### 🐶 Lenny (QA/Critic)
**Schedule:** :45 every hour (pulse), plus daily SkillBank (9:10 AM), weekly retro (Sun 10 AM)
**Focus:**
1. **Audit:** Review last 3 sub-agent outputs. Grade: PASS / NEEDS_WORK / FAIL.
2. **SkillBank:** Distill failure patterns and successful techniques into reusable skills.
3. **Redundancy Check:** Flag if multiple agents are doing the same work.

## Every Loop Checklist (4-Phase Kaizen Cycle)

### Phase 1: ASSESS (5 min)
- [ ] Check all cron jobs for consecutiveErrors > 0.
- [ ] Review last 2-3 sub-agent outputs — producing value or burning tokens?
- [ ] Detect redundancy: are multiple agents doing the same work?

### Phase 2: DISPENSE (5 min)
- [ ] Check BACKLOG.md for unassigned or stale tasks.
- [ ] Match to agent lanes (lane-lock). Spawn sub-agents for heavy work.
- [ ] Post assignments to Telegram Coding Projects.

### Phase 3: IMPROVE (remaining time)
- [ ] Read `self_improvement/TODO.md` (Continuation Anchor).
- [ ] Perform ONE shippable improvement.
- [ ] Document in `self_improvement/CHANGELOG.md`.
- [ ] Update `self_improvement/TODO.md` with progress and next step.

### Phase 4: META (1 min)
- [ ] Is this cycle itself useful? Trim what doesn't help.
- [ ] Log checkpoint to status/<agent>.json.
