#!/usr/bin/env bash
# rollout_model_policy.sh — inject the canonical Model Policy block into project
# CLAUDE.md / AGENTS.md (local + fleet) in ONE idempotent pass.
#
# USAGE (after Michael approves — protected-file writes require his consent):
#   bash scripts/rollout_model_policy.sh                          # local canonical projects
#   FLEET_HOSTS="rosie winnie airy" bash scripts/rollout_model_policy.sh   # + fleet hosts
#
# Idempotent: files already carrying the marker are skipped. Logs to scripts/rollout.log.
# Block source of truth: docs/model-policy-block.md  (generated SSOT: docs/MODEL_CATALOG.md)
set -uo pipefail

MARKER="MODEL_POLICY_V1"
SELF_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BLOCK="$SELF_DIR/../docs/model-policy-block.md"
LOG="$SELF_DIR/rollout.log"
: > "$LOG"

[ -f "$BLOCK" ] || { echo "ERROR: $BLOCK missing — run model_latest.py --write first"; exit 1; }

# ---- inject one file: insert marker+block after the first '# ' title (or prepend) ----
inject() {
  local f="$1"
  [ -f "$f" ] || { echo "  (missing) $f"; return; }
  if grep -q "$MARKER" "$f"; then echo "  (already has policy) $f"; return; fi
  python3 - "$f" "$BLOCK" "$MARKER" <<'PY'
import os, sys
path, block_path, marker = sys.argv[1], sys.argv[2], sys.argv[3]
with open(block_path) as b: block = b.read().rstrip("\n")
with open(path) as fh: text = fh.read()
if marker in text:
    sys.exit(0)
text = text.lstrip("\n")
head = ""
if text.startswith("#"):
    nl = text.find("\n")
    head = text[:nl] + "\n" if nl != -1 else text + "\n"
    text = text[nl+1:].lstrip("\n") if nl != -1 else ""
out = f"{head}\n<!-- {marker} -->\n\n{block}\n\n{text}"
tmp = path + ".tmp"
with open(tmp, "w") as fh: fh.write(out)
os.replace(tmp, path)
PY
  echo "  + injected -> $f"; echo "$f" >> "$LOG"
}

# canonical local targets (paths with authoritative CLAUDE.md/AGENTS.md)
LOCAL_TARGETS=(
  "/Users/mfethe/Projects/buildbid/CLAUDE.md"
  "/Users/mfethe/openclaw-shared/workspace/buildbid/CLAUDE.md"
  "/Users/mfethe/protelynx/AGENTS.md"
  "/Users/mfethe/Projects/protelynx/AGENTS.md"
)

echo "== Local project injection (marker $MARKER) =="
for f in "${LOCAL_TARGETS[@]}"; do inject "$f"; done

# ---- fleet hosts (best-effort; construct-pro + project copies live here) ----
FLEET_HOSTS="${FLEET_HOSTS:-}"
if [ -n "$FLEET_HOSTS" ]; then
  echo "== Fleet injection (${FLEET_HOSTS}) =="
  # stage the block once for scp
  scr="$(mktemp -d)"
  cp "$BLOCK" "$scr/block.md"
  for H in $FLEET_HOSTS; do
    echo "--- $H ---"
    scp -q -o BatchMode=yes -o ConnectTimeout=8 "$scr/block.md" "$H:/tmp/block.md" 2>/dev/null \
      || { echo "  (scp failed — skipping $H)"; continue; }
    ssh -o BatchMode=yes -o ConnectTimeout=8 "$H" "MARKER='$MARKER' bash -s" <<'EOF2'
set -u
block=/tmp/block.md
find "$HOME" -maxdepth 4 \( -iname 'CLAUDE.md' -o -iname 'AGENTS.md' \) \
  -not -path '*/node_modules/*' -not -path '*/.git/*' 2>/dev/null \
  | grep -Ei 'buildbid|bidcraft|construct|protelynx|construction-bid' \
  | while IFS= read -r f; do
      [ -f "$f" ] || continue
      grep -q "$MARKER" "$f" && { echo "  (already) $f"; continue; }
      python3 - "$f" "$block" "$MARKER" <<'PY'
import os, sys
path, block_path, marker = sys.argv[1], sys.argv[2], sys.argv[3]
with open(block_path) as b: block=b.read().rstrip("\n")
with open(path) as fh: text=fh.read()
if marker in text: sys.exit(0)
text=text.lstrip("\n"); head=""
if text.startswith("#"):
    nl=text.find("\n"); head=text[:nl]+"\n" if nl!=-1 else text+"\n"
    text=text[nl+1:].lstrip("\n") if nl!=-1 else ""
out=f"{head}\n<!-- {marker} -->\n\n{block}\n\n{text}"
t=path+".tmp"; open(t,"w").write(out); os.replace(t,path)
PY
      echo "  + injected -> $f"
    done
rm -f /tmp/block.md
EOF2
  done
  rm -rf "$scr"
fi

echo "== done. Affected files logged in $LOG =="