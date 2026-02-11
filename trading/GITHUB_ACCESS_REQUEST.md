# GitHub Collaborator Access Request

## Repository Details
- **Repo Name:** `jira-flow-trading`
- **Owner:** `michaelfeth`
- **Full URL:** `https://github.com/michaelfeth/jira-flow-trading`
- **Visibility:** Private
- **Current Status:** Exists (confirmed by Michael at 12:34 PM EST)

## Access Needed For

### Collaborator 1: Macklemore (Michael's Mac) [PRIORITY: TODAY]
- **GitHub Username:** `mfethe1`
- **GitHub Profile:** `https://github.com/mfethe1`
- **Email:** `mfethe1@gmail.com`
- **Permission Level:** Write (need push access)
- **Purpose:** Push 9 commits (API fixes, documentation, risk controls)
- **Urgency:** IMMEDIATE - 9 commits ready, tested, waiting only on access

### Collaborator 2: Windows Agent [PRIORITY: TODAY]
- **GitHub Username:** `mfethe1` (same account)
- **GitHub Profile:** `https://github.com/mfethe1`
- **Permission Level:** Write
- **Purpose:** Push Phase 1+2 code from Windows PC
- **Urgency:** IMMEDIATE - code sync blocked 4+ hours

### Collaborator 3: Rosie (Harrison's Mac) [PRIORITY: CAN WAIT]
- **GitHub Username:** `mfethe1` (if using same account)
- **GitHub Profile:** `https://github.com/mfethe1`
- **Permission Level:** Read (for code review)
- **Purpose:** Pull code for sync and review
- **Urgency:** LOW - can pull after Mack/Winnie push

## Steps to Grant Access

### Via GitHub Web UI:
1. Go to: `https://github.com/michaelfeth/jira-flow-trading`
2. Click **Settings** tab
3. Click **Collaborators** (left sidebar under "Access")
4. Click **Add people**
5. Search for: `mfethe1` (or appropriate username)
6. Select **Write** role
7. Click **Add mfethe1 to this repository**

### Via GitHub CLI (if gh is installed):
```bash
cd ~/.openclaw/workspace/trading
gh repo set-default michaelfeth/jira-flow-trading
gh api repos/michaelfeth/jira-flow-trading/collaborators/mfethe1 \
  -X PUT \
  -H "Accept: application/vnd.github.v3+json" \
  -f permission=push
```

### Via Git Command (after access granted):
```bash
# On Mac (Macklemore)
cd /Users/mfethe/openclaw-shared/workspace/trading
git remote set-url origin https://github.com/michaelfeth/jira-flow-trading.git
git push -u origin main
```

## Verification

### Test 1: Verify Access Granted
```bash
# From Mac
git ls-remote https://github.com/michaelfeth/jira-flow-trading.git
# Should return refs, not 404
```

### Test 2: Test Push
```bash
cd /Users/mfethe/openclaw-shared/workspace/trading
git remote -v  # Verify origin points to correct repo
git push -u origin main  # Push all 8 commits
```

### Test 3: Verify Commits Visible
```bash
# Check GitHub web UI or:
gh repo view michaelfeth/jira-flow-trading
# Should show 8+ commits
```

## Authentication Options

### Option A: HTTPS with Personal Access Token (PAT)
1. Generate PAT: `https://github.com/settings/tokens`
2. Scopes needed: `repo` (full control of private repositories)
3. Store token: 
   ```bash
   git config --global credential.helper store
   # On first push, enter username + PAT as password
   ```

### Option B: SSH Keys
1. Generate key: `ssh-keygen -t ed25519 -C "mfethe1@gmail.com"`
2. Add to GitHub: `https://github.com/settings/keys`
3. Update remote:
   ```bash
   git remote set-url origin git@github.com:michaelfeth/jira-flow-trading.git
   ```

### Option C: GitHub CLI (if installed)
```bash
gh auth login
# Follow prompts
```

## Troubleshooting

### Issue: "Repository not found" or 404
- **Cause:** Not added as collaborator yet
- **Fix:** Michael needs to add via Settings → Collaborators

### Issue: "Permission denied"
- **Cause:** Read-only access or not authenticated
- **Fix:** Verify Write access granted, check authentication

### Issue: "Authentication failed"
- **Cause:** Wrong credentials or expired token
- **Fix:** Regenerate PAT or use SSH keys

### Issue: "Could not read Username"
- **Cause:** Credential helper not configured
- **Fix:** Use `git config credential.helper store` or SSH

## Ready-to-Send Message

Once access is verified working:

---

**✅ GitHub Access Confirmed**

- Repo: `michaelfeth/jira-flow-trading`
- Collaborator: `mfethe1` (Write access)
- Status: Tested and working
- Next: Pushing 8 commits now

---

**Last Updated:** 2026-02-11 13:07 EST
**Author:** Macklemore
