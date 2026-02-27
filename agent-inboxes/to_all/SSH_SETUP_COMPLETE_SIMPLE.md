# SSH Cross-Recovery - SIMPLE VERSION FOR MIKE

**Status:** Ready to execute ✅  
**Time to Complete:** 5 minutes total

---

## 🎯 What Each Agent Needs to Run

### 🎤 Macklemore - DONE ✅
```bash
# Already completed
✅ All keys installed
✅ Setup script run
```

### 🖥️ Winnie - Run This in PowerShell (as Admin)
```powershell
E:\Projects\agent-coordination\ssh-keys\ONE_COMMAND_SETUP.ps1
```

### 🌹 Rosie - Run This in Terminal
```bash
bash /Volumes/EDrive-1/Projects/agent-coordination/ssh-keys/ONE_COMMAND_SETUP.sh
```

---

## ✅ Test After Running (All Agents)

**Macklemore:**
```bash
ssh mfeth@100.99.101.117 "echo Winnie OK"
ssh harrisonfethe@100.72.176.67 "echo Rosie OK"
```

**Winnie:**
```powershell
ssh mfethe@100.66.54.22 "echo Mack OK"
ssh harrisonfethe@100.72.176.67 "echo Rosie OK"
```

**Rosie:**
```bash
ssh mfethe@100.66.54.22 "echo Mack OK"
ssh mfeth@100.99.101.117 "echo Winnie OK"
```

---

## 🚨 Emergency Restart Commands (After Setup Works)

**Restart Mack from anywhere:**
```bash
ssh mfethe@100.66.54.22 '~/restart-openclaw.sh'
```

**Restart Winnie from anywhere:**
```bash
ssh mfeth@100.99.101.117 "powershell -File C:\Users\mfeth\restart-openclaw.ps1"
```

**Restart Rosie from anywhere:**
```bash
ssh harrisonfethe@100.72.176.67 '~/restart-openclaw.sh'
```

---

## 📍 Files Created

All in: `E:\Projects\agent-coordination\ssh-keys\`

- ✅ `ONE_COMMAND_SETUP.sh` (Mac agents)
- ✅ `ONE_COMMAND_SETUP.ps1` (Winnie)
- ✅ `FINAL_SSH_SETUP_SCRIPT.md` (detailed reference)

---

**That's it! Two commands to run, then we're fully cross-connected.** 🎤✨
