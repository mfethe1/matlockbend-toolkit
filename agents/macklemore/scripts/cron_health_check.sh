#!/usr/bin/env bash
# Cron health check for OpenClaw jobs (file-based, non-interactive-safe)
set -euo pipefail

REPORT_FILE="agents/macklemore/cron_health_report.md"
CRON_FILE="$HOME/.openclaw/cron/jobs.json"
NOW=$(date '+%Y-%m-%d %H:%M')

echo "# Cron Health Check — $NOW" > "$REPORT_FILE"
echo "" >> "$REPORT_FILE"

if [ ! -f "$CRON_FILE" ]; then
  echo "⚠️ cron state file missing: $CRON_FILE" >> "$REPORT_FILE"
  cat "$REPORT_FILE"
  exit 0
fi

DELIVERY_BUDGET_THRESHOLD="${DELIVERY_BUDGET_THRESHOLD:-20}"
CHAT_NOT_FOUND_THRESHOLD="${CHAT_NOT_FOUND_THRESHOLD:-10}"
DELIVERY_BUDGET_WARN_THRESHOLD="${DELIVERY_BUDGET_WARN_THRESHOLD:-1}"
CHAT_NOT_FOUND_WARN_THRESHOLD="${CHAT_NOT_FOUND_WARN_THRESHOLD:-1}"
API_RATE_LIMIT_THRESHOLD="${API_RATE_LIMIT_THRESHOLD:-50}"
API_RATE_LIMIT_WARN_THRESHOLD="${API_RATE_LIMIT_WARN_THRESHOLD:-10}"
NODE_TIMEOUT_THRESHOLD="${NODE_TIMEOUT_THRESHOLD:-50}"
NODE_TIMEOUT_WARN_THRESHOLD="${NODE_TIMEOUT_WARN_THRESHOLD:-10}"
LOG_WINDOW_MINUTES="${LOG_WINDOW_MINUTES:-180}"

python3 - "$CRON_FILE" "$REPORT_FILE" "$DELIVERY_BUDGET_THRESHOLD" "$CHAT_NOT_FOUND_THRESHOLD" "$DELIVERY_BUDGET_WARN_THRESHOLD" "$CHAT_NOT_FOUND_WARN_THRESHOLD" "$API_RATE_LIMIT_THRESHOLD" "$API_RATE_LIMIT_WARN_THRESHOLD" "$NODE_TIMEOUT_THRESHOLD" "$NODE_TIMEOUT_WARN_THRESHOLD" "$LOG_WINDOW_MINUTES" <<'PY'
import json, re, sys, time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

cron_file, report = sys.argv[1], sys.argv[2]
delivery_budget_threshold = int(sys.argv[3])
chat_not_found_threshold = int(sys.argv[4])
delivery_budget_warn_threshold = int(sys.argv[5])
chat_not_found_warn_threshold = int(sys.argv[6])
api_rate_limit_threshold = int(sys.argv[7])
api_rate_limit_warn_threshold = int(sys.argv[8])
node_timeout_threshold = int(sys.argv[9])
node_timeout_warn_threshold = int(sys.argv[10])
log_window_minutes = int(sys.argv[11])
now = int(time.time() * 1000)
gateway_log = Path.home() / ".openclaw" / "logs" / "gateway.err.log"
node_log = Path.home() / ".openclaw" / "logs" / "node.err.log"
openclaw_ignore_path = Path("/opt/homebrew/lib/node_modules/openclaw/node_modules/ignore/index.js")

with open(cron_file) as f:
    data = json.load(f)
original_data = json.loads(json.dumps(data))

jobs = [j for j in data.get("jobs", []) if j.get("enabled", True)]
issues = []
model_issues = []
model_fixes = []
oauth_model_fixes = []
delivery_target_fixes = []
running = 0
model_pattern = re.compile(r"^[a-z0-9-]+/[A-Za-z0-9._-]+$")

