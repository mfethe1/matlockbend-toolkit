# JiraFlow Startup Script
# Usage: .\startup.ps1
# Or: powershell -ExecutionPolicy Bypass -File startup.ps1

param(
    [switch]$StopOnly
)

$ErrorActionPreference = "Continue"
$ProjectRoot = $PSScriptRoot

Write-Host "`n=== JiraFlow System Startup ===" -ForegroundColor Cyan

# Step 1: Kill existing processes
Write-Host "`n[1/4] Stopping existing services..." -ForegroundColor Yellow

# Kill processes on port 8000 (backend)
$backendPids = Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique
if ($backendPids) {
    foreach ($procId in $backendPids) {
        Write-Host "  Stopping backend (PID: $procId)..." -ForegroundColor Gray
        Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
    }
    Start-Sleep -Seconds 2
}

# Kill processes on port 3002 (frontend)
$frontendPids = Get-NetTCPConnection -LocalPort 3002 -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique
if ($frontendPids) {
    foreach ($procId in $frontendPids) {
        Write-Host "  Stopping frontend (PID: $procId)..." -ForegroundColor Gray
        Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
    }
    Start-Sleep -Seconds 2
}

Write-Host "  Done." -ForegroundColor Green

if ($StopOnly) {
    Write-Host "`n=== Services Stopped ===" -ForegroundColor Cyan
    exit 0
}

# Step 2: Start Backend
Write-Host "`n[2/4] Starting backend (FastAPI on port 8000)..." -ForegroundColor Yellow
Start-Process -FilePath "cmd.exe" -ArgumentList "/c", "`"$ProjectRoot\start-backend.bat`"" -WindowStyle Minimized
Write-Host "  Backend starting..." -ForegroundColor Gray

# Wait for backend to be ready
$backendReady = $false
for ($i = 1; $i -le 30; $i++) {
    Start-Sleep -Seconds 1
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:8000/health" -UseBasicParsing -TimeoutSec 2 -ErrorAction SilentlyContinue
        if ($response.StatusCode -eq 200) {
            $backendReady = $true
            break
        }
    } catch {}
    if ($i % 5 -eq 0) {
        Write-Host "  Waiting for backend... ($i/30)" -ForegroundColor Gray
    }
}

if ($backendReady) {
    Write-Host "  Backend ready!" -ForegroundColor Green
} else {
    Write-Host "  Backend may still be starting. Check the backend window." -ForegroundColor Yellow
}

# Step 3: Start Frontend
Write-Host "`n[3/4] Starting frontend (Next.js on port 3002)..." -ForegroundColor Yellow
Start-Process -FilePath "cmd.exe" -ArgumentList "/c", "`"$ProjectRoot\start-frontend.bat`"" -WindowStyle Minimized
Write-Host "  Frontend starting..." -ForegroundColor Gray

# Wait for frontend to be ready
$frontendReady = $false
for ($i = 1; $i -le 30; $i++) {
    Start-Sleep -Seconds 1
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:3002" -UseBasicParsing -TimeoutSec 2 -ErrorAction SilentlyContinue
        if ($response.StatusCode -eq 200) {
            $frontendReady = $true
            break
        }
    } catch {}
    if ($i % 5 -eq 0) {
        Write-Host "  Waiting for frontend... ($i/30)" -ForegroundColor Gray
    }
}

if ($frontendReady) {
    Write-Host "  Frontend ready!" -ForegroundColor Green
} else {
    Write-Host "  Frontend may still be starting. Check the frontend window." -ForegroundColor Yellow
}

# Step 4: Summary
Write-Host "`n[4/4] System Status" -ForegroundColor Yellow
Write-Host "  Backend:  http://localhost:8000" -ForegroundColor $(if ($backendReady) { "Green" } else { "Yellow" })
Write-Host "  Frontend: http://localhost:3002" -ForegroundColor $(if ($frontendReady) { "Green" } else { "Yellow" })
Write-Host "  API Docs: http://localhost:8000/docs" -ForegroundColor Gray

Write-Host "`n=== Startup Complete ===" -ForegroundColor Cyan
Write-Host "To stop: .\startup.ps1 -StopOnly`n" -ForegroundColor Gray
