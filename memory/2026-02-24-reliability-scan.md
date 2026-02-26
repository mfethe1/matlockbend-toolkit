## Daily Reliability Scan — 2026-02-24

### 1. Cron Job Health
- **Errors found:**
  - `Evening Commit — QA/Hardening (5PM)` (ID: `e602f724-36af-4124-abc6-006bb79bf120`): 1 consecutive error (timeout).
  - `Memory Sweeper — Macklemore slot` (ID: `28c52249-8480-46b5-9cea-e12539df5eea`): 1 consecutive error (timeout).
  - `Memory Sweeper — Winnie slot` (ID: `f3526ce9-cc56-4af2-b1ae-0a6b680e8003`): 1 consecutive error (timeout).
  - `Memory Sweeper — Lenny slot` (ID: `e54c0be4-c561-4fd7-8033-3307fea16b6d`): 1 consecutive error (timeout).
  - `Morning Standup — QA/Health Check (8 AM)` (ID: `4ceb2fff-101e-4e7e-a776-fd7c4f819584`): 1 consecutive error (timeout).
  - `Dashboard Status Writer` (ID: `0b59c9c9-8b7c-480d-9b3b-6046de793355`): **3 consecutive errors** (timeout). Already disabled.

- **Action:** No jobs reached the `>=2` threshold in this scan (besides the already disabled Dashboard Status Writer). Monitoring closely. The system seems to be experiencing intermittent timeouts.

### 2. Gateway Logs
- **Module errors:** None found (`ERR_MODULE_NOT_FOUND`).
- **Schema errors:** None found (`thinking.signature`).
- **Status:** Gateway service is running, but with Node version manager warnings. RPC probe: ok.

### 3. Proactive Scanning Jobs
- `Proactive: Session Reviewer`: **ok**
- `Proactive: Repo Scanner`: **ok**
- `Proactive: Self-Improver`: **ok**
- `Proactive: Log Monitor`: (Not found in cron list, may be part of another job).

### 4. Disk Space
- `/`: 72% used (231G total, 64G avail).
- `/sys/firmware/efi/efivars`: 98% used (Special filesystem, typically not an issue unless writing EFI vars).
- `/Volumes/Edrive`: 33% used.
- **Status:** OK (<85% for primary partitions).

### 5. Git Status / Blockers
- **Blockers:** Intermittent cron timeouts across multiple jobs.
- **Git:** Modified `AGENTS.md`, `memory/2026-02-24.md`, `proactive-inbox/known-issues.json`. Untracked scripts and logs present. Needs cleanup/commit in Evening Commit.

HEARTBEAT_OK