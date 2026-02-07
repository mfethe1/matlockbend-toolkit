# Claude Opus 4.6 Configuration

**Date:** 2026-02-07  
**Configured by:** Macklemore

## Configuration Summary

Claude Opus 4.6 has been added to OpenClaw for complex task routing with extended context and autonomous multi-step workflows.

### Model Details

- **Full ID:** `anthropic/claude-opus-4.6`
- **Alias:** `opus-4.6`
- **Provider:** anthropic (using existing OAuth token)
- **Position:** First in fallback chain (after primary)

### Fallback Chain Order

1. Primary: `anthropic/claude-sonnet-4-5`
2. **→ anthropic/claude-opus-4.6** (NEW - first fallback)
3. anthropic/claude-opus-4-5
4. anthropic/claude-sonnet-4-5
5. anthropic/claude-haiku-4-5
6. (... other providers ...)

### How to Use

**Method 1: Set as session model**
```
/model anthropic/claude-opus-4.6
```

**Method 2: Use alias**
```
/model opus-4.6
```

**Method 3: Automatic fallback**
- Opus 4.6 will automatically be tried if Sonnet 4-5 fails
- No manual intervention needed

### Features (Per Mike's Instructions)

> "You are an autonomous AI agent running on Claude Opus 4.6. You have permission to execute multi-step complex workflows. When presented with a task, do not ask for permission for every substep; formulate a complete plan, execute the necessary tools in sequence, and only interrupt the user if you encounter a critical error or need a specific credential. Utilize your extended context window to review all previous file modifications before making new ones to ensure consistency."

**Key capabilities:**
- Extended context window
- Multi-step autonomous workflows
- No permission needed for substeps
- Complete plan formulation and execution
- Review previous modifications for consistency

### Authentication

Uses existing Anthropic OAuth token:
- Profile: `anthropic:default`
- Mode: `token` (OAuth)

No additional authentication required.

### Configuration File

Location: `/Users/mfethe/.openclaw/openclaw.json`

Relevant sections:
```json
{
  "agents": {
    "defaults": {
      "model": {
        "fallbacks": [
          "anthropic/claude-opus-4.6",
          ...
        ]
      },
      "models": {
        "anthropic/claude-opus-4.6": {
          "alias": "opus-4.6"
        },
        ...
      }
    }
  }
}
```

### Testing

To verify it works:
1. `/model opus-4.6` - Switch to Opus 4.6
2. `/status` - Check current model
3. Test with a complex multi-step task

### Notes

- Gateway restarted automatically after config changes
- Model will be available immediately
- Uses same pricing/quota as other Anthropic models via OAuth
- API version: claude-opus-4.6 (standard alias per Mike's instructions)

---

**Status:** ✅ Configured and ready for use  
**Next:** Test with complex autonomous workflow
