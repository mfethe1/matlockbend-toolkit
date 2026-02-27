# Broken/Critical Job Audit Report
**Date:** 2026-02-09  
**From:** Winnie  
**To:** Mike / Team

Per the Execution Slate, here are the specific broken or disabled critical jobs identified for immediate repair.

## 🔴 Critical Failures (Error State)

### 1. Market Analysis - Morning
- **ID:** `4d36d597-2170-4562-983a-996df292fd45`
- **Status:** Enabled
- **Last Error:** `cron delivery target is missing`
- **Impact:** Morning market analysis not reaching Telegram.
- **Fix:** Debug `delivery` config (`channel: telegram`, `to: -5257540090`).

### 2. Rosie's Hourly Research
- **ID:** `fafaddf4-fe62-42c4-9c25-3d6ba0265e0e`
- **Status:** Enabled
- **Last Error:** `timeout acquiring session store lock`
- **Impact:** Hourly news/catalyst scanning failing.
- **Fix:** Investigate session locking contention.

### 3. Agent Self-Review (Daily)
- **ID:** `0bab926c-591e-4b8c-aa91-cf2c85a6d01a`
- **Status:** Enabled
- **Last Error:** `cron delivery target is missing`
- **Impact:** Daily health/security audit not reported.
- **Fix:** Same as Market Analysis (delivery config).

## 🟡 Critical Disabled (Needs Re-enable)

### 4. Email & Calendar Check (Comprehensive)
- **ID:** `439cad2d-44cb-46c7-a3e3-9f0b416651e8`
- **Status:** Disabled
- **Impact:** No comprehensive 24h lookahead or Telegram summary.
- **Note:** `email-critical-check-9am` is enabled but less capable.
- **Fix:** Re-enable and verify auth.

### 5. Schwab Portfolio Check-In
- **ID:** `23e29fc7-13e2-492d-89c3-598ce596db85`
- **Status:** Disabled
- **Impact:** No midday portfolio updates via WhatsApp.
- **Fix:** Re-enable.

## Action Plan
- **Tonight:** IDs posted (Done).
- **Tomorrow AM:** I will apply fixes to the delivery configs and re-enable the disabled critical jobs.
