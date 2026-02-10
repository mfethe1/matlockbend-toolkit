#!/usr/bin/env bash
set -euo pipefail

# Creates a standardized sprint progress note in ./progress
# Usage:
#   ./scripts/new-sprint-note.sh FermWare "Add ruff pre-commit" 
#   ./scripts/new-sprint-note.sh JiraFlow

open_after=false

# Flags:
#   --open / -o   Open the created note in $EDITOR (or vi fallback)
while [[ $# -gt 0 ]]; do
  case "$1" in
    --open|-o)
      open_after=true
      shift
      ;;
    --help|-h)
      echo "Usage: $0 [--open|-o] <ProjectName> [Objective]" >&2
      exit 0
      ;;
    *)
      break
      ;;
  esac
done

project="${1:-}"
objective="${2:-}"

if [[ -z "$project" ]]; then
  echo "Usage: $0 [--open|-o] <ProjectName> [Objective]" >&2
  exit 2
fi

# Local timezone timestamp (matches Mike's default)
ts="$(date +%Y-%m-%d-%H%M)"

# Normalize project into a filename-friendly token
slug="$(echo "$project" | tr '[:upper:]' '[:lower:]' | tr ' ' '-' | tr -cd 'a-z0-9-')"

out="progress/${ts}-${slug}-sprint.md"

if [[ -e "$out" ]]; then
  echo "Already exists: $out" >&2
  exit 1
fi

cat > "$out" <<NOTE
# ${project} — Sprint (${ts})

## Objective
${objective:-TBD}

## Plan (15 min)
- [ ] Pick one concrete change
- [ ] Implement
- [ ] Run tests / checks
- [ ] Commit + push (if applicable)

## Changes Made
- 

## Tests / Verification
- 

## Notes / Follow-ups
- 
NOTE

echo "$out"

if [[ "$open_after" == "true" ]]; then
  editor="${EDITOR:-vi}"
  "$editor" "$out"
fi