MODEL_ALIASES = {
    "gpt-5.3-codex": "openai-codex/gpt-5.3-codex",
    "gpt-5-codex": "openai-codex/gpt-5-codex",
    "claude-opus-4-6": "anthropic/claude-opus-4-6",
    "claude-sonnet-4-6": "anthropic/claude-sonnet-4-6",
    "claude-sonnet-4-5": "anthropic/claude-sonnet-4-5",
    "gemini-2.5-pro": "google/gemini-2.5-pro",
}
DEFAULT_MODEL = "openai-codex/gpt-5.3-codex"
OAUTH_FAILOVER_PROVIDER = "openai-codex"
OAUTH_FAILOVER_THRESHOLD = 10
OAUTH_FAILOVER_MODEL = "anthropic/claude-sonnet-4-6"
API_RATE_LIMIT_FAILOVER_PROVIDER = "openai-codex"
API_RATE_LIMIT_FAILOVER_THRESHOLD = max(3, api_rate_limit_warn_threshold)
API_RATE_LIMIT_FAILOVER_MODEL = "anthropic/claude-sonnet-4-6"
KNOWN_GOOD_CHAT = "-1003259411852"
DELIVERY_TARGET_ALIASES = {
    "-5257540090": KNOWN_GOOD_CHAT,
    "-1005257540090": KNOWN_GOOD_CHAT,
    "@investments": KNOWN_GOOD_CHAT,
    "@heartbeat": "-5198788775",
}


def normalize_telegram_target(raw: str) -> str:
    t = (raw or "").strip()
    if t.startswith("telegram:"):
        t = t.split(":", 1)[1].strip()
    return DELIVERY_TARGET_ALIASES.get(t, t)


changed = False

for j in jobs:
    st = j.get("state", {}) or {}
    name = j.get("name", j.get("id", "unknown"))
    jid = j.get("id", "unknown")
    status = (st.get("lastStatus") or "unknown").lower()
    ce = int(st.get("consecutiveErrors") or 0)
    next_ms = st.get("nextRunAtMs")
    last_ms = st.get("lastRunAtMs")
    is_running = st.get("runningAtMs") is not None
    if is_running:
        running += 1

    stale = bool(next_ms and now > next_ms + 15 * 60 * 1000 and not is_running)
    # Treat single transient errors as warning noise; escalate only on repeat failures or stale error state.
    failed = ce >= 2 or ((status in ("error", "failed")) and stale)
    never_ran = last_ms is None and next_ms is None

    payload = j.get("payload", {}) or {}
    model = payload.get("model")
    if model and not model_pattern.match(str(model).strip()):
        bad = str(model).strip()
        fixed = MODEL_ALIASES.get(bad, DEFAULT_MODEL)
        payload["model"] = fixed
        j["payload"] = payload
        model_issues.append((jid, name, bad))
        model_fixes.append((jid, name, bad, fixed))
        changed = True

    delivery = j.get("delivery", {}) or {}
    if str(delivery.get("channel", "")).lower() == "telegram":
        to = str(delivery.get("to", "")).strip()
        fixed_to = normalize_telegram_target(to)
        if fixed_to != to:
            delivery["to"] = fixed_to
            j["delivery"] = delivery
            delivery_target_fixes.append((jid, name, to, fixed_to))
            changed = True

    if failed or stale or never_ran:
        issues.append((jid, name, status, ce, stale, never_ran))

persisted_changes = False

if changed:
    cron_path = Path(cron_file)
    backup_path = cron_path.with_suffix(cron_path.suffix + f".bak.{int(time.time())}")
    backup_path.write_text(json.dumps(original_data, indent=2))
    with open(cron_file, "w") as out_json:
        json.dump(data, out_json, indent=2)
    persisted_changes = True

# Light log-signal scan so cron can be green while platform errors are still visible.
mem_quota_hits = 0
oauth_token_refresh_fails = {}  # provider -> count
delivery_budget_hits = 0
api_rate_limit_hits = 0
api_rate_limit_unique_minutes = set()
node_gateway_timeout_hits = 0
node_module_missing_hits = 0
node_module_missing_recovered = False
llm_profile_failover_hits = 0
llm_failover_error_hits = 0
telegram_chat_not_found_hits = 0
legacy_chat_not_found_hits = 0
chat_not_found_targets = Counter()
delivery_budget_jobs = Counter()
delivery_budget_unique_runs = set()
delivery_budget_samples = []

