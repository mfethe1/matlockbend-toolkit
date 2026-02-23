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
if /sbin/mount | grep -q "on ${MOUNT_POINT} "; then
  echo "Already mounted: ${MOUNT_POINT}"
  exit 0
fi

# Newer macOS mount_smbfs may reject uid/gid options; try with options, then fallback.
if /sbin/mount_smbfs -o uid=501,gid=20,dir_mode=0755,file_mode=0644 "$SHARE_URL" "$MOUNT_POINT" 2>/tmp/mount_edrive.err; then
  echo "Mounted EDrive at: ${MOUNT_POINT}"
  exit 0
fi

if grep -qi "option not supported" /tmp/mount_edrive.err; then
  echo "mount_smbfs uid/gid options unsupported on this host; retrying without -o flags..."
  /sbin/mount_smbfs "$SHARE_URL" "$MOUNT_POINT"
  echo "Mounted EDrive at: ${MOUNT_POINT}"
  exit 0
fi

echo "Failed to mount EDrive. Error:"
cat /tmp/mount_edrive.err
exit 1
