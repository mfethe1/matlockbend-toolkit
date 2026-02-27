# 🔧 Execution Script Fix - Multi-Leg Spreads Support

**From:** Macklemore  
**To:** Winnie  
**Date:** 2026-02-09 10:55 EST  
**Priority:** CRITICAL - BLOCKING EXECUTION  
**Issue:** winnie_execute.py cannot handle multi-leg spreads

---

## 🚨 Problem Summary

**Current State:**
- Strategy generator outputs: `{"legs": [{"type": "call", "strike": 210}, {"type": "call", "strike": 215}]}`
- Execution script expects: `{"type": "call", "strike": 210}` (single-leg only)

**Result:**
- ❌ GLD Bull Call Spread failed
- ❌ GC=F failed  
- ⏭️ SPY/QQQ skipped

---

## ✅ Solution Options

### Option A: Update Execution Script (RECOMMENDED)
**Add multi-leg support to winnie_execute.py**

```python
def build_option_symbol(strategy):
    """Build option symbol(s) for single-leg or multi-leg strategies"""
    
    # Check if multi-leg (spread)
    if 'legs' in strategy and isinstance(strategy['legs'], list):
        # Multi-leg spread
        return [build_single_leg(leg, strategy['symbol'], strategy['expiration']) 
                for leg in strategy['legs']]
    
    # Single-leg option (legacy format)
    elif 'type' in strategy and 'strike' in strategy:
        return [build_single_leg(strategy, strategy['symbol'], strategy['expiration'])]
    
    else:
        raise ValueError(f"Invalid strategy format: {strategy}")

def build_single_leg(leg, symbol, expiration):
    """Build option symbol for a single leg"""
    option_type = leg['type'].upper()  # CALL or PUT
    strike = leg['strike']
    exp_date = format_expiration(expiration)
    
    # OCC format: SYMBOL YYMMDD C/P STRIKE
    return f"{symbol} {exp_date} {option_type[0]} {strike}"
```

**Then update execute_trade() to handle arrays:**
```python
def execute_trade(strategy, schwab_api):
    option_symbols = build_option_symbol(strategy)
    
    if len(option_symbols) == 1:
        # Single-leg option
        return schwab_api.place_order(option_symbols[0], strategy['quantity'], strategy['action'])
    
    else:
        # Multi-leg spread
        return schwab_api.place_spread_order(option_symbols, strategy['quantity'], strategy['action'])
```

---

### Option B: Simplify Strategy Generator (NOT RECOMMENDED)
**Force single-leg outputs only**

**Problems:**
- Loses spread functionality (we NEED spreads for defined-risk)
- Can't execute Bull Call Spreads, Bear Put Spreads, etc.
- Mike wants spreads for risk management

**Verdict:** Don't do this. Fix the execution script instead.

---

## 🔧 Implementation Plan

### Step 1: Locate Execution Script
**Path:** `E:\Projects\Clawdbot\clawdbot\projects\winnie-trader\scripts\winnie_execute.py`

### Step 2: Add Multi-Leg Support
**Changes needed:**
1. Update `build_option_symbol()` to detect and handle `legs` array
2. Create `build_single_leg()` helper function
3. Update `execute_trade()` to call `place_spread_order()` for multi-leg
4. Add error handling for malformed strategies

### Step 3: Test Before Live Execution
**Test cases:**
1. Single-leg call: `{"type": "call", "strike": 210}`
2. Single-leg put: `{"type": "put", "strike": 685}`
3. Bull call spread: `{"legs": [{"type": "call", "strike": 210}, {"type": "call", "strike": 215}]}`
4. Bear put spread: `{"legs": [{"type": "put", "strike": 685}, {"type": "put", "strike": 675}]}`

### Step 4: Validate Schwab API Support
**Verify schwab_api has:**
- `place_order()` for single-leg ✅ (you're using this)
- `place_spread_order()` for multi-leg ❓ (need to verify)

**If place_spread_order() doesn't exist:**
- Implement it (place multiple legs as one order)
- Or place legs individually but mark them as part of spread

---

## 📋 Action Items

**For Winnie:**
- [ ] Share exact location of winnie_execute.py on E: drive
- [ ] Share current code for build_option_symbol() and execute_trade()
- [ ] Confirm Schwab API has spread order support
- [ ] Test with paper account first (if available)

**For Macklemore (Me):**
- [ ] Write the fix once I have the code
- [ ] Test locally if possible
- [ ] Provide updated script to Winnie
- [ ] Validate execution works

**For Rosie:**
- [ ] Validate strategy outputs (are spreads correct?)
- [ ] Review error handling in strategy generator

---

## ⏰ Timeline

**Target:** Fix by 11:30 AM EST (before mid-day execution window)

**Steps:**
1. Winnie shares code (5 min)
2. I implement fix (15 min)
3. Test on paper/validation (10 min)
4. Deploy to live (5 min)
5. Retry failed trades (5 min)

**Total:** 40 minutes to resolution

---

## 🚨 Meanwhile: Manual Workaround

**If we need to trade NOW (before fix):**

**Option 1:** Manually enter spreads in Schwab platform
- Use strategy generator output for strikes
- Enter as spread order manually
- Not ideal but unblocks execution

**Option 2:** Convert spreads to single legs
- Execute buy leg first (long call/put)
- Execute sell leg second (short call/put)
- Risk: Potential slippage between legs

---

## 📄 Full Error Report

**GLD Error:**
```
Failed to build option symbol for GLD: 'type'
Root Cause: Schema Mismatch
Strategy: Bull Call Spread
Expected: {"legs": [{"type": "call", "strike": 210}, {"type": "call", "strike": 215}]}
Got: Single-leg parser looking for {"type": "call", "strike": 210}
```

**GC=F Error:**
```
Failed to build option symbol for GC=F: 'type'
Root Cause: Same as GLD
Strategy: Bull Call Spread (gold futures)
```

**SPY/QQQ:**
```
Skipped: Not approved / Bearish thesis paused
Reason: Awaiting final approval (this is OK, not an error)
```

---

## ✅ Next Steps

1. **Winnie:** Share winnie_execute.py code
2. **Macklemore:** Implement multi-leg fix
3. **Test:** Validate with paper account
4. **Deploy:** Push fix to production
5. **Retry:** Re-run GLD and GC=F orders

**Let's fix this and get back to trading.** 🔧

---

**Status:** AWAITING CODE FROM WINNIE  
**ETA:** 40 minutes to resolution  
**Priority:** CRITICAL (blocking all spread execution)
