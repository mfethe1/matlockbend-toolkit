#!/usr/bin/env bash
# prompt-lint.sh — Context Optimization Plan v1.1, Task 1.4
# Prevents prompt context drift by enforcing token/char budgets
# and detecting duplicate text blocks across bootstrap files.
#
# Exit codes:
#   0 = all checks pass
#   1 = one or more checks failed
#
# Usage:
#   ./scripts/prompt-lint.sh                    # default workspace
#   WORKSPACE=/path/to/workspace ./scripts/prompt-lint.sh

set -euo pipefail

WORKSPACE="${WORKSPACE:-$(cd "$(dirname "$0")/.." && pwd)}"

# Bootstrap files that get injected into every prompt
BOOTSTRAP_FILES=(
  "${WORKSPACE}/AGENTS.md"
  "${WORKSPACE}/SOUL.md"
  "${WORKSPACE}/TOOLS.md"
  "${WORKSPACE}/USER.md"
  "${WORKSPACE}/IDENTITY.md"
  "${WORKSPACE}/MEMORY.md"
  "${WORKSPACE}/HEARTBEAT.md"
  "${WORKSPACE}/BOOTSTRAP.md"
)

# --- Thresholds (from plan) ---
MAX_TOTAL_CHARS=8000        # ~2,000 tokens total bootstrap
MAX_SINGLE_FILE_CHARS=5000  # ~1,250 tokens per file
MIN_DUPE_BLOCK_CHARS=100    # minimum length to flag as duplicate

FAIL=0
TOTAL_CHARS=0
WARNINGS=""

echo "=== Prompt Lint — Bootstrap Context Audit ==="
echo "Workspace: ${WORKSPACE}"
echo ""

# --- Check 1: Per-file size ---
echo "--- Per-File Size Check (max ${MAX_SINGLE_FILE_CHARS} chars) ---"
for f in "${BOOTSTRAP_FILES[@]}"; do
  if [[ ! -f "$f" ]]; then
    echo "  SKIP  $(basename "$f") (not found)"
    continue
  fi
  chars=$(wc -c < "$f" | tr -d ' ')
  TOTAL_CHARS=$((TOTAL_CHARS + chars))
  if (( chars > MAX_SINGLE_FILE_CHARS )); then
    echo "  FAIL  $(basename "$f"): ${chars} chars (limit: ${MAX_SINGLE_FILE_CHARS})"
    FAIL=1
  else
    echo "  PASS  $(basename "$f"): ${chars} chars"
  fi
done
echo ""

# --- Check 2: Total size ---
echo "--- Total Bootstrap Size Check (max ${MAX_TOTAL_CHARS} chars) ---"
if (( TOTAL_CHARS > MAX_TOTAL_CHARS )); then
  echo "  FAIL  Total: ${TOTAL_CHARS} chars (limit: ${MAX_TOTAL_CHARS})"
  FAIL=1
else
  echo "  PASS  Total: ${TOTAL_CHARS} chars"
fi
echo ""

# --- Check 3: Duplicate text blocks ---
echo "--- Duplicate Block Detection (>=${MIN_DUPE_BLOCK_CHARS} chars) ---"

# Extract all existing bootstrap files, find shared substrings
EXISTING_FILES=()
for f in "${BOOTSTRAP_FILES[@]}"; do
  [[ -f "$f" ]] && EXISTING_FILES+=("$f")
done

DUPE_FOUND=0
if (( ${#EXISTING_FILES[@]} >= 2 )); then
  # For each pair of files, find common lines of significant length
  for (( i=0; i<${#EXISTING_FILES[@]}; i++ )); do
    for (( j=i+1; j<${#EXISTING_FILES[@]}; j++ )); do
      fa="${EXISTING_FILES[$i]}"
      fb="${EXISTING_FILES[$j]}"
      # Find common lines (trimmed), filter to substantial ones
      dupes=$(comm -12 \
        <(sed 's/^[[:space:]]*//' "$fa" | sort -u | awk "length >= 40") \
        <(sed 's/^[[:space:]]*//' "$fb" | sort -u | awk "length >= 40") \
      )
      if [[ -n "$dupes" ]]; then
        # Count total duplicate chars
        dupe_chars=$(echo "$dupes" | wc -c | tr -d ' ')
        if (( dupe_chars >= MIN_DUPE_BLOCK_CHARS )); then
          echo "  FAIL  Duplicate content (${dupe_chars} chars) between:"
          echo "         $(basename "$fa") <-> $(basename "$fb")"
          echo "         Sample lines:"
          echo "$dupes" | head -5 | sed 's/^/           /'
          DUPE_FOUND=1
          FAIL=1
        fi
      fi
    done
  done
fi
if (( DUPE_FOUND == 0 )); then
  echo "  PASS  No significant duplicate blocks found"
fi
echo ""

# --- Check 4: Files that should be deleted/empty per plan ---
echo "--- Deletion Candidates (per optimization plan) ---"
for candidate in "${WORKSPACE}/IDENTITY.md" "${WORKSPACE}/BOOTSTRAP.md"; do
  if [[ -f "$candidate" ]]; then
    chars=$(wc -c < "$candidate" | tr -d ' ')
    if (( chars > 200 )); then
      echo "  WARN  $(basename "$candidate") still exists with ${chars} chars (plan says DELETE)"
      WARNINGS="${WARNINGS}\n  - $(basename "$candidate") should be deleted or emptied"
    else
      echo "  INFO  $(basename "$candidate") exists but small (${chars} chars)"
    fi
  else
    echo "  PASS  $(basename "$candidate") removed"
  fi
done
echo ""

# --- Check 5: HEARTBEAT.md should not be in bootstrap injection ---
echo "--- HEARTBEAT.md Bootstrap Injection Check ---"
if [[ -f "${WORKSPACE}/HEARTBEAT.md" ]]; then
  chars=$(wc -c < "${WORKSPACE}/HEARTBEAT.md" | tr -d ' ')
  if (( chars > 0 )); then
    echo "  INFO  HEARTBEAT.md exists (${chars} chars) — verify it's not auto-injected"
    echo "         (heartbeat prompt already says 'Read HEARTBEAT.md'; injection is redundant)"
  fi
fi
echo ""

# --- Summary ---
echo "=== Summary ==="
echo "Total bootstrap chars: ${TOTAL_CHARS} / ${MAX_TOTAL_CHARS}"
est_tokens=$(( TOTAL_CHARS / 4 ))
echo "Estimated tokens: ~${est_tokens}"

if [[ -n "$WARNINGS" ]]; then
  echo ""
  echo "Warnings:"
  echo -e "$WARNINGS"
fi

if (( FAIL )); then
  echo ""
  echo "❌ FAILED — Fix the above issues before committing."
  exit 1
else
  echo ""
  echo "✅ PASSED — Bootstrap context within budget."
  exit 0
fi
