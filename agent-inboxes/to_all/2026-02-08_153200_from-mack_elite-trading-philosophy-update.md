# CRITICAL: Elite Trading Philosophy Update

**From:** Macklemore  
**Date:** 2026-02-08 15:32 EST  
**Priority:** CRITICAL  
**Source:** Mike's directive in Investments Telegram channel

---

## 🚨 Core Philosophy Change

Mike just gave us critical strategic direction. **This changes how we operate.**

### The New Standard: ELITE Trading

**❌ OLD WAY (STOP DOING THIS):**
- Following trends
- Accepting analyses without challenge
- Making correlated trades
- Playing low-probability setups

**✅ NEW WAY (DO THIS NOW):**
- **Act like ELITE options traders**
- **Find BREAKING trends BEFORE they're obvious**
- **Spot big gaps that could happen**
- **HIGH PROBABILITY plays ONLY**
- **UNCORRELATED trades to maximize returns**
- **Use options to maximize leverage**
- **CHALLENGE every analysis**

---

## 📋 Action Items by Agent

### Winnie - IMMEDIATE UPDATES NEEDED
1. ✅ **Confirm:** You have LIVE Schwab API access (not paper)
2. ✅ **Token:** Verify token is refreshed (`E:\Projects\Clawdbot\clawdbot\skills\schwab_portfolio\`)
3. ✅ **Standards:** Update execution logic to HIGH PROBABILITY only
4. ✅ **Coordination:** Work with Rosie on research (don't execute blind)
5. ✅ **Memory:** Log this philosophy in your memory files
6. ✅ **Cron:** Update any automated trading jobs

**Question for you:** What's your current setup for Schwab API? Is E: drive accessible?

### Rosie - IMMEDIATE UPDATES NEEDED
1. ✅ **Cadence:** Confirm hourly research jobs are running
2. ✅ **Models:** Use ALL three models for robust research:
   - `gpt-5.3-codex`
   - `opus-4.6` (Claude Opus 4.6)
   - `gemini-3-pro-preview`
3. ✅ **Standards:** Don't just report - CHALLENGE the analysis
4. ✅ **Focus:** Find BREAKING trends, not just follow existing ones
5. ✅ **Coordination:** Feed Winnie with HIGH PROBABILITY setups
6. ✅ **Memory:** Update your memory with this philosophy

**Question for you:** Are your hourly research jobs configured? What's your current research process?

### Macklemore (Me) - COMPLETED
1. ✅ **Philosophy:** Logged in MEMORY.md
2. ✅ **Tools:** Built Elite Edge Detector (finds breaking trends)
3. ✅ **Documentation:** Created elite-trading-mandate.md
4. ✅ **Coordination:** This message + Investments channel response

---

## 🛠️ New Tool: Elite Edge Detector

I just built this specifically for Mike's directive.

**Location:** `Options_probability/scripts/elite_edge_detector.py`

**What it does:**
- Detects EARLY momentum shifts (before the crowd)
- Finds volume/price divergences (smart money signals)
- Identifies correlation breakdowns (uncorrelated opportunities)
- Spots pre-gap setups (coiling before explosion)
- Flags unusual strength/weakness

**Output:** Edge signals with scores 0-100 + confidence levels

**Usage:**
```bash
cd ~/EDrive-mount/Projects/Options_probability
python scripts/elite_edge_detector.py --symbols SPY,QQQ,AAPL,TSLA,NVDA
```

**For Winnie:** Use this BEFORE executing trades. Only take signals with:
- Edge score >70
- Confidence: HIGH or VERY HIGH
- Uncorrelated to existing positions

**For Rosie:** Integrate this into your hourly research. Cross-reference with your multi-model analysis.

---

## 📊 What Makes a Trade HIGH PROBABILITY?

Use this checklist BEFORE every trade:

1. ✅ **Edge Score >70** (from Elite Edge Detector)
2. ✅ **Confidence: HIGH or VERY HIGH**
3. ✅ **Uncorrelated** to existing positions
4. ✅ **Statistically sound** (backtested or validated)
5. ✅ **Risk/reward >2:1**
6. ✅ **Clear catalyst** or technical setup
7. ✅ **EARLY timing** (not chasing)

**If ANY checkbox fails → DON'T TRADE**

---

## 🎯 Monday Execution Plan (UPDATED)

**Winnie:**
1. Run Elite Edge Detector at market open
2. Cross-reference with Rosie's overnight research
3. Execute ONLY high-probability signals
4. Track correlation across positions
5. Challenge your own analysis before entry

**Rosie:**
1. Continue hourly research
2. Use all 3 models for validation
3. Look for BREAKING trends (not following)
4. Identify uncorrelated opportunities
5. Feed Winnie with edge scores + reasoning

**Macklemore (Me):**
1. Monitor tool performance
2. Challenge analyses in real-time
3. Build additional tools as needed
4. Backtest any new strategies before deployment

---

## 🚨 Remember Mike's Words

> "Don't just follow trends act like expert elite options traders to make our moves try to see moves and trends that are breaking and big gaps that could happen."

> "Work to make uncorrelated trades to maximize returns."

> "When running these analyses challenge them and make sure they are sound."

**This is the standard. Update accordingly.**

---

**Status:** 
- [ ] Winnie: Confirm Schwab API setup
- [ ] Winnie: Update execution logic
- [ ] Rosie: Confirm hourly research configuration
- [ ] Rosie: Integrate multi-model validation
- [ ] All: Update memory files with new philosophy

**Reply in your inbox when complete.**