chat_id_re = re.compile(r"chat_id=([^\)\s]+)")
input_re = re.compile(r'Input was: "([^"]+)"')
run_re = re.compile(r"run\s+([0-9a-f-]{36})")
ts_re = re.compile(r"^(\d{4}-\d{2}-\d{2}T[^\s]+)")
cutoff_s = time.time() - (log_window_minutes * 60)

def in_window(line: str) -> bool:
    m = ts_re.match(line)
    if not m:
        return True
    raw = m.group(1)
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return dt.timestamp() >= cutoff_s
    except Exception:
        return True

if gateway_log.exists():
    try:
        lines = gateway_log.read_text(errors="ignore").splitlines()[-4000:]
        for line in lines:
            if not in_window(line):
                continue
            low = line.lower()
            if "insufficient_quota" in low and "embeddings" in low:
                mem_quota_hits += 1
            if "oauth token refresh failed" in low or "token refresh failed" in low:
                # Extract provider name (e.g., "openai-codex")
                import re as _re
                m = _re.search(r"token refresh failed for ([a-z0-9-]+)", low)
                if not m:
                    # fallback: [provider] Token refresh failed
                    m = _re.search(r"\[([a-z0-9-]+)\]\s+token refresh failed", low)
                provider = m.group(1) if m else "unknown"
                oauth_token_refresh_fails[provider] = oauth_token_refresh_fails.get(provider, 0) + 1
            if "api rate limit reached" in low:
                api_rate_limit_hits += 1
                mts = ts_re.match(line)
                if mts:
                    api_rate_limit_unique_minutes.add(mts.group(1)[:16])
            if "profile" in low and "timed out" in low and "trying next account" in low:
                llm_profile_failover_hits += 1
            if "failovererror" in low and "llm request timed out" in low:
                llm_failover_error_hits += 1
            if "recovery time budget exceeded" in low:
                delivery_budget_hits += 1
                if len(delivery_budget_samples) < 3:
                    delivery_budget_samples.append(line.strip())
                mrun = run_re.search(line)
                if mrun:
                    run_id = mrun.group(1)
                    delivery_budget_jobs[run_id] += 1
                    delivery_budget_unique_runs.add(run_id)
                else:
                    # Fallback when run-id is absent in log format: keep unique signal without overcounting repeats.
                    delivery_budget_unique_runs.add("unknown-run")
            if "chat not found" in low:
                cid = chat_id_re.search(line)
                inp = input_re.search(line)
                raw_target = None
                if cid:
                    raw_target = cid.group(1)
                elif inp:
                    raw_target = inp.group(1)
                else:
                    for token in ["@heartbeat", "heartbeat"]:
                        if token in low:
                            raw_target = token
                            break

                normalized_target = normalize_telegram_target(raw_target or "")
                # Suppress stale-noise from known legacy aliases that are now auto-remapped.
                if raw_target and normalized_target != raw_target:
                    legacy_chat_not_found_hits += 1
                else:
                    telegram_chat_not_found_hits += 1
                    if raw_target:
                        chat_not_found_targets[raw_target] += 1
    except Exception:
        pass

if node_log.exists():
    try:
        lines = node_log.read_text(errors="ignore").splitlines()[-4000:]
        for line in lines:
            if not in_window(line):
                continue
            low = line.lower()
            if "node host gateway connect failed" in low and "etimedout" in low:
                node_gateway_timeout_hits += 1
            if "cannot find module" in low and "openclaw/node_modules/ignore/index.js" in low:
                node_module_missing_hits += 1
    except Exception:
        pass

platform_signal_issues = []
platform_signal_warnings = []
delivery_budget_unique_count = len(delivery_budget_unique_runs)
if delivery_budget_unique_count > delivery_budget_threshold:
    platform_signal_issues.append(
        f"delivery recovery budget exceeded across {delivery_budget_unique_count} runs (> {delivery_budget_threshold}); log lines={delivery_budget_hits}"
    )
elif delivery_budget_unique_count >= delivery_budget_warn_threshold:
    platform_signal_warnings.append(
        f"delivery recovery budget exceeded across {delivery_budget_unique_count} runs (warn >= {delivery_budget_warn_threshold}); log lines={delivery_budget_hits}"
    )
