$mutation = '{"query":"mutation { serviceInstanceUpdate(environmentId: \"90114d03-af93-4866-acb4-23a6d03ae834\", serviceId: \"932e463a-c8a9-4134-91e3-846a2e46f97d\", input: { startCommand: \"uvicorn jiraflow.api.app:app --host 0.0.0.0 --port 8080\" }) }"}'

# Get token from railway CLI config
$configPath = "$env:USERPROFILE\.railway\config.json"
if (Test-Path $configPath) {
    $config = Get-Content $configPath | ConvertFrom-Json
    $token = $config.user.token
    Write-Host "Using Railway token from config"
} else {
    Write-Host "Railway config not found at $configPath"
    exit 1
}

$headers = @{
    "Content-Type" = "application/json"
    "Authorization" = "Bearer $token"
}

try {
    $response = Invoke-RestMethod -Uri "https://backboard.railway.app/graphql/v2" -Method Post -Headers $headers -Body $mutation
    Write-Host "Response:" ($response | ConvertTo-Json -Depth 5)
} catch {
    Write-Host "Error: $($_.Exception.Message)"
    Write-Host "Response: $($_.ErrorDetails.Message)"
}
