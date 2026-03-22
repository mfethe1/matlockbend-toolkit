$query = '{"query":"query { service(id: \"932e463a-c8a9-4134-91e3-846a2e46f97d\") { serviceInstances { edges { node { startCommand } } } } }"}'

# Get token from railway CLI config
$configPath = "$env:USERPROFILE\.railway\config.json"
$config = Get-Content $configPath | ConvertFrom-Json
$token = $config.user.token

$headers = @{
    "Content-Type" = "application/json"
    "Authorization" = "Bearer $token"
}

try {
    $response = Invoke-RestMethod -Uri "https://backboard.railway.app/graphql/v2" -Method Post -Headers $headers -Body $query
    Write-Host "Response:" ($response | ConvertTo-Json -Depth 10)
} catch {
    Write-Host "Error: $($_.Exception.Message)"
    Write-Host "Details: $($_.ErrorDetails.Message)"
}
