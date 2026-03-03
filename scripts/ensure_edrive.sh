#!/usr/bin/env bash
# ensure_edrive.sh - Fixes Edrive mount and symlink issues using sudo
set -euo pipefail

log() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') [edrive-recovery] $1"
}

# 1. Check if the target is already working
if ls /Volumes/Edrive/Projects >/dev/null 2>&1; then
    log "/Volumes/Edrive is fully accessible. Nothing to do."
    exit 0
fi

log "Edrive is not accessible at /Volumes/Edrive. Attempting recovery..."

# 2. Check if it's mounted at the secondary mount point
if ! /sbin/mount | grep -Fq " on /Users/mfethe/EDrive-mount "; then
    log "Not mounted at ~/EDrive-mount. Triggering automount..."
    if [ -x /Users/mfethe/bin/edrive-automount.sh ]; then
        /Users/mfethe/bin/edrive-automount.sh || log "Automount script returned non-zero, but continuing to check."
    else
        log "Automount script missing. Cannot mount."
        exit 1
    fi
fi

# Wait a second to let mount settle
sleep 2

# Check again
if ! /sbin/mount | grep -Fq " on /Users/mfethe/EDrive-mount "; then
    log "Failed to mount at ~/EDrive-mount. Network might be down or Tailscale offline."
    exit 1
fi

log "Mount confirmed at ~/EDrive-mount."

# 3. Ensure the /Volumes/Edrive path exists as a symlink
if [ ! -L /Volumes/Edrive ]; then
    log "Symlink /Volumes/Edrive is missing or broken. Recreating via sudo..."
    
    # Clean up empty directory if it exists and isn't mounted
    if [ -d /Volumes/Edrive ]; then
        if ! /sbin/mount | grep -Fq " on /Volumes/Edrive "; then
            sudo -n rmdir /Volumes/Edrive 2>/dev/null || true
        fi
    fi
    
    # Create the symlink
    sudo -n ln -s /Users/mfethe/EDrive-mount /Volumes/Edrive
    log "Symlink created."
else
    log "Symlink exists but might have been stale. Touching to refresh..."
    touch /Volumes/Edrive 2>/dev/null || true
fi

# 4. Final verification
if ls /Volumes/Edrive/Projects >/dev/null 2>&1; then
    log "SUCCESS: /Volumes/Edrive is fully accessible."
    exit 0
else
    log "ERROR: Still cannot read /Volumes/Edrive/Projects after recovery."
    exit 1
fi