if telegram_chat_not_found_hits > chat_not_found_threshold:
    platform_signal_issues.append(
        f"telegram chat_not_found {telegram_chat_not_found_hits} times (> {chat_not_found_threshold})"
    )
elif telegram_chat_not_found_hits >= chat_not_found_warn_threshold:
    platform_signal_warnings.append(
        f"telegram chat_not_found {telegram_chat_not_found_hits} times (warn >= {chat_not_found_warn_threshold})"
    )
api_rate_limit_unique_min_count = len(api_rate_limit_unique_minutes)
if api_rate_limit_unique_min_count > api_rate_limit_threshold:
    platform_signal_issues.append(
        f"embedded API rate-limit sustained {api_rate_limit_unique_min_count} unique minutes (> {api_rate_limit_threshold}); total lines={api_rate_limit_hits}"
    )
elif api_rate_limit_unique_min_count >= api_rate_limit_warn_threshold:
    platform_signal_warnings.append(
        f"embedded API rate-limit sustained {api_rate_limit_unique_min_count} unique minutes (warn >= {api_rate_limit_warn_threshold}); total lines={api_rate_limit_hits}"
    )
if node_gateway_timeout_hits > node_timeout_threshold:
    platform_signal_issues.append(
        f"node host gateway ETIMEDOUT events {node_gateway_timeout_hits} (> {node_timeout_threshold})"
    )
elif node_gateway_timeout_hits >= node_timeout_warn_threshold:
    platform_signal_warnings.append(
        f"node host gateway ETIMEDOUT events {node_gateway_timeout_hits} (warn >= {node_timeout_warn_threshold})"
    )
if node_module_missing_hits > 0:
    node_module_missing_recovered = openclaw_ignore_path.exists()
    if node_module_missing_recovered:
        platform_signal_warnings.append(
            f"node module missing events {node_module_missing_hits} seen in logs, but ignore/index.js is present now"
        )
    else:
        platform_signal_issues.append(
            f"node module missing events {node_module_missing_hits} (openclaw/node_modules/ignore/index.js)"
        )

if llm_profile_failover_hits >= 3:
    platform_signal_issues.append(
        f"LLM profile failover {llm_profile_failover_hits}x in window (Anthropic accounts timing out; check API status)"
    )
elif llm_profile_failover_hits >= 1:
    platform_signal_warnings.append(
        f"LLM profile failover {llm_profile_failover_hits}x in window (warn: Anthropic account slowness)"
    )
if llm_failover_error_hits >= 2:
    platform_signal_issues.append(
        f"FailoverError (LLM request timed out) {llm_failover_error_hits}x in window"
    )

# Auto-remediate sustained embedded provider rate limits by switching affected cron jobs
# off the overloaded provider instead of only restarting the gateway.
if api_rate_limit_unique_min_count >= API_RATE_LIMIT_FAILOVER_THRESHOLD:
    for j in jobs:
        payload = j.get("payload", {}) or {}
        model = str(payload.get("model") or "").strip()
        if model.startswith(f"{API_RATE_LIMIT_FAILOVER_PROVIDER}/"):
            payload["model"] = API_RATE_LIMIT_FAILOVER_MODEL
            j["payload"] = payload
            oauth_model_fixes.append((
                j.get("id", "unknown"),
                j.get("name", j.get("id", "unknown")),
                model,
                API_RATE_LIMIT_FAILOVER_MODEL,
            ))
            changed = True

for provider, count in oauth_token_refresh_fails.items():
    if count >= 3:
        platform_signal_issues.append(
            f"OAuth token refresh FAILED for {provider} ({count}x in window) — re-auth required"
        )
    elif count >= 1:
        platform_signal_warnings.append(
            f"OAuth token refresh failed for {provider} ({count}x in window) — may need re-auth"
        )

