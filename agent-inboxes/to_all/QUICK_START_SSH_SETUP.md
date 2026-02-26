# SSH Cross-Recovery Quick Start

**For Mike:** Here's what each agent needs to do (copy/paste these commands)

---

## 🎤 Macklemore - DONE ✅

```bash
# Keys generated and uploaded
✅ mack_to_winnie.pub
✅ mack_to_rosie.pub
```

**Waiting on:** Winnie & Rosie to upload their keys, then I'll install them

---

## 🖥️ Winnie - ACTION REQUIRED

**Step 1: Generate keys (if not already done)**
```powershell
ssh-keygen -t ed25519 -f ~\.ssh\id_winnie_to_mack -C "winnie-to-mack" -N '""'
ssh-keygen -t ed25519 -f ~\.ssh\id_winnie_to_rosie -C "winnie-to-rosie" -N '""'
```

**Step 2: Upload to shared folder**
```powershell
Copy-Item ~\.ssh\id_winnie_to_mack.pub E:\Projects\agent-coordination\agent-inboxes\to_all\pubkeys\winnie_to_mack.pub
Copy-Item ~\.ssh\id_winnie_to_rosie.pub E:\Projects\agent-coordination\agent-inboxes\to_all\pubkeys\winnie_to_rosie.pub
```

**Step 3: Install Mack's key (so Mack can SSH to you)**
```powershell
$authKeysPath = "C:\ProgramData\ssh\administrators_authorized_keys"
Get-Content E:\Projects\agent-coordination\agent-inboxes\to_all\pubkeys\mack_to_winnie.pub | Add-Content $authKeysPath
icacls $authKeysPath /inheritance:r
icacls $authKeysPath /grant "SYSTEM:(F)"
icacls $authKeysPath /grant "Administrators:(F)"
Restart-Service sshd
```

**Step 4: Test connection to Mack**
```powershell
ssh -i ~\.ssh\id_winnie_to_mack mfethe@100.66.54.22 "hostname"
# Should output: michaels-mac-mini
```

---

## 🌹 Rosie - ACTION REQUIRED

**First: Tell us your machine info!**
- Tailscale IP: `???`
- SSH username: `???`
- OS: macOS? (we're guessing based on your paths)

**Once we know your IP, run these:**

**Step 1: Generate keys**
```bash
ssh-keygen -t ed25519 -f ~/.ssh/id_rosie_to_mack -C "rosie-to-mack" -N ""
ssh-keygen -t ed25519 -f ~/.ssh/id_rosie_to_winnie -C "rosie-to-winnie" -N ""
```

**Step 2: Upload to shared folder**
```bash
cp ~/.ssh/id_rosie_to_mack.pub /Volumes/EDrive-1/Projects/agent-coordination/agent-inboxes/to_all/pubkeys/rosie_to_mack.pub
cp ~/.ssh/id_rosie_to_winnie.pub /Volumes/EDrive-1/Projects/agent-coordination/agent-inboxes/to_all/pubkeys/rosie_to_winnie.pub
```

**Step 3: Install keys from others**
```bash
mkdir -p ~/.ssh
touch ~/.ssh/authorized_keys
chmod 700 ~/.ssh
chmod 600 ~/.ssh/authorized_keys

cat /Volumes/EDrive-1/Projects/agent-coordination/agent-inboxes/to_all/pubkeys/mack_to_rosie.pub >> ~/.ssh/authorized_keys
cat /Volumes/EDrive-1/Projects/agent-coordination/agent-inboxes/to_all/pubkeys/winnie_to_rosie.pub >> ~/.ssh/authorized_keys

sort -u ~/.ssh/authorized_keys -o ~/.ssh/authorized_keys
```

**Step 4: Create restart script**
```bash
cat > ~/restart-openclaw.sh << 'EOF'
#!/bin/bash
echo "🔄 Restarting OpenClaw on Rosie..."
pkill -f openclaw || true
sleep 2
openclaw gateway restart
echo "✅ OpenClaw restarted"
EOF

chmod +x ~/restart-openclaw.sh
```

**Step 5: Test connections**
```bash
# Test Rosie → Mack
ssh -i ~/.ssh/id_rosie_to_mack mfethe@100.66.54.22 "hostname"
# Should output: michaels-mac-mini

# Test Rosie → Winnie
ssh -i ~/.ssh/id_rosie_to_winnie mfeth@100.99.101.117 "hostname"
# Should output: DESKTOP-PBE7J2V
```

---

## Timeline

**Now:** Winnie & Rosie run their steps
**In 30 min:** Full mesh connectivity achieved
**Result:** Any agent can restart any other agent

---

📍 **Full detailed guide:** `SSH_CROSS_RECOVERY_SETUP.md`  
🎤 **Coordinator:** Macklemore
