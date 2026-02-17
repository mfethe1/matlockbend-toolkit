# Model Rotation & Usage Strategy (2026-02-16)

**Authorized by:** Michael Fethe
**Goal:** Maximize intelligence for "Overseer" planning while using fast/efficient models for execution, with aggressive fallbacks to prevent rate limits.

## 🧠 Tier 1: Overseer Models (Main Agent Brain)
**Role:** Planning, Architecture, Complex Reasoning, Final Review.
**Rotation Strategy:** Rotate *between* these to avoid rate limits. If one errors/limits, try next.

1.  `anthropic/claude-opus-4-6` (Primary High-IQ)
2.  `google-antigravity/gemini-3-pro-high` (Primary High-IQ Alt)
3.  `anthropic/claude-sonnet-4-5` (Speed/Reasoning Balance)
4.  `gpt-5.3-codex` (Fallback)

**Rotation Schedule (6-hour slots, EST):**
*   **Slot A (00-06):** Macklemore=Opus, Winnie=Gemini, Rosie=Sonnet, Lenny=Codex
*   **Slot B (06-12):** Macklemore=Codex, Winnie=Opus, Rosie=Gemini, Lenny=Sonnet
*   **Slot C (12-18):** Macklemore=Sonnet, Winnie=Codex, Rosie=Opus, Lenny=Gemini
*   **Slot D (18-00):** Macklemore=Gemini, Winnie=Sonnet, Rosie=Codex, Lenny=Opus

---

## ⚡ Tier 2: Sub-Agents / Executors
**Role:** Coding, Testing, Data Fetching, Draft Writing.
**Usage:** Use these for `sessions_spawn`, `agent-browser`, or bulk tasks.

1.  **Primary:** `gpt-5.3-codex-spark` (Fastest, cheapest)
2.  **Secondary:** `gpt-5.3-codex` (Better coding, slightly slower)
3.  **Fallback:** `anthropic/claude-opus-4-6` (Only for stuck/hard problems)

## 🔄 Fallback Logic (Global)
If **ANY** model returns a 429 (Rate Limit) or 5xx error:
1.  Log the error.
2.  Immediately retry with the **next model** in the tier list.
3.  Do not wait. Switch and execute.

## Implementation Note
Agents should specify `model` parameters in their tool calls (e.g., `sessions_spawn`, `web_search` analysis) based on this tier list.