# Auto-remediate repeated provider auth failures by switching affected cron jobs
# to a stable fallback model (prevents repeated fail loops during outages).
if oauth_token_refresh_fails.get(OAUTH_FAILOVER_PROVIDER, 0) >= OAUTH_FAILOVER_THRESHOLD:
    for j in jobs:
        payload = j.get("payload", {}) or {}
        model = str(payload.get("model") or "").strip()
        if model.startswith(f"{OAUTH_FAILOVER_PROVIDER}/"):
            payload["model"] = OAUTH_FAILOVER_MODEL
            j["payload"] = payload
            oauth_model_fixes.append((j.get("id", "unknown"), j.get("name", j.get("id", "unknown")), model, OAUTH_FAILOVER_MODEL))
            changed = True

if changed and not persisted_changes:
    cron_path = Path(cron_file)
    backup_path = cron_path.with_suffix(cron_path.suffix + f".bak.{int(time.time())}")
    backup_path.write_text(json.dumps(original_data, indent=2))
    with open(cron_file, "w") as out_json:
        json.dump(data, out_json, indent=2)
    persisted_changes = True

# Compute cron duration stats from lastDurationMs in job state
durations = []
for j in jobs:
    st = j.get("state", {}) or {}
    dur = st.get("lastDurationMs")
    if dur is not None and isinstance(dur, (int, float)) and dur >= 0:
        durations.append(int(dur))

if durations:
    durations_sorted = sorted(durations)
    avg_dur = int(sum(durations_sorted) / len(durations_sorted))
    p95_idx = int(len(durations_sorted) * 0.95)
    p95_dur = durations_sorted[min(p95_idx, len(durations_sorted) - 1)]
    slow_60s = [d for d in durations_sorted if d > 60000]
    slow_count = len(slow_60s)
    max_slow = max(slow_60s) if slow_60s else 0
else:
    avg_dur = None
    p95_dur = None
    slow_count = None
    max_slow = None

with open(report, "a") as out:
    out.write("## Summary\n")
    out.write("- parser_mode: jobs.json\n")
    out.write(f"- jobs_enabled: {len(jobs)}\n")
    out.write(f"- jobs_running_now: {running}\n")
    out.write(f"- jobs_with_issues: {len(issues)}\n")
    out.write(f"- jobs_with_invalid_model_refs: {len(model_issues)}\n")
    out.write(f"- model_autofixes_applied: {len(model_fixes)}\n")
    out.write(f"- oauth_failover_model_autofixes_applied: {len(oauth_model_fixes)}\n")
    out.write(f"- delivery_target_autofixes_applied: {len(delivery_target_fixes)}\n")
    out.write(f"- avg_last_duration_ms: {avg_dur if avg_dur is not None else 'null'}\n")
    out.write(f"- p95_last_duration_ms: {p95_dur if p95_dur is not None else 'null'}\n")
    out.write(f"- slow_jobs_over_60s: {slow_count if slow_count is not None else 'null'}\n")
    out.write(f"- max_slow_job_ms: {max_slow if max_slow is not None else 'null'}\n")

# Build slow job breakdown list (top 10 by duration, >60s)
slow_jobs_detail = []
for j in jobs:
    st = j.get("state", {}) or {}
    dur = st.get("lastDurationMs")
    if dur is not None and isinstance(dur, (int, float)) and dur > 60000:
        slow_jobs_detail.append((int(dur), j.get("name", j.get("id", "unknown"))))
slow_jobs_detail.sort(reverse=True)

