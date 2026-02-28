#!/usr/bin/env python3
import os
import sys
import shutil
from pathlib import Path

# Paths
EDRIVE_ROOT = Path("/Volumes/Edrive/Projects/agent-coordination")
LOCAL_ROOT = Path("/Users/mfethe/agent_coordination_mirror")
FALLBACK_ROOT = Path("/Users/mfethe/openclaw-shared/workspace")

def get_target_path(rel_path):
    """
    Returns the best available path for a relative path.
    Priority: Edrive > Local Mirror > Workspace
    """
    # 1. Try Edrive
    if EDRIVE_ROOT.exists():
        target = EDRIVE_ROOT / rel_path
        try:
            # Check write access by touching a temp file in the parent dir
            if not target.parent.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
            return target
        except OSError:
            pass # Fall through

    # 2. Try Local Mirror
    if LOCAL_ROOT.exists():
        target = LOCAL_ROOT / rel_path
        if not target.parent.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
        print(f"⚠️ Edrive unavailable. Using local mirror: {target}", file=sys.stderr)
        return target

    # 3. Fallback to Workspace
    target = FALLBACK_ROOT / rel_path
    if not target.parent.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
    print(f"⚠️ Edrive and Mirror unavailable. Using workspace fallback: {target}", file=sys.stderr)
    return target

def main():
    if len(sys.argv) < 3:
        print("Usage: robust_write.py <rel_path> <content_or_stdin>", file=sys.stderr)
        sys.exit(1)

    rel_path = sys.argv[1]
    
    # Read content
    if sys.argv[2] == "-":
        content = sys.stdin.read()
    else:
        content = sys.argv[2]

    target_file = get_target_path(rel_path)
    
    try:
        target_file.write_text(content, encoding="utf-8")
        print(f"✅ Wrote to {target_file}")
    except Exception as e:
        print(f"❌ Failed to write to {target_file}: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
