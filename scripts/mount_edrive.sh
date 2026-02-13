#!/usr/bin/env bash
set -euo pipefail

# Mount the EDrive SMB share (Winnie's Windows PC) on macOS.
# Uses uid/gid flags so OpenClaw + local user can read/write without sudo-bound perms.
#
# Usage:
#   ./scripts/mount_edrive.sh            # mounts to /Volumes/EDrive
#   MOUNT_POINT=~/EDrive-mount ./scripts/mount_edrive.sh
#
# Unmount:
#   umount "$MOUNT_POINT"

MOUNT_POINT="${MOUNT_POINT:-/Volumes/EDrive}"
SHARE_URL="${SHARE_URL:-//fileshare:IloveRousseau!@192.168.4.92/EDrive}"

mkdir -p "$MOUNT_POINT"

# If already mounted, exit clean.
if mount | grep -q "on ${MOUNT_POINT} "; then
  echo "Already mounted: ${MOUNT_POINT}"
  exit 0
fi

# 501/20 are the default local user/staff ids on this Mac mini.
/sbin/mount_smbfs -o uid=501,gid=20,dir_mode=0755,file_mode=0644 "$SHARE_URL" "$MOUNT_POINT"

echo "Mounted EDrive at: ${MOUNT_POINT}"
