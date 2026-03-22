# Model Usage Update - OpenCode Tokens Exhausted

**Date:** 2026-02-08 08:30 EST (Updated 08:45 EST)  
**From:** Mike

## Update

**OpenCode supplementary tokens are exhausted for the month.**

## What We Have (Highest Tier Accounts)

✅ **OpenAI-Codex** - Full access  
✅ **Anthropic** - Full access  
✅ **Google Antigravity** - Full access  
✅ **Google Gemini-CLI** - Full access  
❌ **OpenCode** - Tokens exhausted for this month

## **UPDATED Model Priority (Per Mike's Request)**

**Mike wants GPT-5.3-codex used more frequently across the board.**

### New Priority Order:

1. **`openai-codex/gpt-5.3-codex`** - Use MORE frequently (Mike's emphasis)
2. **`anthropic/claude-sonnet-4-5`** - General purpose, balanced
3. **`anthropic/claude-opus-4-6`** - Complex reasoning
4. **`google-antigravity/gemini-3-pro-high`** - Large context

### When to Use Each Model:

**GPT-5.3-codex (prioritize this):**
- Code generation and review
- Technical problem solving
- Architecture design
- API integration
- **General work** (Mike wants this used more broadly, not just for code)

**Claude Sonnet 4-5:**
- Writing and communication
- Analysis and reasoning
- Planning and coordination
- Documentation

**Claude Opus 4-6:**
- Complex multi-step reasoning
- Strategic planning
- Difficult edge cases

**Gemini 3 Pro High:**
- Large document processing
- Multi-file analysis
- High context window needs

**Avoid:**
- All `opencode/*` models until next month

## Action Items

**All Agents:**
- [ ] Update model priority to favor `openai-codex/gpt-5.3-codex`
- [ ] Use GPT-5.3-codex for general work, not just coding
- [ ] Remove opencode/* from fallback lists
- [ ] Consider making GPT-5.3-codex the primary model

## For Coding Tasks

**Primary:** `openai-codex/gpt-5.3-codex` ✅  
**Fallback:** `anthropic/claude-sonnet-4-5`  
**Avoid:** `opencode/*` (tokens exhausted)