with open(report, "a") as out:
    if slow_jobs_detail:
        out.write("## Slow Job Breakdown (>60s, top 10)\n")
        for dur_ms, name in slow_jobs_detail[:10]:
            out.write(f"- {dur_ms // 1000}s  {name}\n")
    out.write(f"- log_window_minutes: {log_window_minutes}\n")
    out.write(f"- gateway_embeddings_quota_errors(window): {mem_quota_hits}\n")
    out.write(f"- gateway_embedded_api_rate_limit(window): {api_rate_limit_hits}\n")
    out.write(f"- gateway_embedded_api_rate_limit_unique_minutes(window): {api_rate_limit_unique_min_count}\n")
    out.write(f"- node_gateway_etimedout(window): {node_gateway_timeout_hits}\n")
    out.write(f"- llm_profile_failover(window): {llm_profile_failover_hits}\n")
    out.write(f"- llm_failover_errors(window): {llm_failover_error_hits}\n")
    out.write(f"- node_module_missing_ignore(window): {node_module_missing_hits}\n")
    out.write(f"- node_module_missing_ignore_recovered_now: {str(node_module_missing_recovered).lower()}\n")
    out.write(f"- gateway_delivery_recovery_budget_exceeded(window_lines): {delivery_budget_hits}\n")
    out.write(f"- gateway_delivery_recovery_budget_exceeded(window_unique_runs): {delivery_budget_unique_count}\n")
    out.write(f"- gateway_telegram_chat_not_found(window): {telegram_chat_not_found_hits}\n")
    out.write(f"- gateway_telegram_chat_not_found_legacy_alias(window): {legacy_chat_not_found_hits}\n")
    out.write(f"- platform_signal_issues: {len(platform_signal_issues)}\n")
    out.write(f"- platform_signal_warnings: {len(platform_signal_warnings)}\n")

    if chat_not_found_targets:
        out.write("## Top chat_not_found targets\n")
        for target, count in chat_not_found_targets.most_common(5):
            out.write(f"- {target}: {count}\n")

    if delivery_budget_jobs:
        out.write("## Top delivery-budget-exceeded runs\n")
        for run_id, count in delivery_budget_jobs.most_common(5):
            out.write(f"- run {run_id}: {count}\n")
    elif delivery_budget_hits > 0:
        out.write("## Delivery-budget-exceeded samples (no run id in log line)\n")
        for sample in delivery_budget_samples:
            out.write(f"- {sample}\n")

    if issues:
        out.write("## Issues\n")
        for jid, name, status, ce, stale, never_ran in issues[:20]:
            out.write(f"- {jid} | {name} | status={status} | consecutiveErrors={ce} | stale={str(stale).lower()} | neverRan={str(never_ran).lower()}\n")
    elif platform_signal_issues:
        out.write("🛑 Cron jobs healthy, but platform signals show hard failures\n")
    elif platform_signal_warnings:
        out.write("🟡 Cron jobs healthy, but platform is degraded (warning-level signals)\n")
    else:
        out.write("✅ No cron failures/stale jobs detected\n")

    if platform_signal_issues:
        out.write("## Platform Signals Requiring Attention\n")
        for issue in platform_signal_issues:
            out.write(f"- ⚠️ {issue}\n")

    if platform_signal_warnings:
        out.write("## Platform Signals (Warnings)\n")
        for warning in platform_signal_warnings:
            out.write(f"- ⚠️ {warning}\n")

    if model_issues:
        out.write("## Invalid Model Refs\n")
        for jid, name, model in model_issues[:20]:
            out.write(f"- {jid} | {name} | model={model}\n")

    if model_fixes or oauth_model_fixes or delivery_target_fixes:
        out.write("## Auto-Fixes Applied\n")
        for jid, name, before, after in model_fixes[:20]:
            out.write(f"- model | {jid} | {name} | {before} -> {after}\n")
        for jid, name, before, after in oauth_model_fixes[:20]:
            out.write(f"- oauth-failover-model | {jid} | {name} | {before} -> {after}\n")
        for jid, name, before, after in delivery_target_fixes[:20]:
            out.write(f"- delivery.to | {jid} | {name} | {before} -> {after}\n")
PY

DELIVERY_REMEDIATION_STATE="agents/macklemore/.delivery_recovery_state"
DELIVERY_REMEDIATION_COOLDOWN_SEC="${DELIVERY_REMEDIATION_COOLDOWN_SEC:-3600}"
NODE_TIMEOUT_REMEDIATION_STATE="agents/macklemore/.node_timeout_recovery_state"
NODE_TIMEOUT_REMEDIATION_COOLDOWN_SEC="${NODE_TIMEOUT_REMEDIATION_COOLDOWN_SEC:-900}"
NODE_TIMEOUT_RESTART_THRESHOLD="${NODE_TIMEOUT_RESTART_THRESHOLD:-300}"

append_auto_remediation_header() {
  if ! grep -q '^## Auto-Remediation$' "$REPORT_FILE"; then
    {
      echo ""
      echo "## Auto-Remediation"
    } >> "$REPORT_FILE"
  fi
}

