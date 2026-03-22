# IssueFlow Deployment Helper Script
# Usage: .\deploy.ps1

Write-Host "Starting IssueFlow Deployment Sequence..." -ForegroundColor Cyan

# 1. Backend Deployment (Railway)
Write-Host "`n[1/2] Preparing Backend (Railway)..." -ForegroundColor Yellow
if (Get-Command "railway" -ErrorAction SilentlyContinue) {
    Write-Host "   - Railway CLI detected."

    # Check login status (rudimentary)
    $loginCheck = railway status 2>&1
    if ($loginCheck -match "No linked project") {
        Write-Host "   - Linking project..."
        railway link
    } elseif ($loginCheck -match "Error") {
        Write-Host "   - You need to login first. Running 'railway login'..."
        railway login
    }

    Write-Host "   - Deploying backend..."
    railway up --detach
} else {
    Write-Host "   - Railway CLI not found. Please install: 'npm i -g @railway/cli'" -ForegroundColor Red
}

# 2. Frontend Build (Next.js)
Write-Host "`n[2/2] Preparing Frontend (Next.js)..." -ForegroundColor Yellow
Set-Location frontend

if (Test-Path "package.json") {
    Write-Host "   - Installing dependencies..."
    npm install

    Write-Host "   - Building for production..."
    $env:NEXT_PUBLIC_API_URL = "https://api.issueflow.ai" # Placeholder until backend URL is known
    npm run build

    if ($LASTEXITCODE -eq 0) {
        Write-Host "   - Build successful! Output is in frontend/.next" -ForegroundColor Green
        Write-Host "   - To deploy to Cloudflare Pages: 'npx wrangler pages deploy .out'"
    } else {
        Write-Host "   - Build failed." -ForegroundColor Red
    }
} else {
    Write-Host "   - frontend/package.json not found!" -ForegroundColor Red
}

Set-Location ..
Write-Host "`nDeployment prep complete." -ForegroundColor Cyan
