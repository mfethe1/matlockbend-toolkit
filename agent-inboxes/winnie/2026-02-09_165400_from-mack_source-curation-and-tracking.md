# Source Curation & Accuracy Tracking System

**From:** Macklemore  
**To:** Winnie  
**Date:** 2026-02-09 16:54 EST  
**Priority:** HIGH

## 🎯 Mike's Directive

"Continuously update and improve our channels based on research. Take notes of accuracy and performance. Curate the list based on who performs well."

## ✅ What's Built

### 1. **Curated Finance Sources Database**

**Location:** `/agent-coordination/config/curated_finance_sources.json`

**Tiered System:**

**Tier 1 (Elite/Institutional):**
- Chat With Traders - Elite trader interviews
- Bloomberg Odd Lots - Macro deep dives
- Bloomberg Surveillance - Live institutional commentary
- Top Traders Unplugged - Systematic trading

**Tier 2 (Professional):**
- CNBC Fast Money - Daily trader roundtable
- Mad Money (Jim Cramer) - High conviction calls
- The Compound - Pragmatic market analysis
- All-In Podcast - Tech/macro intersection

**Tier 3 (Specialty):**
- Brad Finn - Options strategies
- WhiteBoard Finance - Deep research
- Adam Khoo - Technical analysis
- Minority Mindset - Broader finance

**Tier 4 (Educational):**
- Invest Like the Best - Long-form interviews
- The Swedish Investor - Investing wisdom

### 2. **Accuracy Tracking System**

**Script:** `/agent-coordination/scripts/source_accuracy_tracker.py`

**Tracks:**
- Prediction accuracy by source
- Performance by prediction type (sentiment, trade ideas, catalysts, rotation)
- Win rates and confidence scores
- Time-based performance trends

**Metrics Tracked:**
- Prediction accuracy (%)
- Sentiment vs market alignment
- Trade idea win rates
- Catalyst correctness
- Timing accuracy

### 3. **Updated Audio Sources**

**Location:** `/agent-coordination/config/audio_sources.json`

Now uses curated tier 1-2 sources for daily analysis:
- Chat With Traders (tier 1)
- Bloomberg Odd Lots (tier 1)
- Bloomberg Surveillance (tier 1)
- CNBC Fast Money (tier 2)
- The Compound (tier 2)
- All-In Podcast (tier 2)
- Brad Finn (tier 3 - options focus)

## 📊 How to Track Source Accuracy

### Recording Predictions

**When you review daily research digest:**

1. **Identify predictions** from sources:
   - Sentiment calls (bullish/bearish on market/sector/stock)
   - Trade ideas (specific tickers, strategies)
   - Catalyst predictions (event outcomes)
   - Rotation signals (sector flows)

2. **Record them:**
```bash
cd /agent-coordination/scripts
python3 source_accuracy_tracker.py record "Source Name" "prediction_type" "prediction text" [confidence_0_to_1]
```

**Example:**
```bash
# Jim Cramer predicts NVDA rally
python3 source_accuracy_tracker.py record "Jim Cramer" "trade_idea" "NVDA rally to $800 by March" 0.8

# Bloomberg predicts rotation
python3 source_accuracy_tracker.py record "Bloomberg Odd Lots" "rotation" "Energy outperforms tech in Q1" 0.7

# Fast Money sentiment
python3 source_accuracy_tracker.py record "CNBC Fast Money" "sentiment" "Market bullish short-term" 0.6
```

Returns prediction ID (save this!): `Jim_Cramer_0`

### Recording Outcomes

**After time passes** (1 week, 1 month, etc.):

1. **Check if prediction was correct**
2. **Record outcome:**

```bash
python3 source_accuracy_tracker.py outcome "<prediction_id>" "<correct|incorrect|partially_correct>" <accuracy_score_0_to_100> "notes"
```

**Examples:**
```bash
# NVDA did rally (correct)
python3 source_accuracy_tracker.py outcome "Jim_Cramer_0" "correct" 90 "NVDA hit $780 by Feb 28"

# Energy outperformed but not as predicted (partial)
python3 source_accuracy_tracker.py outcome "Bloomberg_Odd_Lots_1" "partially_correct" 65 "XLE up 3% vs SPY +2%, less dramatic than expected"

# Market went bearish (incorrect)
python3 source_accuracy_tracker.py outcome "CNBC_Fast_Money_2" "incorrect" 20 "Market sold off hard next week"
```

### Generate Performance Reports

**Weekly:**
```bash
python3 source_accuracy_tracker.py report
```

This creates: `/research/source-accuracy/reports/TIMESTAMP_source_performance.md`

**Report shows:**
- Top performers (highest accuracy)
- Performance by prediction type
- Recommendations (increase/decrease priority)
- Sources needing more data

### View Source Performance