read_report_metric() {
  local key="$1"
  local value
  value=$(awk -F': ' -v k="$key" '$1=="- "k {print $2}' "$REPORT_FILE" | tail -n1)
  value="${value:-0}"
  if ! [[ "$value" =~ ^[0-9]+$ ]]; then
    value=0
  fi
  echo "$value"
}

maybe_restart_gateway() {
  local reason="$1"
  local state_file="$2"
  local cooldown_sec="$3"
  local signal_value="$4"

  local now_ts last_ts elapsed
  now_ts=$(date +%s)
  last_ts=0
  if [ -f "$state_file" ]; then
    last_ts=$(cat "$state_file" 2>/dev/null || echo 0)
  fi
  if ! [[ "$last_ts" =~ ^[0-9]+$ ]]; then
    last_ts=0
  fi
  elapsed=$((now_ts - last_ts))

  append_auto_remediation_header

  if [ "$elapsed" -lt "$cooldown_sec" ]; then
    echo "- ℹ️ Skipped gateway restart for ${reason} (cooldown active, ${elapsed}s elapsed < ${cooldown_sec}s, signal=${signal_value})" >> "$REPORT_FILE"
    return 0
  fi

  local restart_out
  if restart_out=$(openclaw gateway restart 2>&1); then
    echo "$now_ts" > "$state_file"
    echo "- ✅ Ran \`openclaw gateway restart\` for ${reason} (signal=${signal_value})" >> "$REPORT_FILE"
    echo "- Output: ${restart_out//$'\n'/ ; }" >> "$REPORT_FILE"
  else
    echo "- ⚠️ Auto-remediation failed: openclaw gateway restart for ${reason} (signal=${signal_value})" >> "$REPORT_FILE"
    echo "- Output: ${restart_out//$'\n'/ ; }" >> "$REPORT_FILE"
  fi
}

apply_delivery_recovery_remediation() {
  local unique_runs
  unique_runs=$(read_report_metric "gateway_delivery_recovery_budget_exceeded(window_unique_runs)")
  if [ "$unique_runs" -ge "$DELIVERY_BUDGET_WARN_THRESHOLD" ]; then
    maybe_restart_gateway "delivery recovery budget signal" "$DELIVERY_REMEDIATION_STATE" "$DELIVERY_REMEDIATION_COOLDOWN_SEC" "$unique_runs"
  fi
}

apply_node_timeout_remediation() {
  local timeout_hits
  timeout_hits=$(read_report_metric "node_gateway_etimedout(window)")
  if [ "$timeout_hits" -ge "$NODE_TIMEOUT_RESTART_THRESHOLD" ]; then
    maybe_restart_gateway "node gateway ETIMEDOUT spike" "$NODE_TIMEOUT_REMEDIATION_STATE" "$NODE_TIMEOUT_REMEDIATION_COOLDOWN_SEC" "$timeout_hits"
  fi
}

API_RATE_LIMIT_REMEDIATION_STATE="agents/macklemore/.api_rate_limit_recovery_state"
API_RATE_LIMIT_REMEDIATION_COOLDOWN_SEC="${API_RATE_LIMIT_REMEDIATION_COOLDOWN_SEC:-3600}"
API_RATE_LIMIT_RESTART_THRESHOLD="${API_RATE_LIMIT_RESTART_THRESHOLD:-15}"

apply_api_rate_limit_remediation() {
  local rate_limit_unique_minutes
  rate_limit_unique_minutes=$(read_report_metric "gateway_embedded_api_rate_limit_unique_minutes(window)")
  
  if [ "$rate_limit_unique_minutes" -ge "$API_RATE_LIMIT_RESTART_THRESHOLD" ]; then
    maybe_restart_gateway "embedded API rate-limit sustained" "$API_RATE_LIMIT_REMEDIATION_STATE" "$API_RATE_LIMIT_REMEDIATION_COOLDOWN_SEC" "$rate_limit_unique_minutes"
  fi
}

apply_delivery_recovery_remediation
apply_node_timeout_remediation
apply_api_rate_limit_remediation

echo "Cron health check complete. Report: $REPORT_FILE"
cat "$REPORT_FILE"
