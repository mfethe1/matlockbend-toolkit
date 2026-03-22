# Security Audit S2 — MCP & Hooks — 2026-03-22
**Auditor:** Macklemore  
**Trigger:** AgenticEdge Weekly Digest item 3 (30 MCP CVEs in 60 days)

---

## Scope
- OpenClaw gateway MCP exposure
- Claude Code MCP marketplace plugins
- Active harness hooks effectiveness
- Safety drift / pre-execution firewall gaps

---

## FINDINGS

### MCP Servers — OpenClaw Gateway
**Status: CLEAN ✅**
- No `mcpServers` configured in `~/.openclaw/openclaw.json`
- No MCP plugin entries in gateway config
- OpenClaw exposes zero MCP attack surface at the gateway level

### MCP Servers — Claude Code Marketplace Plugins
**Status: REVIEW NEEDED ⚠️**

Installed marketplace plugins (`.mcp.json` files in `~/.claude/plugins/`):
| Plugin | Auth Type | Risk |
|--------|-----------|------|
| stripe | HTTP → https://mcp.stripe.com | **HIGH** — external cloud endpoint |
| supabase | Unknown | Medium |
| github | Unknown | Medium |
| playwright | Local stdio | Low |
| context7 | Unknown | Medium |
| linear | Unknown | Medium |
| greptile | Unknown | Medium |
| gitlab | Unknown | Medium |
| firebase | Unknown | Medium |
| serena | Unknown | Low |

**Critical:** Stripe plugin uses `type: "http"` pointing to `https://mcp.stripe.com`. If this activates with a project's Stripe keys, any agent using Claude Code could make Stripe API calls via MCP without explicit per-call approval.

**However:** These plugins are in `~/.claude/plugins/marketplaces/` and do NOT appear in `~/.claude/settings.json` as active `mcpServers`. They are installed but NOT ACTIVE unless explicitly wired to a project. Risk is **dormant but real**.

**Action required:** Audit which are actually wired in any `.claude` project config files.

### Claude Code Hooks — Harness Enforcement
**Status: SOLID ✅ with one gap**

All 5 hook types configured and scripts present:
- `PreToolUse`: optimized_pre_tool_hook.py + git_checkpoint_hook.py + pre-tool-gate.sh ✅
- `PostToolUse`: post-tool-verify.sh (tsc, pylint, shellcheck) ✅  
- `Stop`: anti-rationalization-stop.sh (blocks premature stops) ✅
- `UserPromptSubmit`: deps_planning_hook.py ✅
- `Notification`: precompact-context-saver.sh ✅

TTSR rules: 10 rules loaded, 5 are BLOCK severity (no-direct-main-push, no-mock-data-production, no-rm-rf, no-env-file-write, no-force-push) ✅

**Gap 1 — `skipDangerousModePermissionPrompt: true`**
This bypasses Claude Code's native permission confirmation dialog. Combined with the PreToolUse hooks, the hooks ARE the only gate. If a hook has a bug or silently fails (non-zero exit ignored), dangerous ops proceed unconfirmed. Recommend adding `"dangerouslySkipPermissions": false` or verifying hooks always exit with code 2 on block (not just stderr).

**Gap 2 — No MCP-specific pre-execution gate**
The pre-tool-gate.sh and optimized_pre_tool_hook.py block Bash/Write/Edit tool calls but do NOT check MCP tool invocations (pattern: `mcp__*`). The arXiv AEGIS firewall paper specifically flags this. If an MCP server were activated, its tool calls bypass our gates.

**Gap 3 — pre-tool-gate.sh protected path list is incomplete**
`.env` is not in the PROTECTED_PATHS list in pre-tool-gate.sh (it IS in TTSR rules and optimized_pre_tool_hook.py, so partial coverage exists — but the bash gate would miss it).

---

## FIXES REQUIRED

### P0 — Verify no Claude Code project has active MCP wiring
```bash
find ~/.claude/projects -name "*.json" 2>/dev/null | xargs grep -l 'mcpServers' 2>/dev/null
```
If any found: audit what's wired and whether auth is properly scoped.

### P1 — Add MCP tool gate to pre-tool-gate.sh
```bash
# Block MCP tool calls unless explicitly allowlisted
if [[ "$TOOL_NAME" == mcp__* ]]; then
    ALLOWED_MCP=("mcp__playwright__navigate" "mcp__playwright__screenshot")
    for allowed in "${ALLOWED_MCP[@]}"; do
        [[ "$TOOL_NAME" == "$allowed" ]] && exit 0
    done
    echo "BLOCKED: MCP tool call $TOOL_NAME not in allowlist" >&2
    exit 2
fi
```

### P2 — Add `.env` to pre-tool-gate.sh PROTECTED_PATHS
Current list misses `.env`. Add it for defense-in-depth.

### P2 — Consider reverting `skipDangerousModePermissionPrompt`
This is a tradeoff between autonomy and safety. Currently the hooks are the only gate. They look solid but are not battle-tested against adversarial framing (the 88% attack success rate in the research applies here).

---

## VERDICT
**Exposure is LOW but not zero.** No active MCP servers present. Hooks are well-built. Main risks are: dormant marketplace plugins that could be activated, and no MCP-specific gate if one ever does get wired.

**Estimated remediation time:** 30 minutes (P0 check + P1 gate addition)
