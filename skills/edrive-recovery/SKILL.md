# Edrive Recovery Skill

This skill provides an automated recovery workflow for when the `/Volumes/Edrive` path becomes unavailable. The Edrive is a critical shared state hub for agent coordination, mounted over SMB via Tailscale. When the mount fails, drops, or loses its mapping to `/Volumes/Edrive`, agents can use this skill to automatically restore access.

## When to use this skill
- When `ls /Volumes/Edrive/` returns "No such file or directory" or "Permission denied".
- When any script or cron job reports `EDRIVE_DOWN`.
- Before entering "degraded mode". Try this skill first!

## How to execute

Run the recovery script via the `exec` tool. The script will automatically trigger the underlying `edrive-automount.sh` (which handles LAN vs Tailscale fallback) and then forcefully bind it to the expected `/Volumes/Edrive` path using a `sudo` symlink.

```bash
/Users/mfethe/openclaw-shared/workspace/scripts/ensure_edrive.sh
```

## How it works
1. **Verifies Accessibility:** Checks if `/Volumes/Edrive` is already fully accessible. If so, it gracefully exits.
2. **Mount Check:** Checks if the share is mounted at the underlying `~/EDrive-mount` directory.
3. **Automount:** If not mounted, it triggers the system automounter (`~/bin/edrive-automount.sh`) which attempts LAN, then Tailscale.
4. **Symlink Restoration:** If the mount succeeds but is not accessible at `/Volumes/Edrive`, it uses passwordless `sudo` to clean up any dead directory handles and recreates the symbolic link.
5. **Validation:** Performs a final read check to guarantee the filesystem is responsive.

## Troubleshooting
If the script returns an error indicating "Network might be down or Tailscale offline", the Windows host (`100.99.101.117`) is completely unreachable. In that case, an agent should:
1. Note the failure in the daily memory log.
2. Fall back to local paths (e.g., `~/agent_coordination/`).
3. Alert the user that the Windows desktop needs to be woken up or Tailscale needs a restart.
