import subprocess
import json
import sys

# Define correct local path (assuming sandbox root is respected)
# Note: Usually OpenClaw sandbox root is ~/openclaw-shared/workspace.
# So absolute path /Users/mfethe/openclaw-shared/workspace/agent_coordination is safe.
LOCAL_PATH = "/Users/mfethe/openclaw-shared/workspace/agent_coordination"

# Jobs to fix
FIXES = {
    "0d4e344f-10d3-4255-8750-a82a9456f893": {
        "message": f"Run daily platform health review: cron reliability, code quality, test coverage, prompt quality, storage usage, data integrity. Use LOCAL coordination paths in {LOCAL_PATH}. Write findings to self_improvement/learnings/LEARNINGS.md and add actionable items to BACKLOG.md. Report concise DID/NEXT/RISK. Do NOT attempt to write to /Volumes/Edrive directly."
    },
    "a02297f0-810d-4171-b8a6-8f5348fd688c": {
        "message": f"Run daily security review with offensive, defensive, data privacy, and operational realism perspectives. Use LOCAL coordination paths in {LOCAL_PATH}. Log recurring error patterns in self_improvement/learnings/ERRORS.md and add mitigations to BACKLOG.md. Do NOT attempt to write to /Volumes/Edrive directly."
    }
}

def update_cron():
    for jid, data in FIXES.items():
        print(f"Updating job {jid}...")
        # openclaw cron edit <id> --message "..."
        try:
            subprocess.run(["/opt/homebrew/bin/openclaw", "cron", "edit", jid, "--message", data["message"]], check=True)
            print(f"✅ Updated {jid}")
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to update {jid}: {e}")

if __name__ == "__main__":
    update_cron()
