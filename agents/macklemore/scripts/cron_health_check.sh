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

python3 - "$CRON_FILE" "$REPORT_FILE" <<'PY'
import json, re, sys, time
from collections import Counter
from pathlib import Path

cron_file, report = sys.argv[1], sys.argv[2]
now = int(time.time() * 1000)
gateway_log = Path.home() / ".openclaw" / "logs" / "gateway.err.log"

with open(cron_file) as f:
    data = json.load(f)
original_data = json.loads(json.dumps(data))

jobs = [j for j in data.get("jobs", []) if j.get("enabled", True)]
issues = []
model_issues = []
model_fixes = []
running = 0
model_pattern = re.compile(r"^[a-z0-9-]+/[A-Za-z0-9._-]+$")

MODEL_ALIASES = {
    "gpt-5.3-codex": "openai-codex/gpt-5.3-codex",
    "gpt-5-codex": "openai-codex/gpt-5-codex",
    "claude-opus-4-6": "anthropic/claude-opus-4-6",
    "claude-sonnet-4-5": "anthropic/claude-sonnet-4-5",
    "gemini-2.5-pro": "google/gemini-2.5-pro",
}
DEFAULT_MODEL = "openai-codex/gpt-5.3-codex"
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
    failed = ce > 0 or status in ("error", "failed")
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

    if failed or stale or never_ran:
        issues.append((jid, name, status, ce, stale, never_ran))

if changed:
    cron_path = Path(cron_file)
    backup_path = cron_path.with_suffix(cron_path.suffix + f".bak.{int(time.time())}")
    backup_path.write_text(json.dumps(original_data, indent=2))
    with open(cron_file, "w") as out_json:
        json.dump(data, out_json, indent=2)

# Light log-signal scan so cron can be green while platform errors are still visible.
mem_quota_hits = 0
delivery_budget_hits = 0
telegram_chat_not_found_hits = 0
chat_not_found_targets = Counter()
delivery_budget_jobs = Counter()

chat_id_re = re.compile(r"chat_id=([^\)\s]+)")
input_re = re.compile(r'Input was: "([^"]+)"')
run_re = re.compile(r"run\s+([0-9a-f-]{36})")

if gateway_log.exists():
    try:
        lines = gateway_log.read_text(errors="ignore").splitlines()[-2000:]
        for line in lines:
            low = line.lower()
            if "insufficient_quota" in low and "embeddings" in low:
                mem_quota_hits += 1
            if "recovery time budget exceeded" in low:
                delivery_budget_hits += 1
                mrun = run_re.search(line)
                if mrun:
                    delivery_budget_jobs[mrun.group(1)] += 1
            if "chat not found" in low:
                telegram_chat_not_found_hits += 1
                cid = chat_id_re.search(line)
                inp = input_re.search(line)
                if cid:
                    chat_not_found_targets[cid.group(1)] += 1
                elif inp:
                    chat_not_found_targets[inp.group(1)] += 1
                else:
                    # fallback for lines with @heartbeat but no chat_id token
                    for token in ["@heartbeat", "heartbeat"]:
                        if token in low:
                            chat_not_found_targets[token] += 1
                            break
    except Exception:
        pass

with open(report, "a") as out:
    out.write("## Summary\n")
    out.write("- parser_mode: jobs.json\n")
    out.write(f"- jobs_enabled: {len(jobs)}\n")
    out.write(f"- jobs_running_now: {running}\n")
    out.write(f"- jobs_with_issues: {len(issues)}\n")
    out.write(f"- jobs_with_invalid_model_refs: {len(model_issues)}\n")
    out.write(f"- model_autofixes_applied: {len(model_fixes)}\n")
    out.write(f"- gateway_embeddings_quota_errors(last2k): {mem_quota_hits}\n")
    out.write(f"- gateway_delivery_recovery_budget_exceeded(last2k): {delivery_budget_hits}\n")
    out.write(f"- gateway_telegram_chat_not_found(last2k): {telegram_chat_not_found_hits}\n")

    if chat_not_found_targets:
        out.write("## Top chat_not_found targets\n")
        for target, count in chat_not_found_targets.most_common(5):
            out.write(f"- {target}: {count}\n")

    if delivery_budget_jobs:
        out.write("## Top delivery-budget-exceeded runs\n")
        for run_id, count in delivery_budget_jobs.most_common(5):
            out.write(f"- run {run_id}: {count}\n")

    if issues:
        out.write("## Issues\n")
        for jid, name, status, ce, stale, never_ran in issues[:20]:
            out.write(f"- {jid} | {name} | status={status} | consecutiveErrors={ce} | stale={str(stale).lower()} | neverRan={str(never_ran).lower()}\n")
    else:
        out.write("✅ No cron failures/stale jobs detected\n")

    if model_issues:
        out.write("## Invalid Model Refs\n")
        for jid, name, model in model_issues[:20]:
            out.write(f"- {jid} | {name} | model={model}\n")

    if model_fixes:
        out.write("## Auto-Fixes Applied\n")
        for jid, name, before, after in model_fixes[:20]:
            out.write(f"- {jid} | {name} | {before} -> {after}\n")
PY

echo "Cron health check complete. Report: $REPORT_FILE"
cat "$REPORT_FILE"