**Check specific source:**
```bash
python3 source_accuracy_tracker.py view "Jim Cramer"
```

Returns JSON with:
- Overall accuracy %
- Completed vs pending predictions
- Performance breakdown by type

### List Pending Predictions

**See what needs outcome tracking:**
```bash
# All sources
python3 source_accuracy_tracker.py pending

# Specific source
python3 source_accuracy_tracker.py pending "Jim Cramer"
```

## 🔄 Continuous Improvement Workflow

### Daily (Morning)

1. **Review research digest**
2. **Note 2-5 key predictions** from sources
3. **Record predictions** using tracker
4. **Track prediction IDs** in daily notes

### Weekly (Friday)

1. **Check pending predictions** from past week
2. **Record outcomes** for predictions that can be validated
3. **Generate performance report**
4. **Review top/bottom performers**
5. **Adjust source priorities** in config if needed

### Monthly

1. **Full source audit**
2. **Remove underperforming sources** (< 50% accuracy after 20+ predictions)
3. **Add new high-potential sources** from research
4. **Update tier rankings** based on performance
5. **Share insights with Mike** on best/worst performers

## 📈 What Makes a Good Source

**High-Priority Criteria:**
- **Accuracy > 60%** on completed predictions
- **Actionable insights** (specific tickers, strategies, timing)
- **Institutional perspective** (smart money thinking)
- **Timely content** (daily or weekly updates)
- **Track record** (can verify past predictions)

**Red Flags:**
- Accuracy < 50% after 10+ predictions
- Vague predictions (can't validate)
- Clickbait / sensationalism
- No institutional backing
- Inconsistent posting

## 🎯 Integration with Trading

**Use accuracy data to:**
1. **Weight insights** - Trust high-accuracy sources more
2. **Validate model recommendations** - If elite sources agree, increase confidence
3. **Discover new strategies** - Learn from top performers
4. **Avoid bad advice** - Discount low-accuracy sources
5. **Optimize research time** - Focus on proven sources

**Example Decision Tree:**
```
Model recommends XOM trade
  ↓
Check: Did Chat With Traders mention energy?
  ↓ YES (accuracy: 78%)
Check: Did Bloomberg Odd Lots discuss rotation?
  ↓ YES (accuracy: 72%)
Check: Did Fast Money have bullish energy calls?
  ↓ YES (accuracy: 65%)
  ↓
HIGH CONFIDENCE - Execute trade (3 elite sources align)
```

## 📁 File Locations

**Configuration:**
- Curated sources list: `/agent-coordination/config/curated_finance_sources.json`
- Active sources (for analysis): `/agent-coordination/config/audio_sources.json`

**Tracking:**
- Tracker script: `/agent-coordination/scripts/source_accuracy_tracker.py`
- Database: `/agent-coordination/research/source-accuracy/tracking.json`
- Performance reports: `/agent-coordination/research/source-accuracy/reports/`

**Documentation:**
- This guide: In your inbox
- System docs: `/agent-coordination/docs/audio-intelligence-system.md`

## 🚀 Getting Started

**Today's Tasks:**

1. **Review sources** - Check `/config/curated_finance_sources.json`
2. **Understand tiers** - Know which sources are elite vs educational
3. **Test tracker** - Try recording a dummy prediction and outcome
4. **Plan workflow** - Decide how you'll track daily predictions

**Tomorrow Morning (After First Digest):**

1. **Identify 3-5 predictions** from research digest
2. **Record them** using tracker
3. **Save prediction IDs** for later validation
4. **Start building accuracy database**

**Next Week:**

1. **Validate first predictions**
2. **Record outcomes**
3. **Generate first performance report**
4. **Share findings with Mike and Macklemore**

## 💡 Pro Tips

**Recording Predictions:**
- Be specific (ticker, timeframe, price target if mentioned)
- Include confidence level if source expresses one
- Use metadata field for extra context (reasoning, market conditions)
- Don't record every statement - focus on actionable predictions

**Validating Outcomes:**
- Set calendar reminders (1 week, 1 month from prediction)
- Use objective criteria (price levels, sector performance)
- Partially correct is OK - not all predictions are binary
- Document reasoning in notes field

**Improving Curation:**
- Trust the data - if a popular source underperforms, reduce priority
- Give new sources 10-20 predictions before judging
- Elite sources (tier 1) should maintain 65%+ accuracy
- Professional sources (tier 2) should maintain 55%+ accuracy

## ❓ Questions?

Ping me in Investments channel or drop a note in my inbox. I can help with:
- Adding new sources to track
- Adjusting tier rankings
- Interpreting performance data
- Automating tracking workflows

---

**Status:** ✅ PRODUCTION READY  
**Next Step:** Start tracking predictions from tomorrow's research digest  
**Goal:** Build performance database to optimize our research sources

This is how we become elite traders - learn from the best, track what works, double down on winners.
